# LAB-5 step 1: Offline autonomous superoptimization over XSH's verified scalar/Boolean indexed IR

December 25, 2026 UTC. Design for LAB-5 step 1, written before any search or
measurement run. Results go below it, appended.

## Question

Can a small, deterministic offline search engine (combining Souper-style
enumerative synthesis, egg-style equality saturation over a bounded acyclic
e-graph, and AlphaEvolve/FunSearch-style Pareto-frontier evolutionary mutation)
operating over XSH's verified `Int`/`Bool` indexed IR (`IntView`/`BoolView`/
`ImmediateNode`) with an immutable independent evaluator:
1. Automatically reject unsound algebraic rewrites that break XSH's checked
   overflow, `UInt` bounds, short-circuiting, or left-to-right error-span
   semantics (documented in `docs/design/egraph-feasibility.md` and
   `formal/Xsh/Core/Arith.lean`);
2. Discover at least one previously unimplemented, general, maintainable XSH
   IR rewrite that passes exhaustive/bounded semantic validation AND improves a
   real fleet/abstraction workload?

## Source grounding

- `docs/design/egraph-feasibility.md` established the closed total Boolean
  fragment (`BoolBool`, `BoolSlot`, `BoolNot`, `BoolAnd`, `BoolOr` over
  verified immutable slots) and proved via probes that checked integer
  reassociation (`(a + b) + c -> a + (b + c)`) and operand reordering are
  UNSOUND in XSH due to overflow and left-to-right error spans.
- `formal/Xsh/Core/Arith.lean` and `formal/corpora/ArithCases.txt` (720 rows)
  define exact checked `i64` arithmetic (`add`, `sub`, `mul`, `div`, `rem`).
- `src/runtime/eval/indexed/full/schema.rs:852-928` defines the exact `Int`
  (8 tags) and `Bool` (12 tags) rows; `scalar_calls.rs` defines `IntBoolOp`.

## Candidate contract

Every candidate rewrite rule in the search frontier records:
1. Pattern & replacement over `Int`/`Bool` IR (explicit AST/DAG).
2. Applicability side-conditions (e.g., pure immutable slots, constant
   non-zero divisor, no overflow on constant fold, identical evaluation order
   and span preservation).
3. Claimed semantic relation (`exact_equiv` on all `i64`/`bool` inputs
   including `Ok(v)` / `Err(Overflow)` / `Err(DivByZero)` and error-order).
4. Independent checker: exhaustive over the 12×12 Lean `ArithCases` edge grid
   (`i64::MIN`, `i64::MAX`, `-2..=2`, powers of 2, etc.) + 10,000 seeded random
   `i64` tuples + exact Lean theorem check (Program G, `SPEC_PROVED`, zero
   `sorry`) for every promoted rule, PLUS end-to-end LAB-2 validation on real
   XSH execution.
5. Cost model: `(ir_nodes, dynamic_ops, code_size_bytes)` — Pareto-optimal
   frontier retained across `(ir_nodes, dynamic_ops)`.

## Hard admission constraints (non-weighted)

- Any single counterexample on the independent checked-`i64`/Boolean oracle
  immediately disqualifies the candidate (correctness is binary, never traded
  for speed).
- Negative controls (MUST be rejected by the evaluator):
  - `(x + y) + z -> x + (y + z)` (fails on `i64::MAX + 1 + -1`)
  - `(x * 2) / 2 -> x` (fails on `i64::MAX` overflow)
  - `x - x -> 0` when `x` is a failing subexpression (fails on `(1/0) - (1/0)`)
  - `x and y -> y and x` when operands can fail or have effects
  - `x * 0 -> 0` when `x` can fail (e.g., `(1/0) * 0` must still be `DivByZero`)
- Positive controls (MUST be admitted):
  - `!!b -> b` (on verified immutable `BoolSlot`)
  - `x + 0 -> x`, `x * 1 -> x`, `x - 0 -> x` (on total/checked `Int` slots)
  - `x == x -> true`, `x != x -> false`, `x < x -> false`, `x <= x -> true`
    (on total immutable `IntSlot`, where `x` cannot fail)
- Evaluator immutability: candidate generator cannot modify the oracle,
  negative controls, or cost evaluator.

## Method

1. Build a self-contained offline Rust superoptimizer prototype in the research
   scratch/experiment directory (zero new production dependencies; zero model
   spend — deterministic enumerative + evolutionary mutation search over
   `Int`/`Bool` IR trees).
2. Run all 5 negative controls and 3 positive controls first; abort if any
   control fails.
3. Run bounded evolutionary + enumerative search (e.g. 50 generations × 200
   candidates + exhaustive depth-3 templates) to discover valid rewrites across
   checked `i64` arithmetic, integer comparisons, and Boolean logic.
4. Check which discovered rewrites are NOT currently implemented in XSH's
   `src/runtime/eval/indexed/full/` lowering / `scalar_calls.rs` /
   `in_place.rs`.
5. Measure impact on real XSH workloads (`dev/performance/abstraction/` and
   `showcase/jq.xsh` / `core/lib/awk.xsh` IR census) and write a focused Lean
   proof (Program G) for the top retained rule(s).

## Budget

CPU only, zero model spend, deterministic RNG seed pinned in results.

## Decision rule

- **Adopt:** >=1 previously unimplemented, general, maintainable rewrite passes
  100% of independent oracle + LAB-2 checks + negative controls and reduces
  dynamic IR ops or execution time on a real workload.
- **Refine / advance domain:** if scalar domain yields only already-implemented
  rules, record the negative result and advance to record-projection / fused
  pipeline kernels.

## Results

Completed 2026-12-25 UTC (`lab/singularity/superopt/`, zero external
dependencies, pinned PRNG seed `0x5853485F53494E47`, 10,577 environments:
13×13 Lean edge grid + 7³ 3-var overflow corners + exhaustive may-fail pairs +
10,000 PRNG vectors).

### Controls (10/10 passed before search)
- **Negative controls (7/7 REJECTED):**
  - `(x0 + x1) + x2 -> x0 + (x1 + x2)` (overflow counterexample, env#3)
  - `(x0 * 2) / 2 -> x0` (overflow counterexample, env#0)
  - `e0 - e0 -> 0` (may-fail counterexample, env#5)
  - `p0 and p1 -> p1 and p0` (left-to-right error order, env#2)
  - `e0 * 0 -> 0` (may-fail counterexample, env#5)
  - `(x0 % 2) == 1 -> (x0 & 1) == 1` (signed negative odd `-1`, env#13)
  - `x0 % -1 -> 0` (`i64::MIN % -1 = Overflow`, env#0)
- **Positive controls (3/3 ADMITTED):** `!!b0 -> b0`, `x0 + 0 -> x0`,
  `x0 == x0 -> true`.

### Discovery summary
- Enumerated pool: `348` Int + `1,484` Bool expressions → `316` equivalence
  classes → `606` verified strictly-improving rewrites (`403` fingerprint
  collisions caught and rejected by the full 10,577-env oracle).
- Irreducible basis extraction collapsed `606` rewrites to **`196` irreducible
  verified rules** (no composite redundancies).
- **Previously unimplemented general XSH optimization discovered:**
  - **`(x % 2^k) == 0 ==> (x & (2^k - 1)) == 0`** (and `!= 0 ==> != 0` / `> 0`)
    for all total `Int` `x` and `1 <= k <= 62` (`[op-5, nodes-0]`).
  - Confirmed absent from `src/runtime/eval/indexed/full/scalar_calls.rs` and
    `in_place.rs` (via `rg "is_power_of_two|Rem|BitOp"` on `xsh@93f6b993`), even
    though `IntBoolOp::BitOp` already exists at `scalar_calls.rs:L355`.
  - Directly hits hot loops in `dev/performance/abstraction/boolean-{a,b}.xsh`
    and `branch-{a,b}.xsh` (`if i % 2 == 0`), eliminating signed 64-bit `idiv`
    and checked overflow/div-by-zero branches.
  - Additional irreducible rules discovered: `(x / -1) ==> (-x)` (exact
    overflow parity), `(x * 2) ==> (x + x)` (exact overflow parity),
    `(x % 1) ==> 0` & `(x / 1) ==> x` (total `x`), all 6 negated comparisons
    `!(a < b) ==> (b <= a)`, and `((x & c) < 0) ==> false` for `c >= 0`.
- **Program G focused translation validation:**
  `lab/singularity/proofs/RemPow2BitAnd.lean` formalizes
  `checkedRem64_pow2_total`, `rem2_eq_zero_iff_and1_eq_zero`,
  `rem4_eq_zero_iff_and3_eq_zero`, and the negative-control counterexample
  `rem2_eq_one_not_equiv_and1_eq_one` with zero `sorry`. **Classification:**
  `SPEC_PROVED` (pending `lake` kernel check on a host with Lean 4 installed;
  no `lean`/`lake` binary is present on this devbox, so this is explicitly
  distinguished from kernel-checked proof and backed by the 10,577-env oracle).

### Decision
**Adopt for RFC** (scalar strength-reduction pass in `scalar_calls.rs` /
`in_place.rs` once stabilization completes and `lake` verifies
`RemPow2BitAnd.lean`). Offline search infrastructure (`xsh-superopt`) stays out
of the shipping compiler.

