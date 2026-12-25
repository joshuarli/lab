import io
import json
from types import SimpleNamespace

import pytest

import fleet_reader
import fleet_tickets as fleet


def block(old: str, new: str) -> str:
    return f"<<<<<<< SEARCH\n{old}=======\n{new}>>>>>>> REPLACE\n"


def test_replacements_are_found_in_the_original_and_may_delete_lines():
    module = "a\nb\nc\nd\n"
    reply = "Here:\n" + block("d\n", "a\n") + block("a\nb\n", "") + "done"
    assert fleet.apply(module, reply) == "c\na\n"


@pytest.mark.parametrize("reply, message", [
    ("just text", "no replacement block"),
    (block("x\n", "y\n"), "block 1 occurs 0 times"),
    (block("a\n", "y\n"), "block 1 occurs 2 times"),
    (block("\n", "y\n"), "block 1 occurs 0 times"),
    (block("a\nb\n", "y\n") + block("b\n", "z\n"), "overlap"),
])
def test_a_reply_that_does_not_apply_says_why(reply, message):
    with pytest.raises(ValueError, match=message):
        fleet.apply("a\nb\n\na\n", reply)


def test_declarations_show_interfaces_without_bodies():
    source = """## Adds.
export pure add(
  a: Int,
  b: Int,
) -> Int {
  secret(a, b)
}

pure secret(a: Int, b: Int) -> Int { a + b }

export type Row = {
  name: Str,
}
export const LIMIT = 3
"""
    assert fleet.declarations(source) == "## Adds.\nexport pure add(\n  a: Int,\n  b: Int,\n) -> Int\nexport type Row = {\n  name: Str,\n}\nexport const LIMIT = 3"


def record(kind: str, **payload) -> str:
    return json.dumps(dict(payload_type=kind, payload=payload))


USAGE = record("run.usage", models=[dict(model=fleet.MODEL, input_tokens=7, output_tokens=5)])


def test_a_completed_call_gives_its_text_and_tokens():
    stdout = "\n".join([USAGE, record("run.terminal.completed", terminal="completed", text="hello")])
    assert fleet.reply_from(stdout) == ("hello", 7, 5)


@pytest.mark.parametrize("records", [
    [USAGE],
    [USAGE, record("run.terminal.failed", terminal="failed", reason="quota")],
    [record("run.terminal.completed", terminal="completed", text="x")],
    [record("task.lifecycle.proposed", event=dict(task_kind="shell.exec")), USAGE, record("run.terminal.completed", terminal="completed", text="x")],
])
def test_a_call_that_is_not_one_plain_answer_is_lost(records):
    with pytest.raises(fleet.LostCall):
        fleet.reply_from("\n".join(records))


def test_every_ticket_runs_twice_in_each_arm_and_has_a_text():
    tickets = json.loads((fleet.LAB / "tasks/fleet-tickets.json").read_text())
    trials = fleet.order(tickets)
    assert len({(trial.ticket, trial.arm, trial.sample) for trial in trials}) == len(trials) == 80
    assert [trial.arm for trial in trials[:4]] == ["B", "C", "C", "B"]
    assert list(fleet.texts()) == [ticket["name"] for ticket in tickets]


def test_both_sets_have_a_text_for_every_ticket_and_share_no_module():
    first, second = (json.loads((fleet.LAB / f"tasks/{name}.json").read_text()) for name in ("fleet-tickets", "fleet-tickets-2"))
    assert list(fleet.texts("fleet-ticket-texts-2")) == [ticket["name"] for ticket in second]
    assert not {(ticket["repository"], ticket["module"]) for ticket in first} & {(ticket["repository"], ticket["module"]) for ticket in second}


def test_a_session_is_kept_in_the_run_and_not_with_the_users_own(tmp_path, monkeypatch):
    calls = []

    def run(command, env, stdout, **_):
        calls.append((command, env))
        stdout.write(b"{}")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(fleet.subprocess, "run", run)
    monkeypatch.setattr(fleet, "reply_from", lambda _: ("reply", 1, 1))
    author = fleet.Author(tmp_path)
    author.ask("one", "text", "an-id")
    author.ask("two", "text")
    (kept, state), (single, plain) = calls
    assert kept[kept.index("--session-id") + 1] == "an-id" and "--no-session-log" not in kept
    assert all(state[name].startswith(str(tmp_path)) for name in ("XDG_STATE_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"))
    assert "--no-session-log" in single and "--session-id" not in single and "XDG_DATA_HOME" not in plain


def answered(*output, status="completed", model=fleet.LUNA):
    return dict(status=status, model=model, output=list(output), usage=dict(input_tokens=7, output_tokens=5))


def message(text):
    return dict(type="message", role="assistant", content=[dict(type="output_text", text=text)])


@pytest.fixture
def luna(tmp_path, monkeypatch):
    monkeypatch.setattr(fleet.subprocess, "run", lambda *_, **__: SimpleNamespace(returncode=0, stdout="sk-secret\n"))
    monkeypatch.setattr(fleet.time, "sleep", lambda _: None)
    return fleet.Luna(tmp_path, "the rules")


def test_luna_gets_the_kept_exchange_and_no_tools(luna, monkeypatch, tmp_path):
    sent, thought = [], dict(type="reasoning", encrypted_content="x")
    monkeypatch.setattr(luna, "send", lambda body: sent.append(body) or answered(thought, message("first")))
    assert luna.ask("one", "question", "an-id") == ("first\n", 7, 5)
    luna.ask("two", "news", "an-id")
    luna.ask("three", "alone")
    assert all("tools" not in body and body["store"] is False and body["max_output_tokens"] == fleet.LONGEST_ANSWER for body in sent)
    assert sent[1]["input"] == [*sent[0]["input"], thought, message("first"), dict(role="user", content="news")]
    assert [item["role"] for item in sent[2]["input"]] == ["developer", "user"]
    assert "sk-secret" not in "".join(path.read_text() for path in tmp_path.rglob("*") if path.is_file())


@pytest.mark.parametrize("response", [answered(message("cut"), status="incomplete"), answered(message("x"), model="gpt-6.2-sol"),
                                      answered(dict(type="web_search_call"), message("x")), None, [], dict(status="completed"),
                                      answered(message("x")) | dict(usage=None), answered(dict(type="message", content=[dict(type="audio")]))])
def test_an_answer_that_is_not_lunas_own_whole_text_is_lost(response):
    with pytest.raises(fleet.LostCall):
        fleet.answer_from(response)


@pytest.mark.parametrize("status", ["completed", "incomplete"])
def test_an_answer_ends_with_its_first_command(status):
    first, last = message("<command>\nls\n</command>") | dict(phase="commentary"), message("<done/>")
    answer = fleet.answer_from(answered(message("I look."), first, dict(type="reasoning"), last, status=status))
    assert answer.text == "I look.\n<command>\nls\n</command>\n" and answer.kept == [message("I look."), first | dict(phase="final_answer")]
    assert fleet.answer_from(answered(message("I read it."), message("No defects."))).text == "I read it.\nNo defects.\n"


def test_an_answer_of_another_model_than_the_one_asked_is_lost():
    assert fleet.answer_from(answered(message("x"), model=fleet.SOL), fleet.SOL).text == "x\n"
    with pytest.raises(fleet.LostCall):
        fleet.answer_from(answered(message("x")), fleet.SOL)


def test_the_price_of_a_reading_counts_each_kind_of_token_once():
    usage = dict(input_tokens=1_000_000, output_tokens=100_000, input_tokens_details=dict(cached_tokens=300_000, cache_write_tokens=500_000))
    assert fleet_reader.cost(usage) == pytest.approx(0.2 * 2 + 0.3 * 0.1 + 0.5 * 2.5 + 0.1 * 10)


class Reader:
    def __init__(self, out, reply=None):
        (out / "calls").mkdir(exist_ok=True)
        self.out, self.reply, self.asked = out, reply, []

    def ask(self, name, prompt):
        self.asked.append(name)
        call = self.out / "calls" / name
        call.mkdir(exist_ok=True)
        (call / "prompt.md").write_text(prompt)
        if self.reply is None:
            raise fleet.LostCall("cut")
        usage = dict(input_tokens=10, output_tokens=10, input_tokens_details=dict(cached_tokens=0, cache_write_tokens=0))
        (call / "response.json").write_text(json.dumps(answered(message(self.reply), model=fleet.SOL) | dict(usage=usage)))
        return self.reply, 10, 10


def test_a_replay_goes_on_with_the_prompts_that_have_no_valid_answer(tmp_path):
    prompts = dict(one="1", two="2")
    with pytest.raises(SystemExit):
        fleet_reader.replay(prompts, Reader(tmp_path), 5)
    (tmp_path / "calls/one/response.json").write_text(json.dumps(answered(message("x"), model=fleet.LUNA)))
    first, second = Reader(tmp_path, "No defects."), Reader(tmp_path, "No defects.")
    fleet_reader.replay(prompts, first, 5)
    fleet_reader.replay(prompts, second, 5)
    assert (first.asked, second.asked) == (["one", "two"], [])


@pytest.mark.parametrize("response", [None, "{", '{"usage": null}'])
def test_a_lost_reading_counts_as_the_most_it_can_have_cost(tmp_path, response):
    lost = tmp_path / "calls/interrupted-1-one"
    lost.mkdir(parents=True)
    (lost / "prompt.md").write_text("prompt")
    if response:
        (lost / "response.json").write_text(response)
    each, reader = fleet_reader.reserve("prompt"), Reader(tmp_path, "No defects.")
    with pytest.raises(SystemExit):
        fleet_reader.replay(dict(one="prompt"), reader, each * 1.9)
    assert not reader.asked
    fleet_reader.replay(dict(one="prompt"), reader, each * 2.1)
    assert reader.asked == ["one"]


def test_an_error_whose_body_cannot_be_read_loses_the_call(luna, monkeypatch):
    class Cut(io.BytesIO):
        def read(self, *_):
            raise TimeoutError

    def refuse(request, timeout):
        raise fleet.urllib.error.HTTPError(request.full_url, 503, "", {}, Cut())

    monkeypatch.setattr(fleet.urllib.request, "build_opener", lambda *_: SimpleNamespace(open=refuse))
    with pytest.raises(fleet.LostCall):
        luna.send({})


@pytest.mark.parametrize("status,code,tries", [(429, "rate_limit_exceeded", 4), (503, None, 4), (400, "invalid_response", 4), (400, "invalid_prompt", 1), (429, "insufficient_quota", 1), (401, "invalid_api_key", 1),
                                               (302, None, 1)])
def test_luna_waits_only_for_errors_that_pass(luna, monkeypatch, status, code, tries):
    calls = []

    def refuse(request, timeout):
        calls.append(request)
        raise fleet.urllib.error.HTTPError(request.full_url, status, "", {}, io.BytesIO(json.dumps(dict(error=dict(code=code, message="sk-secret"))).encode()))

    monkeypatch.setattr(fleet.urllib.request, "build_opener", lambda *_: SimpleNamespace(open=refuse))
    with pytest.raises(fleet.LostCall) as lost:
        luna.send({})
    assert len(calls) == tries and "sk-secret" not in str(lost.value)


def test_the_call_limit_stops_the_author(tmp_path):
    with pytest.raises(fleet.BudgetSpent):
        fleet.Author(tmp_path, limit=0).ask("one", "text")


def test_an_unreadable_judgement_is_not_charged_to_the_author(tmp_path, monkeypatch):
    class Author:
        out = tmp_path

        def ask(self, name, text):
            (tmp_path / "calls" / name).mkdir(parents=True)
            return block("a\n", "b\n"), 1, 1

    def unreadable(*_):
        raise json.JSONDecodeError("cut", "", 0)

    (tmp_path / "m.xsh").write_text("a\n")
    monkeypatch.setattr(fleet, "judge", unreadable)
    trial = fleet.Trial("t", "B", 1)
    with pytest.raises(json.JSONDecodeError):
        fleet.attempt_trial(trial, "t-B1", Author(), tmp_path, tmp_path, dict(module="m.xsh"), "", "")
    assert trial.verdicts == []


def test_a_resumed_trial_keeps_the_interrupted_call_in_the_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(fleet.Path, "home", lambda: tmp_path / "home")
    author = fleet.Author(tmp_path)
    (tmp_path / "calls/one").mkdir()
    monkeypatch.setattr(fleet.subprocess, "run", lambda *_, **__: fleet.subprocess.CompletedProcess([], 1))
    with pytest.raises(fleet.LostCall):
        author.ask("one", "text")
    assert len(list(tmp_path.glob("calls/*"))) == 2
