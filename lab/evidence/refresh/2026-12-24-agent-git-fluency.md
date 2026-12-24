# Do fleet agents waste model calls on Git?

Result for [LAB-1](../../../docs/research/LAB-1-agent-git-fluency.md), 2026-12-24.
**Outcome: defer.** There is too little to save, so no live trial was run. The
stop rule was committed in `3d8e95f` before anything was counted.

## Usage

[`git_usage.py`](../../git_usage.py) read every local Claude Code and Codex
session and the 15 bridge worker sessions that had a shell. It prints totals
only.

| Agent | Sessions | Model calls | Run some Git | Run only Git | Git-only right after Git-only |
| --- | ---: | ---: | ---: | ---: | ---: |
| Claude Code coordinator | 19 | 6,533 | 2,588 (40%) | 71 (1.1%) | 5 (0.1%) |
| Codex coordinator | 4 | 9,328 | 2,890 (31%) | 73 (0.8%) | 9 (0.1%) |
| Bridge workers | 15 | 1,419 | 240 (17%) | 92 (6.5%) | 19 (1.3%) |

Agents use Git all the time, but they put it in the same call as other work.
A skill or a typed operation can only remove a call that does nothing else.
The last column counts the calls that a better recipe could most clearly have
joined to the one before.

The rule was to stop when avoidable Git calls are under 2% of all calls. By
the last column every group is under it. Coordinators are under it even if
every Git-only call could go. Workers are not: their ceiling is 6.5%, and half
of those calls run `add` and `commit`.

## Published benchmark

VCBench at `5f895b7` (MIT) reports two different units.

| Report | Unit | Plain Git |
| --- | --- | --- |
| July, tasks 1 to 6 | Mean Git commands | 8 to 18, but 30 to 48 for multi-amend and split commit |
| September, tasks 7 to 13 | Median model calls | 2 to 5, usually level with GitButler or lower |

The large gains are in rewriting history. The fleet reserves that for the
coordinator, and `rebase` is not among the common Git-only commands.

## Preflight

The lane ran all 13 tasks offline in a container, with one Git binary. The
unmodified verifiers accepted every native Git solution and rejected one wrong
state for each task. A second run gave the same result. For tasks 2 to 5 the
wrong state was an unsolved fixture with one extra commit, which is a weak
check. The image had Git 2.39.5, not the fleet's version.

Upstream verifiers never look at hooks or the reflog, and most do not fully
check the index. The guards allow `--no-verify`. A pass there does not show
that an agent followed fleet policy. Tasks 2 to 6 and 10 to 12 also need
rebases, amends or merges that fleet workers may not do.

usr states rules for these operations without a command to run: staging part
of a file, reviewing a branch without a terminal, resolving a conflict, and
recovering from a failed hook.

The container, its check script, the task table and the per-verifier gaps with
line references are in commit `49ca6fe`. They were removed afterwards because
nothing uses them while the study is deferred.

## Limits

- 38 sessions from one person's Mac, and most calls come from long coordinator
  campaigns. Only 15 worker sessions had a shell.
- Calls are the only cost measured. Wrong commits, lost edits and bad conflict
  resolutions were not counted, nor were the tokens of long diffs.
- The classifier reads command text. Two hand-checked samples of about 50 calls
  each found errors that were then fixed: turns that also polled, and commit
  messages containing a semicolon.

## Reopen when

- Git-only calls pass 5% for coordinators, or 10% for workers over at least 50
  sessions.
- Agents are seen losing work or committing the wrong files. That would be a
  study of correctness, not of call counts.
- XSH or xgit needs a tested contract for Git operations. Start from `49ca6fe`.
