# LAB-61: Can a conservative direct name route remove actual observed decoder call overhead?
Status: running
Priority: P0
Effort: M

## Question
Unlike LAB52's falsified cold-body split, test whether actually avoiding the decoder call on an independently proven ordinary subset materially reduces XLD parser allocation churn. Keep existing name validation/slicing and all nonordinary inputs in original decoder. This is isolated source-level attainable economics, not a generic compiler or production parser change.

## Design
[Exact prior observed attribution, no-EF marker proof, preregistered route and full-object controls](../../lab/evidence/refresh/2026-12-27-lab61-xld-name-direct-route.md). Original pristine XLD archive and actual all64 parse-only cohort, pinned published runtime, no other interventions. Gate actual baseline source-bound names calls/root share; candidate route actual ordinary decoder calls removed, separate malformed/UTF8/PUA/marker controls verify fallback. Full typed result equality, same existing 225+225 tests including exhaustive name exercises and tiny real link/errors, matched runtime allocation counts/bytes and complete profiles. Source call/checkpoint changes prohibit native/interruption/production/speed claims.

## Decision
Pending.
