# LAB-87: Can selective row materialization avoid a full column escape?
Status: registered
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
Pending.
