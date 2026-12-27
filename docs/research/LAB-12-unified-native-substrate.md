# LAB-12: Unified Native Substrate, Layout Specialization & Compilation Economics
Status: completed
Priority: P0
Effort: L

Disposition: research archive; production adoption held.

## Summary
Can a single unified native substrate — combining Isomer v2 locally justified layout specialization, Morphic/Perceus borrow inference with XSH `errdefer` legality, bounded native recursion with pure interpreter fallback, and split-`.rlib` incremental compilation — materially accelerate real unmodified XTS and XLD workloads while keeping compilation latency practical and preserving 100% behavioral parity?

**Receiving projects:** `laputa-systems/xsh` (`native-lex` / native compilation captain), `laputa-systems/xts`, `laputa-systems/xld`.

## Motivation
- `LAB-11` showed that dense scalar lists (`#1693`) reduced isolated kernel memory by `4×` (`32 → 8 B/int`) yet reduced XLD fixture RSS by only `0.7%`, suggesting, but not proving, that retained records (`Relocation`, `Symbol`, `Section`) and interpreter fallback boundaries may matter more for the real workload.
- Unmodified `xts@08f501b5` expanded `Cursor` from 48 to **67 fields**, runs `2,731×` slower than Bun `1.2.14` cold (`51.4 s` vs `18.82 ms`), and only `24.6%` of dynamic self-time was natively covered at `xsh@cbfcff1791` (`8.8%` for XLD).
- Monolithic `compiled.rs` builds suffered two $O(K^2)$ `rustc` MIR drop-elaboration blowups (`>600 s` on XTS, `>323 s` on XLD) and `635 ms` `FullVerifier` startup overhead on standalone native executables.

## Design
- **Hypothesis & disproof:**
  - *H1 (Unified Native Coverage):* Unlocking `TagPayload`, `TagFields`/`TagTest`, `LetRecord`/`ForRecord`, `Ty::Bytes`, `Int` bitwise ops, bounded native recursion (`MAX_NATIVE_STACK_DEPTH=128`, `frame_machine_depth<=2`), and pure `call_interpreted` fallback increases XTS/XLD dynamic coverage and delivers byte-identical native speedups without `unsafe` or stack overflows.
  - *H2 (Isomer + Morphic Layout/Ownership):* Locally justified `BoxColdFields` + `PackListOfStruct` / `SoA` reduces XLD retained aggregate memory by `4–10×` and XTS 67-field `Cursor` backtrack cost by `>3×` over flat structs; plain `Box<Enum>` vs `u32` Arena is tested neutrally.
  - *H3 (Compilation Economics):* Eliminating $O(K^2)$ MIR drop edges, embedding pre-verified `ProofPolicy::Trust` sidecars, and splitting generated code into trait-mediated `.rlib` shards achieves subsecond incremental `-O0` rebuilds and `>15×` faster `-O2` edits without `rustc E0460` cascades.
  - *Disproof criteria:* Any semantic mismatch across 3-way differential testing, any `unsafe` code, any `sorry` in Lean proofs, or speedup disappearing after accounting for startup/fallback overhead.
- **Inputs (pinned):**
  - `xsh@cbfcff1791a41ceecc43db100081303af6355549` (live check-in `b2f6bdd9d7`), `xts@08f501b5185949daec8360916bf06e161e65d728` (live check-in `68a85d1463`), unpinned local XLD snapshot / 41-object ELF64 fixture (revision and input digests missing), `lab@77754bc2e09e49223bea53694c745c3eac889ee2`.
  - Incumbents: Bun `1.2.14`, GNU `ld`, Lean `v4.35.0`, `rustc 1.100.0 (0ef1bc386 2026-11-09)`.
- **Method & controls:** Exact matched-corpus 3-way differential validation (`xsh` vs `XSH_INTERNAL_TEST_FORCE_FRAMES=1` vs standalone native binary), byte-identical JS/ELF output checks, deadline/SIGTERM interruption latency controls, synthetic 32-byte `Val` allocator model, and mechanized Lean 4 proofs.
- **Must hold:** Zero `unsafe` in XSH; zero `sorry`/`Lean.ofReduceBool` in Lean; unconditional `FullVerifier::verify_structure` + LAB-8 `ProofBounds::check`; no disruption to `xsh` master or open PRs (`#1677`, `#1657`, `#1663`, `#1697`).

## Alternatives considered
- **Separate parallel designs per lane (A/B/C/D):** Rejected per owner steering; layout, ownership, lowering, and legality share one coupled substrate contract (`DenseList` panic at `runtime.rs:264` proved the risk of uncoordinated changes).
- **Safe `u32` Arena for XTS ASTs:** Evaluated in `phase4_layout/` Part 3 and **rejected** (`5.43×` slower walk than `Box<Enum>` due to bounds checks).
- **Direct `.rlib → .rlib` shard edges:** Tested in `phase4_inc/bench_inc.py` and **rejected** for impl-only early cutoff (`rustc E0460` SVH mismatch); replaced with zero-`unsafe` trait/table indirection in `xts_types`.
- **Implementing `RangeCheckUnsigned` in XSH:** Tested via `rustc -C opt-level=2 --emit=asm` and **deferred/rejected** (LLVM already emits `addq $-48; cmpq $10; setb`).

## Open questions
- Linux static-PIE musl/Crabc qualification remains with the `xsh` release captain (all measurements here are `x86_64-unknown-linux-gnu` `--profile verification`).
- Target `>85%` dynamic coverage, not a predicted result: the six historical listed XTS uncovered functions sum to 34.4%, so their full coverage would reach at most 70.1% (35.7 + 34.4) on the old denominator. Evaluate `ValidatedType` and typed enum payload fields, then remeasure a complete current native inventory and fallback count on pinned XTS/XLD.

## Decision
**Refine / hold (research archive, not production promotion).** Independent review in [PHASE-4-NATIVE-CONVERGENCE.md](PHASE-4-NATIVE-CONVERGENCE.md) records the limitations. Advance only disjoint, independently qualified bugfixes/compile improvements after the serialized native owner handoff; keep Full verification. Hold the Trust sidecar, real layouts/borrow inference, whole-program substrate and incremental compiler until the downstream gates are satisfied.
- **Historical observations (author-reported, not independently rerun):**
  - Unmodified `native-xts` (`565` funcs, `35.7%` dynamic self-time): `22.29 s` vs `51.40 s` cold (`2.31×`) / `33.85 s` warm (`1.52×`), **100% byte-identical JS (`186,330 B`)**, `--help` startup `635.3 → 100.9 ms` (`6.30×`), break-even `2` cold / `5` warm runs.
  - Unpinned historical `native-xld` (`591` funcs, `31.7%` dynamic self-time): `1,242.1 ms` vs `8.63 s` cold (`6.95×`) / `1,616.3 ms` warm (`1.30×`), **100% byte-identical ELF64 (`108,408 B`, runs to exit `54`)**, `--version` startup `635.6 → 195.4 ms` (`3.25×`).
  - `native-lex compare`: `1,107` inputs (`336` failing), `0` differ; `SH1` lexer `24.90×` faster (`3,754.4 → 150.8 ms`).
  - Synthetic Isomer + Morphic layout model (not integrated): XLD `6.33×` smaller (`L3`) / `7.27×` smaller & `20.91×` faster reloc pass (`L4`); XTS 67-field `Cursor` split `8.05×` vs `RecordVec` / `3.81×` vs flat struct.
  - Lean 4 `LayoutAndBorrowLegality.lean`: author-reported kernel check of codec round-trips and a pure one-slot Nat model; does not prove runtime borrow/cleanup legality.
  - Compilation economics: eliminated two $O(K^2)$ MIR drop bombs (`native-xts` `>600 s → 37.95 s`, `native-xld` `>323 s → 23.09 s`); partial unlinked-shard microfixture = **`952.7 ms` (`-O0` dev, subsecond)** / **`2.48 s` (`-O2`)**; no-op **`1.27 ms`**.
  - Recorded narrow OptiMuzz comparison (success stderr and full diagnostics not compared; SIGTERM has no readiness handshake): **`31/31` passed (`0` mismatches)**, `SIGTERM` stop latency `3.41 ms` vs `3.51 ms` interpreter.
- **Downstream owners:** `laputa-systems/xsh` native compilation captain (Tranches A–D after `#1677`/`#1657`/`#1697` merge window).
- **Reopening conditions:** Recover exact XLD source/input and generated XTS artifacts; independently qualify actual shipping Linux static-PIE musl/Crabc, exact native semantic/interruption behavior, real layout field/alias/cleanup contracts, and full incremental linkage + complete provenance. Preserve the Lane E historical `abi_changed:false` inconsistency until replay.

- **Bounded B follow-up:** [independent 4201 admission and actual linked replay](../../lab/evidence/refresh/2026-12-27-lab12-native-b-4201.md) qualifies a narrow experimental Int/fieldless-Tag/immutable-Bytes subset on GNU verification. Direct scalar CLI witness remains held; shipping-product qualification and production adoption remain held.
