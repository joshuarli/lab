import io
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


def test_a_cut_patch_is_never_judged():
    class Cut:
        def run(self, _):
            return 0, "x" * 1_000_000

    with pytest.raises(LostCall):
        agent.patch_of(Cut())


def test_a_lost_trial_runs_once_more(tmp_path, monkeypatch):
    bench = agent.Bench(tmp_path, tmp_path, tmp_path, tmp_path, "", {}, {})
    turns = []

    def trial(ticket, text, author, turn):
        turns.append(turn)
        raise LostCall("gone")

    monkeypatch.setattr(bench, "trial", trial)
    result = bench.run({"name": "t"}, "", None)
    assert turns == ["", "-again"]
    assert (result.verdict, result.lost) == (None, "gone; gone")
