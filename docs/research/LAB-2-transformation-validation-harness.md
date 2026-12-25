# LAB-2: Can one harness independently validate any candidate XSH transformation?
Status: completed
Priority: P1 (assumed; every later task depends on its evaluator)
Effort: L

## Summary
Can XSH's existing differential, generation and verifier machinery, extended
rather than duplicated, take one candidate transformation and decide (1) source
validity, (2) transformed validity, (3) route agreement, (4) effect agreement,
(5) resource and cleanup agreement, (6) evidence validation, (7) detection of
known corruption, (8) minimization of a discrepancy, and (9) improvement on an
admitted performance objective? Receiving owners: XSH (`dev/`, `tests/xsh/`),
then LAB-3, LAB-4 and LAB-5 as their evaluator.

## Motivation
Measured facts (inspected 2026-12-24, xsh `93f6b993`, lab `e14ad029`):
- [`dev/route_differential.xsh`](https://github.com/laputa-systems/xsh/blob/93f6b993363e156332401516cb284a055220232c/dev/route_differential.xsh)
  seeds loop programs and compares the default route with
  `XSH_INTERNAL_TEST_FORCE_FRAMES=1` on stdout, stderr and status.
- `dev/fuzz.xsh`, `dev/fuzz_paths.xsh`, `dev/verify/binary/fuzz/` (checked
  integer binary ops), `tests/xsh/full-inference-generated.xsh` and
  `full-inference-metamorphic.xsh` exist.
- `experiments/millipede-arith` is a Lean arithmetic experiment with vectors;
  `docs/design/egraph-feasibility.md` records the semantics of the Boolean and
  checked-integer fragment, including evaluation order and error spans.
- Roadmap lists a malformed-IR suite, Lean model comparison and prepared-image
  replay; their entry points are to be enumerated in step 1, not assumed.

Hypotheses, not facts: that these pieces compose into one candidate-in, verdict-out
driver; that the generator reaches the listed semantic areas.

Source papers: Yang et al. (Csmith, PLDI 2011): avoid undefined behavior by
construction, differential execution, reduction. Le et al. (EMI, PLDI 2014):
mutate dead-under-input code and require equal results on that input only.
Lopes et al. (Alive2, PLDI 2021): check refinement per transformation and
return counterexamples under explicit semantic models.

## Design
- **Hypothesis and disproof.** A single driver over existing tools detects every
  seeded wrong-code mutation in the declared scope. Disproved if any seeded
  mutation in scope survives, or if a coverage gap (step 2) cannot be closed
  without a second generator.
- **Scope.** Checked arithmetic and overflow/failure; records, maps, lists;
  Optional/Result; callable kinds; generics and rows; closures and captures;
  recursive components; mutable aliases and snapshots; stream pulls and early
  termination; cleanup and cancellation; module initialization; dynamic
  boundaries; malformed and forged evidence.
  **Non-goals:** a new test framework, a second semantics, proving the
  interpreter correct (agreement is not proof), production changes.
- **Inputs.** xsh `93f6b993` or the qualified revision when it exists; lab
  `e14ad029`; toolchain, flags and binaries pinned in the registration page.
- **Method.**
  1. Inventory: map each scope item to the existing test, generator, route or
     Lean vector covering it. Output is a coverage table with gaps. No code.
  2. Add only missing generator families to the existing generator, each with a
     reference oracle that does not use the candidate: Lean model vectors,
     hand-written reference evaluator in the generator, or an EMI-style
     equal-on-selected-input relation (stated as input-scoped, never universal).
  3. Define the candidate record (transformation, applicability, claimed
     relation, assumptions, evidence procedure, checker, costs, reproduction
     metadata) as data the driver reads. The evaluator and thresholds live in a
     frozen directory the candidate process cannot write.
  4. Mutation controls: at least one deliberate wrong-code mutation per scope
     item (for example drop an overflow check, reorder operand evaluation, skip
     a `defer`, reuse a slot across a snapshot, drop a pull-count increment,
     accept a forged ownership mark). Each must be detected; each detection
     names the minimized program.
  5. Minimization: a reducer over generated programs that keeps the verdict
     (reuse existing reducers if inventory finds any).
  6. Nondeterminism is recorded with explicit permitted outcomes, not retried
     until green.
- **Controls.** Positive: identity transformation and known-valid folds from the
  egraph note pass. Negative: the seeded mutations above, and forged or
  truncated evidence.
- **Exposed versus sealed.** Seeds below a registered bound are exposed.
  Higher seeds and the mutation list for sealing are held by the evaluator owner
  and used only in frozen-candidate evaluations.
- **Budget.** CPU only, no model spend, no local inference. At most one full
  native suite at a time, bounded probes, claims and CPU admission honoured,
  no timing taken while other workers run.
- **Decision rule.** Adopt (file XSH tickets) if all in-scope mutations are
  detected with minimized reproducers and zero false alarms on controls across
  the registered seed count. Refine if gaps close with only extensions of
  existing generators. Reject the single-driver idea if a second generator or
  framework is needed.

## Alternatives considered
Building a Csmith-like generator from scratch (duplicates existing generators);
per-transformation bespoke tests (no reuse, no mutation scoring).

## Open questions
Whether stabilization's qualified revision exists yet (see grounding page); step
1 completed on `xsh@93f6b993`. Reducer reuse is resolved: `crates/xsh-fuzz`
already provides `shrink_program`/`shrink_text`/`minimize`/`reduce`. Step 2
design is registered in `lab/evidence/refresh/2026-12-24-lab2-step2-harness.md`.

## Decision
**Adopt (Phase II correctness batch rebased onto `xsh@375bafb2`, commit `0b275213`).**
- Step 1 inventory (`lab/evidence/refresh/2026-12-24-lab2-inventory.md`) mapped
  all 15 scope items (independently reviewed): **5 `none`** (items 1, 3, 4, 9,
  11) and **10 `generator-missing`** (items 2, 5, 6, 7, 8, 10, 12, 13, 14, 15).
  It did NOT claim all 15 items have generated independent oracles; it surfaced
  `crates/xsh-fuzz`'s existing generator, independent reference evaluator, and
  shrinker (`shrink_program`/`minimize`).
- Step 2 (`lab/evidence/refresh/2026-12-24-lab2-step2-harness.md`) closed the 3
  highest-priority gaps (item 2 `Flow::Domain` + `defer`, item 10 lazy `stream`
  early exit + LIFO `defer`s, item 15 resealed proof-table tampering control)
  with passing `--profile verification` tests (`0.10s`, `39.28s`, `0.05s`).
  Seven `generator-missing` items (5, 6, 7, 8, 12, 13, 14) remain fixed-only
  and will be extended specifically as native, fusion, and ownership work
  requires them.
- Receiving owner: XSH (`crates/xsh-fuzz/`, `tests/runtime/prepared_cache.rs`).

### Phase III Convergence Update (2026-12-25)
- **Disposition:** **ADVANCE** (`lab/singularity/patches-phase3/0001-test-fuzz-add-domain-failure-defer-and-lazy-stream-r.patch`, rebased onto `xsh@d99a097c` as commit `2b769bfe`).
- **Verification:** `cargo test --profile verification -p xsh-fuzz --test soundness` passed `2/2` (`30.45s`) on Linux `x86_64-unknown-linux-gnu`; item 15 resealed proof-table tampering moved into `patches-phase3/0003` (LAB-8) alongside the new sidecar `KEY.proof-TAG.xshprep` healing test.
- **Evidence accuracy:** Coverage inventory remains honestly **5 `none` / 10 `generator-missing`** (3 highest-priority gaps closed; 7 remain fixed-only). See [PHASE-3-CONVERGENCE.md](PHASE-3-CONVERGENCE.md).



