import json

import pytest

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
