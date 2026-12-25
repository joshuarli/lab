# LAB-6: Does naming a relevant paper, or describing its method, improve an agent's engineering outcomes?
Status: draft (blocked: no authorized model budget)
Priority: P3 (assumed)
Effort: M

## Summary
Measure on matched tasks whether (A) a precise task, (B) the same task naming
one relevant paper, or (C) the task plus an accurate compact description of the
paper's applicable method and invariants changes first-attempt correctness,
repair turns, defects and accepted-solution quality. This is a behavioral
question about prompts. It makes no claim about training. Receiving owner: lab
and usr agent instructions.

## Motivation
Untested hypothesis from the campaign brief. Lab already has exposed and sealed
task sets, independent acceptance, repair budgets, disposable guests and
registered designs (`docs/studies.md`, `lab/evidence/refresh/`). Prior small
screens show limits: 17 versus 24 of 48 gave p = 0.17 (studies.md), so samples
must be sized in advance.

## Design
- **Hypothesis and disproof.** C improves accepted correctness over A by at
  least a registered margin; B alone does not. Disproved if C is not better than
  A at the registered interval, or if gains vanish on sealed tasks.
- **Inputs.** Tasks drawn from LAB-2 to LAB-5 sub-problems with independent
  oracles, each with one paper clearly relevant. Same model, reasoning effort,
  tools, context, repair budget, difficulty and evaluator across arms; attest
  actual provider, model and reasoning configuration from the harness, not
  display labels. Order randomized, seeds recorded.
- **Measures.** First-attempt and final correctness, repair turns, semantic
  defects from independent review, performance of accepted implementations,
  tokens and elapsed time per accepted result.
- **Must hold.** No credentials in guests, offline execution, no cross-provider
  or cross-budget comparison, sealed tasks used once.
- **Budget.** Zero until an owner authorizes a dollar and call limit. Sample size
  and power calculation are to be registered with the budget.
- **Decision rule.** Preregistered before any spend; null results retained.

## Open questions
Blocked on authorization to spend. Task authoring should wait until LAB-2
oracles exist.

## Decision
Pending.
