# LAB88 — preregistration

Question follows LAB82 #103 exact b88f0998ca98df669a48c8e0faac31991d341141,
where 35-event cold request traffic regressed, 109-event total declined.
Use exact merged LAB76 original authored 35 and 109-event inputs/oracles
and all three independent qualified implementations, original LAB82
compact-mode output and allocation reports. Stats component scope
unchanged; no actual production source/consumer/service/browser
execution, no new semantic model or language syntax, no model or
held-out task. Exact published XSH4201 x86 Linux Crabc:
xsh SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.

## Separation and frozen gate

Machine-generate three `component.xsh` modules from exact LAB76
normal-path core prefix. Assert source replacements unique (or
explicit known occurrence count), preserve every actual algorithm,
validation, stage/index/row/patch work and existing representation/
counters. Remove only test-only mutation choice and unused full
reference derive in simple/root-scoped; normal-path substitutions
are exact, not changed semantics. Keep real sort-mode parameter.
No blanket data representation/counter elimination. Export Host,
Event, Input, Node, Patch and thin Session/Advance types and
start/advance/current typed API over exact transition, derive/reactive,
diff_nodes and returned state. Module imports use normal XSH module
resolution. Driver source shared identically among three variants:
compact-only observer uses actual same per-event compact record
fields/patch-count calculations and final view as LAB82 compact,
now no unused retained-trace code or dynamic policy branch. Separate
verify driver serializes all after event loop; never imported by
compact measurement. Both use exact same library API. No full
reference/trace/mutation code compiled in measured compact entry,
except core counters and helper functions still used by actual
component. Charge explicit API records/module boundaries; comparison
to LAB82 combines separation + API overhead, not causal isolation
of individual compile functions. Separate source bytes and hashes
recorded, source transformations reproducible.

Actual xsht check both entries/each module; no invalid program
measurement. Full independent verify observer default/forced per
dataset/arm against previously independently accepted all event
statuses/effects/fragment bytes/patch sequences (12 actual).
Independent original external full oracle/patch identity
already frozen in LAB76; verify original exact source/receipts
manifest and replay verifier on recorded original traces before new
measurement. Compact observer default/forced per dataset/arm
(12 actual) exactly same semantic result AND raw output bytes as
LAB82 compact. Require both gates before allocation observation,
no oracle adjustment. If genuine type/check/source failure, retain
first diagnostic; only approved narrow mechanical module packaging
correction and prospective exact freeze allowed.

Cold allocation: cache off, default frames, 2 serial repeats/3 arms/
2 datasets =12 `xsht runtime-stats --json REPORT main.xsh` actual
processes, A/B/C then C/B/A. Same isolated input, private HOME/TMPDIR,
LC_ALL=C, XSH_MODULE_PATH=absolute private cwd, no inherited XSH flags.
Require exact compact output status0 empty stderr, tracking_active
true, execution phase present. Compare requests/bytes, separate
construction/controller/execution and thread-local peak (not physical
heap/RSS); sum requested traffic only not phase peaks. Compare prior
LAB82 same compact-only observer; extra library boundary and eliminated
test/oracle code jointly affect actual result. No time measurement.

Prepared: separate ordinary xsh runs same entry/cwd/input, Full via
XSH_PREPARED_CACHE_VERIFY=1 (exact published cache verification flag
as LAB73 prior qualified receipts). For each of 6 dataset/arm combinations
one cache-off, one fresh private cache miss/store, one repeat hit.
Each has XSH_PREPARED_CACHE_RECEIPT unique path, ordinary stock
cache and no proof trust relaxation. Require exact output bytes/status
all, record cache lookup/proof/module/whole-store receipt and private
cache file names/hashes/sizes before/after, no cached binaries uploaded.
If cold miss/store or warm hit not observed, preserve exact outcome
and do not claim prepare reuse. If ordinary hit succeeds, one prospective
warm runtime-stats invocation per eligible arm with same Full env+receipt.
If tool disables cache, ignores receipt or no exact hit, stop further
warm allocation runs after first such test; explicitly report warm
allocation unmeasured, no inference from ordinary hit alone.
Otherwise 2 serial warm allocation repeats per eligible arm (12 max),
same verified output, track allocation phase deltas separately with
actual hit receipt; no weakening Full or custom toolchain. 90s bound
per process; no GPU, network or new Rust core build.

Decision: if lean cold preparation closes previous short-case deficit
report actual; if not, do not rescue claim by shifting to warm without
actual receipt. Retain baseline/simple/root tradeoffs by workload,
not one universal recommendation. Production-shaped typed library
is still a deterministic isolated component, not actual Stats
equivalence, real browser/UI or general framework. No speed/timing
claim from diagnostic clocks.

## Mechanical export packaging correction — prereg before recheck

Original exact source freeze a14c97e3dbc69cbb6562f40066821ffe9604c4d5;
actual all nine check invocations exit2. Each has precisely ten
`check.missing-public-doc` and one `check.public-result-error`;
checker explicitly says spell existing broad Error result and
suggests addition `, Error`. No source algorithm or oracle defect.
Coordinator approved only factual preceding public doc comments
on those ten generated declarations and explicit `Result[Advance,
Error]` (existing broad error semantics). Keep original sources,
all nine raw failures and separate corrected source tree. No
driver/body/representation/oracle change or execution before recheck.

## Actual source, semantic and allocation gates

Exact prereg683daf35afec299ecd6753741ae77cc23c976392, original source
freeze a14c97e3dbc69cbb6562f40066821ffe9604c4d5, mechanical public
packaging-only correction registration d2b1a76, corrected source
c4e3217f0930f560b17ebe9395c2d8bb1001dabe. Both original LAB76 and
LAB82 evidence manifests green, independent previous six archived
full trace verifiers green (actual old oracle/patch/identity, not new
XSH execution). Exact published binary SHA and version checks pass.
Generated source transformations are explicit one-match or known
count (source-transformations.json); no mutation mode in actual
component apart from real sort's mode, no candidate's unused baseline
derive, existing layout and counters unchanged. Corrected export
comments and explicit existing Error only; main and verify identical
to frozen driver. Measured source closure excludes verify.xsh.

| Source bytes | baseline | simple | root-scoped |
|---|---:|---:|---:|
| LAB82 single driver | 13,383 | 20,456 | 20,865 |
| Lean component.xsh | 13,085 | 17,716 | 18,125 |
| Shared compact main.xsh | 734 | 734 | 734 |
| Lean measured source total | 13,819 | 18,450 | 18,859 |

All nine initial module/entry checks failed exactly diagnosed public
doc/result packaging, preserved with original bytes. All nine corrected
actual xsht checks exit0. All 24 actual full-observer and compact
default/forced semantic executions exit0, empty stderr, independently
validated and raw bytes identical to corresponding LAB82 gate outputs.
Thus entire prior full trace status/effect/HTML/patch/identity semantics
same; independent observer separate from measured module entry.
No held-out/new author data or actual Stats source execution.

Actual 12 cold instrumented runs across 2 datasets, 3 implementations,
2 repeats A/B/C, C/B/A. All status0 empty stderr, exact output bytes
against compact semantic gate, tracking_active true, workers zero.
All reported allocation counters and peaks exactly repeat for each
pair. Two observers qualified but **only compact measured** here; no
silent mixing of LAB82 retained policy. No timing comparison.
Driver removes empty full-trace list and dynamic observer policy;
component API returns state, statuses/effects, nodes/patches typed
together; those API values are charged. Existing core algorithms,
state and counters preserved, not a new implementation variant.

| Dataset / arm | Construction requests | Construction bytes | Execution requests | Execution bytes | Execution peak |
|---|---:|---:|---:|---:|---:|
| 35 baseline | 97,422 | 17,069,181 | 45,445 | 6,974,838 | 269,914 |
| 35 simple | 143,250 | 24,378,798 | 32,047 | 5,492,917 | 316,820 |
| 35 root-scoped | 153,748 | 26,447,642 | 32,268 | 5,531,067 | 320,520 |
| 109 baseline | 97,422 | 17,068,645 | 369,084 | 50,167,079 | 1,975,898 |
| 109 simple | 143,250 | 24,378,093 | 169,679 | 27,365,282 | 1,980,403 |
| 109 root-scoped | 153,748 | 26,445,961 | 164,011 | 26,407,030 | 1,991,007 |

Controller alloc requests4/requested bytes2,656 for all; execution
ending live balance0. Exact phase peaks, ending balances and raw
diagnostic clocks retained separately. Alloc requests/requested bytes
not physical heap/RSS; peak thread-local stage balance not simultaneous
process physical memory. No sum of peaks.

35 simple execution requested bytes −21.25%, request count −29.48%
vs lean baseline; peak +17.38%. 109 simple execution requested bytes
−45.45%, requests −54.03%, peak +0.23%. Root-scoped large further
requested-byte reduction3.50% vs simple and ~3.34% request reduction,
slightly higher peak. Small root overhead persists.

| Dataset / arm | LAB82 compact construction bytes | Lean construction bytes | LAB82 compact summed requested bytes | Lean summed requested bytes |
|---|---:|---:|---:|---:|
| 35 baseline | 15,809,242 | 17,069,181 | 22,709,210 | 24,046,675 |
| 35 simple | 27,045,413 | 24,378,798 | 32,408,371 | 29,874,371 |
| 35 root | 29,066,224 | 26,447,642 | 34,468,570 | 31,981,365 |
| 109 baseline | 15,809,177 | 17,068,645 | 65,988,482 | 67,238,380 |
| 109 simple | 27,045,348 | 24,378,093 | 54,326,631 | 51,746,031 |
| 109 root | 29,066,159 | 26,445,961 | 55,387,908 | 52,855,647 |

Requested traffic sum across construction/controller/execution
(here exact repeat pair) includes whole cold source preparation,
input/compact serialization, interpreter and library API overhead.
Lean simple construction absolute decreases ~2.67MB vs LAB82,
while baseline increases ~1.26MB with larger API/module entry.
Joint isolation+API result, not per-function causal attribution:
could reflect removed reference/mutation/trace paths, exports,
module preparation, type/driver changes. Actual simple short cold
aggregate deficit improves from +42.7% to **+24.23%** vs matching
baseline, not eliminated. Root short +33.0%. Large simple −23.04%
vs matching lean baseline (LAB82 −17.67%); root −21.39%
(LAB82 −16.06%). Thus observed cold crossover still between the
two different actual fixture sizes/event distributions; not a
single event count or amortization proof. Cold preparation remains
substantial after lean separation, including existing candidate
representation and typed state/record logic. Cannot establish it
is fundamentally inherent to all possible reactive libraries.
No unobserved warm allocation offset or short-case rescue.

## Actual ordinary Full prepared-cache gate

18 distinct ordinary stock xsh processes (6 dataset/arm combos ×
cache off, private cold miss, same-cache warm), exact compact output
raw bytes and status0, empty stderr against semantic gate.
XSH_PREPARED_CACHE_VERIFY=1 in every prepared/off arm, explicit Full
hit per existing qualified product. Actual every cold receipt directory
policy / entry miss / store stored / proof none, warm hit / store none
/ proof none; all six warm receipts **decode.count=1,
structure.count=1, full.count=1, proof.count=0**. Off receipt policy
off / disabled / none / none. Modules/units no separate action;
same cached whole prepared image verified rather than new module
compilation claims. Cold/warm files exactly same names, sizes,
SHA256 for whole and manifest, no proof sidecar; hash manifests
retained, not cache binary blobs.

| Dataset | baseline whole bytes | simple | root-scoped |
|---|---:|---:|---:|
| 35 | 148,065 | 219,440 | 222,891 |
| 109 | 147,980 | 219,335 | 222,786 |

Distinct private code origins per dataset; image bytes not assumed
cross-origin reusable. The actual warm allocation capability probe
(regression baseline once) invoked xsht runtime-stats under same
Full cache env, exact output status0 and raw stats report present,
but **no prepared-cache receipt file**. Cache file hashes unchanged.
Per prereg stop further warm allocations: cannot prove instrumented
hit nor subtract verification overhead. Retain that report explicitly
unqualified; do not compare its counters as warm. Actual ordinary
Full reuse and correctness established; verified warm allocation
economics not measured. No trust relaxation, no custom toolchain.

## Decision

**Advance the bounded typed library design**, not production
adoption. Actual logic survives real XSH module interface with
separate verification artifact. Lean module improves prior cold
case substantially, but 35-event cold still loses requested traffic;
109-event simple wins, root specialized wins on execution only,
cold aggregate simple best. Prepared whole-image Full reuse works
on exact module entry; can test actual prepared economics externally
once instrumented hit attribution is possible. Maintain distinction
cold script vs persistent component and repeated refresh; no
universality. Existing full snapshot validation, stable sorting,
index updates, typed patch lookup/scans, state COW and output observer
still contribute; no individual cost attribution or change to those
algorithms. Larger module state/type scope remains visible cold
construction burden. Correctness and requested allocator traffic
only, no time, frontend/browser performance, actual Stats fidelity,
physical heap or deployment claims. Next meaningful gate is actual
scoped component and browser behavior qualification if environment
permits, not another ungrounded generic framework.

## Reproduce

[Assets](assets/lab88-lean-reactive-library/) original generated
sources and corrected/ separate, exact source transform generator,
packaging fix generator, original+corrected source manifests.
Adjacent LAB76 and LAB82 frozen inputs, oracle, accepted raw
traces and original allocation reports. Verify all manifests
and generated source equivalence (PYTHONDONTWRITEBYTECODE=1).
Copy corrected arm component.xsh/main.xsh/verify.xsh, prior dataset
as input.json into separate private cwd. Use exact published binaries
and XSH_MODULE_PATH/private cwd, private HOME/TMPDIR, cache off,
LC_ALL=C, bounded 90s; xsht check component, main, verify separately;
xsh verify.xsh and xsh main.xsh normal/forced; compare full and
compact actual output with LAB82 raw trace and independent oracle.
Cold xsht runtime-stats --json REPORT main.xsh, default frames, two
runs per arm. Ordinary xsh main.xsh with unique prepared cache receipt
and one fresh private owner-only cache off/cold/warm, XSH_PREPARED_CACHE_VERIFY=1,
verify output against frozen compact and actual receipt decode/
structure/full. The single instrumented warm probe was not admitted
as a hit, do not infer warm allocation from it. Raw receipt ledger
stores 366 exact source-process/verification/cache observation files
losslessly; readable raw JSON stats/cache receipts, deduplicated
gzip other bytes. Analyze.py verifies receipt hashes, original
diagnostic categories, exact prior output, Full hits and source cache
hash equality, reproduces allocations.tsv and cache.tsv.
