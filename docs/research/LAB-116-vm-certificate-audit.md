# LAB-116 — Independent typed VM certificate audit

Status: completed, certificate feasibility established on bounded actual emitted cohort; arbitrary-IR admission gap remains. Production held. Research-only, no XSH/compiler production edits.

Question: can actual archived LAB89/95/103 compiler output supply the initialized-slot and typed-successor obligations of LAB109, and what precisely does the current typed-stack verifier fail to reject? Do not claim the model theorem authenticates actual bytecode or proves source equivalence.

Frozen Lab source commit `b40ff25059eaf7c1a81bf17fa902edec8aa4fd42`. Verified exact Git blob identities before execution:

- `singularity-lab89-control/pipeline.xsh` — 417cc4c9d1216574cb23e06976d77a41c88ce88e
- `singularity-lab89-control/lexer.xsh` — 22972d34b876d4f5c9a2522d2e73e9b59069c488
- `singularity-lab89-control/numeric.xsh` — eaac883b8720e997ee0def3a8649c0b69d454cff
- `singularity-lab89-control/parser.xsh` — acf706b2360e9523b8cb70b1ce0d124d6b4cad39
- `singularity-lab89-control/control_parser.xsh` — 88f83738feef41b2f60e8ef0b333c712f5641cbe
- `singularity-lab89-control/function_parser.xsh` — 9b7b98281463dde8b3c9f2ad14a5994525c996b6
- `singularity-lab89-control/fixtures.json` — 3026be45abbb9e4538a164d27cff0598925e1222
- `singularity-lab95-bytes/pipeline.xsh` — 813c3b8dbf3e72f927b06d9bfec9d495e031ccdf
- `singularity-lab95-bytes/lexer.xsh` — 22972d34b876d4f5c9a2522d2e73e9b59069c488
- `singularity-lab95-bytes/numeric.xsh` — eaac883b8720e997ee0def3a8649c0b69d454cff
- `singularity-lab95-bytes/parser.xsh` — 4228b97edfc4e35af66dc6d67c44cd7129698853
- `singularity-lab95-bytes/control_parser.xsh` — d211fca901062e4a4bd3b4719028c22097833bf6
- `singularity-lab95-bytes/function_parser.xsh` — 9b7b98281463dde8b3c9f2ad14a5994525c996b6
- `singularity-lab95-bytes/fixtures.json.gz.b64` — 601e02df50c1cbdd9722f1f31c3f8037426b2ff6
- `singularity-lab103-collections/pipeline.xsh` — 8b68f1cfbcb335134d19f724f969c8b90c43d32d
- `singularity-lab103-collections/lexer.xsh` — 22972d34b876d4f5c9a2522d2e73e9b59069c488
- `singularity-lab103-collections/numeric.xsh` — eaac883b8720e997ee0def3a8649c0b69d454cff
- `singularity-lab103-collections/parser.xsh` — 7c9b90c03a11d014d155da794796e4fb62dc81a5
- `singularity-lab103-collections/control_parser.xsh` — 4ba971baf9357e0a38927600d425a6fc41f71291
- `singularity-lab103-collections/function_parser.xsh` — 1352aa2a4eb35ad8e6d4bc68d9ac049c2725f23e
- `singularity-lab103-collections/fixtures.json.gz.b64` — 25170fad9dc3b9c4c2fcf8c97903caf93e1e9254
- `lab109-init-proof/InitVM.lean` — 4dfbddd5b24e2ca24cfe725d5fd2e87d9ccc6a7f
- `lab109-init-proof/TypedVM.lean` — 7d24dd1f6a3551f257881da942e01a8be5b2fe25

The local paths above are cohort-relative aliases for Lab's archived `lab/singularity/lab89-control-flow`, `lab95-bytes-library`, `lab103-collections-record`, and LAB109/LAB104 Lean source directories. No historic author-program inputs. Published XSH4201fdd5 exact x86 static Crabc xsh SHA256 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d; fresh isolated copied modules; cache off, XSH_MODULE_PATH exact isolated cohort. No core build. The controller and exact selected source manifest will be committed before compile.

Frozen cohort IDs, selected from the archived fixtures JSON (decompress exact archived gzip base64 where needed):
- LAB89: euclid, sum-conditional, nested-loops, zero-loop, shadow-branch, shadow-init, both-arms-return, condition-call, branch-chosen-error, budget-loop, leaked-local, wrong-while-type.
- LAB95: lead-0, whole-scan, alias-rebind, present-zero-lazy, absent-lazy-overflow, negative-index-fallback, byte-len, wrong-byte-index, wrong-fallback.
- LAB103: bitlen-0, add-8-8, sub-8-0, alias-index, record-field-alias, append-alias, field-projection, literal-negative-read, positive-oob-index, descending-range, range-bound-once, zero-range, wrong-record-field, unsupported-record.

A read-only adapter calls exact `pipeline.compile` and reports returned Program + actual `pipeline.verify_program` only; never calls execute. Require actual admitted/refused outcomes by frozen owned fixture labels, no partial function list on refusal, all exact compiler source bytes. For all admitted functions independently validate signatures/slots/parameter prefix, opcode and numeric bounds, relative PC edge targets, typed stacks on each reachable path, exact joins, every reachable load dominated by definite init; actual stores add initialized slot, entry only argument prefix; derive fixed point by set intersection on every incoming edge (including loop). Validate all PCs have mapped certificate states or explicitly refuse unknown/unreachable; unknown op/type/arity rejected. Validate earlier-only calls with exact target parameter/return type and actual main zero args; stack top is last in Lab IR vs first in Lean; translate relative jumps to absolute, distinguish skip branch transfer, OptionalInt fallback. Do not silently project unsupported operators into theorem: only push Int/Bool, load/store, +, /, <, not, jump, jump-false-pop, return directly correspond to LAB104/109 base model. Other actual opcodes and call ABI are independently checked extensions, not proven transfer semantics.

Negative check-only mutation fixture (no VM execution) constructs typed but uninitialized Bool local, branch-only initialization, loop-zero initialization, valid both-arms initialization and dominating store, wrong main arity, plus invalid branch target/stack join/call ABI/Bytes payload/unknown unreachable opcode; compare exact original verifier and independent checker. Explicitly preserve expected counterexample: current verifier's declared-type loads don't track initialization, and verifies functions independently without main ABI/complete dead-PC checks. No fabricated source compiler defect if actual emitted IR passes. Require verifier negative control to reject each mutation except documented current-vs-independent checker gap; independent verifier rejects all malformed/uninitialized, accepts valid positive checks. Mutation only validated, never executed by any runtime. No proof reuse, no production, no performance or native claim. Bounded single lightweight published tool invocations per cohort + mutation per relevant compiler, timeout 90s each; no concurrency benchmark. Archive compact exact certificate and result, source/IR hashes, current verifier outcomes, limits and implementation seam (producer certificate plus independent load/activation binding, no unchecked Program construction).

## Observed disposition

[Actual receipt](../../lab/evidence/refresh/2026-12-27-lab116-vm-certificate-audit.md): all 29 admitted programs across 35 frozen owned inputs independently certified (107 functions, 4296 PCs, 4461 edges, 71 backedges). Six source refusals empty. Actual original verifiers accept five distinct malformed/uninitialized IR cases across all three snapshots (15 check-only acceptances), independent rejects all; six valid controls accepted both, eleven malformed controls rejected both. No hostile IR execution, no theorem authentication claim, no production change. LAB118 owns integration; use the archived independent auditor and extend source-defined typed obligations for new opcodes. Original preregistration and corrections retained in evidence.
