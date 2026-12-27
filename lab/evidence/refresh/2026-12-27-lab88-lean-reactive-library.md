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
