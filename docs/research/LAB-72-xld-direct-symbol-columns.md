# LAB-72: Can an exact symbol column producer avoid post-parse transposition?
Status: completed
Priority: P0
Effort: M

## Question
[LAB66](LAB-66-xld-symbol-columns.md) showed real allocation/retention
benefit with a ten-column source snapshot after parsing boxed Symbols.
Can an isolated direct producer retain complete columns from the actual ELF
reader without first materializing Symbol rows, preserving error order and
group/relocation contracts?

## Design
[Preregistration and controls](../../lab/evidence/refresh/2026-12-27-lab72-xld-direct-symbol-columns.md).
Same original input, pin and query. Compare pristine A, post-parse
transpose B and direct-column D in one matched source and measure each
separately. Direct producer must build all ten columns and publish only a
complete row table; the original parser's group projection and relocation
count use explicit checked fields, existing file validation is unchanged.
Verify complete typed Object restoration and actual later rank/full-row
consumer via restored public linker boundary. No compiler, native or
production claim.

## Decision
**Refine independent direct producer; hold production.** Exact all64 complete Object/column/rank parity and 225+225 restored-row gates, actual memory vs pristine A -24.19% incremental private/PSS, -10.42% tracked peak, -4.65% events, -1.21% requested bytes. Direct vs matched transpose B -3.86% requested bytes misses separate preregistered >=5% gate. No whole link, automatic compiler, native or speed claim.
