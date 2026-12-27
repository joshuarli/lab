# LAB-31 — record storage liveness vs ordered evaluation

[Task](../../../docs/research/LAB-31-record-evaluation-effects.md).
Frozen Lab parent `28e4696d3d85e7d8b1794ae3cdc9e7a7bda11ce2`.
This is separate from LAB19 invariant motion, LAB23 consuming forwarders,
LAB25 capability lifetime, and LAB14 representation. No new core build.

## Registered hypothesis and decision (before execution)

Canonical physical storage and the last-writer map describe *where* a
record value ends up; they do not justify moving or dropping source
evaluations. A compiler-local rule should separate an ordered event
schedule (including eval/fail/cleanup/observation) from deferred/private
final field storage. Only a strictly certified total, immutable, non-owning
scalar read or literal can be a possible erased dead operand; even that
requires exact checkpoint and observer preservation not tested in source
analogues. A safer first transformation for an all-Int unique-field
record evaluates every field once in original order and writes each result
to its known private final slot, with publication only on success.
Unknown, effectful, potentially failing, allocating/owning or
mutable-dependent operations fail closed. No reordering of spreads,
checked paths, or general record arguments.

Inputs: XSH actual master `3aa4dcb9692136f1fd0b3797653a0c4a6fd69639`,
published XSH `4201fdd5ccafb958839a81aa25558a671ed31d9c` x86 static
Crabc xsh SHA-256
`67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`;
xsht
`07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`.
Real XTS `296bb3346211fa91a6b28aeca644ea636430ac5c` and XLD
`3c24a3806746e683fd7143967e9364ff6dd4b2e8` source anchors, not executed.
Current-master and published exact Git blobs agree for SPEC
87451d5087f31484f99752149397312b863c1f1e, effects.rs
6cefc88287662e0e32934bdf666bf16944ba15aa, lower/values.rs
58eacfed190c5f64ee55a0e60065570375aebc05 and scalar_calls.rs
bf72266eb97f06726d0c01a15774a39277f7f69e; schema.rs differs
(e6243cdd master vs 12730eb3 release) and lowered_ops.rs differs
(4ecb349f vs 26a6c819), so do not assert full source/runtime equivalence.
Current SPEC 6.4: every record entry evaluates exactly once in source order,
even when overwritten; functional updates publish nothing on failure.
Scalar RecordReturn eval_record_return explicitly fills SmallVec in lexical
field order then allocates sorted RecordVec, while its compiler side
constructs a sorted index map and rejects duplicate names. The typed
checked_record_field_writers proof maps last writers, not evaluation
liveness; ExprRecord zero capability flags are not a totality proof.

Frozen [independently-authored control source](../../../docs/research/patches-lab31/controls.xsh),
commit d627bbdb28312eaceb58ef2cbae77c964f5efbe1, Git blob
8cb38c033c65401505129dedecd249c22cdc15c1. No generated/author programs,
no real fleet execution, no external fixture subprocess or network.
Only resource modes create private cwd-relative ./scratch, check absent
then allocate temporary rooted directories and observe exact scoped cleanup.
Run `xsht check controls.xsh`, then `xsh controls.xsh -- <mode> [args]`
under a fresh private cwd for each invocation, ordinary and
`XSH_INTERNAL_TEST_FORCE_FRAMES=1`. Preserve stdout, stderr, exit, source
operation identity for faults, resource cleanup and actual forced marker
where emitted. No exact source location parity claim across edited source
arms: distinguish original operation vs changed order. Do not weaken
semantic controls to force a pass. If checker rejects a fixture spelling,
record diagnostic and append one bounded mechanical syntax correction
before runtime; no altered decision rule.

### Fixed oracle

All stdout outputs here are line-based, newline terminated. For each row,
original and staged must match expected values/traces. Sorted/elided/partial
are deliberately invalid except the total control. Status 0/stderr empty
unless fatal noted. No runtime performance interpretation.

| Family / arguments | Original and staged | Deliberately naive arm |
| --- | --- | --- |
| total | 18 equalities (nine total immutable reorder and nine overwrite/elision) | both permitted within source semantic scope |
| fatal / 0 9223372036854775807 | rc3, stdout outer-defer, division-by-zero operation is first | sorted rc3, integer-overflow first and outer-defer |
| effect | 5,9; z,a | sorted 5,9; a,z |
| mutation | 1,1; write,read | sorted 1,0; read,write |
| checked no no | z; z:body,z:defer,outer:defer | sorted a; a:body,a:defer,outer:defer |
| checked yes no | a; z:body,z:defer,a:body,a:defer,outer:defer | sorted a; a:body,a:defer,outer:defer |
| checked yes yes | 7,7; z:body,z:defer,a:body,a:defer,outer:defer | sorted 7,7; a:body,a:defer,z:body,z:defer,outer:defer |
| overwrite | 99,2; dead | elided 99,2; blank trace |
| overwrite-fatal / 0 | rc3, no stdout, division-by-zero at discarded operand | elided rc0 stdout 99 |
| update | 10,20; z,a:body,a:defer (no partial publication) | partial-invalid 1,20; same trace |
| resource | 4,4; z:body,z:defer,a:body,a:defer; both released | sorted 4,4; a:body,a:defer,z:body,z:defer; both released |
| deadline | slow:start,slow:defer; timeout | sorted a,slow:start,slow:defer; timeout |

The bounded list is 34 invocations per evaluator mode (including nine
checked invocations), no repetitions for performance. Timeout arm uses
actual 100ms deadline and 3s sleep; external per-invocation watchdog 5s
prevents hangs. Serial low-priority CPU, no compiler, model, sealed tasks,
or unrelated fleet operation. The deadline demonstrates owned cleanup
and ordering on this cooperative path only, not external OS signal parity.
If the release's forced-frame marker is not emitted for a control, label
it a requested rather than witnessed forced route; no artificial marker.
No timing figures used.

Decision: **refine** only if every original/staged pair and negative
control behaves according to the independent oracle, and current source
has a concrete unverified allocation/ordered-effect optimization seam;
otherwise reject instruction reordering/dead-operand elision or defer on a
failed oracle. Direct storage placement with identical source schedule is
not a shipping change or measured benefit. Preserve current observer/poll,
failure spans, partial publication, width/hidden fields, alias/cleanup
contracts. Generalization requires actual typed verifier integration,
observation and interruption evidence, and matched real product benefit
above noise. No such experiment on this host.

## Results

Pending.

### Bounded syntax correction before any runtime execution

The initial checker exited 2, exactly three check.bare-print-ident diagnostics:
lines 91 `print e.message`, 172 `print row.z`, 179 `print base.z`.
The text lacks required dollar shorthand for bare print field access.
Original fixture SHA-256
`60281ccc99af306367622a8a8176a504b13dc2f7449a3ddde77dd8cb5d76dc94`.
Change only these three expressions to `print $e.message`,
`print $row.z`, and `print $base.z`, as the checker explicitly recommends;
no oracle, operation, order or runtime behavior change. No runtime arm has
run. Check exact corrected source once before execution.
