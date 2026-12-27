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
