# LAB84 preregistration — private byte-builder proof

Current exact XSH 35e375a971999a07faafd7267932d69277ee4d91, source inspected with matching
previous local file blobs:
src/modules/bytes.rs 0cd07a7f25e198608e0d7c835f6cad8417c360d7,
lowered_run.rs 8d0730aec9e7e71c25774301a7ae706fc57c67e1,
lowered_ops.rs 4ecb349f1dded3708c4d989fbc1a6c0601b1b56e,
indexed/full/hand_over.rs e3201938ff99905b80be255c95e114aad73f73f2,
SPEC.md 87451d5087f31484f99752149397312b863c1f1e.
bytes.zero:116 uses checked signed nonnegative length/usize conversion,
try_reserve_exact with catchable Err, then initializes zeros. with_bytes_arc
291 validates patch_range394 (usize try conversion, checked addition,
end≤len) and Arc::make_mut; preserves input old value on failure.
lowered_bytes_with_bytes accepts BytesView exact slice, materializes owned
Arc and restores original view on invalid patch; lowered_bytes_value reads
actual slice (separate from backing identity). lower concat accepts typed
List[Bytes] and uses native concat. SPEC assignment Str/Bytes immutable
and earlier aliases retain old values. Hand-over proof special-cases
`bytes.with_bytes(data,...) ?? data` with restoration on failure; cannot
assume no allocation or unique alias from spelling. Original zero
allocation is checked and not freely removable. LAB75 source experiment
did not preserve original per-byte poll/allocator schedule; LAB67 actual
late signal/cleanup counterexample forbids blanket fusion.

Published experiment runtime distinct from source: exact 4201fdd5ccafb958839a81aa25558a671ed31d9c
x86 static Crabc xsh SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
No actual consumer input mutation or benchmark, no compiler/native.

Frozen model.mjs:
- representable signed domain 0≤N≤MAX, checked offset/length
  0≤start≤N, 0≤length≤N−start. Independent mathematical oracle uses exact
  unbounded sum; test N∈{0,1,7,MAX−2,MAX}, start∈{-1,0,1,6,7,MAX−1,MAX},
  len∈{0,1,2,7,MAX}. Exact agreement; overflow wrap and negative-offset
  omission actual counterexamples; empty start=N accepted.
- Exhaustive small N=0..6, all 0,1,2 patches, start−1..N+1,
  length0..3, ordinal-distinct fixed bytes. Independent reference ordered
  overwrite array vs disjoint certificate sorted positive chunks/zero
  gaps/trailing fill. All admitted exact bytes, invalid ranges refuse,
  positive overlaps (source allowed) refuse; naive overlap sorted chunk
  attempt has actual divergence. Include all 6 triple permutations with
  touching intervals and terminal empty. Actual source data snapshot length
  and model exact view/version premise; reject stale view/forged length,
  builder-feedback, invalid byte, negative length. Every false owner/escape/
  feedback/observer/view/allocation premise, truthy wrong type/extra fact
  refuses. Empty patches retain check/evaluation, only physical bytes absent.
- Independent modeled source/candidate schedule on same three unordered
  disjoint patches (incl zero terminal): reserve event, per-zero logical
  poll, source-order prepare owned handle/defer-read/release, bounds,
  per-write logical poll, publish-poll and publish, outer defer. Inject
  error/cancellation at every explicit modeled check/poll/reserve and nil.
  Candidate physical output only reconstructed at final publication;
  reserve/checkpoints logical replay (not actual runtime instrumentation).
  One accepted candidate all exact terminal/output/ordered events/owners;
  deliberately broken late-reserve, omit zero/write poll, sorted evaluation,
  omit empty, drop cleanup, publish early each ≥1 counterexample. Model
  does not authenticate proof facts or solve allocation exhaustion,
  cleanup failure suppression, concurrency/resource transfers or actual
  checkpoint mapping; reject these unsupported shapes in compiler.

Frozen controls.xsh (actual source analogues):
- Check once each exact source. Run ordinary and
  XSH_INTERNAL_TEST_FORCE_FRAMES=1 independent reference vs plan: valid
  unordered actual view patches and terminal empty, bad -1 and1 (injected
  late checked error), root-ref/root-plan bad−1 and1 (actual owned
  FsRoot data readable in defer and disposed, no stale root paths). Valid
  bytes0102000009; fault:1, no output bytes and identical logical event
  logs. Resource root count3/2 respectively. Original backing/slices exact.
- overlap-ref/plan (last-writer-wins bytes00020900; plan refusal falls
  back before callbacks), invalid-ref/plan (bounds:0 first), deliberately
  invalid-sorted (bounds:1 first), empty-ref/plan length0 (valid terminal
  patch still visited), negative-ref/plan actual bytes.zero checked error
  before prepare, feedback vs feedback-early (actual image07000700 vs
  07000000, retained old zeros; evolving builder view cannot be
  pre-evaluated). Plan checks descriptors before effects and falls back
  to original on invalid/overlap; evidence is deterministic semantic
  outcome not exact logical allocation/poll schedule. Plan retains original
  bytes.zero checked reservation but adds zero/concat later (cannot
  claim equivalent allocation exhaustion). Independent root/trace checks
  no runtime route claim.
- For actual direct normal/marker compare stdout/stderr/status exactly
  within same mode and reference-vs-plan pairs, expected selected negative
  divergence. All source control failures intentionally reported as Result,
  exit0. Raw traces ordinary/marker for ref/plan bad1, root-ref/root-plan
  bad1, invalid-ref/plan/sorted, feedback/early (9 pairs), match exact
  non-timing event fields within same fixture+mode; source candidate code
  differs so do not claim cross-shape trace equality.
- Freeze signal-file.mjs (same bounded verified LAB67 per-child marker
  handshake, only named modes changed). Actual signal-ref/plan/short
  both ordinary and marker-set; send SIGTERM only when private unique
  ./ready contains exact "ready" inside later callback; 5s watchdog
  owns only test child. Reference/plan send real signal, nonzero,
  defer:1+outer, no successful publish; prefix short no marker/signal,
  successful output, skipped opportunity. No timing; one attempt, hold
  gate if handshake fails. No arbitrary sleep-based readiness.

Decision: all model accepted cases exact, all named mutants counterexample,
actual deterministic pairs/negative controls and owned cleanup pass.
Then refine a narrow generic typed private owner/interval plan with explicit
logical ordered checkpoint and allocator premise. Actual source checks and
model do not authenticate proof or physical allocation. Future compiler must
derive original reserve/failure/cancel/observer/source-region ownership
evidence from verified typed IR and preserve actual behavior; otherwise
fall back before effects. No compiler/product changes or shipping claims.

## Supplemental certificate schema hardening (before rerun)

V1 actual finite model and actual runtime witnesses passed. Final prototype
interface review found extra descriptor keys ignored by the internal model:
not an appropriate typed verifier boundary. Freeze V2 closed-schema check:
only plain descriptor records with exact required fields, exact Boolean
premise record, actual descriptor list, exact byte list and typed field.
Seven independent malformed controls (extra descriptor field, missing
required field, null descriptor, nonlist, nonbyte data, noninteger byte,
nonrecord premises) must refuse. Original arithmetic, interval/case,
fact/identity and schedule enumeration unchanged; compare every original
model output field exactly; no new actual runtime run. These toy schemas
remain internal and not authenticated XSH IR.

## Actual outcome — 2026-12-27 UTC

Frozen model v1 SHA f097ca4930b567b42e12791e37ff8ecce305f988cff4d172bd3a4e33f7c10999,
v1 actual output SHA0837c4772f6336c272311985221fa16873dfe6f47900829781693903893f725b.
Model v2 SHA03b8d4ce5d433572cd000e6e1c706dfbcd423e0d997394a5831f6611f6f8eb25,
v2 actual output SHAfa1b1e5996acd846ee3bdd526e4bcc6b4884bb45bd29297af6896e719c23b3e9.
All V1 original output fields exactly equal decoded V2 excluding the seven
added schema controls; all seven refused. [Complete model-v2 output](2026-12-27-lab84-model-v2.json)
retains witnesses, denominators, proof refusals and ordered traces.

### Independent finite interval and schedule model

- 175 i64 arithmetic cases, zero mismatch vs independent exact BigInt
  oracle; 50 signed-wrap mutant admissions, 18 negative-offset mutant
  admissions, 4 exact terminal empty cases. First overflow example
  (N=0, start=1, len=MAX) wraps end in signed i64; exact range refuses.
  Negative example (0,−1,0), exact valid empty (0,0,0).
- 4,655 all 0/1/2-patch exhaustive small-domain plans: **963 admitted,
  zero byte divergences**, 3,424 malformed bounds refused, 268 valid
  reference last-writer-wins overlaps refused; all 268 naive sorted
  chunk attempts diverged from reference (e.g. refuse vs valid output).
  Includes 148 accepted terminal empty and 381 accepted unordered
  pairs. All six touching/disjoint triple permutations with terminal
  empty matched. Exhaustive only over registered finite inputs, not
  entire machine integer/byte domain.
- Eight fact refusals (six false required premises, truthy wrong type,
  unknown property), five exact descriptor malformed cases (stale view,
  wrong length, builder-feedback, invalid byte, negative len). V2 seven
  supplemental malformed schemas (extra/missing field, null descriptor,
  nonlist, nonbyte data, noninteger, nonrecord facts) all refused.

Logical scheduled prototype actual results, each 17 injections (nil plus
16 original explicit logical checkpoints/operation ids):

| Model plan | Cases | Divergences |
|---|---:|---:|
| full logical replay candidate |17|0|
| late reserve |17|17|
| drop zero checkpoint |17|16|
| sort before source-order evaluation |17|11|
| omit empty patch |17|4|
| drop cleanup |17|11|
| drop write checkpoint |17|9|
| early publish |17|8|

Seven unsafe schedules 76 actual attempted divergent outcomes of 119 cases.
All modeled owned handles cleaned or explicit mutant effect omitted,
terminal and publication identity compared. The reference and candidate
model use the same restricted scheduling engine with independent ordered
direct-write vs final-chunk materialization and literal strategy mutations;
not a compiler theorem. Logical placement proof is arithmetic, actual
runtime checkpoint equivalence needs further evidence. Modeled facts
are not authenticated from typed IR; no physical allocation proof.

### Published actual runtime witnesses

controls.xsh SHA5f41af204d3b7a6171a2a2d2d847e753e8ad51d82a1e564c75cb33400f40dc2d,
checker exit0. **38/38 direct executions** (19 each ordinary/canonical
force marker), status0 and empty stderr, all19 paired mode outputs exactly
matched. Eight reference/plan comparisons per mode matched actual output
and logical callback/defer logs. [Exact direct and trace receipts](2026-12-27-lab84-runtime-controls.jsonl).

- Unordered external Bytes views + terminal empty: both
  `ok:0102000009\nprepare:0,defer:0,prepare:1,defer:1,prepare:2,defer:2,outer\n`.
  Actual unsorted logical callback order remains; original backing/slices
  checked exact. Late injected failure: both
  `err:fault:1\nprepare:0,defer:0,prepare:1,defer:1,outer\n`,
  no published output.
- Actual rooted capability on each visited patch: success three roots,
  same deferred reads, order and removed:3; late failure two roots,
  removed:2, error and original cleanup identical. Every path asserted
  absent, scratch root directory final child count0.
- Overlap reference and refused-plan dispatch both actual last-writer-wins
  `ok:00020900\nprepare:0,defer:0,prepare:1,defer:1,outer\n`;
  no new error for legal overlapping source. Actual malformed reference
  and fallback `err:bounds:0\nprepare:0,defer:0,outer\n`, unsafe
  sorting before evaluation `err:bounds:1\nprepare:1,defer:1,outer\n`.
- Empty N0 patch at0 both `ok:\nprepare:0,defer:0,outer\n`: empty
  bytes do not erase callback/defer. Negative size actual bytes.zero Err
  before any prepare (both `err:length cannot be negative\nouter\n`).
- Actual evolving-owner read-back `image:07000700; old:00000000\n`;
  prefetching stale view `image:07000000; old:00000000\n`. Earlier
  immutable alias retained exact zeros; not a claim of actual physical
  storage mutability.

**18/18 raw traces**, nine normal/marker pairs exact all non-timing event
fields, source spans/payload/link identity included. Counts:
ref1/plan1 33/43, root-ref1/root-plan1 61/71, invalid-ref/plan/sorted
30/36/32, feedback/early24/24. Cross-shape raw call traces differ:
the actual source plan has extra validation, allocation, sorting and concat
events; no observer identity claim and direct promotion would be unsound.
Actual marker requested, not a direct frame/leaf-route witness.

### Actual controlled external signal

Frozen runner a7766fc606385ab17660ff92fee0b46986bcf52e428fce58fdf7a5f3a8794bc6,
[actual signal receipt](2026-12-27-lab84-signal.json) SHA
3b3317ad1e922ecd83076fc6e25ec2925787da57dd4684c9397145ad230f507d.
Four reference/plan normal/marker children wrote exact private ready marker
at later patch, runner sent actual SIGTERM to exact child, all code3,
terminating signal null, no watchdog/timeout, empty stderr, exact stdout
`prepare:0\ndefer:0\nprepare:1\nready\ndefer:1\nouter\n`.
No result publication. Both prefix mutant modes exited0, no ready or
signal, stdout `prepare:0\ndefer:0\nouter\nok:0000000009\nprepare:0,defer:0,outer\n`.
Actual bounded late interruption equally observable in both source analogues;
not arbitrary interval-loop or native signal equivalence.

No allocation failure stress, no core/native/compiler build, no receiving
product changes, no timing/speed or physical storage evidence. Candidate
source performs extra allocation and validation; actual deterministic source
outputs/cleanup corroborate semantics distinction, not a proof of optimizer.
