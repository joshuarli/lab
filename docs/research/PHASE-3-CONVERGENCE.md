# XSH Singularity Phase III — Architectural Convergence Receipt

**Date:** 2026-12-25 UTC  
**Coordinator:** Antigravity Neon (within existing fleet authorization boundaries; zero paid model spend, zero local inference, zero `unsafe` code, zero `xsht fmt`)  
**Live Fleet Pins (refreshed 2026-12-25):**
- `laputa-systems/xsh`: `d99a097c97a8003619fb05d5b0467fd8ef503756` (includes `#1610` `feat/native-lex`, `014d0b13` native tracebacks, `3da5210e` sidecar proof storage `KEY.proof-TAG.xshprep`)
- `laputa-systems/stuff`: `7ee0437` (`docs/roadmap.md`: Linux stabilization closed; `release-93f6b993` qualified)
- `joshuarli/usr`: `728d4a2`
- `laputa-systems/xts`: `42f39e8b`
- `laputa-systems/freight`: `0236c03b`
- `joshuarli/lab`: `655afdc` (PR `#4` branch `research/singularity-v2`)
- **Pinned Formal Toolchain:** Lean `v4.35.0` (`leanprover/lean4:v4.35.0`, matching `xsh/formal/lean-toolchain`)
- **Host / Measurement Caveat:** Devbox is Linux `x86_64-unknown-linux-gnu` (`rustc 1.100.0`, `nightly-2026-11-09`, `--profile verification`, dynamically linked to `libc.so.6`). All verification-profile numbers below are **GNU devbox measurements**, NOT static-PIE musl/crabc shipping-product qualification. The local unstaged `tests/helpers/owner_exit.rs` GNU shim was applied only inside a `trap`-guarded integration test invocation and is never committed or exported.

---

## 1. Selective Triage of the Phase II Patch Stack (DO NOT MERGE WHOLESALE)

Rebased onto live `xsh` `origin/master` (`d99a097c`). Clean PR-ready patches live in [`lab/singularity/patches-phase3/`](../../lab/singularity/patches-phase3/).

| Candidate | Scope & Files | Phase III Disposition | Verification on `d99a097c` |
| --- | --- | --- | --- |
| **`patches-phase3/0001`** (LAB-2) | `crates/xsh-fuzz/` domain-failure `defer` + lazy `Stream` early-exit regression tests | **ADVANCE** | `2/2` `xsh-fuzz --test soundness` pass (`30.45s`) |
| **`patches-phase3/0002`** (LAB-5) | Shared checked helpers (`pow2_rem_zero_mask`, `rem_pow2_zero_negate`, `eval_rem_pow2_zero`) in `src/arith.rs`, wired into `scalar_calls.rs`, `values.rs`, `pipeline.rs` + `tests/xsh/int-arithmetic-routes.xsh` | **ADVANCE** | Lean `v4.35.0` `SPEC_PROVED` (allowed axioms only); `arith::tests` covers `k ∈ 1..=62` + 7 negative controls; `46/46` default + `46/46` `FORCE_FRAMES=1`; `1.07–1.14×` interp speedup |
| **`patches-phase3/0003`** (LAB-8) | Strengthened `ProofBounds::check` in `structure.rs` (`O(N)` forest acyclicity, `HEIGHT_LIMIT`, trailing `End`, row-block forest, `in_place` tag eligibility, kind/op validation) + 28 `PROOF_FORGERIES` + sidecar `KEY.proof-TAG.xshprep` test | **ADVANCE** | `30/30` `image_round_trip::` unit tests (all 28 forgeries refused); `74/74` `runtime::prepared_cache::*` pass; `-0.34%` warm overhead on `stuff-repomod-help` |
| **`patches-phase3/research-01-native-record-structs.patch`** (LAB-4B / LAB-3) | General native Rust structs (`Rec{id}` + `into_v`/`from_r`) in `experiments/native-lex/translate.rs` (~190 LOC, zero `libxsh`/`LoweredValue` edits, zero `unsafe`) | **HANDOFF TO NATIVE LANE** | `622/622` `compare` + `560/560` `compare-cases` (`0 differ`); `44–71×` vs interp, `3.5–8.2×` vs boxed `native-lex` across 2-int, 3-int, and 4-mixed records |
| Phase II `0003` (LAB-4A `release_shared_list_weak_caches`) | `src/runtime/eval.rs` | **REJECT** | Hypothesis refuted (`vec_moves=0, elem_clones=0` on baseline); regressed `weak==0` (`~2×`) and broke chained `LIST_EXTENSIONS` (`ext_hit2/3: Some(N) -> None`) |
| Phase II `0005` (LAB-4B `LoweredValue::RecordInt2`) | 562 LOC across 20 files | **REJECT / PARK IN INTERPRETER** | `1.20–1.24×` on 2-int only, `0.96×` (zero alloc reduction) on 3-int `Triple`; superseded by general native structs (~190 LOC, 1 file, `44–71×`) |
| Phase II `0004` + `0008` (LAB-7 serial fold fusion) | 445 LOC in `serial_pipeline.rs` + `pipeline.rs` | **PARK IN INTERPRETER** | `72/72` semantically sound across 14 invariants + 60 seeded pipelines, `1.52–1.89×` on matched-source record pipelines, but regressed scalar `sum`/`fold` (`0.87–0.96×`); carry legality rules to native lowering |
| Phase II `0007` (LAB-4/LAB-7 negative controls) | `tests/xsh/singularity-phase2-controls.xsh` | **KEEP** | Retain as regression tests with LAB-2 / native pipeline work |

---

## 2. Linux x86-64 Qualification of Merged `experiments/native-lex` (`d99a097c`)

`feat/native-lex` (`#1610`) and native tracebacks (`014d0b13`) are already merged on `origin/master`. Independently reproduced on Linux x86-64 (`--profile verification`, GNU devbox):
- **Full Rust corpus differential parity (`src/` + `crates/`, 1,058 `.rs` files + built-in inputs):** **`1,680` inputs, `223` failing, `0` differ.** Deadline (`50 ms`) and `SIGTERM` signal (`50 ms`) interruption matched identically between Interpreter and Native.
- **Random traceback/error cases (`experiments/native-lex/cases.xsh`):** **`560` inputs, `176` failing, `0` differ.**
- **Serialized 5-round interleaved timing (`crates/xsh-fs/src/*.rs`, 9 files × 5 reps, subtracting `count=0`):**
  - Interpreter net median: **`4,164.73 ms`** (`[4,136.41, 4,398.98]`)
  - Native net median: **`160.06 ms`** (`[154.94, 164.33]`)
  - **Net speedup:** **`26.02×`** (**`3.84%`** of interpreter — matching the roadmap's `3.9%` instruction share).
- **Platform gaps remaining for shipping qualification:** Static-PIE musl/crabc linkage (devbox lacks `x86_64-unknown-linux-musl` target; `ldd` confirms dynamic `libc.so.6`), Linux arm64 qualification, and Forge build integration.

---

## 3. Shared Optimization Qualification Matrix

All measurements on identical unmodified source & runtime-supplied inputs (`XSH_PREPARED_CACHE=0` unless testing cache hits; serialized quiet runs).

| Workload / Optimization | Baseline Interp (`d99a097c`) | Candidate Interp | Baseline Native C0 (boxed) | Candidate Native C1 (structs) | Checked Rust | Classification |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| **`boolean-a.xsh`** (`RemPow2IsZero`, `0002`) | `50.14 ms` | **`44.00 ms` (`1.14×`)** | *(LLVM `-O2`: `testb $1, %dil; sete %al`)* | *(same)* | `testb + sete` | Interp-only gain (`1.07–1.14×`); LLVM already folds; tiny shared `src/arith.rs` helper -> **ADVANCE** |
| **`branch-a.xsh`** (`RemPow2IsZero`, `0002`) | `189.43 ms` | **`176.94 ms` (`1.07×`)** | *(same)* | *(same)* | `testb + sete` | Same |
| **`pipe-where-rem2`** (`RemPow2IsZero`, `0002`) | `31.15 ms` | **`28.43 ms` (`1.10×`)** | *(pipelines N/A)* | *(pipelines N/A)* | — | Same |
| **`case_rec2_inline`** (`n=200k` / `1M`) | `266.36` / `1321.73 ms` | *(unpaired `375bafb2` run: `194.4 -> 156.81 ms`, `1.24×`)* | `25.94` / `131.07 ms` (`10.27×`) | **`3.74` / `18.97 ms` (`71.22×` / `6.94× vs C0`)** | `0.23` / `1.15 ms` | Native general structs obsolete `RecordInt2` -> **REJECT `0005`, HANDOFF `C1`** |
| **`case_rec2_call`** (`n=200k` / `1M`) | `171.43` / `832.27 ms` | *(unpaired `375bafb2` run: `102.6 -> 85.53 ms`, `1.20×`)* | `26.24` / `130.86 ms` (`6.53×`) | **`3.76` / `18.95 ms` (`45.59×` / `6.98× vs C0`)** | `0.22` / `1.14 ms` | Same |
| **`case_rec3_call`** (`n=200k` / `1M`) | `179.94` / `879.73 ms` | *(unpaired `375bafb2` run: `115.0 -> 119.77 ms`, `0.96×`)* | `31.53` / `162.23 ms` (`5.71×`) | **`3.85` / `19.87 ms` (`46.74×` / `8.19× vs C0`)** | `0.24` / `1.20 ms` | Proves `RecordInt2` brittleness vs general structs |
| **`case_rec4_mixed`** (`n=200k` / `1M`) | `693.73` / `3576.52 ms` | *(unaccelerated)* | `46.29` / `232.31 ms` (`14.99×`) | **`13.04` / `65.64 ms` (`53.20×` / `3.55× vs C0`)** | `0.30` / `1.55 ms` | Works on mixed `{Int, Bool, Str}` records |
| **`xsh-fs lex`** (9 files × 5 reps) | `4,164.73 ms` | — | `159.44 ms` (`26.12×`) | **`156.10 ms` (`26.68×`, `1.02× vs C0`)** | — | Zero regression; tokens still box on `list_push` |
| **`stream-rec2-sum`** (matched source, 50k) | `128.37 ms` (`100k` allocs) | `67.92 ms` (`0004+0005`, `1.89×`) | *(pipelines N/A)* | *(pipelines N/A)* | — | Confounded with `0005`; `stream-rec3-sum` is `1.65×` |
| **`stream-scalar-sum`** (matched source, 200k) | `52.11 ms` | **`59.80 ms` (`0004`, `0.87×` REGR.)** | *(pipelines N/A)* | *(pipelines N/A)* | — | **PARK `0004`+`0008` in interpreter** |
| **`stuff-repomod-help`** (warm cache, `0003`) | `57.05 ms` (uncached `6,476 ms`) | **`56.86 ms` (`-0.33%` delta)** | — | — | — | Hardened `ProofBounds::check` costs ~0% -> **ADVANCE** |

> **Phase IV Arithmetic & Attribution Errata (2026-12-26):** Three rows above (`case_rec2_inline`, `case_rec2_call`, `case_rec3_call`) originally displayed `0005` candidate timings from an earlier `375bafb2` run alongside `d99a097c` baselines, making the displayed `1.24×`/`1.20×`/`0.96×` ratios disagree with the `d99a097c` column. They are now explicitly marked as unpaired `375bafb2` runs with both raw paired numbers shown, and all ratios in this table were re-verified to 2 decimals (`57.05 -> 56.86 ms` is `-0.33%`; `4164.73 / 159.44 = 26.12×`). Also note that the historical `47×` XTS scanner figure cited in fleet summaries was owner-reported on the pinned 48-field `7f12fb2` oracle, not independently reproduced here; live `xts@08f501b5` expanded `Cursor` to 67 fields and is independently measured in Phase IV.

**Key Native-Backend Discovery (`objdump -d` on `xsh_case_rec3_call`):**  
The remaining gap between `native-C1` (`3.76 ms` / `18.8 ns/iter`) and checked Rust (`0.23 ms` / `1.15 ns/iter`) is **almost entirely `rt.poll(At(...))`** making two out-of-line `libxsh` calls (`Span::new` + `service_pending_signal`) on every loop back edge (`~17 ns/iter`). Inline countdown safepoint polling (`if countdown == 0 { rt.poll(at)?; countdown = 1024; }`) would preserve `<20 µs` signal/deadline latency while collapsing tight-loop overhead toward `~75–85%` of checked Rust.

---

## 4. Next Substantial Native Fleet Workload Recommendation (Profile-Driven)

Profiled unmodified `xts/tests/parser.xsh` (`xts@42f39e8b`) on live `xsh@d99a097c` (`xsht runtime-stats` + `xsht profile`):
- **Total run:** `prep = 2,995.74 ms`, `exec = 1,874.23 ms`, **`2,263,864` allocations (`401.91 MB`, peak `5.49 MB` — `73×` allocation-to-peak churn!)**.
- **#1 hottest leaf function:** `xts/src/scanner/scanner.xsh::scan` (`18,163` calls, **`487.39 ms` exclusive = 26% of entire test suite**, `475,460` allocs / `162.34 MB`).
- **Next hottest functions:** `parse_as` (`160.12 ms`), `expression` (`147.40 ms`), `primary_type` (`91.53 ms`), `union_or_intersection` (`86.41 ms`) — all passing/returning multi-field `Cursor`/`Token`/`Span` records.
- **Recommendation:** Prioritize **`xts/src/scanner/scanner.xsh::scan`** (and then the XTS parser component) as the next substantial unmodified fleet workload for `experiments/native-lex` after `lex` and `inventory` (Freight `plan Crabc` is 66% `rustc` subprocess; Buildlib executes in 1–3 ms; XTS Voxl bundling is 2.9 s of pure XSH compute vs 8 ms in esbuild).

---

## 5. Narrow Autonomous Superoptimization — Domain 2 (`RangeCheckUnsigned.lean`)

1. **196-rule basis audit (`lab/singularity/superopt/src/main.rs`):** Relabeled empirical outputs honestly (`10,577` finite envs ≠ universal equivalence). Audit of the 196 rules: **68** empirically single-use & `MayFail`-safe; **128** require total/effect-free slots (**95** repeat a slot); **13** top-level commuted duplicate pairs; **180** constant-abstracted skeletons.
2. **Domain 2 discovery (directly motivated by `xts/src/scanner/scanner.xsh::scan`):** Over 35 hot byte/scalar classification sites use `(b >= lo and b <= hi)` / `(b >= lo and b < hi)`. Proved universally in [`lab/singularity/proofs/RangeCheckUnsigned.lean`](../../lab/singularity/proofs/RangeCheckUnsigned.lean) on pinned Lean `v4.35.0` using pure `omega` (zero `sorry`, zero `bv_decide`/`Lean.ofReduceBool`, **ONLY `[propext, Classical.choice, Quot.sound]`** — `SPEC_PROVED` and compliant with `xsh/formal/scripts/AuditAxioms.lean`):
   - `in_closed_range_iff_u64_sub_le`: `lo ≤ x ∧ x ≤ hi ↔ (x.toUInt64 - lo.toUInt64 ≤ hi.toUInt64 - lo.toUInt64)` for all `lo ≤ hi : Int64` (including `Int64.minValue..Int64.maxValue`, zero signed overflow).
   - `in_half_open_range_iff_u64_sub_lt`: `lo ≤ x ∧ x < hi ↔ (x.toUInt64 - lo.toUInt64 < hi.toUInt64 - lo.toUInt64)` for all `lo < hi : Int64`.
   - Negative controls retained: inverted bounds (`lo > hi`) fail; effectful/failing operands violate short-circuit evaluation count (so Domain 2 requires a verified total local slot, unlike `RemPow2BitAnd`).

---

## 6. Formal Evidence Classification Audit (`xsh/formal/coverage.json` Vocabulary)

| Claim | Accurate Classification | Notes |
| --- | --- | --- |
| `RemPow2BitAnd.lean` (`1 <= k <= 62`, `== 0`/`!= 0`, effectful `e`) | **`SPEC_PROVED`** | Kernel-checked Lean `v4.35.0`, axioms `[propext, Classical.choice, Quot.sound]` |
| `RangeCheckUnsigned.lean` (`[lo, hi]` & `[lo, hi)`, all `Int64`) | **`SPEC_PROVED`** | Kernel-checked Lean `v4.35.0`, axioms `[propext, Classical.choice, Quot.sound]` |
| `src/arith.rs` + `scalar_calls`/`values`/`pipeline` `RemPow2IsZero` | **`RUST_CONFORMANCE`** | Finite tests (`k=1..62` × edge grid + `int-arithmetic-routes.xsh`), NOT `EXTRACTED_REFINEMENT` |
| `superopt` 196-rule basis | **Finite empirical equivalence** | 10,577 finite environments — NOT universally proved |
| XSH-483 prepared cache + hardened `ProofBounds::check` (`0003`) | **Structural-verified trusted caching (`EXTERNAL_ASSUMPTION` for semantic proof tables)** | Structural memory safety & bounded DAG/row-forest execution verified on every load; semantic proof tables trusted under owner-only cache boundary (`ORACLE=1` verifies); NOT untrusted PCC (`ARTIFACT_CERTIFIED`) |
| `lab/singularity/backend_slice/stencils.c` | **Precompiled C functions** | Not a full Copy-and-Patch code generator/relocator; superseded as primary backend by merged `experiments/native-lex` |
