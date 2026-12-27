# LAB-201: Does ordered fixed-token first-byte filtering remove material work?
Status: accepted
Priority: P1 (assumed)
Effort: S

After LAB198, an independent profile census identifies a large nonnested
fixed_at→prefix_at call region and proves many impossible calls. Test
one general cached first-byte filter in the existing ordered helper,
not a new lexer/table or a change to the numeric prefix implementation.

[Prospective registration](../../experiments/singularity/lab201-fixed-first-byte/PREREG.md)
fixes exact source, matched current A/A and whole-byte thresholds,
independent helper and existing comprehensive semantic gates. The
[materiality screen](../../experiments/singularity/lab201-fixed-first-byte/RESIDUAL-SCREEN.md)
justifies a single test, not a forecast. No production, native or
latency claim.

## Decision
Pending one registered candidate, qualified only if every gate passes.
