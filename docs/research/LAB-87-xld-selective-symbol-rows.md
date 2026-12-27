# LAB-87: Can selective row materialization avoid a full column escape?
Status: completed
Priority: P0
Effort: M

## Question
LAB79's actual direct-column resolution stayed compact but full plan
restoration erased retention and peak savings. XLD's version/export
decision is a genuine later consumer that only needs winning rows after
its original selection predicates. Can exact selective full-row fallback
preserve sufficient representation through this boundary?

## Design
[Preregistered experiment](../../lab/evidence/refresh/2026-12-27-lab87-xld-selective-symbol-rows.md).
Same actual 64-object direct-column resolver, compare F full plan escape,
E direct projection, G full row only for exact demanded original winners,
at actual version/export decision. Full original result/error/ordering,
complete demanded typed row equality, explicit full escape fallback,
independent materialization call profiles, actual retained/peak/traffic.
No compiler, whole-link, native or speed claim.

## Decision
**Refine selective demanded-row materialization, hold production and further source micro-tuning.** Actual 2,830 complete demanded rows vs 19,850 full escape (85.74% fewer), measured G -19.36% tracked peak/-13.63% absolute RSS/-2.78% requested bytes vs F; near E projection (+0.43% requests/+0.007% peak). Full original Result/ordering/demand parity and 333+333 adapter tests. Shared PSS mapping confound retained, no E/G PSS inference. Larger-host compiler gates in evidence, no general lazy semantics/native/whole-link claim.
