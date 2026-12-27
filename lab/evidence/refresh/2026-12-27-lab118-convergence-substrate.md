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
