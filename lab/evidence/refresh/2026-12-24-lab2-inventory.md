# Which semantic areas does XSH's existing test machinery already cover, and where are the gaps?

December 24, 2026 UTC. Design for LAB-2 step 1, written before the first run.
Results go below it, appended. Read-only: no model calls, no builds beyond what
the commands below need, no production changes.

## Hypothesis and disproof

Every scope item in [LAB-2](../../docs/research/LAB-2-transformation-validation-harness.md)
maps to at least one existing generator, test, Lean vector or route. Disproved
for an item if no artifact at the pinned revision exercises it with an oracle
that does not come from the code under test. Gaps, not failures, are the result.

## Inputs

- xsh `93f6b993363e156332401516cb284a055220232c` (re-pin to the qualified
  revision if one is recorded before the run; record which was used).
- lab `b91164e` or its successor on `research/singularity-v2`.
- Starting files: `dev/route_differential.xsh`, `dev/fuzz.xsh`,
  `dev/fuzz_paths.xsh`, `dev/verify/binary/fuzz/`, `tests/xsh/full-inference-*.xsh`,
  `tests/runtime/prepared_cache.rs`, `tests/sema_bundle_view.rs`,
  `formal/coverage.json`, `formal/corpora/*Cases.txt`, `formal/Xsh/Conformance`,
  `experiments/millipede-arith`.

## Method

For each of the 15 scope items in LAB-2 (checked arithmetic, overflow/failure,
records/maps/lists, Optional/Result, callable kinds, generics/rows,
closures/captures, recursive components, aliases/snapshots, stream pulls and
early termination, cleanup/cancellation, module initialization, dynamic
boundaries, malformed evidence, forged evidence) record:
(a) covering artifacts by path; (b) the oracle's source and whether it is
independent of the implementation (Lean model, hand reference, recorded
fixture, or self-agreement); (c) whether it generates inputs or is fixed;
(d) whether a wrong-code mutation would be caught, judged by reading, not
claimed; (e) gap class: none, oracle-weak, generator-missing, not-covered.
Output: one table appended to this page. Reading plus `rg`; no suite is run.

## Must hold

The table cites a path and line for every "covered" claim. A cell that cannot
be cited is a gap. No judgement that a mutation "would be caught" without naming
the assertion that fails.

## Budget

One agent session, scout tier acceptable for the search, a reviewer-tier agent
checks the table against the files. No compute beyond reading.

## Decision rule

Zero or few gaps: LAB-2 step 2 shrinks to the reducer and mutation suite. Many
oracle-weak cells: the first work is independent oracles (Lean vectors) before
generators. Any not-covered item in the cleanup, cancellation or forged-evidence
areas is scheduled first, since the native campaign depends on them.

## Results

Completed 2026-12-25 UTC on `xsh@93f6b993363e156332401516cb284a055220232c` (read-only; zero test suites run; zero paid model spend; executed by coordinator + 2 parallel read-only `research` subagents + 1 independent fresh-context `research` reviewer on the remote devbox harness with `Model: inherit`).

### Major infrastructure discovery

`crates/xsh-fuzz/` already implements:
- A seeded well-typed program generator (`crates/xsh-fuzz/src/generator.rs`)
- An independent hand-written reference evaluator (`crates/xsh-fuzz/src/eval.rs`)
- Differential soundness tests (`crates/xsh-fuzz/tests/soundness.rs:L233-L269`)
- A structural AST + line-range reducer/shrinker (`crates/xsh-fuzz/src/shrink.rs:L116` `shrink_program`, `L172` `shrink_text`; `crates/xsh-fuzz/src/driver.rs:L65` `minimize`, `L149` `minimize_format`; `crates/xsh-fuzz/src/main.rs:L116-L131` `reduce` subcommand)

LAB-2 therefore extends `crates/xsh-fuzz/` + Lean conformance suites + `dev/route_differential.xsh`; it does not build a new generator or reducer.

### 15-item coverage table (independently spot-checked)

| # | Scope item | (a) Covering artifacts (path:lines) | (b) Oracle source & independence | (c) Input mode | (d) Concrete mutation & failing assertion | (e) Gap class |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Checked arithmetic | `src/runtime/eval/arith_conformance.rs:L31-L50` (`formal/corpora/ArithCases.txt:L1-L722`); `dev/verify/binary/fuzz/fuzz_targets/checked_int_binary.rs:L36-L64`; `src/runtime/eval/indexed/full/arith_route_tests.rs:L115-L600`; `crates/xsh-fuzz/src/eval.rs:L1108-L1165`; `tests/xsh/int-arithmetic-routes.xsh:L54-L114` | Lean model, hand reference, recorded fixture, self-agreement | both | Truncating vs floor div (`-7 / 2 -> -4`) fails `arith_conformance.rs:L47`, `checked_int_binary.rs:L60-L61`, `arith_route_tests.rs:L529-L533`, `int-arithmetic-routes.xsh:L74` | `none` |
| 2 | Overflow and failure | `src/runtime/eval/arith_conformance.rs:L23-L50`; `checked_int_binary.rs:L36-L64` (helper only); `arith_route_tests.rs:L535-L569`; `tests/xsh/int-arithmetic-routes.xsh:L102-L172`; `dev/route_differential.xsh:L442-L461` (div-by-zero self-agreement). **Excluded from `xsh-fuzz`:** `crates/xsh-fuzz/src/eval.rs:L4-L7,L44-L52,L530-L535` + `generator.rs:L54-L75` retry/discard all `Flow::Domain` draws | Lean model (helper), hand reference (helper), recorded fixture (e2e), self-agreement (e2e generated) | fixed (e2e independent); generated (helper / self-agreement only) | `i64::MIN % -1 -> Ok(0)` fails `arith_conformance.rs:L47` and `arith_route_tests.rs:L551-L556`; **uncaught in generated e2e:** overflow inside nested `defer`/loop skipping cleanup (`xsh-fuzz` discards `Flow::Domain`) | `generator-missing` |
| 3 | Records, maps, lists | `crates/xsh-fuzz/src/eval.rs:L268-L310,L580-L712,L823-L929`; `crates/xsh-fuzz/tests/soundness.rs:L233-L253`; Lean scripts `formal/tests/scripts/test-{record-update,map-literal,list-access,list-execution,list-splice}.xsh`; `src/runtime/eval/membership_conformance.rs:L331-L345` | hand reference, Lean model | both | In-place mutation of `base` in `{...base, f: v}` fails `crates/xsh-fuzz/src/harness.rs:L527-L532` and `test-record-update.xsh:L16-L17` | `none` |
| 4 | Optional and Result | `crates/xsh-fuzz/src/eval.rs:L488-L498,L568-L579,L720-L747,L781-L819`; Lean corpora in `src/sema/check/{result_control,ordinary_invocation,guard_control}_tests.rs` and `src/runtime/eval/{guarded_postfix,result_diagnostics}_tests.rs`; `dev/route_differential.xsh:L241-L255` | hand reference, Lean model, self-agreement | both | Eager RHS eval in `Ok(v) ?? rhs` fails `crates/xsh-fuzz/src/harness.rs:L527-L532` and `guarded_postfix_tests.rs:L22` | `none` |
| 5 | Callable kinds | `crates/xsh-fuzz/src/ast.rs:L113-L119`, `generator.rs:L560-L655` (top-level `pure`/`proc`/`stream` + alias calls only); Lean corpora `ordinary_invocation_tests.rs:L8-L21,L163-L207`, `producer_callback_tests.rs:L8-L72`; `tests/xsh/typed-callables.xsh:L1-L1606` | hand reference, Lean model, recorded fixture | both (top-level); fixed (first-class/HO & `cli`) | Accepting `proc` as `pure` fails `ordinary_invocation_tests.rs:L189`; **uncaught in generated e2e:** higher-order `TypedCall` dispatch/effect mismatches | `generator-missing` |
| 6 | Generics and rows | Solver-level generated: `src/sema/constraints/reference_tests.rs:L571-L728` vs `crates/xsh-fuzz/tests/support/inference_oracle.rs`; Lean fixed: `formal/corpora/QuantifiedRowCases.txt:L1-L102` (`ordinary_invocation_tests.rs:L106-L159`); metamorphic/fixed: `crates/xsh-fuzz/tests/support/metamorphic.rs:L149-L336`, `tests/xsh/full-inference-{metamorphic,generated}.xsh`. `xsh-fuzz/src/ast.rs:L22-L38` is monomorphic only | hand reference (solver), Lean model (fixed), self-agreement (metamorphic) | generated (solver); fixed (e2e) | Dropping row `lacks` fails `reference_tests.rs:L585-L600`; missing nested field fails `ordinary_invocation_tests.rs:L132`; **uncaught in generated e2e:** lowering/runtime bugs on arbitrary generic instantiations | `generator-missing` |
| 7 | Closures and captures | `tests/xsh/full-inference-ground-captures.xsh:L1-L166`; `tests/xsh/full-inference-captured-callables.xsh:L1-L127`; `tests/xsh/capture-refresh.xsh:L1-L157`; `tests/xsh/full-inference-metamorphic.xsh:L185-L218`. `xsh-fuzz` only exposes top-level `const` (`eval.rs:L1071-L1073`) and pipeline loop vars (`soundness.rs:L255-L269`) | recorded fixture, self-agreement, hand reference (limited) | fixed (captures); generated (`const`/loop-stage only) | Missing capture refresh after callee `Err` fails `capture-refresh.xsh:L47,L60`; generalizing mutable capture fails `full-inference-captured-callables.xsh:L24-L38` | `generator-missing` |
| 8 | Recursive components | Lean fixed: `QuantifiedRowCases.txt:L34-L102` (`ordinary_invocation_tests.rs:L40-L159`); `tests/xsh/full-inference-recursive-components.xsh:L1-L607`. `xsh-fuzz/src/generator.rs:L390-L394` is a strict DAG (zero self/mutual recursion) | Lean model, recorded fixture, self-agreement | fixed | Monomorphizing mutually-recursive SCC fails `full-inference-recursive-components.xsh:L52-L55` and `ordinary_invocation_tests.rs:L71-L72,L96-L102` | `generator-missing` |
| 9 | Mutable aliases and snapshots | `tests/xsh/list-append-aliasing.xsh:L14-L261`; `list-append-top-level-aliasing.xsh:L1-L250`; `shared-list-values.xsh:L1-L216`; `state-hand-over.xsh:L89-L220`; `tests/runtime/collections.rs:L429-L469`; `crates/xsh-fuzz/src/eval.rs:L260-L295` (`soundness.rs:L234-L253`) | hand reference | both (COW >32 & `hand_over` fixed-only) | Skipping COW uniqueness check on `list.push` fails `list-append-aliasing.xsh:L31-L34,L158-L161`, `collections.rs:L468`, `soundness.rs:L234-L253` | `none` |
| 10 | Stream pulls and early termination | `tests/xsh/stream-producers.xsh:L9-L247`; `tests/xsh/yield-delegation.xsh:L39-L243`; `tests/xsh/stream-loop-bindings.xsh:L6-L91`; `tests/xsh/stage-list-stream-parity.xsh:L35-L120`; `crates/xsh-fuzz/src/eval.rs:L943-L1025` (`for`-pipeline stages only). **`xsh-fuzz` eager-stream gap:** `eval.rs:L1074-L1083` eagerly materializes `FnKind::Stream` into `Val::List` | hand reference, self-agreement | fixed (lazy producers & `yield @`); generated (`for`-stages only) | Eagerly draining a `stream` or skipping early-exit `defer` fails `stream-producers.xsh:L18-L39` and `yield-delegation.xsh:L73-L82`; **uncaught by `xsh-fuzz`** | `generator-missing` |
| 11 | Cleanup and cancellation | Lean corpora: `src/runtime/eval/{cleanup_order,cleanup_policy,deadline_policy}_conformance.rs` (`CleanupOrderCases.txt` 14,762 rows, `CleanupPolicyCases.txt` 349 rows, `DeadlinePolicyCases.txt` 2,925 rows); `tests/runtime/signal_storm.rs:L688-L785` (96 seeded plans); `tests/xsh/{defer-blocks,errdefer,within,with-resource,process-regrouped-cancel}.xsh` (`within.xsh:L154-L162`); `xsh-fuzz` (`defer` only) | Lean model, hand reference, self-agreement | both (`errdefer`/`within` fixed-only) | FIFO `defer` or `within` interrupting cleanup fails `cleanup_order_conformance.rs:L52`, `errdefer.xsh:L37,L57`, `within.xsh:L154-L162`, `deadline_policy_conformance.rs:L90-L92`, `signal_storm.rs:L737` | `none` |
| 12 | Module initialization | `tests/xsh/stdlib/module.xsh:L7-L62,L1879-L1965,L2388-L2513`; `tests/xsh/dynamic-module-imports.xsh:L166-L235`; `tests/runtime/prepared_cache.rs:L2071-L2104,L2309-L2340`; `tests/sema_bundle_view.rs:L212-L266` | hand reference | fixed | Re-running shared module init or skipping dynamic cycle check fails `module.xsh:L2435,L1957-L1965,L2511-L2512` and `prepared_cache.rs:L2071-L2104` | `generator-missing` |
| 13 | Dynamic boundaries | `tests/xsh/dynamic-boundaries.xsh:L1-L200`; `dynamic-error-boundary.xsh:L1-L35`; `runtime-type-contracts.xsh:L18-L165`; `schema-validation-boundaries.xsh:L1-L175`; `json-require-boundaries.xsh:L22-L100`; `stdlib/module.xsh:L272-L470` | hand reference | fixed | Implicit `Any` coercion or accepting negative `UInt` fails `dynamic-boundaries.xsh:L9-L11,L75-L77` and `runtime-type-contracts.xsh:L25-L30,L36` | `generator-missing` |
| 14 | Malformed evidence (incl. IR) | `src/runtime/eval/indexed/full/payload_store_conformance.rs:L93-L184` (`PayloadStoreCases.txt`); `src/runtime/eval/indexed/full.rs:L43250-L43395,L48500-L48533`; `program_image.rs:L2133-L2176`; `tests/runtime/prepared_cache.rs:L563-L608,L2829-L2874` | Lean model, hand reference, self-agreement | fixed | Dropping bounds/tag check in `ExprView::decode` or `PreparedSchema::take` fails `full.rs:L43261-L43270`, `payload_store_conformance.rs:L130-L133`, `program_image.rs:L2171-L2174` | `generator-missing` |
| 15 | Forged evidence | `full.rs:L34368-L38720,L48480-L48533,L64767-L64794`; `verify_schemes/import_contract_tests.rs:L142-L319`; `verify_effects/tests.rs:L4310-L4535`; `formal_bridge/raw_full.rs:L578-L616` (`ResourceDocuments.lean`); `tests/runtime/prepared_cache.rs:L611-L670,L1537-L1568,L2829-L2952` | Lean model, hand reference | fixed | Bypassing `blake3`/executable check (`program_image/proof.rs:L127-L132`) fails `prepared_cache.rs:L2875-L2885,L2913-L2952`. **Confirmed uncaught mutation:** resealing a tampered `in_place` boolean or `ImmediateRow` inside the proof section while preserving envelope checksum, format version, executable fingerprint, blake3 digest, and `ProofBounds` (`structure.rs:L385-L435,L512`) is accepted as `ImageProof::Trusted` when `XSH_PREPARED_CACHE_ORACLE` is unset (`proof.rs:L212-L215,L239-L244`) | `generator-missing` + confirmed resealed-proof-table gap |

### Decision-rule outcome

- **Counts:** 0 `not-covered`, 0 `oracle-weak`, 5 `none` (items 1, 3, 4, 9, 11), 10 `generator-missing` (items 2, 5, 6, 7, 8, 10, 12, 13, 14, 15).
- **Independent review:** All 8 audited citations plus the `crates/xsh-fuzz` shrinker check were verified against the live tree (`within.xsh` range corrected to `L154-L162`; item 15 resealed-proof-table gap independently confirmed).
- **Scheduled next (LAB-2 step 2, registered in `2026-12-24-lab2-step2-harness.md`):**
  1. **Forged evidence (item 15, highest priority per decision rule):** add a negative control for resealed tampered `in_place`/`ImmediateRow` proof tables (and flag the trust-boundary finding for XSH-483 / Program F).
  2. **End-to-end overflow/failure generator (item 2):** extend `crates/xsh-fuzz` to keep an explicit `Flow::Domain` lane (checking error kind, blamed span, and `defer` cleanup on overflow/div-by-zero) instead of discarding all domain failures.
  3. **Lazy stream-producer generator (item 10):** extend `crates/xsh-fuzz` `FnKind::Stream` evaluation from eager `Val::List` to lazy pull cursor with early `take`/`break` and `defer` assertions.
  4. **Unified candidate-validation driver + mutation controls:** wrap `crates/xsh-fuzz` (`minimize`/`reduce`), `dev/route_differential.xsh`, and Lean conformance targets behind one candidate record schema with frozen evaluator thresholds.

