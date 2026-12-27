# LAB-42: Can an already validated ELF64 header row avoid repeated checked field wrappers?
Status: completed
Priority: P0
Effort: M

## Summary
Test one exact source-level validated row fast path in current pinned XLD object parsing. The actual 64-object GNU archive cohort is parse-only, not a full link or shipping product. First measure real baseline eligible root share from the same complete cohort. Only if material, compare original exact parser and isolated candidate with old checked fallbacks intact. No representation, ownership or compiler changes.

## Motivation
The current parser validates the entire section header table or one 64-byte extended numbering row before calling private `header_at`, which then invokes nine independently checked field wrappers. The existing real 64-input cohort has 13,731 section headers. Tiny prior two-object profile proves the method exercised but not cohort economics. Avoid a name-cache straw man: a read-only exact input scan showed no repeated nonzero name offsets inside section or symbol string tables.

## Design
[Exact preregistered profile gate, validated-row source proof, full typed Object equality and malformed controls](../../lab/evidence/refresh/2026-12-27-lab42-validated-elf-header-load.md). Compare same published4201 runtime, original archive+ordered manifest and exact XLD source. Baseline gate ≥5% actual observed parse-root allocation events/bytes. Candidate full independent Object results, 225 existing smaller ELF/reloc/emit gates, actual small link and failure fixtures, exact default/forced and cumulative allocation evidence. No full-cohort link, native, interruption or shipping claims.

## Decision
**Refine allocation reduction, hold production/native.** [Actual full outcome](../../lab/evidence/refresh/2026-12-27-lab42-validated-elf-header-load.md#outcome-substantial-measured-real-parsing-allocation-reduction-refine-hold-productionnative): complete actual all64 typed Objects and diagnostics equal both routes; 225+225 real smaller gates and four exact tiny-link arms pass. Real parse-census execution −16.61% allocation events/−6.96% requested bytes, unchanged tracked peak. No speed or native/full-link claims; root stopped noisy timing.
