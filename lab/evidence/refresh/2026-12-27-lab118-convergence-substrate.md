# LAB118 first convergence milestone — preregistration

Base master b40ff25059eaf7c1a81bf17fa902edec8aa4fd42 exactly merged LAB103.
Copy its one common lexer/numeric/parser/function_parser/control_parser/
pipeline once into convergence (BASELINE.sha256; historical LAB103
unmodified), evolve only that forward toolchain. Exact verified
published x86 Crabc 4201fdd5ccafb958839a81aa25558a671ed31d9c XSH
67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d and
XSHT 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
Same source language, exact compiler IR, fixed fuel and observer
results. No dual interpreters or per-study VM copy. Root writer owns
this tree, coordinate LAB114 syntax extension once frozen.

Mechanism A: actual finite definite-init certificate from verified typed
program CFG; parameter prefix only at entry, store adds exact index,
join intersects every predecessor, both edges of conditional and
short-circuit/fallback, return terminal, jump exact target, loops to
fixed point. Separate finite checker validates each reachable load,
entry subset of arguments, shape and exact successor inductivity,
all reachable stack/kinds through existing typed verifier, zero-arg
entry. Actual compiled program+certificate passed in process, no trust
of serialized data. Preserve LAB109 InitVM.lean and base TypedVM.lean
theorems as formal contract references; their abstract VM is not
a proof of this actual compiler. Uninit on reachable direct/one-branch/
zero-iteration/loop/fault edges or adversarial missing/superset/wrong
shape certificate must reject; existing typed but uninitialized bad IR
must not execute. Legit backedge/store/parameter/joins must pass.

Mechanism B independent: actual closed typed scalar frame slots mapped
in source slot order to homogeneous Int/Bool columns, mapping exact
fn.slot_types; every other type remains original immutable Value
fallback (Bytes/List[Int]/WideSum/OptionalInt). No changing public
record fields, aggregate assignment, projections, error order, or
underlying list identity/snapshot semantics. Banked-only dynamic
per-slot valid-initialization guard to avoid trusting malformed
uninitialized IR. Combined can omit that dynamic load check only after
exact certificate authentication. All modes execute the same typed
IR and step counter, no fuse/change instruction count. No transfer or
physical in-place reuse (LAB106/111 need all retained/deferred roots and
complete effect/authentication); no eager fusion (LAB110 finite
producer/total private sink lacks actual admitted opcode). No new
language challenge or arbitrary input execution.

Four independently selectable arms: boxed baseline (legacy source
compile/execution), cert-only boxed (new independent authentication),
banked-only (typed auth and runtime init checks), combined (typed cert +
banked, same IR). First actual same-source compilation and exact
per-mode Execution/error/fuel, compare default/forced controls,
complete scalar/list/record results and no-refusal partial IR.
Preserve original LAB103 independent oracle and all frozen prior
LAB83/89/95/103 cases; actual source WC Unicode helper and shuf wider
arithmetic library body unchanged. First tranche directed original
fixtures and malformed bytecode certificate controls; then full original
prior corpus (same expected original hold/refusal labels), not lower
acceptance. Actual longer representative safe fleet input: bounded
captured bytes of existing frozen XTS public fixture used with exact WC
UTF-8 width helper, within supported 1024 literal bytes, source provenance
and all selected contiguous data. No arbitrary TS program execution,
no corpus speed claim. Compare real independent oracle. Runtime-stats
on one same exact nontrivial fixture and separate repeated execution
arm, report overall preparation/exec allocator events/request bytes/
peak, clearly interpreted mini VM not native layout savings. No timing
claim on shared host. Each guarded run 180s and MemAvailable≥1.5GiB,
partition all-case gates by fixed record order if needed. Preserve
all failed runs and exact immutable receipt/hash.

Any full-XSH claim requires actual native IR with verified local slot
storage descriptors/unboxed runtime and correct region/alias/span/
resource effect proofs, actual unmodified XTS/XLD qualification on
larger host. No product edits, heavy compiler build, repin, deployment,
model/sealed/xinfer. Continuous substrate through qualified next
mechanisms; explicitly fail closed if not represented.

## Prospective certificate audit amendment before second implementation

During first source replay (pipeline SHA
9a192a7d4ea6fe6458d296689338be7f6af5cc8771503a8e6f8b5599936544e2),
independent scrutiny identified a certificate-boundary gap:
`derive_init` rejects unreachable PCs, but verifier's all-row
`reached` test alone could trust a forged reachability bit for an
unreachable unknown opcode since the original typed verifier checks
reachable instructions only. Do not conflate generated certificate
success with arbitrary certificate authentication. Preserve first
actual cohort under this exact SHA; do not count it as final proof.

Next exact correction: independent source CFG reachability walk
starting at PC0, marking only actual valid successor targets, then
require every code row visited before local certificate check. No
reachability claim from certificate input or trusting admitted flag.
Keep existing initialization fixed-point generator and local
inductivity checks. For independent banked route also require original
typed verifier and complete reach walk before any execution; runtime
uninit guard remains. Add explicit forged-dead all-true certificate
control on CI116 unknown-dead bytecode, nonempty valid slots and
parameter-prefix/tamper checks. It must fail without executing any
malformed bytecode. Repeat exact 11 mutant, 35 actual 4-mode default/
forced and full 1,285 cases under final source. Previous evidence
remains distinct. Same semantics/slot layout; no optimization gate
relaxation.

## Prospective next integration milestone (after first arm qualification)

Exact independently green LAB114 merged a0d258ea98ed6b2ad7941612a97c4c15e88ee7d0,
source pipeline SHA6122031b36f8755993d185933934a80c17a5babf605d8eb684b3e74644891d1f,
parser 203bebb91ac52088cc2c399c8848152aa92a97e99751ed5cb7b65e1c0ae9773c,
function parser 33253ea0d00619c7b5c52529e22012f3609e447322e8b25d68ed3068be1e0c5d,
control parser 4c365eb9ecc94d11367fb3ddb40b18d77207046098d414fb9f5fef6876bc730f;
lexer, numeric unchanged. Port exact changes by three-way against
LAB103 base; preserve first common candidate immutable commit
e12ffad (pipeline SHA06508290…972c). No separate VM; no source
changes while first replay active. New opcodes exactly tar-invalid,
result-ok/err/is-ok/is-err/result-try, break placeholder resolved to
ordinary jump. On result-try success the checked typed successor
contains Int and same init facts; Err returns same Result from current
frame (terminal, no escaping handler) and prior stack prefix abandoned.
All other aggregate values use original immutable fallback storage,
no columns/ownership shift on Result payload. Keep full actual payload
bytes/UTF8 validation and result render. Preserve actual nearest-loop
guarded break target, fuel and all errors; no arbitrary nominal/error
effects or defer support.

Harden shape authentication for all candidate routes: validate exact
closed source ABI (allowed function params, return, zero-arg final
main), original typed verifier and canonical arg/data channels
(opcode arg only int/bool/list-build/load/store/call/branches; payload
only bytes/tar-invalid). Complete independent CFG reachable rows and
typed init checker unchanged; dynamic banked guard retains separately
selected path. This addresses actual CI LAB121 24 malformed/valid
check-only cases incl 9 old accepts (uninitialized result, one branch,
zero loop, wrong main arity/error return/error parameter, hidden
handler, noncanonical result arg/payload), no executed malformed.
Do not change baseline typed verifier semantics; baseline only actual
compiler-produced source. Use exact 139 original LAB114 real/owned
oracle cases and 1285 prior frozen cases; include independent CI121
19 admitted/6 refusal and every exact 24 check-only control, ordinary/
forced selected first and complete default cohort. Run actual exported
initialized facts and layout mapping against independent auditor (no
self-signed claim). Preserve current raw records and adverse runs.
No speculative optimizer correctness from typed Result alone; further
ownership/fusion remains blocked until actual IR authenticates
all effects/roots. Larger host packet defines actual source owner.

## First arm completed: actual selectable convergence substrate

Source final e12ffad pipeline SHA
065082909231fed15fbba6943151fe26236f63ce7c59678c6c83650403a7297c;
the exact complete old source first-arm SHA9a192a7d…44e2 remained
frozen during its own actual runs. Prior syntax/missing-names and
ground producer lower errors and certificate export parse error
preserved, corrected prospectively, final actual XSHT check green.
No weakened gate. Certificate path is actual source-derived typed
stack/slot CFG with finite initialization facts, independent
reachability and inductive validation; no proof claim for production.
Banked-only guards every loaded slot; combined authenticates
certificate and uses same typed bytecode/fuel with the guarded static
slot layout. Native scalar emit already unboxes actual Rust Int/Bool;
this is mini-VM frame storage only.

* First pre-reach arm and final reach-fixed independently each:
  1,285 entire default frozen cases, 1,084 complete successes,
  162 expected faults, two fuel budgets, 37 refusals, zero holds,
  **3,744 exact mode comparisons** including full typed Value,
  status/error and remaining fuel; zero mismatches. Frozen prior
  47+605+35+320 and actual shuf278, no cherry-picked cases.
* Final 35 independently selected real prior source controls normal and
  forced each: 25 successes, 3 faults, 1 budget, 6 refusals; 87 exact
  mode comparisons per route, byte-identical summaries and empty stderr.
  11 independent CI116 mutations check-only both routes, all five old
  unsafe accepts correctly rejected; two positive controls and four
  existing rejects preserved. Added forged reached=true hidden-opcode
  certificate rejected both routes. No malformed bytecode executed.
* Actual emitted 35 Program+InitCertificate JSONL SHA
  1730f0877ee199cc57f7b8a11515047b5caa5ec7d281b54b8537956f2b702159
  identical pre/final. Independent LAB121 audit compared six refused
  null/empty code and 29 admitted source IRs, all 107 functions,
  4,296 PCs, 4,461 edges, 71 backedges, exact Bool initialization
  vectors versus independently computed typed-stack fixed points.
  LAB125 independently inspected actual frame layout from isolated
  observation-only adapter: 440 slots (295 Int, 1 Bool, 144
  aggregate), all accesses/args match logical mapping; separate
  actual compiled mixed-frame Bool loads/stores control and 13
  check-only perturbations reject. This is not a producer theorem.
* Actual complete captured real XTS tests/multiple source bytes from
  exact da724, four original files totaling 531 bytes; 10 ordered
  contiguous <=64B chunks, no missing bytes, all ASCII verified;
  unchanged actual WC continuation/byte_in_range/sequence_width body,
  added owned count_scalars adapter scans every input byte in original
  order. No arbitrary TS execution. 20 direct actual reference calls
  ordinary/forced all exact independent UTF-8 counts; 10 common
  mode cases each route, all 30 mode comparisons exact. The adapter
  tests a complete real data input and repeated helper calls, not
  whole wc CLI or full XTS compiler. Every arm output 531 scalars/23,297
  remaining steps (once), 1,593/69,891 (three times). All 150 declared
  frame-slot cells, 110 scalar across these ten compiled programs.

### Actual interpreted-mini-VM economics (no timing inference)

All eight exact product-pinned `xsht runtime-stats` invocations
successful, no worker allocations, exact stdout/status and remaining
fuel matched per repeat; same compile once per chunk and selected
mode per repeat. Allocation bytes/count track requests, execution peak
thread-local balance not process RSS or retained memory. Construction is
~66.10 MB requested, 261,282 events each, 13.54 MB tracked peak; below
table shows actual execution (includes source compiler, route auth and
result formatting). Actual layout uses ordinary typed XSH lists, not
proof of physically unboxed arrays.

| repeat | mode | allocation events | requested bytes | tracked peak bytes |
| --- | --- | ---: | ---: | ---: |
| 1 | baseline | 4,891,126 | 1,147,068,026 | 780,400 |
| 1 | cert | 5,175,861 | 1,166,770,946 | 798,688 |
| 1 | banked | 5,097,752 | 1,172,676,864 | 788,072 |
| 1 | combined | 5,266,521 | 1,184,332,014 | 801,424 |
| 3 | baseline | 5,263,841 | 1,193,212,965 | 780,504 |
| 3 | cert | 6,117,255 | 1,252,256,181 | 798,904 |
| 3 | banked | 5,883,511 | 1,270,019,019 | 787,952 |
| 3 | combined | 6,389,400 | 1,304,939,241 | 801,848 |

One/three-repeat requested-byte overhead cert +1.72%/+4.95%, banked
+2.23%/+6.44%, combined +3.25%/+9.36%; events +5.82%/+16.21%,
+4.22%/+11.77%, +7.68%/+21.38%. Execution tracked-peak overhead
~0.95–2.73%. Per-invocation auth plus scalar boxing at read and dispatch
are present implementation costs, not isolated causal attribution.
**Reject bank layout as a demonstrated economic improvement**; retain
only independently selectable authenticated semantic reference for
larger actual frame/aggregate qualification. Cert is valuable
correctness boundary but its cost must eventually amortize on
authenticated prepared program; no further speculative scalar banking
optimization solely from these negative numbers. Keep safe default
boxed, hold product/native merge; no performance/noninferiority claim.

Raw phase manifests: [pre-correction](../../singularity/convergence/evidence/first-arm/manifest.tsv),
[reach-fixed exact](../../singularity/convergence/evidence/reach-fixed/manifest.tsv).
Reproduce on pinned pair using `freeze_batches.py PRIVATE_BATCH_DIR`,
`guard.py` per manifest ordered batch, then `freeze_fleet_bytes.py`
and `run_fleet_bytes.py`. All executed source adapters and true input
identities recorded; full larger-host [implementation packet](../../singularity/convergence/LARGER-HOST.md).
Next exact LAB114 and subsequent independently qualified schema
integration should reuse this toolchain/VM, with new actual ABI
certificate checks and same historical corpus. No unverified feature
or production language claims.

## Prospective preparation-once economics and scalar reboxing screen

Separate from Result feature admission and original scalar-bank experiment.
Keep exact integrated Result compiler/VM once its full 139+1285
and independent audit gates pass. Refactor route construction into one
private prepare(authenticated immutable Program, mode) producing
private route or the same admission error; all existing code executes
via that exact route and same typed instructions. Add only a
source-bound batch adapter that compiles the same source once and,
within one private invocation, either authenticates each call
(incumbent behavior) or authenticates exactly once and runs each
repetition with fresh frames/stack/init state and exact initial fuel.
No externally constructible/deserializable prepared route, verifier
flag, cross-source/path cache, mutation of complete Program, schema,
instructions, constants, call identities or defaults. Reuse private
proof/route only under unchanged immutable Program value and mode;
all typed shape/CFG/inductive checks prior to preparation are preserved,
not silently dropped. Every admitted repetition uses identical
instruction semantics and remaining fuel. Preserve invalid source
before unknown-mode precedence, no execution for refused source, zero/
out-of-bound requested repeat refusal. Do not evaluate malformed IR
even for a negative test. All invalid/forged metadata tests remain
checker-only. Actual source with same structural shape but changed
literal/Err payload must independently compile and return new output
(no stale proof/cache reuse). Both ordinary/forced actual 35/25 prior
CI source cases and real fleet input, all four arms, full ordered
results/errors/fuel; full existing 1424 default cases if shared
execute_mode refactor alters its source path. No observer/general
cleanup/async claim: mini VM has no such opcode, instruction fuel
unchanged. Owned actual outer-host process ready marker then OS
interrupt control if feasible (own child only, same observed status
and no completed marker); not proof identical external delivery
timing/poll cadence or production native interruption.

Economics matched preparation arms through actual frozen 531B
four-file ten-chunk complete XTS source data using unchanged WC helper
same outcome, same compile and slot counts; compare 1,3,8
repetitions per program, all four mode selectors, both repeated
per-call and prepared-once, no reuse across programs. Same adapter
returns same full FuelResult values, actual ordinary
xsht runtime-stats requests/peak for each exact arm; report
auth amortization vs extra representation boxing, no noisy CPU claim.
One-repeat actual effects are overhead control, not expected speedup.
All bounded, MemAvailable≥1.5GiB, max180s per run. Preserve old
bank loss and all controls; material requested-allocation reduction
must be measured, not inferred from fewer checks.

Independently screen actual complete allocation-site profile after
preparation arm: source identity and scopes int_value, bool_value,
slot_layout, prepare_mode, actual bank read path, verify/generate
certificate and VM run. Compare exact result and profile completeness,
do not attribute all scalar reconstruction to bank slot reads (it
also serves arithmetic/comparison/literal results), nor sum overlapping
inclusive attribution. If no authenticated meaningful isolated
rebox opportunity, park without another speculative representation.
If positive, prereg a genuinely independent source-bound next
intervention; no fused/changed VM logical instructions or fuel,
no production/native effect/interrupt claim.

## Result/break integrated exact result

Common tree continued from verified first merged #150 (merge3c715666).
Clean three-way against exact LAB103 historical base and merged LAB114:
port actual previous parser/function-parser/control-parser pinned hashes
and actual one pipeline, not a second runtime. Exact integrated
candidate commit ddeade17daaa5b74953b281d8b1d0ceefd6ef5c3 pipeline
SHA fc8005fc1ed957af444d4bde68b804081431be456b2792dc99d825e964dd523b.
Independent canonical source ABI and instruction arg/payload validator,
actual reachability and inductive initialized facts; terminal Err
return uses exact existing Result and does not execute later caller
instruction within failed frame. Existing minimum fuel accounting
and boxed fallback maintain aggregate snapshot; no new error handler.
Actual current typecheck four modules green with same published pair.

* Both ordinary and forced: all 24 CI121 check-only controls passed,
  including nine incumbent unsafe malformed accepts newly rejected,
  four valid accept and eleven prior rejects preserved, forged
  reached=true hidden handler certificate rejected. Prior 11 check-only
  controls exact as before. All malformed bytecode unexecuted.
* Both routes exact independent 25 source fixtures, 16 complete
  successes (including exact nominal UTF8 Err payload), 3 original
  faults, 6 expected refusals, 57 complete mode value/error/fuel
  comparisons each.
* Full 139 actual merged LAB114 source cases (127 success, six
  runtime fault, six refusals; 399 comparisons); full 1,285 prior
  cases (1,084 successes,162 faults,2 budgets,37 refusals;3,744
  comparisons). All 1,424 actual default cases, **4,143 exact**
  complete mode value/error/fuel comparisons, zero discrepancies,
  zero holds. Preserve actual source owners' pinned oracle, no
  baseline or scope downgrade.
* Actual exported 25 Program/certificate JSONL SHA
  be78208561f9096b1ef62b6593b03794cd745994cfd70ff80fe30465902c07b3.
  Independent LAB125 Result companion [#155](https://github.com/joshuarli/lab/pull/155)
  head66c9eb80…6b28, merged244050a, all 19 admitted/6 refusals
  structurally match previous actual IR/independent CFG and slot
  placement. 50 functions,1700PCs,1805 continuation edges,40
  backedges,10215 initialized bits,16 actual Err-terminal sites.
  178 logical slots (145Int/33 aggregate), six Result slots
  (8 stores/6 reads), no raw error slot; all445 loads/163 stores/77
  argument placements/34 calls checked. Independent result SHA
  1176fe61affe6c3e1fc334666adea500bdf791303dc004d5bedac115243b07dc.
  The static study is not a native or runtime memory proof.

Raw all receipts [result-integrated manifest](../../singularity/convergence/evidence/result-integrated/manifest.tsv).
Source and new actual input SHA manifests frozen in common repo.
Existing typed mini subset now executes real tar octal helper, WC
UTF8 helper and shuf arithmetic through shared implementation;
no claim generalized XSH schema/nominal error algebra or shipping
performance. Proceed next prepared-once economics, then exact
qualified LAB123 general schema observer-qualified merge.

## Prospective finite general-schema integration after preparation economics

Exact LAB123 merged51091a32 owner source fa2e5d8f627aca9e53605c7ba1757ca3e6a281a0.
Remote current master verified immutable archived pipeline SHA
803f4bbc6d75996a4d2a5af02c20f228bdd997ed2d75e0009acfa08d968533ec,
schemas dffe3fb633caec3417c1ab7745bafd06085c61168876aa529f7143aaeee30b13,
all exact other component manifests. Use three-way against exact
merged LAB114 and fully qualified preparation baseline; one common
interpreter, no parallel compiler or new language features. Actual
LAB123 extends Instruction.kind, Program ordered schemas and
observer; Value full typed fields, variant, payload_kind, observer.
Keep exact donor schema parse and typed verifier; source-order record
field evaluation then complete canonical field-order construction,
record projection exact schema owner/index, variant-build schema
and variant payload index. Result target inst.kind only constructor,
Err terminal preserves concrete original error family+variant+all
fields and rewraps declared result success type; normal successor
gets exact source value type. Aggregate fallback unchanged, never
turn a nominal payload into a guessed same-shape family. Scalar
canonical typed read reconstructs exact donor scalar flat values
only; no optimized field transfer/liveness arm until independently
authenticated real schema roots.

Independent convergence shape authentication must validate the whole
schema owner table, source-expressible params/returns/zero-arg main
and actual observer domain. Direct entry only Int/Bool/List[Int]
or non-Bytes-leaf record; non-Result observer must empty. Result
success domain is exact supported JSON leaf or record (no Bytes,
enum or non-JSON success); every potentially returnable local error
variant under specific family or broad Error must provide typed Str
message. Observer exact existing error family.variant with Str
message; observer may intentionally be a different nominal family
for false nominal identity. Preserve nominal false, don't require a
match with current payload family. Canonical instruction arg channels:
existing int,bool,slot,call,list-build,branches + record-build,
record-field,variant-build owner; data only bytes/text payload and
those three typed schema positional channels; kind only Result
constructors. Original typed verifier validates exact field types,
permutation, index bounds, target Result and error compatibility.
Complete CFG reachability/initialized facts and source-bound private
prepared Program unchanged, no serialized proof authority. Both
baseline and selected entry execution attach observer only on
successful outermost execution exactly donor; actual execution failure
preserves failure without fabricated observer.

Independent LAB143 schema-native controls frozen before integration
(44 valid/malformed check-only, exact Program fields; source positive
true/false nominal observer and widening with prefix, external
welltyped-changed schema binding controls distinct from type
verification). Do not execute malformed IR. New Program type changes
old fixed TarError opcode, so old check-only control archive remains
unchanged and is covered by independent new equivalent schema-native
init/ABI/hidden-handler/operand/payload controls; no silent synthetic
schema remapping to weaker oracle. All exact 1424 prior source cases
and 135 new primary source cases with explicit original holds plus
8 additional typed payload cases; actual source-owned references and
selected ordinary/forced mode comparisons. Independent emitted
typed CFG/init and private bank mapping on exact source; no general
schema observer closure claim beyond admitted finite flat schemas.
Keep prepare-once authority exact under new full Program and
schema/observer identity, independent repeated source check.
No product/native/performance/recursion/module/effects expansion.

## Preparation-once exact economics (source-bound mini-VM)

Candidate aee63106fd9891a6175b19fcd8cd1d8175452e25, pipeline
SHA 14a2efaad95d977ad059620977f061d3d0916cbf59c0ca561370009382b97591.
Private PreparedMode is not an exported capability. Each source batch
compiles once, passes the exact same immutable Program in both
prepare_mode and run_prepared, returns ordered observations only;
all typed proof checks preserved, no cross-source cache. Independent
CI source review confirmed only actual same-value call sites, route
authority private, execution function unchanged and every execution
fresh at initial fuel4096. Legacy boxed execute_mode on arbitrary
Program remains a trusted source-only path, not an external security
boundary; no general hostile-IR or persisted cache claim.

Actual both ordinary/forced 35+25+10 independent prior/new/fleet
source cases each route, 840 complete ordered each-vs-once result/fuel
comparisons per route, 696 valid executions and 48 mode-specific
source refusals, zero holds or discrepancies. Authority checks both
routes exact: prior source shape same-length literal 1/2/1,
same-length Unicode Err payload changed é 雪→ß 花,
repeat count0/9 refusal, source refusal before invalid mode,
fresh state and budget/error ordering. Four direct actual reference
runs independently return exact original/changed nominal message.
Four actual owned child SIGTERM tests (both strategies, both routes,
ready marker before compilation/admission/batch) all marker witnessed,
signal sent to owned child group, exit3, stdout/stderr empty,
no completed marker, no guard. This is outer process compatibility
only, **not proof of identical internal host poll cadence or
interruption timing**, and no production effect contract was changed.

Matched 24 actual ordinary runtime-stats invocations, all outputs
byte-identical per 1/3/8 repetition cohort and no guard/worker
allocation in measured route (verify exact JSON per archive);
complete same frozen 531B real XTS source stream, ten source-bound
WC helper programs, 150 declared slots/110 scalar. Compile once per
source and returned full outcome/fuel matched. Allocation requests
not retained heap, tracked peak thread-local only. No noisy CPU
claim. Exact summaries below as each→once, percentages are savings.

| repeat | mode | requested bytes each | once | requested-byte delta | allocation event delta |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | baseline | 1,150,838,786 | 1,150,824,162 | −0.001% | −0.002% |
| 1 | cert | 1,173,954,694 | 1,173,942,398 | −0.001% | −0.001% |
| 1 | banked | 1,177,392,540 | 1,177,373,332 | −0.002% | −0.001% |
| 1 | combined | 1,191,514,490 | 1,191,502,890 | −0.001% | −0.001% |
| 3 | baseline | 1,199,203,341 | 1,199,163,717 | −0.003% | −0.007% |
| 3 | cert | 1,268,463,713 | 1,222,282,433 | −3.641% | −11.385% |
| 3 | banked | 1,278,826,087 | 1,264,820,295 | −1.095% | −4.228% |
| 3 | combined | 1,321,132,493 | 1,274,814,901 | −3.506% | −10.953% |
| 8 | baseline | 1,320,118,592 | 1,320,014,224 | −0.008% | −0.020% |
| 8 | cert | 1,504,756,204 | 1,343,132,364 | −10.741% | −27.404% |
| 8 | banked | 1,532,411,298 | 1,483,439,394 | −3.196% | −10.762% |
| 8 | combined | 1,645,220,304 | 1,483,096,896 | −9.854% | −25.522% |

One-repeat controls negligible, no universal performance inference.
8-repeat cert requested saving 161,623,840B, combined 162,123,408B.
Tracked peak near identical for same route (cert 765,412→763,348 B,
combined 768,252→766,268 B at eight repeats), not a retained-memory
claim. Actual preparation amortization is a meaningful independent
mini-VM allocator-traffic result. Keep private source-bound API;
candidate for further qualified XSH substrate work, not native merge.

### Actual callsite causal screen

Eight actual matched source attribution profiles (four modes × each/
once at repeat3) complete, no dropped/omitted path calls; source SHA
verified, exact per-site spans and original output. Reproduce with
analyze_prepared.py; deterministic analysis SHA
eb49bfcb6c834cbdd80ff3dc87e875399868cb128927ea03bfe52da73f5c8551.
Inclusive profile facts (not additive across nested scopes):
cert prepare_mode actual calls30→10, bytes69,349,796→23,175,700
(−46,174,096B, matches overall allocation traffic effect), generate_init
30→10, verify_init30→10, authenticate_shape60→20. VM run_prepared
calls30 unchanged, bytes72,564,640→72,557,656. Combined preparation
69,567,824→23,254,176B, same VM run calls30. This distinguishes
actual removal of repeated authentication from execution optimization.
Compile itself dominates observed source workload (~1.126GB inclusive
root bytes); no complete product compile-cost claim.

Independent actual scalar rebox source callsite capture (not broad
int_value attribution): exact call-site span
int_value(int_slots[address.column]) in both banked/combined,
each/once, 12,804 calls, 38,412 allocation requests, 3,380,256B
regardless of auth reuse. No Bool slot reads on this ASCII helper
workload; do not infer general Bool. Whole banked once root
1,264,770,534B, isolated direct rebox ~0.267% root. Banked VM
run_prepared 131,257,756B versus boxed72,595,936B once; direct
read reboxing alone cannot close 58,661,820B gap. Keep banked
semantic mode as independent control, not economic improvement.
Park narrowly optimizing this confirmed low-root-share callsite;
seek genuine aggregate layout/ownership after schema integration,
not speculative scalar micro-tuning. No overinterpretation of nested
inclusive attribution or assumed native physical allocation.

Final full refactor regression on exact prepared source:
1,424 default prior cases, 1,211 success/168 actual expected faults/
2 fuel budgets/43 refusals/0 holds, 4,143 exact mode result/error/fuel
comparisons, zero mismatch. All 29 ordered batch summaries/stderr
byte-identical to previously qualified Result receipts, all prior
11 and Result24 check-only controls both ordinary/forced byte-identical
to previous exact source. No malformed execution. Full exact raw
[prepared-once manifest](../../singularity/convergence/evidence/prepared-once/manifest.tsv).
Actual matched allocation improvement only for repeated auth of
same immutable Program; no repeated absolute CPU or native speed
claim, keep guarded source-only scope. Next finite generalized schema
integration against this exact baseline.

## Finite general schemas: integrated shared source qualification

Exact source f1ca15f897016d8c4dd39ef6f2824607e27dc35e pipeline SHA
d13f6b3f0cefa01f7f9d2a7ca974764413d3e4858dbb056cbbb5b46a1c060a35 and
schemas dffe3fb633caec3417c1ab7745bafd06085c61168876aa529f7143aaeee30b13.
One actual common typed VM; immutable donor LAB123 parser/schema
extension intact, exact source-bound private prepare-once and typed
cache authority unchanged. Three structural integration conflicts
resolved in same path; actual first checker diagnostic reserved run
binding archived, corrected prospectively to outcome, seven checked
modules pass. Independent observer-valid/source ABI and canonical
operand channel auth; typed stack verification donor preserved.
Success only entry attaches program.observer, nominal Err payload
family/variant/fields exact; failure unannotated as donor. No schema
normalization or generic representation inferred from a type name.
All aggregate values remain unchanged boxed fallback, certified scalar
bank mode retained only as semantic control.

Actual complete primary/payload cohort: 135 original qualified fixture
rows including explicit 11 holds + 8 typed payload cases, all 143
default, 90 complete success/21 expected fault/21 refuse/11 holds,
333 exact mode result/error/fuel comparisons. Prior 1,424 default
cases all exact (all 29 stdout+stderr summaries byte-identical to
previous qualified preparation baseline). Total **1,567** actual
default source cases, 1,301 successes/189 faults/2 budgets/64
refusals/11 original holds, **4,476 exact mode comparisons**, zero
discrepancies, no guard fired. No invented pass for holds.

Selected exact schema-native independent actual 35 source cases both
ordinary/forced: 27 full successes,1 actual fault,7 refusals,84 exact
mode comparisons each; separate eight finite payload cases both
routes exact all successes and 24 mode comparisons each. Actual
check-only 44 independent controls both routes byte-identical:
7 valid preserved,19 incumbent rejects preserved,18 incumbent
unsafe accepts newly rejected. Explicit forged hidden-handler reach
row rejected. No malformed VM execution; wrong nominal owner,
same-shape record permutation, wrong field/payload, wrong UTF8,
unused operand kind/data/arg, out-of-domain observer, uninit/hidden
handler/entry ABI all exact. Directly source-bound preparation proof
preserved after extension: same authority stale payload/repeat/mode
checks both routes exact, actual 35 schema source cases each route
420 each-vs-once full ordered observations,336 executions/28
mode refusals; same complete values/error/fuel. No generalized
schema/native/effect/interruption claim.

Actual source-bound Program + certificate export SHA
344055325a24d62a9f1a2751fdb37daa97f0e55103e332a5b913eb83f790a7f1.
Independent LAB143 integrated read-only audit of this exact source:
all 35 Programs structurally identical to prior donor/reference
(28 admitted/7 refused), ordered schemas (62 actual schema rows)
and four observer identities exact; 118 functions / 1,007 PCs /
900 ordinary edges / 862 init bits (635 true), exact independent
typed control-flow and slot state. 76 logical slots (15 Int /
61 aggregate), all actual mapping/156 load-store/57 calls/15 arg
placements,39 checked Err terminals including two nonempty-prefix
widening sites. All 44 owner check-only receipts independently
matched, exact 7/37. No malformed execution and no independent
native/physical allocation proof.

Raw [schema-integrated manifest](../../singularity/convergence/evidence/schema-integrated/manifest.tsv)
145 gzip bodies with exact uncompressed byte counts/SHA. Scope
flat finite source-local schemas only, no recursive/modules/general
patterns/effects. Observer closure explicit. Next projection-only
materialization hypothesis requires independent LAB151 source/IR
literal, nominal identity, ordered field use and first fault controls
plus private representation/virtual fuel; no code added here.

## Projection-only private scalar bundle — preregistered separate arm

Exact qualified common schema baseline 96418daca34212503bde9a1e7aaae0f1b8afb958
merged #171 at ff1c53bb; pipeline d13f6b3f0cefa01f7f9d2a7ca974764413d3e4858dbb056cbbb5b46a1c060a35,
schemas dffe3fb633caec3417c1ab7745bafd06085c61168876aa529f7143aaeee30b13.
Exact LAB151 independently qualified archive c8d0e957517db236364bb6f76eb1a1de055e0e27,
merged fd973f2d. Actual certificate.mjs SHA
1b6ba7c72b1c30b4078e33aeb527ac1629069d91e5334c0e9ab880dc983db328;
prior-certificate SHA82132af7653b904ca14af9092470b57d16bf1a6b1389e3617a2ae91d17e12d58.
85 prior source/call sites (65 success,20 runtime) plus four owned
admitted and 12 strict refused; 69,004 virtual prefix/fault checks,
85 BigInt rows and 30 forged check-only controls. Virtual ledger is
not actual candidate execution proof. Freeze exact whole current
typed Program under private source-bound authentication. No externally
constructible plan, externally trusted flag, serialized proof or stale
reuse. Never execute malformed Program or counterfeit plan.

Use existing lexer and control_parser AST to reparse exact immutable
caller declaration, match actual typed call node and every direct
record argument's ordered fields and canonical Int/Bool literal
or unary negative atom to lossless typed IR producer instructions.
Must be unique exact matching AST call subtree with exact source span;
canonical literal syntax checked by actual token sequence after AST.
Do not infer source identity from a same-shaped nominal name,
substring match or secondary parser. Compare exact schema/param
owner/permutation/literal values and source spans with LAB151
independent source/IR certificates. All parameters nonempty scalar-only
nominal records, all demanded; only straight-line allowed callee
scalar/local ops, every parameter load followed by owner-matching
scalar record-field and sole predecessor, no parameter store, opaque
call/branch/return/forward/equality using aggregate or Result propagation
inside callee. Result scalar or exact direct return scalar record
build, local slots scalar, all actual callee PCs reachable.
Reverse exact literal/neg + record-build for every argument including
first origin, sole predecessor of every subsequent PC in suffix,
first origin predecessor rule, no cycles/repeated origin, no
alternate entry, no partial evaluation/restart. If uncertain before
execution, leave canonical ordinary route. All 85+4 plan expectations
and 12 refusal controls exact (or explicit conservative hold,
never broaden by ad hoc case names).

Implement two separately selected certified modes in existing single
VM: projection-probe keeps ordinary record materialization and counts
actual executed eligible record-build PC; projection replacement
uses private side bundle of canonical ordered scalar field data,
non-observable inert placeholder only in verified direct call
argument/load boundaries. No public Value representation changed.
Pass private bundle only to exact admitted call and matching nominal
parameter; callee load→field reconstructs ordinary canonical scalar,
no ordinary aggregate/equality/observer/escape consumes placeholder,
no stores or other unsupported use. Dynamic defensive fail-closed
must never trigger valid qualified source. Preserve every original
logical instruction, same per-instruction fuel decrement and checked
first error, return, field evaluation order, alias snapshots, no
mutation/reuse/physical ownership claim. Private count through nested
calls and failure/budget paths, compare actual probe vs replacement
counts and full original FuelResult on every case. Ordinary public
FuelResult and modes unchanged; source-only test observers expose
counts and bounded actual budget comparisons, not a public fuel
setting, route or certificate. Actual per-budget source-bound replay
canonical/probe/replacement at every integer fuel 0 through full
original executed fuel +1 (≤128, explicitly report bounded-out
control if any); compare exact error/value/remaining incl exhaustion
before/after each record-build/call and checked first failure. All
12 owned refusal controls use ordinary route, no fallback replay
after effects. Actual host owned readiness/SIGTERM compatibility
if feasible, no claim exact internal host poll cadence.

Real evidence: exact LAB140 frozen 140 source corpus and LAB151 16
owned controls (source/IR/budget/BigInt expectations). Compare
actual plan observation and 85+4 independent expected identities,
count actual site reach (prior runtime may fail before call).
Separate real data economics only:
previous exact already-owned LAB14 XLD object.manifest.tsv SHA
b725b7d16471a46f05b3d9f5f4674ed133bba9b359448d3f0b77a93d4338e762,
64 ordered actual object size rows totaling 6,360,904 B, 32 adjacent
pairs all inputs, exact Count.add unmodified donor
6f60f52ea1097a9ad74e96fd95e4790f5e18c120ef46ec629572291ccf8084b4.
Each pure source adapter converts the two actual size integers to
base-1e9 Count literal fields/ordered permutations and returns
exact Count.add JSON, independent integer oracle and actual pinned
direct source reference both routes. Use one donor repeated,
not broad XLD product or native coverage. Match ordinary certified,
probe, replacement source-bound data, repeat1/8 actual allocation
requests/peak, charge all plan parsing/auth/metadata costs, exact
logical output/fuel/actual materialization count. No timing claim.
Keep all source held/refused or unsupported gates explicit. Full
1,567 prior source ordinary four-mode regression after shared
execution refactor; actual projection source cohort and new 32
data cases, independent candidate plan+observer/fuel check before
research disposition. No production/native or whole-XLD link
claims. Reject/park if real economic gain not shown, no speculative
bank optimization or unrelated corpus fetch. Resource guard
MemAvailable≥1.5GiB max180s per process, coordinate other active
lanes.

### Prospectively frozen owned mixed scalar controls

Actual final plan export of the original 156 sources showed all 342
selected literal fields Int, not Bool. This supplement is independent
of the original 89 sites and 32 real-data pairs and leaves exact
a8b3911e940e89ffeda4831e2c86aa0f4bc58156 pipeline unchanged.
Four new owned source controls: mixed pair true/false with differing
Int and field permutation, direct false Bool return, checked callee
Int overflow after the Bool projection, branch-callee ordinary
fallback. Freeze exact sources/status/render/error and expected
eligible build reaches (2,1,1,0) in projection-bool4*.json before
their first run. Require independent original source references on
both actual pinned routes, actual plan/IR source identity and
cert/probe/replacement full typed results, all executed logical
budgets and reached-build counts. Any discrepancy holds the Bool
domain of the candidate; no tuning after results or counting these
as LAB151 prior controls.

### Result — semantic pass; reject current materialization representation

Exact authored candidate a8b3911e940e89ffeda4831e2c86aa0f4bc58156
pipeline SHA13d2b910e35c26e89b423f28742e019990b4f66ecf075528924b01ffac38b4c3.
Archived separately as
`experiments/singularity/lab118-projection-materialization/`, complete
source diff e1cac84b8fc9fe405add1eb0063eb56b5e4e3de4bd68a528793d932496ef6e4a.
The forward common pipeline has been restored byte-identical to #171
(d13f6b3f0cefa01f7f9d2a7ca974764413d3e4858dbb056cbbb5b46a1c060a35).
Verified application of archived patch in independent disposable
directory exactly reproduces candidate SHA. No projection side
instrumentation, extra empty argument lookup or plan parsing on the
forward common route. Baseline qualified prior source unchanged.

The emitted source witness uses actual existing lexer and control
parser, exact parsed AST node/ordered literal lexeme and raw span,
plus unique exact matching emitted producer window (even two
otherwise identically lowering independent source calls cannot borrow
one AST witness). No secondary parser and no external authority.
Actual all156 source plan rows, 89 selected sites (88 distinct source
IDs), 342 Int fields exactly matched independent LAB151 caller/callee/
producer/source/owner/permutation/literal/span identities; no extras,
no missing. The probe counts *reached eligible record-build PCs* while
keeping ordinary materialization; replacement counts the same reach
while skipping construction of the selected aggregate and using a
private scalar side bundle. This count is neither actual allocator
count nor a general proof every record is eliminated.

* Original 156 source rows per pinned normal/forced route: 125 success,
  30 exact runtime faults, one exact source refusal. Each route exact
  full FuelResult, materialization-probe/replace reach equality and
  selected 172 executed build reaches; 67 valid zero-activation fallback
  +1 refusal. Actual 150 complete bounded-prefix cases and 4,232
  full actual three-arm budget triplets per route; 5 valid zero-site
  long controls exceeded prereg ≤128 prefix bound
  (tar-guarded-nested-break 173, control-sum-conditional 169,
  control-nested-loops 211, shuf-record-field-alias 328,
  tar-tandem-real-overflow-first 817 used fuel).
  These five have exact full4096-fuel parity, not complete prefix
  enumeration. Refusal has no executable prefix. All raw matched
  normal/forced observations byte-identical. Independent CI expanded
  each selected straightline checked IR call schedule and verified
  *actual* cumulative reached selected build count at every budget,
  bounded by observed first fault/return; not merely twin agreement.
* Separate actual 64-object LAB14 size manifest (same SHA as prereg,
  6,360,904 bytes total) paired in order 32 Count.add donor inputs:
  exact independent integer reference and actual original pinned
  source 64/64 direct invocations both routes. All32 actual Programs
  and plans matched canonical nominal owner, ordered source field maps,
  raw integer literals and manifest; 960 complete actual budget
  triplets plus64 executed eligible reaches per route. Normal/forced
  raw identical. This is real XLD data in a small source adapter,
  **not an XLD linker execution**.
* Separately frozen four mixed Int/Bool actual owned controls (not
  added to old denominator): actual checked source, plans, emitted
  CL IR and complete budgets both routes. Direct8 statuses/stdout and
  overflow stderr exact, each route60 budget triplets and4 selected
  build reaches (2/1/1/0) with retained branch fallback; four Int
  +four Bool actual literal source spans/raw values/original
  permutations. Independent CI confirmed exact checked overflow at
  callee0 PC8 add, budget13 charged (before13 step-limit, at/after13
  original first fault). No AST-admission broadening after results.
* Six actual owned SIGTERM processes cert/probe/replace x both routes
  ready-before-batch, SIGTERM sent, exact rc3, no completion and empty
  stdout/stderr, no guard. Process-level interruption compatibility
  only, does not establish internal host poll/cleanup/span parity for
  native optimized code.
* Whole shared candidate ordinary four-mode regression actual 1,567:
  1,301 success / 189 faults / 2 fuel budgets / 64 refusals / 11 prior
  documented holds; 4,476 exact mode comparisons, zero discrepancy.
  Final checker green. Initial exploratory checks failed due wrong
  tool flag, spacing, named constructors and missing public docs,
  corrected prospectively before exact candidate freeze. Extra lint
  returned1 with22 style/scope warnings (incl baseline scope unused
  exports), retained raw; no lint-green claim or suppressions.
* Six actual isolated allocator processes on all32 real size pairs.
  Same instrumented candidate source, same root for repeat1/8, exact
  independent reference outputs and logical fuel across arms; probe
  and replacement reach64/512 selected builds, cert zero. Construction
  near-identical 27-byte requested-traffic difference across arms (exact totals recorded),
  no CPU/wall performance inference; actual execution:

| Repeats | Arm | Allocation requests | Requested bytes | Peak tracked bytes |
| --- | --- | ---: | ---: | ---: |
| 1 | cert | 3,574,810 | 840,102,292 | 574,940 |
| 1 | probe | 6,910,905 | 1,654,403,714 | 639,524 |
| 1 | replace | 6,917,439 | 1,654,912,192 | 644,100 |
| 8 | cert | 3,762,844 | 871,812,274 | 585,356 |
| 8 | probe | 7,108,543 | 1,688,734,707 | 649,860 |
| 8 | replace | 7,159,829 | 1,692,507,057 | 654,556 |

Replacement relative to probe at repeat1 +0.095% requests / +0.031%
requested bytes / +0.716% tracked peak; at repeat8 +0.721% / +0.223%
/ +0.723%. Replacement vs cert (including reparse and plan auth) at
repeat8 +90.277% requests / +94.137% requested bytes / +11.822%
peak. The candidate's reparse/plan costs dominate; exact component
attribution is not established by these root counters. Even the
isolated replacement with common plan cost is adverse, so do not
perform extra matched old-baseline timing or claim a physical memory
or general native win. Instrumentation also altered candidate cert
route across the VM; comparisons only between exact same candidate
arms, not against canonical uninstrumented prior #171.

Park current side-bundle representation, retain semantic evidence and
complete patch, retain qualified #171 shared common source. Next actual
question is direct source compiler/preparation allocation attribution
on the unchanged canonical common tree (not another record
representation tweak or speculative native product change). Production
native typed direct argument/tuple lowering remains separately
conditional on actual source identity, effects, checkpoint/alias and
shipping-product measured economics; no promotion.
