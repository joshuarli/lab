# LAB-53: Verify immutable byte-view row bounds relationally
Status: completed
Priority: P0
Effort: S

LAB42 established a real XLD guarded header-reader improvement. LAB51 rejected
additional symbol/relocation source rewrites because the actual direct reads
already use optional native scalar read functions. This study asks whether a
single sound local compiler certificate could prove the bounds of fixed-width
row reads in both shapes without source rewrites. No compiler build or product
change; no claim of speed or accepted implementation.

- Audit current exact producer evidence, range and Bytes lowering/verification.
- Independently model exact-view length, positive fixed stride, quotient,
  half-open loop item, field offset and supported read width using finite
  arbitrary-precision adversarial enumeration; prove signed representability.
- Separately check actual published XSH bounded loop, malformed row, empty,
  stale sliced view, equal-length shifted slice, invalid read widths/offsets,
  negative range, signedness, overflow and outer cleanup in ordinary and
  forced-frame modes. Preserve actual observer evidence, not measured speed.
- Reject if certificate is redundant, admits invalid fields or suppresses
  checked error, first fault, evaluation, observer/poll/defer effects.
- Refine only if a narrow owner-bound authenticated witness can be verified
  by existing producer machinery. Missing modulo guard is not inherently
  unsafe for complete rows but must retain malformed-input behavior. No
  unchecked pointers, wide language proof framework or compiler prototype.

See [registration](../../lab/evidence/refresh/2026-12-27-lab53-immutable-view-bounds.md).

## Source audit and precise certificate

All relevant inspected file blobs matched the pinned current XSH revision.
`ProducerPrefixContext::optional_path_is_narrowed` verifies owner/range,
binding identity and bounded path (producers.rs:1293); declaration/loop
path proofs and snapshots use existing write-invalidation evidence
(producers.rs:1935,1960 and indexed/full.rs test
`optional_field_guard_outside_a_loop_requires_the_loop_to_preserve_the_path`).
This is a real existing structural proof seam, **not** a relational length
solver. `IndexedConfiguredRangeBounds` (indexed/full.rs:21300+) authenticates
actual factory/type/slots; existing nonfallible Range tests concern the Int
bound's type, not mathematical inequalities. Validated Range is a unary
interval, not a relation between a view length and a loop index. The direct
ScanBytes lowering (lower/scalar.rs:778+) is a narrow recognized stats loop,
not generic bounds inference, and its distinct poll cadence cannot be reused
as this rule.

`read_int_bits` (modules/bytes.rs:809–852) validates nonnegative offset,
exact width in {1,2,4,8}, and saturating end within the **actual** slice.
Unsigned reads zero extend smaller widths, but width8 is bits cast to i64;
signed reads preserve sign extension and exact endian convention.
`read_int_le` returns Option; lowered_run.rs:3106–3112 returns Int or Null;
there is no established general unchecked variant. `LoweredBytesView`
(eval.rs:2485+) has Arc backing and separate start/end, so same Arc or same
length is not sufficient to identify the read. A marker that merely asserts
"pure conversion" is not an authenticated bounds witness.

### Arithmetic proof (not verified compiler)

Let exact immutable byte-view v have representable length L, 0 ≤ L ≤ MAX
(i64 MAX), and compile-time stride W > 0. Existing source-domain validation
L % W == 0 dominates the loop and its checked error stays. q = L/W ≥ 0.
Authenticate actual one-argument counted `range(q)` producer and exact
current item i with 0 ≤ i < q, no coercion or substitution. SPEC says negative
range counts down; do not apply without the nonnegative quotient proof.
For a literal field offset o≥0 and supported width w∈{1,2,4,8}, require
o+w≤W (constant arithmetic checked at compile time). Then
0 ≤ iW ≤ iW+o ≤ iW+o+w ≤ (i+1)W ≤ qW ≤ L ≤ MAX.
All original multiplication/addition operands/results are representable, and
the read cannot be out of bounds. L%W==0 is unnecessary for the arithmetic
(last inequality holds for floor quotient) but mandatory for preserving
the original malformed data response. For one guarded row (LAB42 header
shape), derive the same local interval by dominating short-circuited tests
0≤at≤L and L-at≥W, yielding at+o+w≤L. Never compute L-at before
the appropriate dominating comparison; do not remove the existing guard,
domain check or alter its first-failure/observer order.

Minimal future implementation witness reconstructs from typed IR and actual
producer/store, not a trusted serialized Boolean: exact lexical owner and
producer identity, exact view binding/version (incl slice start/end), actual
len producer, dominating guard/quotient facts, authenticated counted-range
item or guarded base, literal stride/field/width and original read call
identity/type, with invalidation on writes/rebind/escape unknown to compiler,
nonmatching producer/path, conditional branch, mutable alias, split-view,
unsupported width or arithmetic overflow. Across loops reuse structural
path-invalidation only as applicable; refuse if proof cannot be reconstructed
within normal verifier budget. Same exact typed operation and safe slice
semantics; initially keep actual read and specialize only the impossible
Null/fallback path in an optional-result context where observers and faults
remain identical. Do not skip operand evaluation, domain error, iterator
creation/allocation, native accessor semantics, interrupt/cancellation poll,
defer or observer events; do not promote to unchecked pointer dereference.
The certificate proves bounds only, not independent invariance or purity,
signed decoding, error elision, alignment, exact field format or cost.

### Decision

**Refine restricted compiler-verifier design; no implementation yet.**
LAB42's independently measured actual source optimization remains evidence,
not a new gain attributed here (13,731 header_at calls, nine checked reader
helper sites 123,579 calls, historical 3,956,224 attributed allocation bytes).
LAB51 already uses direct symbol/relocation reads with zero direct allocations
at 262,712 calls; do not optimize that again merely because the proof exists.
The model and actual published control confirm the distinction between local
bounds proof and broader effects; no measured benefit from compiler
transformation. See [actual evidence](../../lab/evidence/refresh/2026-12-27-lab53-immutable-view-bounds.md#actual-results-2026-12-27-utc).

Reopen only with an actual typed emitter/FullVerifier seam and representative
remaining hot guarded-read wrappers. Candidate gates include forged proof
owner/path/length/slice/stride/width, rebinding, interrupted prefix, invalid
tail, zero count, negative range, signed extremes, checked arithmetic,
actual malformed-file exact first diagnostic and observer ordering,
complete native-vs-baseline XLD real current fixture + matched CPU/alloc
economics, static musl/Crabc x86 and ARM control. Until then a finite
mathematical model and interpreter controls are not qualification.
