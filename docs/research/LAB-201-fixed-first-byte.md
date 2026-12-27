# LAB-201: Does ordered fixed-token first-byte filtering remove material work?
Status: completed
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
Adopt the one registered common lexer helper on the research compiler.
[Actual result](../../experiments/singularity/lab201-fixed-first-byte/RESULTS.md)
records fresh current whole requested-byte reductions of WC10 43.42579%,
Count32 58.27686%, Schema35 57.33847% and all semantic/peak gates.
No production/native/latency/RSS claim.
