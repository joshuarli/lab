# Can a local agent contribute a missing Buildlib regression?

The [task runner](https://github.com/laputa-systems/buildlib/blob/a8dee71a38360e7cddea279087b05653615a4d54/src/buildlib/xsh/task_runner.xsh#L207-L218)
uses the original error variant to distinguish command failures and
startup failures. The graph tests at this revision cover outcomes,
ordering and concurrency. They do not call `settle` directly. This is
a live test contribution opportunity. The earlier [implementation
exercise](2026-12-22-integration.md#editing-a-complete-module) used
a historical parent. Both tickets concern the same API. Keep them in
development.

## Contract before authoring

Run the guidance pair with the [manual guest inputs](../../README.md#manual-guest-queue)
and official Glimmer INT4. Use one fresh guest, the usual 12 calls
and one final submission. No task-specific hints, judge feedback or
existing model solutions. Keep the two input files pinned together
at Buildlib `a8dee71a38360e7cddea279087b05653615a4d54`.

```sh
python3 lab/autonomy.py "$OUT" --int4 "$SPLASH" --tasks settle_tests --aid none --tools check
```

The initial shell copy creates the original 11,538-byte test suite
as `solution.xsh` and a 9,889-byte local import for checking. Both
come from the task file. The independent judge ignores the guest's
copy of the import. Require an unchanged prefix and one new test named
`test_settle_preserves_typed_causes`.

1. Run the original module with its native configuration, all eleven
   original tests and the new test. Require 12 completions and exit 0.
2. Run the exact new test in a fresh directory for each of seven
   separate changes to Buildlib. Drop the cause, erase its type while
   preserving its message, change the task key, make legacy outcomes
   disagree, or attach a spurious cause to a conflict, a blocked task
   or a current task.
3. Require the exact test's `case_finished` event to report failure
   and a completed run with exit 1 on every changed implementation.
   Compile failures, missing tests, skips and timeouts earn no credit.
4. Review the source separately for relevance, type and payload checks,
   a deterministic graph, serial and parallel execution and the absence
   of unrelated edits. Reapply to the current parent and repeat the
   surrounding module checks before submitting for human review.

The [offline driver](../../xsh/causes_driver.xsh) is run only by Code
Mode. To check the grader, run the following with the same environment.

```sh
.work/venv-task/bin/python -m pytest -q lab/test_xsh_history.py lab/test_autonomy.py \
  -k 'causes or scripted_module_edit'
```

The positive control rejects every changed implementation. Removing its
type assertions lets the message-preserving change escape. A scripted
guest appends a trivial assertion. It passes all 12 tests, survives
every changed implementation and earns no proposal.
