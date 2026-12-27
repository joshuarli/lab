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

## Actual results (2026-12-27 UTC)

Source-frozen fixture hashes:
- v1 bc85087e3cafc848c37a873f2758479d10475b81456d254d74f5b164d652f9e5
- v2 fcb0b1d5914bae8eed8eb31055b2224a65e5626ad2dda79b18dfa1de2edeaf67
- v3 6fe1d56ca41d04e1ffa65c01de87c9fbfa4d403d514144142143661b08a1b843
- v4 a1d40b1c792321bb87b0a31177da52097b98a486b1ab0db8dbb4f18cb921d9ea
- model.mjs 1e417a7f571aee53e425ece1e1187cae70b08068bc6cf12342b3e8bb6e9e3091
- model.json 27d825f320e0f725bfd006ccad227092ab6028c6fa70a9ca97daeff83fb9b39f

Finite model actual result (Node BigInt, never XSH or product timing):
61,720 cases, **789 admitted, zero unsafe**. 1,809 otherwise safe complete
rows from nondivisible lengths: removing the modulo guard is still a change
to the domain contract, not justified by the proof. Removing individual
width, exact-view, index and field conditions admitted 138, 789, 1068 and
1694 unsafe cases respectively. Example tuples format
(known L,stride,item,field offset,width,actual view L,absolute offset):
width (3,3,0,0,3,3,0); stale view (1,1,0,0,1,0,0);
item (0,1,-1,0,1,0,-1); field (1,1,0,-1,1,1,-1).
Identity control uses a stale empty view; does not model real aliasing.
No claim of exhaustive 64-bit enumeration; arithmetic proof is separate.

Published executable actual `xsht check controls-v4.xsh` exit 0.
Five normal and five correctly marker-set executions (canonical
XSH_INTERNAL_TEST_FORCE_FRAMES=1) matched bitwise stdout/stderr and status.
Previous typo-marked five runs excluded. Actual stdout, exit and semantic
trace receipt (SHA256 of JSON array with only start_time_us and duration_us
removed, all event links, spans and payloads otherwise unchanged):

| Mode | Exit | Exact stdout (newline terminated) | Events | canonical trace SHA256 |
|---|---:|---|---:|---|
| valid | 0 | rows: 1027,2055; empty; signed | 16 | 06e0b14c4803c9b1287e30de08220828f04c8f1f029d0edc7ce4864b84143b20 |
| partial | 0 | partial: 5 | 6 | 70eedcf974488abd0214851421b1d296e7fd0b8e364a070b6b85f1e12a7dd1e4 |
| stale | 0 | stale-view: [1027,null]; equal-length shift: 770 | 12 | c34b800600302856c01eb4b389e0e2d71398b9f4e36cc3d9e1102ec4afac5e2f |
| invalid | 0 | invalid width/offset; descending range | 12 | bf0a37f06a51c07b29b8758d9e2cef49b458f2120aae0f698e0d337f6370210b |
| fault | 3 | before\ncleanup | 9 | b7bc675a68a517020247568bd931219a0ba765ec10f2ff00b4de30b2bd145e83 |

Exact standalone normal-vs-canonical-marker stdout SHA256 by mode:
valid bd3be6bfd0757940b50461ccc5c4ca64dc39c84ed79e2a705de38c56266cc4de;
partial b6cab622e62bfd16b70a3a167f7fc484898d54941359c48375479f3a8ba90bda;
stale f3ea5e678d3a890e8409471290914f2c172b30156f89f08054a28225be9db073;
invalid f1044f9a69a568e5446c95abaee3ae740cbc7d80abf3ea95c9bd893a077b614a;
fault b9651b8d1a776a8d9cb81d5749a6a5a298b8d91d6a6bf9c0474b714b1f3303f6.
Four successes empty stderr; error stderr SHA256
5341cc0ec0e97515a3809049fa4bfeffe24e256126b13e5f8a1e773aabb8afad
contains executable path and integer overflow at controls-v4.xsh:23:42–48.
No module read event after fault; cleanup core.print occurred before
runtime.error. Partial returned before any byte read. Stale-view retained first
row, second read returned Null; equal-length shifted view read different
value, demonstrating identity is semantic, not merely a length. Endian/sign
controls pass; negative range yields 0,-1.

Ten actual raw traces (normal/marker-set for each mode) matched
stdout/stderr/status within trace mode and exact canonical event arrays.
Two actual valid-mode published observer profiles completed, both complete
true, zero dropped/omitted, no opaque regions; normal profile SHA256
68727622a8f89af830889280873d49f9958cf82b8bf1fc0de8f2a10e2e7dcf8f,
marker-set 5b2b5150ec7ba6d90ea8c79e2504e216399f49cc6111cd5fc4cbccba2199083c.
Source shows marker is read by evaluator at eval.rs:5231, but these reports
have no explicit route field; no direct frame-route coverage claim. Neither
trace nor profile establishes cancellation scheduling or candidate parity.

No compiler built, no optimized program produced or measured, no consumer
changes, no accepted performance or shipping claim.
