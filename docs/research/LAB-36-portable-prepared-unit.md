# LAB-36: Can a checked prepared unit be relocated across exact worktrees without weakening image identity?
Status: completed
Priority: P1 (assumed)
Effort: M

## Summary
Find the smallest verifier-backed reusable artifact whose source identity is explicitly relocatable. Distinguish existing dynamic module units from whole-entry reuse that could realize LAB-28's measured cold startup cost. Deliver an implementable bounded prototype contract and independent controls; no production code or claim of reuse.

## Motivation
LAB-28 observed independent second-checkout cold-minus-warm cost of 6.924s XTS and 3.510s XLD and near-doubled cache storage, but both entry receipts had zero units. Current XSH source 3aa4dcb9692136f1fd0b3797653a0c4a6fd69639 (not the binary used in controls): `src/runtime/eval/lowered_run/units.rs` unchanged since 4201, unit keys include absolute module identity/text/import closures; typed SourceId/TypeDefId slots already exist, while source digest names, module identity and untyped symbol table are path-bound. The current image/proof format binds exact source and image bytes. A portable leaf alone does not accelerate XTS/XLD top-level preparation.

## Design
- Hypothesis: independent resolver-derived relative slots can preserve exact graph identity while separating path-dependent runtime identities; full verifier and source-derivation/link checks remain mandatory after relocation. If whole-entry wire comparisons show differences beyond source header, a header-only design is not justified.
- Scope: exact pinned source audit, read-only actual LAB28 image/proof structure comparison, small existing published-product controls for dynamic units, source paths, order, shadow, symlink/identity and stale proof, finite independent model of candidate admission. No core, no compiler change, no use/reseal of existing LAB28 artifact, no timing/qualification claim.
- Inputs/method/budget/gates frozen in [protocol](../../lab/evidence/refresh/2026-12-27-lab36-portable-prepared-unit.md).
- Prototype first possible stage: a stateless leaf with no user imports and no typed schema/link dependencies or path-valued language data rewritten, exact root-relative regular UTF-8 sources; actual independently resolved source and typed relocation roles; verify activated scope. If leaf admission cannot realize measured entry economics, hold it as a correctness pilot and explicitly identify or defer whole-entry integration. Full-entry proof must be derived fresh after installation context is reconstructed; do not trust old proof.
- Full prototype advancement requires exact same product gates and new actual XTS/XLD whole-entry cold/warm parity, independently rerun resolver/diagnostic/path/nominal identity oracles; no relaxed cache locator, image header editing or cross-context proof trust.

## Alternatives considered
Current path-bound cache remains safe. Blind key normalization, replacing arbitrary strings, trusting path-mapped old proof, canonicalizing the entry operand, or caching only mtimes are not viable. A new verifier-backed source-slot image format or prior verified units are credible only with independently reconstructed resolution and full verifier.

## Open questions
Does the whole-entry image's body and symbols remain identical after separately normalizing only typed source identities? How much of standalone unit code is portable vs runtime path-sensitive? Which unit reuse path is actually exercised by fleet consumers?

## Decision
**REFINE, implementation HOLD.** Actual read-only LAB28 whole-entry image census: XTS/XLD source vectors equal after diagnostic path mapping;93/161 path-bearing canonical symbol entries; body differs at 268/447 positions, exactly checkout root prefix occurrences in same-length A/B copies. 244/305 immediate-length-prefixed known source names,24/142 unknown role occurrences. Header-only design falsified; typed contextual codec is promising. Proof bodies equal after distinct exact-image bindings, no reuse authority. Existing cache behavior and dynamic unit witness validated (110 correct runtime controls after one recorded invalid fixture syntax failure); 4096-state prospective admission model 2 accepted/4094 rejected/0 discrepancies, explicitly not compiler proof. Detailed [evidence](../../lab/evidence/refresh/2026-12-27-lab36-portable-prepared-unit.md). 

[Implementation contract](patches-lab36/IMPLEMENTATION-CONTRACT.md) grounds source interfaces, typed roles and conservative admission with exact actual loader/SourceMap/definition/SymbolOwner mapping, fresh full verifier, source-derived contracts and selected CLI activation, fallback on ambiguity, no existing proof. Dynamic leaf only a risk-reduction pilot; **real XTS/XLD top-level units=0**, prioritize separate verifier-backed whole-entry route and actual unchanged consumer gates, unequal-length paths, all identity/stale/diagnostic/cleanup tests. Owner must authorize actual larger-host patch/build; no candidate or production claim.