# LAB184 — Remove the special handler by eliminating captured outcomes

Preregistered 2026-12-27 UTC before candidate execution. LAB166 V6 immutable pure textual language (base `db07002aaad0cf97ee34aaa0c68cf98466200903b5ec7648f1ef394cea950510`, inferred `9f79935033e035c4ba1efa4e9653d1af4bbb05914c6102c1139a69b54c0cc6d9`) is the fixed incumbent. LAB182 established that current XSH can use precise family unions. This tests a narrower independent subtraction, not replacement of XSH.

## Arms and hypotheses

- A exact V6 handler and immutable capture/resume. B replace the special abortive handler parser/check/eval node with `case captured-expression with{success(v)=>{...}; Domain.Label(p)=>{...}; otherwise;}`. The explicit success arm binds the saved ordinary value, label arms bind exactly the declared payload. The optional `otherwise;` is explicit default **retransfer** of the original unmatched saved outcome, not catchall arbitrary code. Absence of it requires the static latent row minus all listed labels be empty. Redundant explicit default allowed for mechanical translation. The scrutinee must be captured; its acquisition effects escape first. No thunk replay. Existing capture/resume/ensure remain. No ordinary sum generalization or new runtime/cancellation primitive.
- Inference: acquisition row union residual if default is present union success-arm row (success reachability not encoded) union each exact label possibility AND that arm row, using existing bounded positive DNF. Refuse unknown/duplicate/provably absent label, missing/duplicate success, omitted residual, malformed payload access/type disagreement. No truncation.
- Derived handler surface uses `case capture(fun(){body}) with{success(fresh)=>{fresh}; LABEL(p)=>{...}; otherwise;}`; generated binder must be hygienic; translation constrained to actual supported source/callback shapes, not a theorem for all V6. Direct case on stored captured values may remove the previous distinct resume/handle pair. Compare a complete fictional catalog report and graph planner, exact preexisting independently authored fixtures and oracles, no actual host or agent actions.
- Predicted same output, static residual and ordered synthetic notes on supported baseline, but no assumption B has less core or source burden. Full exact graph276 and catalog55/273 where supported; actual inferred higher-order 64 label-subset pair controls with success, both exact transfer labels and conditional arm/callback rows. Independent selective stored-data controls: success transformation, omitted/default propagation, nested retransfer, callback acquisition transfer, eager first transfer and cleanup once. Deliberate mutants wrong default, replay/duplicate trace, dropped residual, unconditional guard, success-arm omission or failure. Compare static and runtime, not timing.
- Source/guide word and byte counts and number of core syntax forms; count both mechanical and direct stored-data surface. Preserve original negative/rerun receipts; no hidden adaptation or fixture shrink. No theorem, ordinary sum unification, production/real effects/model/agent authoring claim. Luna unavailable. Meaningful failure is a valid result.

Exact local existing Node v24.24.0 binary SHA `564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd`. Candidate manifest will be appended before invocation.

## Frozen first invocation

Archive source head536a8e7c. SHA-256:
- base.mjs 11132f25a5235fa48b938bff2e7f7da0a275c952d7ead5413b7defc2fb1f6b0b
- inferred.mjs 5a411e35f6b23927fe5542695f642b6d3871237ba32cc3ede1d1922caf572d57
- verify.mjs 0f04e67be83bfb436557457e2d105841f1c8baeb3f2fefd4954b7f5da6e19cbd
- guide.md 357d1c42bc449bb6fad793d59a426b7a746686555231db1bbff740b34766fab8
- LAB150 exact planner a4a56f0630d8f8fbf8bb9038714d5a24860b2d7be458155d4493f8aeaf6f5788, fixture-gen f6aa0fca9efb21908620f1df24a78a2d30dfe8de074848caf30a0af46a29a6a0, oracle b1384c74220d2fadb4cc3d0781c9d72de83aab006e7d070669b8086986cc12d8
- LAB174 exact model 989066d70e5e6176a6b8261f73b8e724afc531b414e717550a9a6828d7385a8c, oracle dc65ab87ffb2a30246d17ccb054527f85cb53ece361bc2607a42e4177b05adcc

Single bounded pinned Node invocation `node verify.mjs`; no product build or timing. Mechanical translator is restricted to these frozen fixture templates, not a new general language front end. Pre-execution code cost A 906 lines/53736 bytes, B 932 lines/55533 bytes (+26/+1797); guide A 467 words/3529 B, B 507/3828. Same number of top-level special control forms (handle replaced by case), additional arm machinery. No claim of reduction if behavioral gates pass.

## First invocation and narrow correction

Actual first exit1, stdout3,862,615 B SHA b96d282bf20e5b0ee818678bd7f621d15b3ae24d97b428e1fc41aa4bf75211dd, stderr0 B. 1841/1842 checks passed. Every normal graph/catalog/row case and focused negative passed; only caseTwice was not killed because its existing selected witness read an already stored immutable variable, so its duplicate scrutinee evaluation had no note side effect. This is an unqualified first mutation run, not an ordinary case failure. Original exact compressed receipt archived as first.out.gz.base64.

Before second invocation, freeze verify-v2.mjs SHA 708f9ebb9a575080aaf1ea08ac42261c4627c761ae77aaa1bca837c8429daef6. Exactly one index changed from 0 to 2 for caseTwice, using the existing checked unmatched-case capture control where the scrutinee invokes `pick` and emits body/cleanup notes. Candidate, all normal expectations, fixtures, and other mutant controls unchanged. No rerun unless this exact correction.

## Exact final result and decision

Second exit0, stdout3,862,613 bytes SHA `8ea0e1025c702cc7e54ddc8a6700042195ba0df71585288ac19997520802a64a`, stderr0 bytes. **1842/1842** exact checks; comparing all records to first invocation, only caseTwice changed False→True. All five deliberately broken modes detected (case scrutinee duplicated, success transformation skipped, wrong default arm, dropped static residual, unconditional label-arm row). Full raw second receipt archived. Each includes actual expected vs actual, not just success counts.

| Actual check cohort | Count | Result |
|---|---:|---|
| LAB174 catalog, 55 batches /273 requests, collect + replay × V6, mechanical V7, direct V7 | 330 | exact stored immutable value, rendered report, payload, row, and ordered trace |
| LAB150 graph, 276 fixtures, raw + explicit classification report × V6/V7 | 1104 | exact output, ordered notes, first transfer, residual row |
| all 64 callback row-subset pairs ×3 concrete inputs × V6/V7 | 384 | closed row equals independent set equation, exact success/transfer/trace |
| focused successful transformation, selected payload, unmatched default, exhaustive, nested reraising, acquisition-first, stored reuse, first transfer | 8 | exact |
| static refusals including obsolete handle surface | 11 | exact diagnostic codes |
| deliberately broken candidate modes | 5 | detected |

Total = 330+1104+384+8+11+5 =1842. In particular, direct classification of a stored catalog outcome bypasses the former resume-to-transfer-to-handler path without replaying the producer. Capture of direct handler body adds another wrapper; nothing here measures runtime memory, timing or real cleanup/cancellation.

| Authored finite source scope | V6 bytes / whitespace words | V7 bytes / words |
|---|---:|---:|
| catalog precise complete functions |3647 /175|3785 /176 mechanically;3704 /172 direct stored case |
| graph planner complete functions |3539 /236|3746 /238 |
| graph explicit classification report adapter |1051 /19|1120 /19 |
| generic guarded callback function |55 /5|93 /5 |
| two executable source files |53736 B /906 lines|55533 B /932 lines |
| guide |3529 B /467 words|3828 B /507 words |

Direct classification is 81 B smaller than the mechanical case equivalent, not an overall win over V6. Count includes all actual graph classification adapter branches rather than concealing them. Mechanical generated identifiers are intentionally conspicuous/hygienic; author aliases could be shorter but not measured. Exact labels still nominal; outcome + capture/raise/resume remain, case replaces handle 1:1 as special control form, adds success/default obligations. Candidate implementation retains the inherited selector mode for unchanged pure cleanup semantics; no unrelated pruning.

**Decision: reject replacing handle on this evidence.** A first-class case over stored outcomes is a coherent distinct operation and may deserve consideration alongside, but eliminating normal handle adds capture/success/default ceremony, increases core and guide footprint, and has no measured author/implementation reduction. Preserve strongest existing V6 and current XSH's actual union capability. No new primitive justified as a result of these same benchmarks alone. Captured-case markup is not generalized arbitrary sums, no proof for all source programs, no claim of principal inference outside existing finite DNF domain. Mechanical fixture-only translator not general; generic success possibility remains conservative. Source review also identifies contextual `otherwise` token in first arm position as a reserved-prefix conflict for a potential qualified label `otherwise.Name` (not executed in frozen corpus); not silently fixed or claimed qualified. No agent-task/model, real host, production, allocation, or performance claims. Luna comparison remains unavailable. Retain both receipts and variants for future evaluation.
