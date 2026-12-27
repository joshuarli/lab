# LAB-53 pre-registration

Pinned current XSH source `ff1c5833289462e40959fb4693743d6e137d8235`; exact observed blobs
for all eight inspected files (local byte match):
- bytes.rs 0cd07a7f25e198608e0d7c835f6cad8417c360d7
- lowered_run.rs 8d0730aec9e7e71c25774301a7ae706fc57c67e1
- indexed/full/verify_schemes/producers.rs 5220800fd3ff9ac405669e21b84d26eee919a238
- indexed/full.rs db5ff84fc0b9e4da9ceb53a47741f0d2fdd6e84d
- lowered_ops.rs 4ecb349f1dded3708c4d989fbc1a6c0601b1b56e
- eval.rs 03166204ce054d00fe25ed527964c8d54e4ed24b
- lower/scalar.rs 7b1883173ae33a0d23fbbb0e170e5a5279e3d4bf
- SPEC.md 87451d5087f31484f99752149397312b863c1f1e

Published runtime/control (distinct source revision):
`4201fdd5ccafb958839a81aa25558a671ed31d9c`, static x86-64 Crabc release:
xsh SHA-256 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d;
xsht SHA-256 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.

Consumers contextual only: LAB42 XLD source 3c24a3806746e683fd7143967e9364ff6dd4b2e8,
LAB51 source contract. No new consumer execution or source edit. No timing.

Frozen fixture `docs/research/patches-lab53/controls.xsh`: check once, run
valid/partial/stale/invalid/fault normal and with XSH_FORCE_FRAMES=1. Record
exit, stdout, stderr hashes. Trace these cases with raw JSONL, compare exact
observable execution; trace reports actual interpreter only. Expect four
positive modes exit zero, overflow nonzero before the read with cleanup and
no unreachable marker; no native route inference. Any fixture syntax error
is a test-authoring failure and requires explicit append-only correction, not
a product discrepancy.

Frozen `model.mjs`: BigInt arithmetic independent of XSH and direct oracle
offset/end/width checks. Lengths 0..16 plus MAX-8, MAX-1, MAX (i64);
stride1..8, field -1..stride+1, widths1,2,3,4,8, every small item from -1
through q+1, selected edge items for huge q, same and stale (actual empty)
view. Zero admitted-invalid; positive witnesses for omitted width, exact
view, loop-index, field-bound requirements; positive safe complete rows
despite nondivisible malformed tail. This does not prove a compiler, view
identity, arithmetic lowering, observer or runtime optimization. Retain
domain guard even though quotient alone suffices for completed-row bounds.

Reject any demonstrated counterexample to the specific certificate. If
controls pass, derive mathematical proof and bounded implementation
contract; hold all actual implementation absent a production owner,
compiler verification, matched observer/interrupt qualification and actual
consumer benefit. No core build, no XSH/XLD writes, no new model calls.

## Fixture correction before execution
Frozen v1 check was rejected by the actual checker (exit 2): mixed list inferred
Int/Null and equality List[Int] vs List[Int?]; nested nominal error constructor
pattern unknown. No execution attempted. Correction v2 fixes list contextual
types and uses explicit error kind narrowing and payload; no input or
expectations changed. V1 remains archived. Finite model passed independently;
no changes to model.

V2 also checker-rejected (exit 2) at detached `else`; V3 joins the `} else`
on one line, otherwise exact same source and expectations. No execution yet.

V3 check also rejected direct `.size` access on narrowed error (exit 2). V4
uses the documented exact error payload pattern `Err(RowError.Partial {size})`
and the same payload assertion. No runtime trial yet; no altered prediction.

V4 checker accepted; first ten execution attempts confirmed predicted output
and exit, but source audit detected prereg force-marker typo. `src/runtime/eval.rs:312`
requires XSH_INTERNAL_TEST_FORCE_FRAMES=1, not XSH_FORCE_FRAMES. First mislabeled
forced attempts do NOT count as forced-route evidence. Repeat only using
canonical marker plus witness in actual observer output. No changed fixture.
