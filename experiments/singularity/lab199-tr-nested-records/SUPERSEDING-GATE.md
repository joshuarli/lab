# Authorized one-row scope extension of historical gate

Recorded before any rerun of the treatment. The immutable original 30-source
schema135-090 input and accepted historical raw output remain in the previous
LAB194/LAB198 archive. Stage1's first actual treatment replay at exact frozen
candidate passed the preceding historical chunks, then failed this batch rc1
solely on `scope-nested-type`. Its raw stdout/stderr/exit and the accepted
original raw stdout are preserved independently in `evidence/first-treatment`.
No compiler source changes were made in response to this failure.

The original source declares `type Inner = {x: Int}`, then `type Outer =
{inner: Inner}` and returns scalar 1. Actual earlier pinned production was
already successful; the old oracle intentionally required a bounded compiler
refusal `record-fields`, not an XSH type error. General ordered nested schema
admission directly changes this scope and cannot remain an unconditional
refusal without a special case. The frozen stage1 depth4/256-row declaration
positives also intentionally use unused schemas. Root explicitly authorized
exactly this one historical scope row to become a prospective positive for
stage1; no other historical row, oracle, raw output, semantics, cap or hold may
change. This is not a claim of original 1567-row byte equality.

`schema135-090.superseding.json` changes only that row's `oracle` from `refuse`
to `success`; verify semantic JSON equality of every other row and every
other field, and preserve exact original source bytes. The stage1 controller
must compare every remaining raw Program JSONL byte to the accepted prior
batch, and require the one deliberately changed row admitted with scalar
output 1, identical logical fuel/results in all four modes, ordinary default
and explicit4096, both host routes, and explicit16384 unchanged-consumption
control. `scope-extension.json` isolates the original source for actual
pinned production default/forced and candidate mode/route replay. Actual
product checker failures are never executed. All 11 prior holds remain
intact; previous 64 refusal scope becomes 63 preserved + one newly admitted
reference-positive. The new historical summary should be 1302 success,
189 runtime, 2 budget, 63 refusals, 11 holds, 4479 mode comparisons and
5972 default==explicit4096 mode equalities, with the other 1566 source rows
exactly unchanged. Any additional deviation stops qualification; no further
reclassification without a new independent gate and explicit root approval.
