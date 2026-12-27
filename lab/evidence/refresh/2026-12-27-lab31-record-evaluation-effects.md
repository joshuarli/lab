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

### Actual result — 2026-12-27 UTC

Corrected control Git blob `07b9f3d7fb3f1cc8f4caa4e6515d6003de78155b`,
SHA-256 `5e96ab3d659a4acda4b19aa9794580bb214e9e85834c612e9f07e433ad960534`.
Published checker exit 0 after the exact three diagnostic fixes. The
actual 68-run source-only matrix completed with no timeout watchdog or
unexpected process failures. An independent comparison against the
registered literal expected stdout/status, fatal diagnostic kind and
source operation/line, signal absence and scratch directory child count
passed **68/68**. All 34 case identities matched byte-for-byte status,
stdout, stderr and directory result between ordinary and requested
forced-frame mode. Direct runs emit no route marker, so these are
requested forced routes, not independent fast/native path witnesses.

- Both total controls: 18 assertions in each mode.
- 11 original/staged case pairs per mode preserve value and trace or the
  expected first fatal operation; 22 deliberately naive transformations
  (11 per mode) changed observable outcomes as predicted.
- Fatal sort changes division-by-zero at `1 / zero` (line 22) to
  integer-overflow at `maximum + one` (line 25); staged source retains
  division at line 28, outer defer printed in all arms. No original compiler
  span-preservation claim across different source snippets.
- Mutation: original/staged row `1,1` with write,read;
  sorted `1,0` with read,write.
- Checked both fail: original/staged `z` first with z-body/z-defer and
  outer-defer; sorted `a` first and never evaluates z. When only a fails,
  same final error message but reordered/skipped z effects and cleanup
  diverge. With both successful, equal record but reversed traces.
- Last-writer elimination: final row remains `99,2`, but a dropped
  overwritten marked operand loses an observation. Dropping a failing
  overwritten division turns exit 3 into successful output 99. Retaining
  original evaluation before final storage preserves the fault.
- Functional update: original and staged failed replacement keep
  `10,20`; a naive earlier partial write leaves `1,20` with identical
  trace. A storage proof cannot authorize early root publication.
- All six scoped-resource arms created two rooted temporary directories,
  read the original contents during each defer, asserted both paths gone,
  and left the private scratch directory empty. Naive sorting changed
  resource/defer trace order.
- All six actual cooperative deadline arms caught Timeout; original and
  staged preserve slow:start,slow:defer and omit field a entirely;
  naive sorted evaluates a before the deadline-triggering field.
  This is not OS signal/complete checkpoint-route qualification.
- Exactly ten fatal rows (five per mode), all expected, with the original
  operation highlighted; remaining 58 status 0, including checked failure
  and deadline cases captured at their declared boundary. No timings,
  native compilation, allocator or product speed claims.

The [path-normalized actual outcomes](2026-12-27-lab31-record-controls.jsonl)
retain each mode, arguments, exit, signal, stdout, complete diagnostic
with source location/expression, scratch child list and process error.
68 JSONL rows, blob `4dc3f979b76c9ea5cfe3834a3ae811251279b52e`,
SHA-256 `f4450a089cba4773e69ab516f6d4bc0317aabf3e0830b0c9cb263e18f8f639c3`.
Unnormalized local raw receipt SHA-256
`e96e70c96fa7b04b18d3901be99d9b081ca191417367ae1e4b4721bbdb3f94cd`.
Only the scratch prefix and executable-location line were normalized.
For reproduction, run each listed `args` in a fresh otherwise empty
directory with exact script and release; normal clears and forced sets
XSH_INTERNAL_TEST_FORCE_FRAMES=1. Resource modes check scratch contents;
deadline retains the five-second outer watchdog. Do not interpret source
rewrites as actual compiler-native optimized execution.

### Current source and receiving decision

Master `3aa4dcb9` full.rs exact inspected Git blob
`db5ff84fc0b9e4da9ceb53a47741f0d2fdd6e84d`;
`checked_record_field_writers` at line 13440 derives last writers in
reverse source order for the type/fact verifier. Its call at 16459
authenticates expected field producer types by those writers; it does not
authenticate erasability of preceding expressions. Current
lower/values.rs:400–477 preserves entry order in BuildExprRow::Record
and update list. Current scalar_calls.rs:1038–1060 and 1830–1877
explicitly segregate field schedule from sorted storage. `ExprRecord`
and `ExprRecordUpdate` flags in schema.rs:998–1005 are zero but the
child operand and frame-control contracts remain. The exact public
EffectSet is a capability bitmask (effects.rs:207); the pure fatal fixture
itself demonstrates that an empty capability bound is not totality.

The source-backed minimal *local* legality contract for this single
optimization is two independent vectors, not a new effect language:
(1) retain source-ordered operand identities, including original error
attributions, checkpoint/observer sequence, checked propagation target,
and ownership/cleanup obligations; (2) a private final field-index map.
A final-writer proof may constrain private materialization; it must not
confer permission to reorder or remove evaluations. Keep the existing
source order including prefix and child evaluation; a private direct
all-Int placement candidate must authenticate exact static width,
no duplicates, complete bijective output index, correct type, no
ownership-bearing values or spreads and no root publication until all
fields succeed. Do not insert new early allocation/failure/cleanup or
change observation routes. Only a separately certified total,
non-owning, immutable scalar read or literal is an erasable candidate,
and even that still requires preserving all observations/checkpoints;
this source experiment does not prove an erasable IR row contract.
Unknown calls, partial arithmetic/indexing, mutable reads, lifetime
operations, checked/fatal failure, cancellation, dynamic widths and
resource scopes fail closed. Nested update root publication remains atomic.

Actual pinned source anchors:

- XTS scanner `first`, scanner.xsh:1075–1076: actual 11-field mixed
  Cursor and nested CursorContext constructor. Not admitted by the
  all-Int scalar RecordReturn path. Earlier layout work must keep
  mixed capability/value lifetime and checked ordering intact.
  Source SHA-256
  `fab47733a0945e05dc84c56c60c101be78666e47215a17830d6ae7792b2da2ca`.
- XTS parser.xsh:3279–3288 `unwrapped` returns two-Int
  `model.Span(start:, end:)` after a loop;
  parser.xsh:10605–10610 `function_declaration_name` instead constructs
  the span with checked addition at the second written operand.
  Even apparently read-only record fields need exact checked
  provenance. Source SHA-256
  `35760066ff3a3d6cfb29f20b16782ca69d169e2ec312f2112a8387f661af9cad`.
- XLD elf/object.xsh:113–131 `read_relocations` builds Relocation with
  four ordered reads, including checked offset arithmetic and nullable
  fallbacks. The schema also has a default optional SourceRelocation
  (contracts/object.xsh:26), so not all-Int scalar admission.
  Source SHA-256
  `f313ae9ea154a63a94c5dac4b145e74d8417287cb46769f99833a04a5b7f9a3c`.
- XLD debug/reader.xsh:6 and 27–43 `Step` has two Int fields, but
  occurs under Result construction in a bounds-checked reader; earlier
  control and exact operand arithmetic must survive. Source SHA-256
  `aa1064b601f700ebce89a468e989aa48ea86b0c504d082541a7448644d6eb34d`.

None of these was modified or executed. There is no measured evidence of
a hot, admitted, wider-than-eight scalar RecordReturn here. Existing
SmallVec inline capacity is eight; eliminating its buffer might merely
remove stack staging or a second pass for narrow records; for wider
records premature destination allocation may itself alter behavior.
The actual current scalar path already preserves the necessary scheduling
distinction. The useful result is therefore a **refined legality contract
and rejection of naive reorder/erase/partial publish**, not a new speed
patch. Reopen a direct-placement implementation only when actual native
or interpreter row attribution identifies a material remaining cost and
the receiving representation owner can qualify exact execution,
observer/error spans, all interruption paths, ownership and matched
consumer results. No general algebra, new compiler build, language change,
production PR or native coverage claim.
