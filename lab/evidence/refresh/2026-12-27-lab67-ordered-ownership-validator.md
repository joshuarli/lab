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
