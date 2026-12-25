# LAB-7: Can effect-sensitive stream fusion eliminate intermediate allocations on XSH record pipelines without breaking pull counts, errors, or cleanup?
Status: accepted (follows LAB-2 evaluator)
Priority: P2 (assumed)
Effort: M

## Summary
Apply Stream Fusion (Coutts, Leshchinskiy & Stewart, ICFP 2007) adapted to
XSH's strict evaluation, checked errors, observable effects, and `defer`
cleanup. On the canonical filter-map-reduce pipeline over statically known
records, determine whether fusing pipeline stages into one loop removes up to
90% of intermediate allocations while preserving exact pull counts, early-exit
`defer` ordering, and error provenance. Receiving owner: XSH lowering /
performance campaign.

## Motivation
- Coutts et al. (ICFP 2007) eliminate intermediate lists by representing
  producers as non-recursive stepper functions (`Done | Skip | Yield`) and
  applying fold/unfold + constructor specialization.
- XSH is **strict**, not lazy Haskell: an empty effect bound `[]` does NOT
  imply observational purity (`print`/`eprint`, integer overflow, div-by-zero,
  divergence, `defer` cleanup, stream pull counts, and ordered map semantics
  remain observable).
- `dev/performance/abstraction/pipeline-{a,b}.xsh` and `stage-{a,b}.xsh`
  already isolate pipeline/stage overhead in XSH; `bench/stream-stage-cost.xsh`
  measures per-stage stream cost.

## Design
- **Hypothesis and disproof.** Fusing statically-known `where`/`map`/`reduce`
  stages over a local list or total producer into one `ImmediateRow`/loop body
  removes >=80% of intermediate execution allocations on eligible pipelines
  while preserving 100% of pull-count, error-order, and `defer` invariants.
  Disproved if fusion requires weaker error-order or pull-count semantics, or
  if per-item boxing dominates over intermediate list allocation.
- **Scope and non-goals.** Record projection, `where`, `map`, `take`, `reduce`
  pipelines over statically known `List[Record]` / `Stream[T]`. Non-goals:
  importing Haskell laziness, reordering observable side effects, fusing across
  unverified dynamic boundaries.
- **Inputs.** `xsh@93f6b993`; `dev/performance/abstraction/{pipeline,stage}-{a,b}.xsh`,
  `bench/stream-stage-cost.xsh`, plus a canonical filter-map-reduce record
  kernel with `xsht runtime-stats --json` attribution.
- **Method.**
  1. Measure baseline allocation count/bytes and wall time on unfused
     `records | where ... | map ... | reduce ...` vs single-loop fused XSH
     using `xsht runtime-stats --json`.
  2. Enumerate exact side-conditions for sound fusion in XSH (no `defer`
     interleaving change, exact pull count under `take(k)`/`first`, exact first
     failing element error & span, exact `Float`/ordered-map semantics).
  3. Validate fused vs unfused equivalence through LAB-2 (including lazy
     `FnKind::Stream` early-exit `defer` negative controls).
- **Controls.** Negative: pipeline where stage 1 fails on element 3 and stage
  2 fails on element 1 (fusing must still report element 1's stage-2 failure
  under pull-based streaming, NOT element 3's stage-1 failure — whereas eager
  list staging reports element 3 first! Fusion must therefore respect whether
  the source is a lazy `Stream` vs eager `List`).
- **Budget.** CPU only, zero model spend, quiet measurement window.
- **Decision rule.** Adopt for RFC if >=50% allocation reduction is measured on
  the canonical kernel with 0 LAB-2 divergences and explicit eager-vs-lazy
  soundness conditions.

## Open questions
Requires LAB-2 step 2's lazy `FnKind::Stream` oracle for full adversarial
validation.

## Decision
**Adopt for RFC** (measured 2026-12-25 UTC, `xsh@93f6b993`, `--profile verification`,
`xsht runtime-stats --json`, quiet window, canonical 50,000-record
`items |> where { |r| r.id % 2 == 0 } |> map { |r| r.val + 1 } |> reduce(0) { |acc, x| acc + x }`,
exact output `1874975000` on both):
- **Unfused pipeline:** `137.64 ms`, `100,196` allocs, `10,760,450 B` (`10.76 MB`), peak `10.75 MB`.
- **Fused single loop:** `12.02 ms` (**11.45x faster**), `124` allocs (**99.88% fewer allocations**), `8,358 B` (**99.92% less memory**), peak `6.82 KB`.
- **Soundness limitation:** Fusion MUST distinguish eager `List` pipelines from
  lazy `Stream` producers so element-order failure reporting and early-exit
  `defer` timing remain exact (validated via LAB-2 lazy-stream controls).
- **Downstream owner:** XSH lowering / performance campaign.

