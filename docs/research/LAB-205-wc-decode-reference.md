# LAB-205: unchanged WC decode closure acceptance reference

Status: completed (reference only)
Priority: P3 (research)
Effort: S

## Summary
Freeze and independently qualify reference semantics for the complete unchanged pure WC UTF-8 decode helper closure. Prepare a usable next-deliverable acceptance packet for the single common compiler writer, not a compiler implementation or a re-run of the already-qualified scalar helper prefix.

## Motivation
LAB95 already qualified continuation/byte_in_range/sequence_width. LAB199 explicitly deferred decode because it exercises Result destructuring, byte slicing/UTF-8, typed List[Str], collect/yield, guard/continue and joins. LAB199 Stage3 (#217) then qualified its separate TR Count/Run helper family. This is the next complete named pure library family, not the full WC applet. No production or native owner changes.

## Design
[Exact preregistration](../../lab/evidence/refresh/2026-12-28-lab205-wc-decode-reference.md) and [frozen packet](../../experiments/singularity/lab205-wc-decode-reference/frozen/metadata.json). Use actual official XSH/xsht 4201fdd5 only, reject on first checker/runtime/result mismatch. 339 deterministic rows over unchanged exact source; reuse previous owned LAB95 input bytes and actual pinned XTS raw bytes, plus explicit new decoder-only cases. Python standard surrogateescape oracle (invalid byte → no clean code point, exactly one X in marked; preserve valid literal X, NUL, BOM and all valid UTF-8). Both normal and forced frames. Check-only negatives are never executed.

## Open questions
Candidate acceptance of generalized pure closure, full WC caller semantics and end-to-end economics remain open. Actual bounded reference passed. No source/VM, compiler, roadmap or production edits.

## Decision
**PASS bounded unchanged product reference; no compiler admission.** [Exact independently audited results and raw receipts](../../experiments/singularity/lab205-wc-decode-reference/RESULTS.md): all 339 inputs/678 normal+forced typed observations, 34 original process receipts and two separately preregistered checker-only controls. Preserve bare-print rejection and actual field diagnostic. Hand off fixture/closure to sole common writer; no product/native or performance claim.
