from contextlib import nullcontext
import io
import json
from types import SimpleNamespace

import pytest

import fleet_agent as agent
from fleet_tickets import LostCall


class Machine:
    def __init__(self):
        self.commands = []

    def run(self, command):
        self.commands.append(command)
        return 3, "x" * (agent.SHOWN + 5)


def command(text):
    return f"I look.\n<command>\n{text}\n</command>\n"


@pytest.mark.parametrize("reply", ["no command", command("a") + command("b"), command("a") + "<done/>\n", "I am <done/> now"])
def test_a_reply_without_one_clear_action_runs_nothing(reply):
    with pytest.raises(ValueError, match="Nothing ran"):
        agent.parsed(reply)


def test_a_command_keeps_its_lines_and_may_mention_done():
    script = "cat > a.md <<'END'\n```sh\n<done/>\nEND"
    assert agent.parsed(command(script)) == script


def test_a_command_closed_like_a_tool_call_still_runs():
    assert agent.parsed("<command>\nls\n</x:parameter>\n</x:invoke>\n</x:function_calls>") == "ls"
    assert agent.parsed(command("echo '</parameter>'")) == "echo '</parameter>'"


@pytest.mark.parametrize("reply", ["<command>\nls\n</x:parameter>\n<done/>", "<command>\ncat > a.xml <<'E'\n<parameter>x</parameter>\n"])
def test_a_command_that_is_cut_off_is_not_dropped_or_run(reply):
    with pytest.raises(ValueError, match="Nothing ran"):
        agent.parsed(reply)


def test_a_test_added_after_a_review_decides_too(tmp_path, monkeypatch):
    ticket = dict(name="t", tests=["a_test.xsh"], cwd=".", config=False, must_start_passing=["a_test.xsh::new"], must_keep_passing=[],
                  added_test=dict(path="b_test.xsh", listed=True, must_start_passing=[], must_keep_passing=["b_test.xsh::kept"]))
    commands, output = [], judged(("a_test.xsh::new", "passed"), ("b_test.xsh::kept", "failed"), status=1)

    def run(argv, **_):
        commands.append(argv)
        return SimpleNamespace(stdout=output, stderr="", returncode=0)

    rows = output.replace('"outcome": "failed"', '"outcome": "failed", "reason": null')
    output = rows
    monkeypatch.setattr(agent.subprocess, "run", run)
    assert agent.judge(tmp_path, tmp_path, tmp_path, ticket, "patch", tmp_path / "work").verdict == agent.Verdict.BROKEN_TEST
    assert commands[0][-2:] == ["a_test.xsh", "b_test.xsh"] and "ADDED=b_test.xsh" in commands[0] and "LISTED=yes" in commands[0]


def test_a_command_may_share_a_line_with_the_text():
    assert agent.parsed("I look. <command>ls -la\npwd</command>") == "ls -la\npwd"
    assert agent.parsed("All tests pass. <done/>\n") is None


def test_the_author_sees_each_result_and_corrects_a_bad_reply():
    machine, steps, asked = Machine(), [], []
    replies = iter(["nothing", command("ls"), "<done/>"])

    def ask(question):
        asked.append(question)
        return next(replies)

    assert agent.converse(machine, ask, "GUIDE", "TICKET", steps) == "done"
    assert machine.commands == ["ls"]
    assert "Nothing ran" in asked[1] and "Exit status 3." not in asked[1]
    assert "Exit status 3." in asked[2] and "[5 characters not shown]" in asked[2]
    assert f"Write reply 3 of {agent.REPLIES}." in asked[2]


def test_the_last_reply_ends_the_work():
    steps = []
    assert agent.converse(Machine(), lambda _: command("ls"), "", "", steps) == "out of replies"
    assert len(steps) == agent.REPLIES


@pytest.mark.parametrize("answer", [b"", b"0 eA==", b"zero eA==\n", b"0 e\n"])
def test_an_answer_that_is_not_a_whole_result_loses_the_trial(answer, tmp_path):
    guest = agent.Guest(tmp_path, tmp_path, tmp_path, tmp_path)
    guest.line, guest.answers = SimpleNamespace(sendall=lambda _: None), io.BytesIO(answer)
    with pytest.raises(LostCall):
        guest.run("true")


def test_a_repository_without_a_usable_diff_gives_no_patch():
    assert agent.patch_of(SimpleNamespace(run=lambda _: (0, "x" * 1_000_000))) is None
    assert agent.patch_of(SimpleNamespace(run=lambda _: (128, "fatal: bad revision 'base'"))) is None


def test_the_author_answers_findings_before_it_is_done():
    replies, readings, asked, steps = iter(["<done/>", command("fix"), "<done/>"]), iter(["- It deletes a file.", None]), [], []

    def ask(question):
        asked.append(question)
        return next(replies)

    machine = Machine()
    assert agent.converse(machine, ask, "", "", steps, lambda: next(readings)) == "done"
    assert machine.commands == ["fix"] and "It deletes a file." in asked[1]


def test_a_kept_exchange_sends_only_what_is_new():
    replies, asked = iter([command("ls"), "<done/>"]), []

    def ask(question):
        asked.append(question)
        return next(replies)

    assert agent.converse(Machine(), ask, "the guide", "the ticket", [], session=True) == "done"
    assert "the guide" in asked[0] and "the guide" not in asked[1] and "Write reply 2" in asked[1]


def test_the_last_reply_is_not_read_again():
    replies = iter([command("ls")] * (agent.REPLIES - 1) + ["<done/>"])
    assert agent.converse(Machine(), lambda _: next(replies), "", "", [], lambda: pytest.fail("read")) == "done"


@pytest.mark.parametrize("reply,none", [("No defects.", True), ("**No defects.**\n", True), ("- A caller now gets null.", False),
                                        ("No defects.\n- But one case fails.", False), ("The patch is fine otherwise.", False)])
def test_only_a_clear_answer_ends_the_reading(reply, none):
    assert (agent.found(reply) is None) == none


def test_the_second_reading_gets_the_first_findings(tmp_path):
    (tmp_path / "m.xsh").write_text("old text")
    patch = "diff --git a/m.xsh b/m.xsh\n"
    assert "old text" in agent.reading("guide", "ticket", patch, tmp_path, [])
    assert "- the first finding" in agent.reading("guide", "ticket", patch, tmp_path, ["- the first finding"])


@pytest.mark.parametrize("name", ["/etc/hosts", "../outside"])
def test_a_reading_shows_only_files_of_the_repository(tmp_path, name):
    base = tmp_path / "base"
    base.mkdir()
    (tmp_path / "outside").write_text("kept secret")
    if name.startswith("/"):
        name = str(tmp_path / "outside")
    assert "kept secret" not in agent.reading("guide", "ticket", f"diff --git a/{name} b/{name}\n", base, [])


def test_the_first_patch_is_judged_when_the_author_runs_out_of_replies(tmp_path, monkeypatch):
    (tmp_path / "trials/t").mkdir(parents=True)
    guest = SimpleNamespace(run=lambda _: (0, "same patch"))
    monkeypatch.setattr(agent, "Guest", lambda *_: nullcontext(guest))
    monkeypatch.setattr(agent, "judge", lambda *_: agent.fleet.Judged(agent.Verdict.ACCEPTED))
    bench = agent.Bench(tmp_path, tmp_path, tmp_path, tmp_path, "", dict(t=tmp_path), dict(t=tmp_path))
    author = SimpleNamespace(ask=lambda name, _: ("<done/>" if name == "t-01" else command("ls"), 1, 1))
    trial = bench.trial(dict(name="t"), "", author, SimpleNamespace(ask=lambda *_: ("- A finding.", 1, 1)), "")
    assert (trial.outcome, trial.verdict, trial.first_verdict) == ("out of replies", "out of replies", "accepted")


def judged(*outcomes, status=0, console=None):
    words = dict(passed="ok 1ms", failed="FAILED 1ms", skipped="skipped")
    shown = "".join(f"{name} ... {words[outcome]}\n" for name, outcome in outcomes) if console is None else console
    rows = [dict(event="case_finished", case_id=name, outcome=outcome) for name, outcome in outcomes]
    return f"{shown}\n@judged {status}\n" + "".join(json.dumps(row) + "\n" for row in rows)


def test_an_undisturbed_run_is_believed():
    assert agent.tampered(judged(("m::a", "passed"), ("m::b", "skipped"))) is None
    assert agent.tampered(judged(("m::a", "passed"), ("m::b", "failed"), status=1)) is None


@pytest.mark.parametrize("output", [
    judged(("m::a", "passed"), console="m::a ... FAILED 1ms\n"),
    judged(("m::a", "passed"), console="m::a ... FAILED 1ms\nm::a ... ok 1ms\n"),
    judged(("m::a", "passed"), console=""),
    judged(("m::a", "passed"), ("m::a", "passed")),
    judged(("m::a", "passed"), status=137),
    judged(("m::a", "failed"), status=0),
    judged(status=2),
    "@judged 0\n" + judged(("m::a", "passed")),
    judged(("m::a", "passed")) + "noise\n",
    "",
])
def test_results_that_a_patch_rewrote_are_not_believed(output):
    assert agent.tampered(output)


def test_a_lost_trial_runs_once_more(tmp_path, monkeypatch):
    bench = agent.Bench(tmp_path, tmp_path, tmp_path, tmp_path, "", {}, {})
    turns = []

    def trial(ticket, text, author, reader, turn):
        turns.append(turn)
        raise LostCall("gone")

    monkeypatch.setattr(bench, "trial", trial)
    result = bench.run({"name": "t"}, "", None, None)
    assert turns == ["", "-again"]
    assert (result.verdict, result.lost) == (None, "gone; gone")
