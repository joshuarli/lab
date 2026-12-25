# LAB-4: Where do real XSH workloads spend allocation, copying and reference-count traffic, and which Perceus/Lean-style inference removes it?
Status: completed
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
**Reject `0003` (LAB-4A) and Reject/Park `0005` (`RecordInt2`); Handoff general native record structs (`research-01-native-record-structs.patch`) to `experiments/native-lex`.**

### Phase III Convergence Update (2026-12-25)
- **LAB-4A (`0003`) — REJECTED (corrected `Arc::make_mut` attribution):** Instrumented `replace_shared_list_item` and `append_shared_list` across `N ∈ {32, 64, 256, 1024, 4096}, M = 1000`. On `origin/master` without `0003`, `Arc::make_mut` disassociates weak refs by moving the `Vec` header in $O(1)$ (`arc_moves = 1000`, **`vec_moves = 0`, `elem_clones = 0`**, flat `~914–1068 µs` across all `N` — NOT $O(N^2)$ cloning). Patch `0003` regressed the common `weak == 0` path by ~2× (`128–280 µs -> 368–590 µs`) scanning 16 `LIST_EXTENSIONS` slots and **broke chained `ACCEPTED` prefix extensions (`ext_hit2/3 = None`)**, degrading $O(1)$ validation into $O(N)$ full rescans.
- **LAB-4B (`0005` `RecordInt2` vs General Native Record Structs) — `RecordInt2` REJECTED/PARKED; Native Structs HANDOFF:**
  - `RecordInt2` (562 LOC across 20 files) covers only 2-int records (`1.20–1.24×` on 2-int; `0.96×` on 3-int `Triple`).
  - General Native Record Structs (`lab/singularity/patches-phase3/research-01-native-record-structs.patch`, ~190 LOC in `experiments/native-lex/translate.rs`, zero `libxsh`/`LoweredValue` changes, zero `unsafe`) emit typed Rust structs for arbitrary statically-known record shapes: **`71.2×` (`case_rec2_inline`), `45.6×` (`case_rec2_call`), `46.7×` (`case_rec3_call`), `53.2×` (`case_rec4_mixed`)** vs interpreter (`3.5×–8.2×` vs boxed `native-lex`), passing `622/622` `compare` + `560/560` `compare-cases` (`0` differ) with zero regression on `xsh-fs` (`159.44 -> 156.10 ms`).
  - `objdump -d` on `xsh_case_rec3_call` verified genuine checked loops and identified **`rt.poll` (`~17 ns/iter`, 2 out-of-line `libxsh` calls/iter)** as the dominant remaining gap to checked Rust (`0.23 ms`).
- See [PHASE-3-CONVERGENCE.md](PHASE-3-CONVERGENCE.md) for full tables and `Arc` scaling measurements.

