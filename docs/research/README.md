# Lab research tasks

A research task asks a question whose answer could change a fleet decision.
It is not an implementation ticket or a promise to ship. Follow the
[RFC convention in usr](https://github.com/joshuarli/usr/blob/897c5a66d73d2fbe5e716d83bd0b1d5062d8eee6/dotfiles/base/.agents/skills/todo/SKILL.md#rfc)
for the shape, and [studies](../studies.md) for the experiment protocol.
A supported negative result is as useful as a positive one.

## Filing and lifecycle

- File one question per `docs/research/LAB-<number>-<slug>.md`. Allocate the
  next unused number; never reuse one. Link the open task from the roadmap
  and extend a matching task rather than duplicating it. The roadmap owns
  sequencing; this directory owns question and design.
- Write only enough to start cold. Pin inspected inputs; identify missing
  pins, access or hardware as blockers, not guesses. Reuse existing lab
  fixtures, judges and harnesses before adding a driver.
- Status is `draft | accepted | running | completed | superseded by LAB-N`.
  Accepted means ready to research, not authorized to spend, start parked
  inference, change production code or merge a prototype. Follow the
  repository's containment, budget and owner-decision rules. A blocked
  task keeps its status and names the blocker in Open questions.
- Start with source study, deterministic replay and the smallest screen.
  Register the exact experiment in `lab/evidence/refresh/` before the first
  run as required by studies. Freeze inputs, oracle and decision rule;
  append deviations and results rather than rewriting the design. Keep
  exposed fixtures separate from sealed qualification tasks.
- Close by filling Decision with adopt, refine, defer, reject or inconclusive,
  the evidence link, limitations, and what would reopen the question.
  A recommendation to adopt is not a merge authorization. File downstream
  implementation tickets or RFCs in their owning repositories as needed.
  Remove completed tasks from the open roadmap sequence; retain the task
  and evidence as a research record, with no separate done list. Unlike
  implementation RFCs, negative research must remain discoverable.

## Template

```markdown
# LAB-N: <decision-oriented title>
Status: draft
Priority: P3 (assumed)
Effort: S | M | L

## Summary
Question, intended decision and receiving project(s).

## Motivation
Observed problem, impact, prior evidence and pinned source links.
Distinguish reported results, measured facts and hypotheses.

## Design
- Hypothesis and disproof: what should improve and what would falsify it.
- Scope and non-goals: what may change; what must remain unchanged.
- Inputs: exact revisions/digests, harness, model/effort, tasks and baseline;
  identify pins to resolve before running.
- Method: smallest useful comparison, controls, order, independent oracle,
  exposed versus fresh split and measurement units.
- Must hold: invariants, containment and policy; include negative controls.
- Budget and stops: bounded calls, elapsed time, cost and prerequisites.
- Decision rule: predeclare thresholds and what each result means.
- Deliverables: reproducible commands, evidence path, result and handoff.
  Name parallel ownership only if it earns its coordination cost.

## Alternatives considered
Credible alternatives and why the proposed experiment discriminates them.

## Open questions
Unresolved assumptions, access, budget or approval blockers; none if empty.

## Decision
Pending. On completion record outcome, decisive evidence, limitations,
downstream owner and reopening conditions.
```

Keep this format for non-language fleet research too; language and API
studies still follow the existing studies protocol and XSH RFC policy.

## Active syntheses
- [PHASE-4-NATIVE-CONVERGENCE.md](PHASE-4-NATIVE-CONVERGENCE.md) — XSH Singularity Phase IV Native Convergence: unified native substrate (`patches-phase4/`), reported GNU native-XTS and unpinned XLD observations, synthetic layout model (`phase4_layout/`), author-reported Lean 4 local codec/slot model (`LayoutAndBorrowLegality.lean`), partial-shard compiler microfixture (`phase4_inc/`), narrow OptiMuzz comparison (`phase4_fuzz/`); reviewed archive, production adoption held, and gated self-hosting milestones (`SH1–SH7`). Registered task: [LAB-12-unified-native-substrate.md](LAB-12-unified-native-substrate.md).
- [PHASE-3-CONVERGENCE.md](PHASE-3-CONVERGENCE.md) — XSH Singularity Phase III architectural convergence, patch triage (`patches-phase3/`), Linux `amd64` `native-lex` qualification, shared optimization matrix, and next-workload recommendations.

