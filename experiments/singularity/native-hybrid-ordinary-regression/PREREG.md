# Shallow ordinary call effect controls, prospective only

Anchor: XSH master ed6672896e713b85393110267d030d65f04df7c6, actual
ordinary release 34d13701b43f9850420efc98e68b0f87bec74565. Reuse
Lab #240 and #242 exact pure/Error and typed result/path controls unchanged.
Existing production tests already cover effectful result fallback, failed
record update and operand faults: tests/xsh/fallback-blocks.xsh
test_error_fallback_evaluates_result_once_before_handler,
tests/xsh/record-update.xsh
test_record_update_failure_stops_later_rhs_and_keeps_published_value,
tests/xsh/inferred-body-order.xsh
test_inferred_operands_fail_where_they_are_evaluated.
This is narrower than those: one named shallow caller and one named leaf,
one visible stdout marker, no fallback body/default/update/cleanup.
Use it only to provide inline mixed-call candidate ordinary comparison,
not as a new general language assertion or evidence of native admission.
No host, network, filesystem side effect, process, recursion, dynamic
dispatch/privilege, or boundary bypass. The candidate is not part of this
experiment. The only authored observable effect is stdout.

Each independent complete source contains exactly one invocation of leaf
and caller in the tested execution. Independent arithmetic oracle:
10 / 2 = 5, plus 1 = 6; one fixed nominal Err Held("held") survives caller
unchanged and matches Err arm; division at n=0 traps before result or
outer print, so exactly one entered line and no value line. The exact
stdout/status for each are frozen in EXPECTED.json. No output line is
ignored, reordered, normalized or counted by substring.
Fault primary span is the six ASCII bytes of "10 / n", line 3 columns
3–8 inclusive; XSH's prior observed diagnostic uses exclusive end
column, so 3:3–3:9. Require actual primary diagnostic location and the
matching runtime summary, then exact raw stderr equality between both
routes. Retain all caller/trace information emitted, do not invent
additional stack frames that ordinary checked-fault diagnostics omit.
Existing #242 ordinary sort/concat runtime summary and direct-operand
fault span establish this diagnostic format.

Check via official xsht check --format json exact source, status0, no
JSON diagnostics; ordinary xsh execution only on checker success. Both
default and XSH_INTERNAL_TEST_FORCE_FRAMES=1, same executable, source,
cwd. First unexpected check/exit/stdout/diagnostic or route-divergence
stops entire experiment; no edit/retry. Preserve exact raw stdout/stderr
and command receipt even on failure. No generated native module,
candidate dispatch, compiler build or production change. This is only
ordinary correct-behavior reference; effectful calls may deliberately
be held by proposed bounded native boundary.

Each process 1GiB AS, 1MiB output file cap, timeout 5s. No core dumps.
Isolated empty HOME/TMPDIR, LC_ALL C.UTF-8, cache off. 1.5GiB available
memory and 64MiB disk floor checked prior to each prospective child.
Expected 2 version + 6 checks + 6 ordinary executions maximum, serial
only after root and independent peer approval. No runtime during freeze.
