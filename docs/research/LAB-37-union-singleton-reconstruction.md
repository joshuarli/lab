# LAB-37: Does singleton type reconstruction materially waste allocations in real XTS?
Status: completed
Priority: P0
Effort: S

## Summary
Study one actual source-level singleton path in XTS `union_or_intersection`: return the already computed `ParsedType` where the parser has exactly one non-leading, terminal part, instead of building/indexing a singleton list and reconstructing the same result. Measure actual eligible paths first using an independently instrumented identity observer. No runtime or compiler changes, no production consumer edit.

## Motivation
LAB30's current complete Tinyspy7 baseline identifies this family at >=6.48 MB locally attributable inclusive allocator traffic after subtracting full observed child traffic, approximately 6.74% of root bytes. This is hotspot attribution, not known avoidable allocation; actual singleton eligibility and full root economics must decide whether to pursue this intervention.

## Design
[Exact preregistration and pinned evidence](../../lab/evidence/refresh/2026-12-27-lab37-union-singleton-reconstruction.md). Frozen source proof and positive/negative witnesses for leading, multiple, pending operator `expect`, malformed and doubled operators, type shape and complete diagnostics. Actual source7 witness profile before candidate, stop if scarce; exact independent unmodified and singleton-return candidate twins, full real parser/forms/operators and CLI parity, matched allocation profiles only. Unprofiled timing only after materially separable real-root change. Preserve source semantics and label altered pure-call/loop checkpoint count; no native or interruption qualification.

## Decision
**Refine narrowly, hold production.** [Actual outcome](../../lab/evidence/refresh/2026-12-27-lab37-union-singleton-reconstruction.md#outcome-source-level-allocation-event-reduction-hold-timing-and-native-claims): separate W actual 791/856 terminal singleton visits, all negative categories reached; five exact full A/B correctness gates, eight complete exact allocation profiles and 24 exact timing invocations. Actual real root −2.61% observed allocation events, only −0.272% bytes; timing inconclusive under same-product variance. No native, interruption or production claim.
