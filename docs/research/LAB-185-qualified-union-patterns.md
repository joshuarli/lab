# LAB185: exact qualified variants in closed nominal error unions
Status: registered
Priority: P0
Effort: M

## Question
LAB182 establishes a strong incumbent: explicit multi-family nominal union propagation, stored generic results, and exhaustive per-family nested matching are all real and correct. Its independently frozen direct qualified variant arm is rejected by the published checker. Can the narrow direct pattern form remove that redundant nesting without sacrificing canonical family identity, payload checks, closed coverage, or ordinary effect semantics?

## Design
[Registration](../../lab/evidence/refresh/2026-12-27-lab185-qualified-union-patterns.md).
Investigate exact current checker, lowering and Full verifier. Closed union of visible nominal error families only; independent canonical family+variant coverage, no bare variant conflation, guard and partial payload exclusions, alias collision refusal. Keep open/mixed Error, target-typed shorthand, inferred widening, nested Result P2 and variant subtraction unchanged. No compiler build or production source edit.
