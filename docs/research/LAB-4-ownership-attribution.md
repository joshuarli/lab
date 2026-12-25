# LAB-4: Where do real XSH workloads spend allocation, copying and reference-count traffic, and which Perceus/Lean-style inference removes it?
Status: accepted
Priority: P1 (assumed)
Effort: M

## Summary
Attribute allocation, boxing, copying, reference-count operations, collection
updates and materialization on pinned fleet workloads, then determine which of
borrow inference, last-use moves, uniqueness-based in-place update, reuse and
drop specialization would remove the dominant costs without a user-visible
borrow checker. Receiving owner: XSH native-compilation and performance
campaigns.

## Motivation
- Perceus (Reinking et al., PLDI 2021): precise RC insertion, drop/reuse
  specialization, garbage-free execution. It assumes programs without cycles
  among reference-counted values and immutable data; reuse in place requires
  proving uniqueness at runtime or statically.
- Counting Immutable Beans (Ullrich and de Moura, IFL 2019): borrowed-parameter
  inference, owned/borrowed annotation, reset/reuse for destructive update in
  Lean 4's compiler.
- XSH facts to verify in step 1, not assume: its values have mutation, aliases,
  snapshots, identity, resources and threads (task statement), so Perceus's
  purity and cycle-freedom assumptions must be checked per representation. The
  IR already carries ownership evidence, layouts and captures (roadmap).
- Roadmap's performance checkpoint records measured abstraction costs (e.g.
  200,000 callback iterations at 68 ms direct versus 478 ms through a typed
  higher-order helper); those are interpreter figures and say nothing yet about
  ownership traffic.

## Design
- **Hypothesis and disproof.** On the portfolio, at least one of the listed
  inferred mechanisms removes a registered share of allocations or RC operations
  on eligible paths while preserving behavior. Falsified if attribution shows no
  such dominant source, or if the mechanism needs an escape hatch, runtime
  fallback or aliasing semantics change to stay sound.
- **Scope.** Attribution plus an analysis prototype on the IR, offline and
  non-production. Include adversarial cases: captured values, nested containers,
  escaped references, shared mutable state, failure paths. **Non-goals:** changing
  the allocator, new syntax, changing aliasing or snapshot semantics.
- **Inputs.** Portfolio in the grounding page (lexer, XSHT analysis, Freight
  planning, Buildlib resolution, Stuff planners, Laputa planning, XTS). Pins
  resolved at registration. Existing `xsht runtime-stats`, call profile and
  allocation counters first; add counters only for gaps.
- **Method.** (1) Attribute per phase, separating preparation, execution and
  host operations. (2) Classify RC and allocation sites by cause. (3) Per
  candidate mechanism, state the soundness condition against XSH's actual
  contracts, then build the smallest analysis and count what it would remove
  (static count first, dynamic after). (4) Validate any transformation through
  LAB-2.
- **Controls.** Negative: programs where aliasing makes in-place update
  observable (snapshot read after update) must keep copying. Positive: unique
  accumulator loops must update in place.
- **Budget.** CPU only; profiling overhead reported (roadmap records 3.74%
  median paired CPU overhead for the existing profiler).
- **Decision rule.** Adopt a mechanism for an RFC if it removes at least the
  preregistered share of its target traffic on at least two distinct workloads
  and passes LAB-2. Otherwise record negative result and the dominant source.

## Open questions
Cycle possibility in XSH heap values and threading semantics need pinned
definitions from `formal/Xsh` or code before any uniqueness claim.

## Decision
Pending.
