import json

import pytest

import fleet_live as live
import fleet_tickets as fleet


class Machine:
    def __init__(self, *_):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def run(self, _):
        return 0, "diff --git a/x.xsh b/x.xsh\n"


class Author(fleet.Calls):
    def __init__(self, out, failures):
        super().__init__(out)
        self.failures = failures

    def ask(self, name, text, session=None):
        call = self.begin(name, text)
        if self.failures:
            self.failures -= 1
            raise fleet.LostCall("no answer")
        usage = dict(input_tokens=1_000_000, output_tokens=0, input_tokens_details=dict(cached_tokens=1_000_000, cache_write_tokens=0))
        (call / "response.json").write_text(json.dumps(dict(usage=usage)))
        return "<done/>", 0, 0


@pytest.mark.parametrize("failures, outcome, replies, dollars", [(0, "done", 1, 0.01), (1, "done", 1, 0.01 + live.most()), (2, "lost", 0, 2 * live.most())])
def test_a_lost_trial_runs_once_more_and_its_calls_count(tmp_path, monkeypatch, failures, outcome, replies, dollars):
    monkeypatch.setattr(live.agent, "Guest", Machine)
    for turn in ("", "-again"):
        (tmp_path / "trials" / ("t" + turn)).mkdir(parents=True)
    trial, patch = live.solve(dict(name="t"), "text", Author(tmp_path, failures), None, None, None, "guide")
    assert (trial.outcome, trial.replies, trial.dollars) == (outcome, replies, pytest.approx(dollars))
    assert trial.changed == (["x.xsh"] if patch else [])


def test_no_call_starts_that_could_pass_the_limit(tmp_path, monkeypatch):
    author = object.__new__(live.Author)
    fleet.Calls.__init__(author, tmp_path)
    monkeypatch.setattr(fleet.Luna, "ask", lambda *_: "asked")
    assert author.ask("one", "text") == "asked"
    for number in range(int(live.LUNA_DOLLARS / live.most())):
        author.begin(f"lost-{number}", "text")
    with pytest.raises(fleet.BudgetSpent):
        author.ask("two", "text")
