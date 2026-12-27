# LAB-61: Can a conservative direct name route remove actual observed decoder call overhead?
Status: completed
Priority: P0
Effort: M

## Question
Unlike LAB52's falsified cold-body split, test whether actually avoiding the decoder call on an independently proven ordinary subset materially reduces XLD parser allocation churn. Keep existing name validation/slicing and all nonordinary inputs in original decoder. This is isolated source-level attainable economics, not a generic compiler or production parser change.

## Design
[Exact prior observed attribution, no-EF marker proof, preregistered route and full-object controls](../../lab/evidence/refresh/2026-12-27-lab61-xld-name-direct-route.md). Original pristine XLD archive and actual all64 parse-only cohort, pinned published runtime, no other interventions. Gate actual baseline source-bound names calls/root share; candidate route actual ordinary decoder calls removed, separate malformed/UTF8/PUA/marker controls verify fallback. Full typed result equality, same existing 225+225 tests including exhaustive name exercises and tiny real link/errors, matched runtime allocation counts/bytes and complete profiles. Source call/checkpoint changes prohibit native/interruption/production/speed claims.

## Decision
**Refine modest allocation reduction; hold production/native.** [Actual outcome](../../lab/evidence/refresh/2026-12-27-lab61-xld-name-direct-route.md#outcome-modest-material-actual-allocation-reduction-refine-hold-production): full64 exact typed Objects both routes, independent mandatory fallback profile old25→candidate15, 225+225 unchanged gates and four exact tiny-link arms; real decoder calls25,648→0 but whole execution only −1.35% events/−0.814% bytes, most original attributed traffic remains at caller. No speed, native, interruption or production claim.
