# LAB-30: Is dominated operator recognition a material allocation sink in real XTS?
Status: completed
Priority: P0
Effort: S

## Summary
Test the attainable whole-consumer benefit of reusing already evaluated operator text at two demonstrably dominated comparisons in the actual current XTS parser. This is a source-level experiment only; it does not add a compiler CSE pass, alter native or interpreter runtimes, or promote a consumer patch.

## Motivation
LAB16's extracted deforestation success transferred to only about 0.01% of real Tinyspy transpile root allocator traffic. In contrast, two exact repeated `operator_text(s)` sites in the frozen fresh `da724127` XTS profile account for 878 dynamic calls, 7,740 inclusive allocation events and 2,248,704 bytes (about 1.2% events/2.34% bytes of the actual source7 transpile root). The same loop already computes the operator once. Test this narrower, larger opportunity without creating a new optimization subsystem.

## Design
[Preregistered exact source/fixture and controls](../../lab/evidence/refresh/2026-12-27-lab30-dominated-operator-recognition.md). Freeze the two actual callsite identities, source hashes and all mutation/continue guards. Run exact unmodified same-source twin vs isolated replacement of only the two comparisons, published pinned runtime, actual Tinyspy7 CLI/files plus full relevant checker/parser/forms/operator tests and complete diagnostic/source-map oracle. Measure actual removed callsites and matched inclusive allocator event/byte changes (root is not sum of nested sites). If whole-root traffic not materially changed within A/A noise, stop. Unprofiled timing only if meaningful and quiet independently available. Removing pure calls at source modifies interrupt checkpoint count; do not infer native/poll equivalence.

## Decision
**Refine, hold automatic or production CSE.** [Exact outcome](../../lab/evidence/refresh/2026-12-27-lab30-dominated-operator-recognition.md#outcome-refine-this-real-source-level-opportunity-hold-automaticproduction-cse): 5 exact real/control A/B comparisons, 8 exact complete profiles, 24 exact timing invocations. Real allocation root −1.54% events/−2.44% bytes, above profile same-product variation, actual selected 878 calls eliminated. Timing inconclusive under large A/A noise; no speed claim. Checkpoint legality and native qualification remain open; no consumer edit or production promotion.
