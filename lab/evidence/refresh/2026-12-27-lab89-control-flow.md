# LAB-89 result: typed imperative control flow, actual owned-source execution

Preregistration #108 / f8f34d0537eed92f30f69a7ad869ad9e3636aac9 before new fixture/reference/candidate execution. Exact published XSH4201fdd5 Crabc x86 and xsht pins in prereg. No historical corpus source executed. Prior 652 owned LAB83 reference outcomes reused, no new external reference runs for them. No native/core/product changes.

## Composed frontend and typed compiler

The original lexer/numeric/expression parser are byte-identical. Existing function_parser.xsh only exposes the already implemented header and simple-statement helper/type (three export/doc changes, existing bodies unchanged). The new control parser uses those helpers, source-start lexed token boundaries and Pratt expressions to produce bounded flattened statement nodes with separate lexical child counts. It accepts source-statement if, optional same-line else, while, explicit nested return and outer simple statements; it refuses value-if, else-if, break/continue, bare contextual syntax and unsupported forms.

Lowering builds fixed typed slot IDs. A fresh lexical block inherits the current bindings, appends distinct slots on nested declarations, resolves the nearest binding, and discards lexical name visibility on block exit; every loop iteration executes declaration stores again. Outer assignments remain visible, nested shadow initializer resolves the outer binding before the new slot exists. Only complete typed functions are emitted; both branches statically checked, condition Bool mandatory. Statement early return targets the function, and both returning arms can end the function. VM executes explicit relative branch/pop, unconditional jumps, loop backedges and the prior expression stack code. Total 4,096 executed instruction budget shared across calls and loops; distinct step-limit, no partial output.

Compiler-created IR must pass a typed stack-signature worklist before admission. All branch target offsets range-checked, all reachable predecessor stack signatures exact at joins and backedges, condition Bool/pop, slot types, call signatures and function return type verified, reachable return required, reachable fallthrough rejected. This is a compiler invariant and not an arbitrary hostile bytecode verifier: no untrusted instruction deserialization, definite-initialization proof, effects, memory ownership or general interruption claims. Source compiler lexical discipline guarantees initialized local slots on qualified programs. Runtime trusts its own checked IR.

## Actual owned source and process qualification

35 independent authored complete source programs. Published reference normal + forced actual 70 process runs, raw reference stderr byte-identical across routes. 18 supported values, 4 expected runtime failures, 11 static/scope refusals, 2 deliberate resource-budget cases; no unresolved holds. Candidate normal + forced actual CLI 70 runs, zero mismatches: exact successful stdout/status, actual expected runtime status3/no stdout and semantic error kind, scope refusals status2/no stdout/explicit reason; budget status3/no stdout/step-limit, separate intentional scope result. Reference 7 static or parse rejects, 4 valid unsupported (value-if, break, continue, else-if). Budget reference valid finite loops printed 1000 and 600; candidate correctly stopped at fixed global budget; no semantic-parity claim on budget controls. Raw incumbent diagnostic spans not reproduced by VM.

Batch executed 40 full compiled function bodies/433 static instructions, no mismatch or partial refusal. Euclid(1071,462) actual result 21, Euclid zero case 24; sum with nested condition, nested loops with reinitialized local, zero loop, nearest lexical binding and outer assignment, branch initializer shadow, both-arm lexical names, early branch/loop return, selected/untaken errors and condition/body first failure. Actual emitted Euclid/backedge, shadow distinct slot IDs and both-arm early-return bytecode retained. Exact static check/lint all12 passed. Initial verifier-only control used unsupported negative assignment index and was corrected to literal exact index before passing final; no fixture or candidate semantic change as a consequence.

Prior LAB83 47 and 605 frozen oracle batches replayed through new compiler+VM, no external reference repeat. Both exact old stdout receipts reproduced, 20 values/15 runtime/12 refusal and 471 values/134 errors respectively, all zero differences, same compiled function/static instruction counts (65/346 and 1,210/5,720). Exact original oracle inputs recreated byte-identically from prior reference.json and compressed raw boundary JSONL using checked-in jq projections. Advanced prototype has 687 total distinct qualified/expected/refused/budget cases across original and new runs, 652 historical *owned* fixtures retained, not historical author corpus.

## Negative controls

- Wrong conditional jump polarity: exit1, 22 actual value/runtime/budget mismatches, including Euclid/nested loops, selected errors and formerly skipped failures.
- Earliest rather than nearest lexical binding lookup: exit1, 4 mismatches (shadow-branch, shadow-init, loop-shadow, and wrong admission of immutable shadow).
- Actual synthetic verifier witness: valid typed join/backedge and reachable return accepted; out-of-range jump, incoming type conflict, incoming depth conflict, wrong Bool condition, reachable fallthrough and no-return cycle all refused. The type/depth conflicting predecessor is arranged to arrive *after* the valid predecessor; removing just the repeated-state stack equality check allows incompatible later predecessor, actual assertion fails exit3 at wrong_type. Verifier inputs only constructed for static checks, never executed. Exact raw mutant reports and source hashes in manifest. All mutants are isolated copies, original candidate fixed across old regression and new process runs.

## Reproduction

In lab/singularity/lab89-control-flow, provide verified pinned XSH/xsht and LAB83 directory:

    node fixtures.mjs > fixtures.json
    node reference.mjs . "$XSH"
    jq -c -f regression47.jq reference.json > runner-cases.json
    "$XSHT" check lexer.xsh numeric.xsh parser.xsh function_parser.xsh control_parser.xsh pipeline.xsh runner.xsh regression_runner.xsh run_owned.xsh frontend_runner.xsh expression_runner.xsh verifier_controls.xsh
    "$XSHT" lint lexer.xsh numeric.xsh parser.xsh function_parser.xsh control_parser.xsh pipeline.xsh runner.xsh regression_runner.xsh run_owned.xsh frontend_runner.xsh expression_runner.xsh verifier_controls.xsh
    "$XSH" verifier_controls.xsh
    "$XSH" runner.xsh runner-cases.json
    node compare-cli.mjs . "$XSH"
    "$XSH" run_owned.xsh owned-cases/euclid.xsh --ir
    "$XSH" run_owned.xsh owned-cases/shadow-branch.xsh --ir
    "$XSH" run_owned.xsh owned-cases/both-arms-return.xsh --ir
    jq -c -f regression47.jq "$LAB83/reference.json" > prior47.json
    base64 -d "$LAB83/boundary-raw.jsonl.gz.b64" | gzip -d | jq -cs -f regression605.jq > prior605.json
    "$XSH" regression_runner.xsh prior47.json
    "$XSH" regression_runner.xsh prior605.json

Mutants: clone same modules/runner/verifier to separate dirs; branch `if !b { ip += inst.arg; continue }` -> `if b { ip += inst.arg; continue }`; shadow `let i = locals.len() - 1 - offset` -> `let i = offset`; join verifier delete `return false unless seen[at].stack == stack`. First two run same runner on frozen runner-cases, third run verifier_controls only. No broad self-host/production, renderer, general grammar or benchmark claim. Next coherent mile is data and loop-control surface chosen by an actual independently executable target program, rather than broad grammar coverage or another native compiler.
