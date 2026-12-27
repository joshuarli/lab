# LAB82 — preregistration

LAB76 PR #98 frozen head44c043d21a33271f663a6a12740e889d4c911159
merged evidence in current Lab; use exact three source preimages and
109-event 108-host valid snapshot plus original 35-event regression.
No new event, behavior variant, product source, syntax, browser,
service, paid/model or held-out work. Stats source contracts already
pinned in LAB76+LAB68. Published x86 Linux Crabc XSH4201:
xsh SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d
xsht SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
`xsht runtime-stats --json REPORT SCRIPT -- MODE` exposes whole
construction/controller/execution thread-attributed allocation
traffic, not an in-script timing or allocation region. Requests and
requested bytes not physical heap/RSS. Peak is stage's saturating
thread-local balance high-water, not simultaneous live process heap.
No timing comparison under shared load. Inspect all phases and
workers; report stable/repeated differences, not CPU speed.

Before measurement:
1. Verify LAB76 source, inputs/oracles, full archived raw trace hashes.
   Execute original full differential for each architecture on 35
   and 109 event datasets, normal+forced, exact semantic/patch oracle.
   Actual original trace must byte-equal exact archived default/forced.
2. Auto-extract byte-exact prefix before top-level `let mode = args[0]`
   from each original (all functions and types unchanged); replace
   only top-level driver. Same original transition + derive/reactive +
   diff_nodes calls, always normal. Remove per-event independent
   derive(empty()) and full trace JSON encoding from hot loop. Keep
   independent proof outside measurement. Driver records compact
   per-event status, effects, node count and patch op counts plus
   final logical view. Full-trace observer additionally retains typed
   Trace values; uninstrumented verify mode serializes those after
   loop, no per-event encoding. Compact-only observer does not retain
   full Trace values. Both policies retain same compact record list and
   same final view; compact output emitted once post-loop, including
   identity of retention policy. Full-trace verify uses same loop and
   retention as retained measure; final output differs by observer only.
3. Check both generated sources and actual uninstrumented verify mode
   default/forced; independently compare every reduced Trace record
   exact fields against original independently accepted full trace
   (original oracle and identity verifier rerun before measurement).
   Then compact-only mode default/forced must byte-equal independently
   precomputed compact semantic summary and final view (JSON semantic
   equality and same raw bytes across matched architecture/route);
   retained measurement output similarly expected and equal except
   retention count differs by policy. No false claim that compact
   summary independently attests each per-event full node, because
   only full verify route proves those; exact shared core calls and
   output-only policy differences are retained/proven.

Measurement: each architecture × two datasets × two observer
policies × two serial repeated allocations (24 instrumented runs)
default frame setting unset, exact published xsht runtime-stats,
cache off, private HOME/TMPDIR, exact argv and stdin absent, LC_ALL=C,
90s per arm, shared load no timing. Require status0, empty stderr
(except documented tool diagnostic), exact compact result/status
per expected frozen summary, tracking_active true and execution
phase present. No warmup/time comparison or cross-policy physical
memory interpretation. Preserve all raw reports, repeated requests/
bytes/peak per phase; compare within exact policy/dataset. Retained
observer may lengthen COW lifetime unlike actual streaming product
and is only matched within policy. Compact observer still retains
compact event counts/effects; it does not retain full intermediate
nodes/patches. Both include loading JSON input, checking/preparation
(separate construction stage), compact output serialization, trace
in observer when retained, core patch scanning and common stats
instrumentation. No claims of per-method allocation attribution,
subtraction across independent runs or physical memory.

Decision before runs: if exact parity fails, do not profile that
arm; document blocker and preserve raw result. If actual allocation
reductions are repeatable in both policies, support scoped XSH
architecture experiment, not production adoption; if mixed or
root-map overhead, retain measured counterevidence and scope to
workload/policy. Always preserve genuine residual sorting, index
validation and patch costs; no target adjustment after results.

## Preflight manifest repair (before any XSH execution)

Original LAB76 manifest digest
6e3afb9cf5f24ca2121341148a07866ae9efc9b9316eee10461ff7c35f6993bf;
actual verification exit1 in fresh checkout, exactly one missing
untracked ignored Python import cache:

    63f39257ba75b8cc8a8fbc8bb5c6bea8caf0d9a3ffcb29718229ba974820865c  ./__pycache__/reference.cpython-312.pyc

Owner approved removing only that line from LAB76 SHA256SUMS.
Corrected digest 31b49e6e5a908f2abede8fcdbd44b6a749d038fed2fb0b3fd47f5efe415abdb4, 199 entries,
all corresponding tracked sources/receipts byte-exact and verified
exit0. No regenerated cache, source, oracle or result changes.
Complete original stderr/status and verification stream preserved.

## Exact semantic gate and measurement boundary

Preregistered df9f163ac61e5671ad0f660be3c7169570655fe8; generated
source/compact-oracle freeze b32fdb8fd087599737272fcc1d6bd3f5c1ffd0d4.
Source manifest records exact original hashes, prefixes and generated
driver hashes. Baseline exact 12,013 bytes prefix; simple 18,970;
root-scoped 19,379. Prefixes are byte-identical to actual prior arms,
including unused original oracle helpers in the latter two. No new
behavior variant. Both published binary SHA/version checks exact.

Actual original 12 runs independent verifier exits0, execution exit0,
and every raw result byte equals existing compressed LAB76 trace (35
and 109 events, baseline/simple/root-scoped, default/forced). All
three generated sources actual xsht check status0. Actual 24 new
uninstrumented semantic gates, 2 datasets × 3 implementations ×
2 observer modes (verify, compact) × 2 interpreter routes: all
status0, empty stderr, independent verifier status0. Verify mode's
full reduced Trace list (event/status/effects/nodes/patches) matches
already independently accepted original full trace for every event;
raw bytes identical across all arms and both routes within dataset.
Compact summary includes per-event status/effects, node count and
exact patch operation counts plus final view; identical raw bytes
across all arms and both routes, independently precomputed expected.

Actual 24 sequential runtime-stats processes, each exit0, no stderr,
tracking_active true, worker stages/requests/bytes/peak zero.
Order A/B/C then C/B/A on each dataset and observer policy.
Retained and compact output per policy byte-identical across all
three arms and both repeats; independent summary/final oracle passes.
Compact actual output also matches uninstrumented compact raw bytes.
The retained observer retains actual typed full Trace records throughout
hot loop and serializes only compact output after loop; verify observer
shares the exact loop but serializes full Trace after loop outside
instrumented runs. Compact observer omits full Trace retention and
still keeps per-event small typed Compact records. No full oracle or
trace JSON serialization inside measured loop; original core still
includes LAB68's dependency-key JSON encoding (the targeted work)
and all existing counters, transition validation, diff_nodes scans.
Whole execution allocation includes cold input JSON decoding plus
compact output encoding and observer costs, not just reactive core.

## Actual repeated allocation observations

All values below are actual allocation requests, requested bytes or
thread-local balance peaks (not physical heap or RSS). Two repeats
identical for each execution field except large retained baseline
A1/A2 listed explicitly. No timing comparison. Controller request
count=4 and requested bytes=2,656 in all 24, execution ending live
balance=0; construction/controller live and peak all retained in
raw reports, never summed as physical memory.

| Dataset / policy | Arm | Execution requests | Execution requested bytes | Execution peak bytes |
|---|---|---:|---:|---:|
| 35 retained | baseline | 45,881 | 6,928,524 | 346,706 |
| | simple | 31,941 | 5,392,426 | 383,667 |
| | root-scoped | 32,170 | 5,430,734 | 386,799 |
| 35 compact | baseline | 45,682 | 6,897,312 | 248,730 |
| | simple | 31,704 | 5,360,302 | 273,479 |
| | root-scoped | 31,978 | 5,399,690 | 278,915 |
| 109 retained | baseline (rep1) | 373,535 | 50,217,759 | 2,343,178 |
| | baseline (rep2) | 373,619 | 50,219,775 | 2,342,818 |
| | simple | 171,726 | 27,323,241 | 2,294,741 |
| | root-scoped | 166,010 | 26,363,827 | 2,304,745 |
| 109 compact | baseline | 373,165 | 50,176,649 | 1,955,850 |
| | simple | 171,210 | 27,278,627 | 1,935,055 |
| | root-scoped | 165,489 | 26,319,093 | 1,945,475 |

35 event compact simple vs baseline: 30.60% fewer execution requests,
22.28% fewer requested bytes, 9.95% higher thread-local execution
peak. Root-scoped is slightly worse than simple. 109 event compact
simple vs baseline: 54.12% fewer execution requests, 45.63% fewer
requested bytes, ~1.06% lower thread-local execution peak. Root-scoped
gains further: 3.34% fewer execution requests and 3.52% fewer requested
bytes vs simple; root-scoped peak 0.54% higher than simple. Similar
direction for retained policy; no inference across policy about
physical memory. LAB76's root map raised its heterogeneous operation
count proxy, yet this larger actual execution consumes fewer allocator
requests. This is measured evidence that operation-count proxy was
not an allocation cost model. Small-case root membership remains
a net execution-allocation cost.

Cold preparation creates an offsetting cost. Same per-arm construction
request counts across repeats, policy and dataset; requested bytes
slightly different by script invocation/dataset. Large compact:
baseline 88,104 / 15,809,177B / peak3,772,155B;
simple151,506 / 27,045,348B / peak4,947,013B;
root-scoped161,501 / 29,066,159B / peak5,133,285B.
Wrapper includes larger exact source and unchanged but unused
reference functions in candidate prefixes; cannot attribute per
frontend phase or assume the entire construction increment is
intrinsic to a minimal production implementation. Report actual cold
preparation, not idealized stripped candidate.

| Dataset / policy | Arm | Construction + controller + execution request totals (rep1) | Requested-byte totals (rep1) |
|---|---|---:|---:|
| 35 retained | baseline | 133,989 | 22,740,425 |
| | simple | 183,451 | 32,440,498 |
| | root-scoped | 193,675 | 34,499,617 |
| 35 compact | baseline | 133,790 | 22,709,210 |
| | simple | 183,214 | 32,408,371 |
| | root-scoped | 193,483 | 34,468,570 |
| 109 retained | baseline | 461,643 | 66,029,595 |
| | simple | 323,236 | 54,371,248 |
| | root-scoped | 327,515 | 55,432,645 |
| 109 compact | baseline | 461,273 | 65,988,482 |
| | simple | 322,720 | 54,326,631 |
| | root-scoped | 326,994 | 55,387,908 |

Sums combine tracked allocator requests by stage (not summing stage
live/peak). At 35 compact, simple cold requested bytes increase
42.7%, root 51.8%; at 109 compact, simple decreases 17.67% and
root decreases 16.06%. Thus actual cold allocations favor simpler
graph over specialized map on large trace, while original baseline
wins short cold invocation. Warm/prepared reuse not measured.
The initial measured core is not an otherwise identical production
library linked into an already-prepared frontend; source size and
retained observer choice matter. No universal break-even extrapolation.

## Decision and residual scope

**Actual bounded advance, not production promotion.** Event-to-field
invalidation avoids large per-transition key encoding/index/row input
work and reproducibly reduces requested allocation traffic in both
matched execution policies for both datasets. Stronger than LAB76's
logical work alone. More precise root membership is workload-dependent:
on larger persistent execution it reduces requested bytes despite
LAB76's coarse bookkeeping proxy worsening, but raises preparation
and slightly increases small execution allocations. Keep both measured
arms, prefer simple for cold larger invocation and actual root-scoped
specialization only if repeated guest metric activity amortizes
maintenance and preparation. Small cold baseline remains best in this
test. Actual existing architecture costs include full snapshot
validation/reconciliation (not a trusted-delta API), map/list updates
and COW, stage filtering/sorting (conservative over-invalidation in
simple), O(n²) lookup/slicing patch routine, compact summary counters
and fixed observer/output. No attribution of allocations to individual
functions; no time, browser, Solid/actual Stats parity, physical heap,
or throughput claims. A scoped real component and prepared/cached
runtime qualification is the next appropriate gate before library
adoption. No product/source changes outside experimental drivers
and corrected archival manifest (tracked-only repair).

## Reproduction and evidence

[Assets](assets/lab82-reactive-allocations/) holds exact generator,
source prefix manifest, all three generated matched wrappers,
compact semantic oracles frozen before execution; input/full oracle/
original source and trace remain in adjacent LAB76 assets. Verify
prior corrected LAB76 manifest and LAB82 prereg/final manifests.
Use PYTHONDONTWRITEBYTECODE=1 for Python helpers. Run prepare.py
and compare regenerated original driver bytes, no oracle regeneration
after result. Private cwd copy original frozen fixture as input.json
(and oracle.json for original verifier), exact source. Verify original
full `xsh original-SOURCE.xsh normal`, both interpreter routes;
then matched `xsh SOURCE.xsh verify` and `xsh SOURCE.xsh compact`,
same normal and forced routes. Compare complete traces and summary
against external verify.py. Then `xsht runtime-stats --json REPORT
SOURCE.xsh -- retained|compact` with default settings,
XSH_PREPARED_CACHE=off, XSH_MODULE_PATH=private cwd, private HOME/TMPDIR
and LC_ALL=C; 90s bound per process. No mixed timing, no force frame
setting for allocation runs. Record all statuses, stdout, stderr.
Raw receipts deduplicated losslessly by SHA256 (393 files in ledger,
actual original/reduced output streams compressed once per unique
byte content; raw report JSON 24 separately readable). Analyze.py
validates every raw receipt digest and raw semantic outputs against
prereg, regenerates allocations.tsv (72 exact phase records).
