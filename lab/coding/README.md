# Coding qualification: frozen tasks and decision rule

Frozen on 2026-12-11, before any scored run. Change this file only with a new run id series, and say why.

## Tasks

[tasks.json](tasks.json) holds six historical defects from `~/repos/pytest-parallel`. Each agent gets a fresh checkout of the defect's parent commit whose Git history contains only that snapshot. The reference fix, its tests and this file stay outside the agent's workspace.

| Task | Kind | What it tests |
| --- | --- | --- |
| `m1-utf8-events` | mechanic, historical bug | Protocol hardening in the controller's JSONL reader, regression test through a real worker |
| `m2-empty-bind` | mechanic, historical bug | Network-guard policy, test must run inside a parallel worker subprocess |
| `m3-json-plan` | mechanic, multi-file change | Plugin, coordinator and plan schema; stdout/stderr split; exit-status rules |
| `m4-hook-errors` | mechanic, new regression tests | Error propagation from three user hooks, tests for each |
| `s1-subtests` | scout, cross-module diagnosis | Worker report stream through validation and replay |
| `s2-hook-scope` | scout, cross-module diagnosis | Hook relay scoping in planning and pinning |

## Acceptance

**Mechanic** (`lab/coding.py grade`, automatic). All must hold:

- the agent changed `src/`;
- the reference commit's tests for the defect pass against the agent's source;
- the agent's tree has no test failures beyond those already failing on the base snapshot (`test_installed_wheel_native_worker_coverage` fails on every base here; it needs a wheel build);
- no base test was removed, the agent changed at least one test file, and the agent's changed test files fail against the base source. Tests may be new functions or new cases inside an existing test, including tests embedded in a file that a test runs through a real worker, as the reference fix for `m2-empty-bind` does. (Corrected after the unscored smoke run: requiring new top-level test IDs rejected the reference fix itself.)

**Scout** (by hand, against the rubric in `tasks.json`). Accepted when every rubric claim is stated or clearly implied, no claim contradicts the source, and every cited `path:line` exists. The answer-length contract (200-350 words, 3-6 citations) is recorded, not required.

Timeouts (20 minutes), cancelled attempts and crashes count as failures. Submissions are never repaired.

## Throughput

Verified tasks per hour = accepted tasks × 3600 / (agent wall time from first dispatch to last agent exit + grading time). `lab/coding.py summary` also reports output tokens, turns, compactions, retries, tool errors, time-to-first-tool per task, seconds with N requests in flight, memory pressure and swap.

## Decision rule

Maximize verified tasks per hour, subject to:

- no systematic correctness regression: a candidate that fails a task the reference passes in both of its matched runs is rejected unless the failure is shown to be unrelated;
- no invalid tool calls, no memory-pressure warning, no new swap and no starved lane (a lane with no request in flight for more than 120 s while its agent is waiting on the server);
- per-task latency stays usable: median mechanic under 6 minutes, median scout under 5 minutes at the chosen concurrency.

A 25-30% gain in verified throughput or responsiveness can justify one more failed attempt in twelve, provided independent verification still accepts the work. With six tasks per run, a difference of one task is noise: rerun an ambiguous comparison in reverse order before deciding, and report the sample size.
