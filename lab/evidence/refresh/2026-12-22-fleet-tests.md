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

## Proposal

[Buildlib #142](https://github.com/laputa-systems/buildlib/pull/142)
proposes a regression for the original module. The
[INT4 guest](2026-12-22-int4.md#guest-deliveries) supplied the
[first passing edit](2026-12-22-proposals/parents/settle_tests.patch).
It exercised a verification failure in addition to probe and apply
failures. Call three reached the 2,048-token cap with an incomplete
tool call. FX recovered on the next request. The first observed edit
passed with no judge feedback. The last request used 21,134 prompt
tokens. The guest delivered one proposal in six calls.

I applied it to `a8dee71a38360e7cddea279087b05653615a4d54` and
[revised the test](2026-12-22-proposals/parents/settle_tests-reviewed.patch)
for review. I replaced a string-based variant helper with typed
assertions, removed a redundant task and annotation, used the callback
argument to check the task name and asserted exactly three causes.
Both versions pass on the original and detect all seven changed
implementations. Count one model delivery. The submitted 43-line
addition at `e650045b262a5d6d420e64c3247a5660d0812555` includes my
edits. Human review and merge are separate outcomes.

### Caller checks

Use the Linux arm64 XSH and XSHT releases from Buildlib's two
`bootstrap/*-runtime.lock` files at the parent above. Verify their
lengths and SHA-256 digests with the project's bootstrap verifier.
The toolchain revision was `88bad0d59cdda37b04ee8ba4f6c0cccbb165cc59`.
This separate consumer check uses the fleet version. The agent and
independent mutation judge both used the matched guidance pair.

In a fresh offline Code Mode boundary, stage only the XSH configuration
and four modules with their repository layout read-only. Use empty
fixture and test directories and a writable temporary directory. Run
from `src/buildlib/xsh` for the parent and each proposed change.

```sh
xsht check ./check_graph.xsh ./check_graph_test.xsh ./task_runner.xsh ./task_runner_test.xsh
xsht test -j 1 ./check_graph_test.xsh ./task_runner_test.xsh
xsht lint ./check_graph_test.xsh
```

The two suites with the new test passed all 18 tests on both proposals.
The parent has 17 tests. All four modules checked. Broad lint exits
1 on the parent with 67 findings and seven notes. The raw test added
two findings. The reviewed change restored the parent's diagnostic
list, excluding elapsed time. This is an affected-module check.
The whole fleet has not been requalified.
