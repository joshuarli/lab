# LAB67 pre-registration

Current XSH `ff1c5833289462e40959fb4693743d6e137d8235`, actual matched local blobs
SPEC.md 87451d5087f31484f99752149397312b863c1f1e, sema/effects.rs
6cefc88287662e0e32934bdf666bf16944ba15aa, indexed/full/schema.rs
e6243cddcecc43b19d334ee350ad51d0f3b65240. Current explicit_run.rs
3624db581f6629b8bd89dcde11f9bc5d2ef324a3 (no claim entire local copy matches).
SPEC 2660 failed comprehension exposes no partial result, filters eager
in nested-for order; 5187 checkpoints during loop/stage/comprehension and
unwind; 3779 primary failure stays primary during cleanup; 5690+ ownership
moves with values to receiving scope, arguments lend; 5700+ scope stops
activities before defers, closes roots/files/locks after defers.
EffectSet capability u8 at 207; ListComp full row zero capability flags but
Scheduled/FrameControl at schema:1022–1026. Do not equate capability-empty
with total, silent, movable or uniquely owned.

XTS exact prior da7241273b4f8fc5f8f86f0f6dad70dd20646851 parser.xsh SHA256
7ccf24f70feaee5a87478e6767d8e55df1762d0c6da5fe343064919cbf7156bd:
duplicate_members lines978–1004 (known eager predicate sink; LAB16 isolated
result positive but whole-product impact parked). parse_as 11009–11018
collects copied records, then publishes all to statements, then remembers
values in a second loop; do not fuse interleaved without proving ordered
failure/observation, retention/ownership and writes. These are source anchors;
actual candidate not emitted or installed. Existing forms.xsh rows904,908,
1869 accepted diagnostics codes/span. Frozen independent wrapper runs unchanged
actual parser only and reproduces their predicates (no full-suite claim).
Published runtime 4201fdd5ccafb958839a81aa25558a671ed31d9c static Crabc x86:
xsh SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d;
xsht SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
Historical XTS pin b29303014216eda9e3ec3625f37d1b89d9003c34 is distinct.

Frozen `docs/research/patches-lab67/validator.mjs`:
closed symbolic ordered DSL, not a compiler proof. Product of effect facets
(read/write, checked/fatal failure location/region, observer, poll, owner,
defer/release, private allocation) with ordered sequence and loop cardinality
node; set union as conservative classification only, never a commutation
grant. Symbolic rule normalizes private sink list append and flag update
only under exact typed/source/callback facts, unique temp, no observable
identity, allocation-total premise; preserves every predicate and poll,
cleanup and delayed publication. Unique exact-record reuse canonicalizes
copy vs storage reuse only with exact type/owner, one owner, last use, no
alias/defer capture/identity and allocation-total; other events literal.
Closed opcode-derived semantics and structured compare, not trust supplied
effect bits. Inputs facts are *premises*, not proof generated from real XSH.

Preregister 15 plans: sink-all, stage-self, unique-record admitted; 12
refused (sink-short, drop-poll, publish-early, drop-cleanup, allocation-
unproved, temp-escaped, stage-interleave, record-alias, record-defer,
record-identity, record-alloc, record-early-release). Independent bounded
operational model over length0..3 all binary item vectors, injected checked
producer/consumer failure at each item, cancellation at each symbolic
checkpoint, named allocation/retained alias/identity/deferred-read adversaries;
record n=0,1,42, failure/cancel before update/before publication. Zero
admitted divergences, every refused plan at least one actual model
counterexample. Report exact per-rule denominator and first witness, no
theorem or actual XSH lowering claim. Modeled resource logical acquisition,
defer read/release and first failure; cleanup failure suppression, external
activity stop, resource transfer and all concurrency are not proven by
this small operational model. Reject unsupported shapes in real compiler.

Frozen controls.xsh: actual checker once; in both ordinary and canonical
marker XSH_INTERNAL_TEST_FORCE_FRAMES=1, list/all/short with bad0 and bad2,
stage/mix bad0/bad2, root-list/root-all/root-short bad0/bad2, snapshot/
overwrite bad0 (18×2? exact matrix 6+4+6+2=18 per mode). Predict list==all
stdout/status/diagnostics, prefix differs with/without late failure;
stage/mix ordered logs differ; root-list==root-all with two root removals
and defer-before-release, root-short only one; snapshot/overwrite deferred
old vs overwritten value differ. All reports catch explicit checked
failure and exit0; no hidden skips. Record actual complete stdout/status
and marker within-fixture, not speed. Run raw observer traces selected
list/all/short bad2, stage/mix bad2, root-list/all bad2, snapshot/overwrite
bad0; exact normal vs marker after timing fields removed. Cross-source
event spans differ and will not be claimed identical; check actual ordered
observable logs/first failure, not call-trace equality across source shapes.

Frozen signal.mjs: own xsh child only, each ordinary and marker-set
interrupt-list/all/short. Ready printed inside later item, send SIGTERM
only after full ready line, 5s watchdog SIGKILL own child only.
Expect list & all signal sent, nonzero outcome, both late cleanup and outer,
no successful publish; compare actual exact stdout, signal/status across
list/all within route. Short succeeds before ready (no signal sent) showing
late cancellation opportunity erased. No timing claim or arbitrary interval
checkpoint equivalence.

Frozen xts-controls.xsh three actual reference parser rows, exact donor
forms diagnostics/checks predicates, run normal and marker-set unchanged
modules in isolated scratch with symlink read-only source. Exact output
TS2300:21, TS2374:21, TS1044:7. If current runtime differs from XTS deployed
pin record actual result, do not modify source/corpus. No candidate XTS
modification. No core build, new product or external actions.

Decision criterion: all closed symbolic expected classifications and finite
counterexamples, actual source behavior incl real resource and signal
witnesses, then refine only a narrow verified shape. Model acceptance does
not prove actual checkpoint mapping, allocation totality, full ownership
or API/observer equivalence; unknowns require refusal, independent real
candidate proof, full product and benefit before promotion.

## Environment and signal correction (before retry)

Initial combined XTS check failed unknown namespaces via symlink because
original repo `xsht-config.ini` (`module_path = .`) was not copied. Separate
controls checker exit0; copied exact existing config into scratch, unchanged
XTS wrapper checker exit0 and both actual runs pass. No source fix or input
change.

Initial frozen stdout-based signal attempt actually produced zero streaming
stdout in four long children; 5s watchdog killed all four SIGKILL before
ready could be read, no SIGTERM sent, no actual cancellation evidence.
Both short mutants exited 0 without readiness. Preserve adverse attempt;
not a language cancellation failure. One corrected attempt frozen in
`signal-controls.xsh` (only additional ready file write inside late callback,
same print and sleep) and `signal-file.mjs` (fresh private child cwd, poll
actual marker contents "ready", then SIGTERM that exact child, timeout kill
only own child). This is a readiness handshake not fixed delay and not a
performance timing; same predicted outputs and cleanup, short must not
create marker. If corrected readiness or cancellation fails, hold explicit
external-signal gate; no further retry.

## Additional validator boundary hardening (before rerun)

V1 actual bounded model passed 3,027 cases and three admitted rules with zero
divergence, 12 refused all counterexamples. Inspection found a prototype
boundary issue: generator ignored extraneous plan fields and truthy certificate
premises. V2 adds closed schema validation, exact Boolean field/premise typing,
unknown kind/strategy/field refusal. Missing premise stays false/not admitted.
Freeze seven malformed/missing controls before rerun: unknown field, mistyped
plan flag, unknown strategy, mistyped premise, unknown premise, missing
allocationTotal, unknown kind. All must refuse. Add explicit unordered facet
join control: pred→consume and consume→pred have same joined facet set but
ordered summaries differ. Existing 15-plan reference/candidate simulator,
case enumeration, expected classifications and all actual XSH witnesses
unchanged. V2 actual model output must match original 15 rows byte-equivalent
after decoding, 7 refused schema controls, same-join/different-order true.
No new compiler or product experiment.

## Actual results — 2026-12-27 UTC

Exact SHA256 frozen model v1 b3dfd6aa4d7730002b523a4e3a7ae03e0770871aa3ca1296ed388dc09865fb92,
v1 output fdf96b9feaadc0ee5ea6f4f4fe8de9c1215609f2da2b6d7928c065d3f3ece181;
v2 source 3b3cfaf3f9419d1040925b4a9a14f8ae2bf477eb2337575162b033757dfeca19,
v2 output ecc69cfb8d711cbac6bc26c1af125c05cd8d7477a2dea4c5b7a1538f358d681f.
Original 15 rows and totals match V2 exactly after decoding. V2
[complete executable model receipt](2026-12-27-lab67-model-v2.json) includes
each first counterexample with terminal, ordered trace and owners.
Source-only bounded model, no actual compiler. No timing interpretation.

| Rule | Symbolic admitted | Actual finite cases | Attempted rewrite divergences |
|---|---|---:|---:|
| sink-all | yes |271|0|
| sink-short | no |271|72|
| drop-poll | no |271|220|
| publish-early | no |271|222|
| drop-cleanup | no |271|172|
| allocation-unproved | no |271|222|
| temp-escaped | no |271|15|
| stage-self | yes |511|0|
| stage-interleave | no |511|352|
| unique-record | yes |18|0|
| record-alias | no |18|6|
| record-defer | no |18|6|
| record-identity | no |18|6|
| record-alloc | no |18|12|
| record-early-release | no |18|6|

Total **3027 cases, 800 admitted cases zero divergence, 2227 refused
cases, 1311 attempted mutant divergences**, every one of 12 refused plans
has a counterexample. Not all refused cases must diverge: refusal means
lack of a general proof. Seven additional malformed/missing schema controls
all refused (unknown extra field, Boolean mistype, unknown strategy,
truthy premise, unknown premise, absent allocation-total proof, unknown
kind). Explicit actual set join control has same `fault,observe,read,write`
facets but opposite ordered schedules; join equality is not a move grant.
The model is independent of published XSH execution; finite inputs and
symbolic strategy grammar are restricted, not a theorem for real IR.

### Actual published source witnesses

controls.xsh SHA bfe9d53b615557e0d558f10ba6df0cc21bec26603fbfeafd0fa2b92b07ab4f66;
xts-controls.xsh 53cf6e96aa6e03592ea6829400fb396955de45a61456447e7783b7855e0d67fa;
exact original config copied to scratch SHA
7328fc2a671d9be15a5da50f60eaf54c811da9e8e8d8bfab8c642b09e4ef2666.
Both separate checks exit0 after the module-config correction, no fixture
rewrite. Real reference XTS wrapper three exact rows passed ordinary and
marker-set: stdout `TS2300:21\nTS2374:21\nTS1044:7\n`, no stderr, status0.
Unchanged modules; not actual transformed XTS or proof of complete caller
activation/candidate benefit.

**36/36 direct executions** status0 (checked errors were intentionally
caught/reported by caller), all 18 normal/marker pairs exact stdout/stderr
(empty stderr). **18/18 raw trace runs** status0; nine pairs equal after
deleting only timestamps/durations; event identity, source spans and
payloads retained. No direct frame/leaf witness or cross-shape exact
trace equality claim. [Exact semantic control receipts](2026-12-27-lab67-source-controls.jsonl)
include stdout, hashes, paired trace counts/hash and parity. Actual key
witnesses:

- Late checked failure list/all: `err:fault:2\npred:1,defer:1,pred:2,defer:2,outer\n`.
  Short returns success without late predicate or cleanup. Success list/all
  visits all three; short only first.
- Stage successful output visits all producer bodies/defers before consumer
  rows2,3,4; mixed interleaves consumer calls. Stage with producer fault2
  emits **no consume**; mixed emits consume:2 before producer2's fault.
  Both catch same failure, but observable effects diverge.
- Root list/all with bad2: `err:root-fault:2\nroot:1,root-defer:1,root:2,root-defer:2,outer\nremoved:2\n`.
  Both actual temporary capabilities readable inside defer then removed
  by ownership scope. Short skipped second resource/fault, reported success
  and removed:1. Success list/all removed2, short removed1. All root paths
  independently asserted absent after return, isolated scratch final child
  count0. No resource retention/leak under executed witnesses.
- Original record snapshot: `result:8; retained:7\ndefer:7\n`. Deliberate
  overwrite mutant: same result/retained snapshot but **defer:8**. Logical
  value equality alone misses delayed observation; actual XSH COW snapshots
  correctly remain7 (not a claim of actual physical alias mutation).

### Actual external signal on owned children

Initial stdout handshake source SHA
5eafd70d4a94c13f516ce33bff4e2902c23a5ed02e2c0b5b78a933a57fca626b,
raw output SHA524167260614da9dc9b02c3f85be165bc4ec63aa96f5281f8ebe33464a44055e.
Four long children had empty stdout before watchdog SIGKILL, no SIGTERM;
**failed handshake only**, not counted as passed cancellation or language
failure. Short two exited status0 without readiness. This motivated
private-file readiness witness with only one retry.

Corrected fixture SHA54e1889a7894491c9b3d9bcb146330d8b90c4ee725c30ca5bbdd94e2feabf3a9,
runner SHA1c0fc595545bcb1d7c392b6f08d3f02bde350a6e0a3c59c21dd10b3b770ce24b;
checker exit0; corrected raw output SHA
23ce0c7057fbe0aacf3c2d74efa42cce79d967ea317d2a0592d61df858b3d98b.
All six follow-up outcomes predicted. The two list and two all (normal/
marker-set) created fresh marker with exact content, runner sent actual
SIGTERM to that exact child, no watchdog; child handled signal and code3,
terminating signal null, empty stderr. Exact stdout across four:
`visit:1\ncleanup:1\nvisit:2\nready\ncleanup:2\nouter\n`.
Neither successful publication nor skipped cleanup. Short both code0,
no marker or SIGTERM, stdout
`visit:1\ncleanup:1\nok:true\nouter\n`. [Actual initial and corrected receipts](2026-12-27-lab67-signal-controls.json)
retain sent/witness/timeout/code and output. This qualifies one actual
late-interrupt behavior in fixture only, not all checkpoint correspondence
or arbitrary external signals/live streams/native cancellation.

No actual compiler or XTS candidate built. No production change, no measured
cost/performance claim, no inference.
