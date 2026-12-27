# LAB-21: Postfix guard removal, isolated toolchain qualification
Status: running
Priority: P0
Effort: M

## Summary
Prototype only the LAB-17 postfix control guard subtraction in an isolated XSH experimental toolchain with a matching agent guide. No product promotion, no new agent calls before independent deterministic qualification and owner decision.

## Motivation
LAB-17 found 757/757 fleet parse roundtrips, 97/97 exposed accepted fixture expansions and checker admissions, but no execution equivalence proof or author benefit. Actual all-sugar expanded fleet source grows 3%. The existing formal expansion already defines the semantic target.

## Design
- Hypothesis: removal of the executable postfix guard parser paths and redundant checker bookkeeping requires less language surface and a smaller guide, preserving all valid migrated semantics and rejecting old syntax explicitly, not silently changing argv or values. Disproof: old valid guard reinterpreted, new semantic mismatch, failing migrated accepted controls, or no true accepted grammar/guide subtraction.
- Inputs: XSH master f23d8dd335403a39f7f0ddcffd64080f2a46a124 (exact source), published 4201fdd5ccafb958839a81aa25558a671ed31d9c x86 checker/executable for migration only, exposed corpus manifest and guide pins from LAB17. Freeze common stdlib migration identical on both source-built arms; all-sugar desugar also formats, no asymmetric input. No model calls.
- Scope: postfix when/unless and contextual postfix if in actual accepted control/assignment/print/expression forms. Prefix if/guard-else/match guard/loop comprehension/filter, return/break-if expressions, bare reserved words and existing argv literal behavior intentionally unchanged. Parser consumes rejected old constructs to emit a migration diagnostic, does not emit executable sugar. Remove actual grammar productions and checker guarded-discard special case. Dormant formal/formatter AST schema can remain only for experimental compatibility; explicitly not a full production trim or proof.
- Controls: existing incumbent desugar defines migrated equivalent; no negating Status. Freeze before/after source manifests and matching guide. Check old syntax rejection for every surface form including grouped run and print; valid command argv literal and return/break-if expression not rejected. Actual independently authored deterministic fixtures for order, guarded effects, failed condition, cleanup/errdefer, interrupt behavior, source output/status; no exposed submitted author code runs on host. Compare both matched source builds in controlled host, not published Crabc versus candidate GNU. No claim of runtime parity from source patch.
- Budget: source-only patch preparation now. One coordinated shared compiler build slot after LAB14, stop if resource limits or shared owner denies. Normal shipping and full formal suite not required for this experimental stage, but must explicitly disclose unqualified legacy tests, exact diagnostics, and any source migration conflicts. No production files or releases. No sealed exam.
- Decision: only a verified isolated candidate (both source-built arms share stdlib common patch, all migrated accepted source controls accepted, old syntax explicitly rejected and no wrong program accepted, deterministic parity mandatory) can be considered for later contained Luna screen. Otherwise refine/defer. Real author gain requires independent fresh registered screen; no merge authorization.

## Deliverables
Registered evidence, common migration patch, candidate-only patch including guide source/generated page and negative controls, exact hashes and build instructions. Separate candidate artifacts not promoted. Source-only receipt clearly distinguished from actual build/execution.

## Decision
Pending. Source-only stack prepared in [patches-lab21](patches-lab21/README.md)
and [registered evidence](../../lab/evidence/refresh/2026-12-27-lab21-guard-subtraction.md).
Both patches check-apply; incumbent admits 8 old + 8 migrated + 1 invariant
control. Candidate is unbuilt: shared build slot after LAB14, actual exporter
regeneration, no source-built parity or author screen yet. Keep held; no product
change.