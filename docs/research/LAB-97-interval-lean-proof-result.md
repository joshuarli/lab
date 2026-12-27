# LAB-97 result — checked finite byte-image theorem

**Disposition:** verified reusable narrow mathematical theorem on exact pinned Lean 4.37.1; no product change. This complements LAB84's logical schedule/certification controls but proves only final image equality under an already validated plan. It does not prove the existing compiler or runtime, physical allocation, ownership/RC, reserve or checked-failure ordering, interrupt polls, defer behavior, exact source-view authenticity, or sort implementation.

## Actual proof and check

Source `lab/lab97-interval-lean-proof/ByteImage.lean` SHA256 9ea267f936348b00861433accdbab93ac286d09c1236f1e6a438efbb72d83a41. Existing Buildlib verified prior Linux archive SHA dd354d8f12414de3ca9c53290c70c38f4272bd6d6c9b659da24fd3438873bea1, size661235214, actual extracted executable d42bdbe506509e88ecadfef183c0df6f55ddb4dd0c7a9933cb224000c0688490. Actual version output: `Lean (version 4.37.1, x86_64-unknown-linux-gnu, commit 6be762c4573d467cf3159beda61a8e74cc269a36, Release)`. Existing verified extraction used directly; no new archive/download/installation or build. Imported Std .olean SHA822688602707c8294670475dfae16f8c15cfabeff7aebe75ca0c65f4ce5efb01 and Init .olean SHA762f86f7f4e90b7fc2e9840d1be8daa788b9059d75e2654f9561ecffab2df85e. No Mathlib or external solver.

From an isolated directory with pinned toolchain, run `lean -DwarningAsError=true ByteImage.lean`. Final actual command from fixed workspace is recorded by `check.py`, with exact guard JSON and raw stdout/stderr/status in `receipts.json`. All statuses and failed source attempts retained. Final exit0, stderr empty, stdout exclusively:
```
'Lab97.sample_application' depends on axioms: [propext, Classical.choice, Quot.sound]
'Lab97.final_image' depends on axioms: [propext, Classical.choice, Quot.sound]
'Lab97.checked_bounds_nat' depends on axioms: [propext, Classical.choice, Quot.sound]
'Lab97.checked_bounds_no_i64_overflow' depends on axioms: [propext, Classical.choice, Quot.sound]
```
These are Lean's ordinary trusted axioms; **no sorryAx, custom axiom, or native_decide**. Warnings denied. Kernel checked theorem and examples from source, not a certificate from a sampled numerical enumerator. No independent executable verification of the entire Lean implementation. Resource guard no trip, min sampled MemAvailable 4690160 KiB over35 samples, 60s cap. Not a benchmark.

Attempt1 failed on induction-bound variable/substitution tactic issues (status1; generated sorryAx visible in faulty output, not accepted). Attempt2 corrected the proof without altering its substantive hypotheses/claim; status0 axioms correct but deprecation warnings, not final acceptance. The final source removes deprecated tactics, adds direct instantiation and explicit non-admission controls, same theorem; pass above. The first two checks used 60s timeout/initial floor checks, not continuous sampling; final checks enforced floor. Both exact revisions and diagnostics retained.

## Argument boundary

`Patch.read` returns optional byte at point i under natural start and array bounds. `overwrite` iterates original descriptors in their original order from seed 0: last covering write wins. This is the mathematical pointwise reference semantics, **not** XSH runtime set code or machine arithmetic. `emit` constructs actual finite List UInt8 with (replicate gap zeros) ++ (payload ++ remainder) and trailing zeros. `Plan n cursor` inductively witnesses each cursor<=next.start, stop<=n, then recurs from stop; base cursor<=n. The theorem accepts candidate list permutation of source with empty payloads filtered out, exact immutable descriptors. It proves length n and at every i<n that candidate getElem? equals the reference some byte. The proof derives pairwise non-overlap from Plan, shows that an absent write preserves value and the unique matching descriptor decides it regardless of order, removes empty payloads for image only, and proves concat pointwise by the three cases gap/inside/after.

`checked_bounds_nat` proves start+length<=n iff start<=n and length<=n-start. With n<=i64::MAX, the natural sum cannot exceed the positive signed range. Negative machine inputs or actual signed wrapping are outside this model and must fail admission; no claim that this theorem validates the machine implementation. Source bounds hypothesis named `_checked` is intentionally retained but is logically redundant **for the image-only algebra**, because an invalid empty descriptor can contribute no byte. It is necessary to the actual source-success precondition; it must not be dropped by a runtime/compiler checker. A separate example rejects an empty at n+1 by bound, while valid empty at n and n=0 are admitted, with no byte effect.

Actual theorem instance `sample_application` uses unsorted source [late, middle, early, empty-at-end] with touching and gap, sorted exact nonempty plan and literal bytes [1,2,3,0,9]. It proves all positions and length via the universal theorem, not just selected example evaluations. Separate kernel controls demonstrate conflicting overlap's order-sensitive value (7 vs9) and impossibility of Plan for those two same-offset rows. No generalized overlap, negative-length, malformed-view, or effect schedule equivalence inferred.

## Follow-up gate

Future compiler adoption requires authentic exact prevalidated source bounds, plan permutation and disjointness, immutable exact byte views, plus the separate LAB84 counterexamples for reserve/check/failure, overlap, feedback, cleanup, ownership/escape and interruption. All must be established using actual XSH IR/runtime and independent verification, not presumed by this mathematical theorem. No source rewrite or production promotion. This is a small proof component to hand to an eventual shared implementation owner, not another competing builder.
