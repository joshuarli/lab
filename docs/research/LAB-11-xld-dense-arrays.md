# LAB-11: Dense scalar lists and non-copying iteration for the XLD runtime fixture
Status: planned
Priority: P2
Effort: M

## Summary
Measure the per-element cost of scalar lists in the XSH runtime after P0 and
specify an internal dense representation for `List[Int] / List[UInt] /
List[Float] / List[Bool] / List[Int?]` behind the existing types, plus a
non-copying iteration fix for shared lists. Basis for an upstream XSH proposal
and prototype; keeps XLD's peak RSS target (391 MB tracked / 471 MB RSS on the
fixture) in view. Evidence:
[2026-12-26-xld-p1-baseline](../lab/evidence/refresh/2026-12-26-xld-p1-baseline.md),
kernels `xld-perf/p1/`.

## Motivation
- LAB-9 measured the xld fixture at 391 MB tracked peak / ~471 MB RSS and
  attributed 49.76 GB of execution allocation to three leaf functions; P0
  (#1669) removed 76% of execution allocation bytes and 27% of CPU but left
  RSS unchanged.
- Element cost today (master + #1669): 33.6 B per `Int` or `Int?` (a
  32-byte `LoweredValue` in a Vec); xld's `List[List[Int?]]` layout tables and
  `List[Record]` tables hold most of the live data.
- Iteration over a shared list clones it: a `for x in xs` loop over 1M ints
  adds 33.6 MB allocation and 32 MB peak.

## Proposal shape (sent to XSH captain)
- Internal `DenseList(Arc<DenseVec>)` behind existing scalar list types (no
  user-visible type change): `DenseVec::{Int(Vec<i64>), UInt(Vec<u64>),
  Float(Vec<f64>), Bool(Vec<bool>), OptInt(Vec<i64> + bitmap)}`; 8 B/element,
  8.125 B for `Int?`; COW like `SharedList`; same value semantics, prepared
  image tags, checker views; non-scalar/mixed lists stay `SharedList`.
- P0b: `ForItems`/`CompIterator::Items` hold `Arc<Vec<LoweredValue>>` + index
  instead of cloning into `Vec::into_iter()`.

## Measurements so far
See the evidence page: 33.6 B/element scalar; 61.4 B/cell rows (incl. row
headers); 45 B per row read after P0; for-loop clone +32 MB peak per 1M list.

## Decision
Measure first on reduced row/table kernels with a prototype branch disjoint
from #1669, then paired xld fixture; route through XSH captain.
