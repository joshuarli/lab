# XSH Singularity Phase IV — Native Convergence

**Date:** December 26, 2026  
**Coordinator:** Antigravity (`agy` Neon coordinator, `joshuarli/lab` branch `research/singularity-phase4`)  
**Status:** Historical research archive (`LAB-12`); **refine / hold production promotion** pending independent product qualification

**Environment Qualification Note:** The author reported the benchmarks below on a Linux `x86_64-unknown-linux-gnu` devbox (`--profile verification`, `opt-level = 2`, `lto = false`, `codegen-units = 64`, `rustc 1.100.0 (0ef1bc386 2026-11-09)`, Lean `v4.35.0`). They are **research convergence receipts**, not shipping static-PIE musl/Crabc qualification.

### Independent review and disposition

The original experiment records and donor patch are preserved, not rerun here. Independent `git apply --check` passed at the exact XSH historical base (12 files, +917/-292); this is applicability, not compilation. The revised checker runs with Python from a fresh checkout and verifies the preserved archive (no Lean/Rust toolchain was available for replay).
The numerical tables below are author-reported GNU devbox measurements, not
independent shipping proof. The checkout-relative receipt verifier checks the
recorded arithmetic and consistency; it does not reproduce native compiler
execution, benchmark results, or Lean kernel verification.

- **Provenance:** the XSH historical base and XTS commit are pinned; the XLD
  snapshot and 41-object inputs lack a commit and content digest. The native
  generated inputs/binaries, workload outputs and raw timing samples are not
  in the PR. The XLD result is an unpinned historical observation, not a
  reproducible qualification. Do not infer current product performance from it.
- **Trust sidecar: hold.** The donor patch binds proof bytes to the fixed
  `xsh-native-embedded-proof-v1` constant rather than exact executable/verifier
  provenance. Keep `ProofPolicy::Full` for production until exact producer,
  schema/toolchain identity, source/image binding, and stale/tampered sidecar
  negative controls have been independently qualified. Structural and proof
  bounds checks alone do not establish semantic equivalence.
- **Layout/borrow: research model only.** The donor does not implement actual
  `BoxColdFields`, `PackListOfStruct`, SoA or record generator. The 32-byte
  synthetic value model is not a typed reproduction of XSH's actual field
  kinds, nondefault cold values or alias behavior. Actual XTS Cursor has 16
  Int, 11 Bool, 36 Lists and one Map, plus other fields; the toy substitutes
  homogeneous cold lists and a synthetic backtrack frequency. Actual XLD
  Place has 17 variants; the toy uses one default placement and mostly/all
  default cold fields. Its 293.6 MB synthetic retained heap is not the
  41-object measured 9.94 MB peak. The Lean theorems concern codec round-trips
  and a pure one-slot Nat model (read-only borrow cannot alias-mutate);
  they do not prove XSH runtime, lowering, cleanup, handlers, interruption
  or storage ownership safety.
- **Incrementality: microfixture only.** The harness compiles 277 of 565 leaf
  functions but links only shards 0/1 into a toy trait driver. Its single
  function edit adds an unused marker to unlinked shard 5, module edit is
  comment-only in unlinked shard 7, and no-op checks source hashes in the
  same process. The preserved scenario 6 receipt says `abi_changed:false`
  even though the checked-in fingerprint includes the whole changed one-line
  trait declaration: this is a code/receipt inconsistency, not a passing
  interface invalidation gate. Scenario 7 changes a hardcoded digest and
  demonstrates refusal, not end-to-end stale-cache safety. No monolithic
  XTS incremental speedup or product incremental qualification follows.
  A real compiler needs full NATIVE linkage and evidence binding generated
  bodies, indices, layouts/check tables, image/sources/proof, runtime,
  toolchain/target and dependency identities. The historical harness uses
  unarchived generated files and devbox paths; it cannot be replayed exactly
  from this PR alone.
- **Differential scope:** 31 recorded cases compare stdout/return code and
  only the first nonempty stderr line on failure. Successful stderr is not
  compared. The separate SIGTERM experiment sleeps 80 ms before signaling,
  without a readiness/loop-entry handshake or complete cleanup/trace
  comparison. It is an observed process-exit latency, not proof of mid-loop
  or interruption semantics. Full XSH product and independent semantic gates
  remain mandatory.

### Current independent consumer check (December 27)

The historical donor is stale relative to XSH `4201fdd5ccafb958839a81aa25558a671ed31d9c`
(after #1677 and #1657 merged), and consumer checkouts have changed: XTS
`296bb3346211fa91a6b28aeca644ea636430ac5c` and XLD
`a18d27b6dd885f487a7a7d65623753e9f6183bae`.
The independent reviewer ran the pinned XTS consumer interpreter entrypoint
(`xsh dev/perf/consumers.xsh --mode all --rounds 1 --warmup 1 --no-instrumented --workload xts-transpile-tinyspy xts-check-project --json .work/tmp/native-qual.json`):
4/4 interpreted output gates passed, including a promoted warm-cache hit;
both precompiled variants were unavailable. Its separate complete seven-source
Tinyspy profile had no dropped/omitted entries, 289 distinct pure/proc
definitions and byte-identical emitted subset to the larger workload. This
is an interpreter profile of candidate hot functions, not native coverage,
qualification or a speed claim. A small independent two-object XLD control
reproduced outputs and exit 43 against GNU ld, with undefined/truncated inputs
refused; it is not the current full 1,217-object x86 runtime fixture. That full
fixture and both native product compilations were not run; the transient
independent raw reports are not archived here. Do not substitute these
controls for matched native current-workload evidence.

---

## 0. Production Delivery Preservation & Owner Steering Alignment

No speculative research patch was merged into `laputa-systems/xsh`, `laputa-systems/xts`, or `laputa-systems/xld`, and no active release or PR was disrupted.

### Live Fleet Pins (2026-12-26)
| Repo | Experiment Base Pin | Owner Check-In Pin (2026-12-26) | Key State |
|---|---|---|---|
| `laputa-systems/xsh` | `cbfcff1791a41ceecc43db100081303af6355549` | `b2f6bdd9d7` | LAB-2/5/8 shipped (`b29303014`); `#1675`, `#1691`, `#1693` merged; `#1677` green on `bc42b76576` awaiting merge window; `#1657` held after `#1677`; `#1697` open (`163×` byte-buffer alloc reduction across 20k writes, `82.75 MB → 0.51 MB`, reinforcing Phase IV ownership inference). |
| `laputa-systems/xts` | `08f501b5185949daec8360916bf06e161e65d728` | `68a85d1463` | `Cursor` expanded from 48 fields (`7f12fb2`) to **67 fields**; historical `47×` scanner speedup was owner-reported on `7f12fb2` and is not extrapolated to live main. |
| `laputa-systems/xld` | unpinned local read-only snapshot (`src/contracts/`) | — | Author-reported 41-object ELF64 x86-64 observation; source/input identity missing, exit `54` reported. |
| `joshuarli/lab` | `77754bc2e09e49223bea53694c745c3eac889ee2` | `77754bc2e0` | PR #4 merged; `LAB-9`, `LAB-10`, `LAB-11` recorded; Phase III errata corrected in `PHASE-3-CONVERGENCE.md`. |
| `laputa-systems/stuff` | `e99bec74b63abe93a6f12111fc4b1f8111cb9c6c` | — | Roadmap & native campaign status preserved. |

**Coordinated Integration Recommendation (Owner Steering):** Reserve a serialized merge window to land and release `#1677` (interruption correctness) followed immediately by `#1657` (native polling) without weakening exact-tree qualification, stopping repeated rebase churn against unrelated `xsh` master commits.

### Adherence to the Five Owner Steering Rules
1. **XLD and XTS drive architecture, not papers:** Dynamic profiles (`xsht profile` + `xsht runtime-stats`) and retained-object models on real unmodified XTS (`08f501b5`) and XLD (`41` ELF64 `.o` files) dictated every representation and translator decision.
2. **One Unified Native Substrate (Lanes A+B+C+D unified):** Layout specialization (Isomer v2), inferred borrowing/ownership (Morphic + Perceus + XSH `errdefer` legality), bounded native lowering/recursion/fallback, and effectful optimization legality share a proposed contract. The research patch implements native lowering experiments, not actual layout specialization (`patches-phase4/0001-phase4-unified-native-substrate.patch`, zero added `unsafe` tokens). Only Lane E (compilation economics) and Lane F (OptiMuzz differential validation + Lean 4 proofs) run as independent verification tracks.
3. **Compilation economics as a first-class gate:** Measured cold/warm startup, `package` time, `rustc` compile+link time, binary size, break-even execution count $N_{\text{break-even}}$, eliminated two real $O(K^2)$ `rustc` MIR drop-elaboration blowups, and demonstrated **subsecond (`952.7 ms` `-O0` / `2.19–2.48 s` `-O2`)** partial shard microfixture timings, not a full incremental rebuild gate.
4. **Author literature context (not independently validated):** Paper citations (`Isomer v2` = *Composable Rewrites for Layouts of Algebraic Data Types*, `arXiv:2611.19113v2`; `Morphic` assumes pure functional code — we mechanized an explicit XSH `errdefer` counterexample showing naive move elimination is unsound without XSH-specific cleanup preconditions).
5. **Self-hosting gated on practical native coverage:** Explicitly separated **Frontend Bootstrap (`SH1–SH4`, Rust+Forge backend)** from **Full Compiler Self-Hosting (`SH5–SH7`)**.

---

## 1. Mandatory Literature Audit & Frontier Scan

| Paper | Actual Result & Assumptions | Relevant XSH Mechanism | Decisive Phase IV Experiment / Disposition |
|---|---|---|---|
| **Isomer v2** — *Composable Rewrites for Layouts of Algebraic Data Types* (`arXiv:2611.19113v2`, Nov 2026) | Locally verified composable layout rewrites (`Pack`, `BoxColdFields`, `UnboxEnum`, `SoA`); automatic selection still needs a bounded cost model. | `LoweredValue::RecordVec` (`32 B`/field), `DenseList`, `#1663` native structs. | **Executed (`phase4_layout/` + Lean 4 `LayoutAndBorrowLegality.lean`):** XLD `500k` relocs `6.33×` smaller (`293.6 → 46.4 MB`) & `700,000×` fewer allocs; XTS 67-field `Cursor` split `8.05×` faster vs `RecordVec` and `3.81×` vs flat `#1663` struct. **Investigate** on actual product fields and nondefault data. |
| **Morphic** — *Fully-Automatic Type Inference for Borrows with Lifetimes* (`OOPSLA 2026`, `doi:10.1145/3798221`) | Infers zero-syntax borrows & lifetimes for a **pure functional** language without effects/cleanup. | `translate.rs` `taken()` handover + `#1697` byte-buffer handover. | **Author-reported Lean model:** proved `move_unsound_when_errdefer_reads` (counterexample when `errdefer` observes a moved binding on checked `?` error) AND `borrow_sound_across_fallible_and_errdefer` (read-only borrow matches clone in the one-slot model). **Model supports testing** borrow inference first; destructive moves need actual effect/alias/cleanup legality. |
| **Marmoset** — *Optimizing Layout of Recursive Datatypes* (`ECOOP 2024`, `arXiv:2405.17590`) | Traversal-order-guided field/child packing for recursive ADTs. | XTS recursive AST (`Expr`, `Stmt`, `TypeNode`). | **Executed (`phase4_layout/` Part 3 — Honest Negative/Nuanced Result):** Plain native `Box<Enum>` (`6.29 MB`, `2.30 ms` 10× walk = **`67.9×` vs `Val::Tag`**) beat bounds-checked `Vec<u32>` Arena (`12.48 ms` walk = **`5.4×` slower than `Box<Enum>`** ; cause not isolated). **Toy result favors** `Box<Enum>`; compare complete realistic workloads before adoption. |
| **Perceus** (`PLDI 2021`) | Exact RC + reuse tokens (`drop_reuse`) for cycle-free functional heaps. | `Arc::make_mut` in `RecordVec`/`SharedList`/`DenseList`. | Compatibility with actual XSH ownership is a hypothesis; validate against alias/cleanup and `#1697`. |
| **weval** — *Partial Evaluation, Whole-Program Compilation* (`PLDI 2025`, `arXiv:2411.10559`) | Specializes an interpreter loop against bytecode via Futamura projection. | `explicit_run.rs` vs `native-lex` direct Rust codegen. | **Defer / Do not adopt as primary backend:** Reported generated Rust experiment achieves `24.90×` on `lex_scalars` with no added `unsafe` tokens in the donor. No matched weval experiment establishes a relative speed result. |
| **eggcc Statewalk DP** — *Efficient Extraction for Effectful E-graphs* (`OOPSLA 2026`, `arXiv:2609.31887v2`) | Linearizes effect tokens in RVSDG/e-graphs to extract optimal schedules without reordering effects. | XSH `EFFECT_TRACE`/`EFFECT_HOST` flags in `schema.rs`. | **Defer online e-graph:** Verified `rustc -O2` already performs scalar range-check folding (`RangeCheckUnsigned.lean` lowered to `addq $-48; cmpq $10; setb`). Retain Statewalk legality rules for offline optimization discovery only. |
| **Fused Relational Operations on Multisets** (`PLDI 2026`) | Compiles multi-stage collection/group/join queries into single-pass loops. | `LAB-7` stream fusion preconditions. | **Defer to native lowering:** Carry LAB-7 eager/lazy error-order legality into native Rust lowering once XTS/XLD hot loops exceed 80% native coverage. |
| **Spatial & Temporal Decomposition for Faster Translation Validation** (`OOPSLA 2026`) | Decomposes whole-program TV into per-function spatial & per-pass temporal obligations. | `FullVerifier` + `ProofPolicy::Trust` + per-transform Lean proofs. | **Research candidate, production hold:** Separate structural verification (always run at load via `FullVerifier::verify_structure` + LAB-8 `ProofBounds::check`) from per-pass semantic proof (`LayoutAndBorrowLegality.lean` + embedded pre-verified proof sidecar). |
| **OptiMuzz** — *Optimization-Directed Compiler Fuzzing* (`PLDI 2025`) | Targets individual optimization legality boundaries instead of random syntax. | `xsh-fuzz` + `native-lex compare`. | **Executed (`phase4_fuzz/run_optimuzz.py`):** 31/31 3-way differential cases passed (`0` mismatches) across recursion cap `128`, `DenseList`, `TagPayload`, `LetRecord`/`ForRecord`, bitwise ops, overflow, `taken` snapshots, and `SIGTERM`. |
| **Frontier Scan** (*When Lifetimes Liberate* `OOPSLA 2026`, *FP²* `ICFP 2023`, *Concurrent Deferred Partial Tracing* `PLDI 2026`, *Columnar Array Transformation*) | Borrow-aware non-escaping allocations; algebraic SoA lifting for read-dominant tables. | XLD `Relocation` pass (`L4` SoA `20.9×` faster scan than `L0` and `3.53×` faster than `L3`!). | **Test `L4` SoA** on actual read-dominant XLD tables after native structs qualify. |

---

## 2. Live-Master Bugs Found & Repaired in Prototype

Inspecting live `xsh@cbfcff1791` immediately exposed **two live defects** in `experiments/native-lex/runtime.rs` caused by recent substrate merges (`#1690`, `#1693`):
1. **Compile failure (`runtime.rs:439`):** `lowered_method_value` signature changed to `MethodArgs` in `#1690` (`Vec::new()` failed `E0308`). Fixed with `Default::default()`.
2. **Runtime panic (`runtime.rs:264`):** `native-lex compare` immediately panicked with `unreachable!("a checked list, not List")` on `LoweredValue::DenseList` introduced in `#1693`. Repaired cleanly with a 16-byte `Copy` `R<'a>(Ref<'a>)` zero-allocation view enum (`Value(&'a LoweredValue) | Int(i64) | Null`) covering `count`, `get`, `list_at`, `from_end`, `list_store`, `push`, `extend`, `same`, `member`, and `join`.

---

## 3. Historical Competitive Baselines & Workload Observations (XTS & XLD)

### 3.1 Unmodified XTS (`08f501b5`) — 10-Module `transpile` (`245,660 B` TS → `186,330 B` JS)

| Engine / Mode | `--help` Startup (ms) | 10-Mod `transpile` Median (ms) | Speedup vs Cold XTS | Speedup vs Warm XTS | Gap vs Bun `1.2.14` | Parity Oracle |
|---|---:|---:|---:|---:|---:|---|
| **Bun `1.2.14` (`Bun.Transpiler`)** | — | **18.82** | — | — | `1.00×` | Incumbent reference (`24.51 MB` RSS) |
| **Interpreted XTS (cold, `XSH_PREPARED_CACHE=0`)** | ~13,000 | **51,397.0** | `1.00×` | `0.66×` | `2,731×` | Baseline (`4.24M` allocs / `554.8 MB` traffic / `7.60 MB` peak on 1 mod = `73×` churn) |
| **Interpreted XTS (warm disk cache)** | 120.1 | **33,846.3** | `1.52×` | `1.00×` | `1,798×` | Warm prepared cache (`0700`) |
| **Phase IV `native-xts` (`XSH_NATIVE_VERIFY_FULL=1`)** | 635.3 | **23,867.4** | `2.15×` | `1.42×` | `1,268×` | 100% byte-identical JS |
| **Phase IV `native-xts` (embedded `ProofPolicy::Trust`)** | **100.9** | **22,285.4** | **`2.31×`** | **`1.52×`** | **`1,184×`** | **100% byte-identical JS (`10` files, `186,330 B`)** |

**Coverage & Amdahl Attribution (`xts/src/xts.xsh`):**
- Native function coverage jumped from **`357 → 565` functions (`+58.3%`, `50.6%` of 1,117)**; dynamic self-time coverage jumped from **`24.6% → 35.7%`** (`992.2 / 2,779.2 ms`), now compiling **100% of unmodified 67-field `scanner.xsh`** plus recursive parser routines (`union_or_intersection`, `name_token`, `operator_text`, `expect`).
- **Amdahl check:** Cold exec-only = `38.4 s`; `38.4 × (1 - 0.357) = 24.7 s`, while observed `22.18 s` native exec-only (`1.73×`) is faster than this coverage-only estimate; attribution is not established without matched profiles. Six large uncovered functions (not the entirety of the remaining `64.3%`) are (`parser.expression` `17.8%`, `emit/names.expression_names` `5.2%`, `parser.function_statement` `3.6%`, `parser.primary_type` `2.9%`, `emit/names.block_names` `2.6%`, `emit/printer.expression_code` `2.3%`). **Hypothesis, not a forecast:** these six functions total 34.4%; compiling all would reach at most 70.1% (35.7 + 34.4) on that historical denominator. Aim for higher coverage using a fresh complete matched native-entry/fallback inventory, and separately measure typed enum fields, validated-record unwrapping and record layouts. Coverage alone does not predict the Bun gap.

### 3.2 Unpinned historical XLD snapshot — 41-Object ELF64 x86-64 Link (`203,016 B` `.o` → `108,408 B` ELF64)

| Engine / Mode | `--version` Startup (ms) | 41-Obj ELF64 Link Median (ms) | Speedup vs Cold XLD | Speedup vs Warm XLD | Gap vs GNU `ld` | Parity Oracle |
|---|---:|---:|---:|---:|---:|---|
| **GNU `ld` (binutils)** | — | **28.17** | — | — | `1.00×` | Output runs to exit `54` (`114,440 B`) |
| **Interpreted XLD (cold, `XSH_PREPARED_CACHE=0`)** | ~4,200 | **8,634.0** (range `7.89–9.38 s`) | `1.00×` | `0.19×` | `306.5×` | Output runs to exit `54` (`1.19M` allocs / `287.6 MB` traffic / `9.94 MB` peak = `29×` churn) |
| **Interpreted XLD (warm disk cache)** | 222.4 | **1,616.3** | `5.34×` | `1.00×` | `57.4×` | Byte-identical ELF64 (`108,408 B`), exit `54` |
| **Phase IV `native-xld` (`XSH_NATIVE_VERIFY_FULL=1`)** | 635.6 | **1,596.1** | `5.41×` | `1.01×` | `56.7×` | Byte-identical ELF64 (`108,408 B`), exit `54` |
| **Phase IV `native-xld` (embedded `ProofPolicy::Trust`)** | **195.4** | **1,242.1** | **`6.95×`** | **`1.30×`** | **`44.1×`** | **Byte-identical ELF64 (`108,408 B`), runs to exit `54`** |

**Coverage & Startup Discovery (`xld/src/main.xsh`):**
- Native function coverage **more than doubled: `290 → 591` functions (`+103.8%`, `42.0%` of 1,408)**; dynamic self-time coverage jumped **`3.60×` (`8.8% → 31.7%`, `465.5 / 1,470.4 ms`)**, unlocking `layout/merge.shard_order`, `debug/words.{mul_wide,add,mul}`, `got.reference`, and `amd64.reference`.
- **Crucial Startup Finding:** Under `XSH_NATIVE_VERIFY_FULL=1`, `635.6 ms` of `FullVerifier` startup erased almost the entire native execution win (`1,596.1 ms` vs `1,616.3 ms` warm cache). Embedding pre-verified proof bytes under `ProofPolicy::Trust` (which STILL runs `FullVerifier::verify_structure` + LAB-8 `ProofBounds::check` unconditionally on load!) cut `--version` startup **`3.25×`** (`635.6 → 195.4 ms`, and **`6.30×`** on `native-xts`, `635.3 → 100.9 ms`), showing a reported `1.30×` warm comparison on this unpinned workload under the experimental trust policy; it does not qualify that policy.

### 3.3 SH1 Lexer & Microkernel Parity (`native-lex compare` & `run`)
- `native-lex compare crates/xsh-fs/src/*.rs`: **`1,107` inputs (`336` failure/traceback cases), `0` differ**; `Deadline` stops both Interpreter and Native at `50 ms`; `Signal` (`SIGTERM`) stops both at `50 ms`.
- `native-lex run` (`5` reps on `crates/xsh-fs/src/*.rs`): Interpreter `3,754,437 µs` (`49,656 kB` peak) vs Native `150,760 µs` (`46,392 kB` peak) = **`24.90×` faster** (`3,754,437 / 150,760 = 24.903×`).

---

## 4. Representation & Ownership Breakthrough (Isomer v2 + Morphic + Marmoset)

Executed in [`lab/singularity/phase4_layout/`](../../lab/singularity/phase4_layout/) using a synthetic 32-byte `Val` (`const _: () = assert!(size_of::<Val>() == 32);`) and `CountingAlloc` global allocator:

### Part 1 — XLD Scale (`500k` Relocations + `250k` Symbols + `50k` Sections)
| Layout | Live Memory | vs `L0` | Heap Allocs | Build (ms) | Reloc Pass (ms) | vs `L0` Pass |
|---|---:|---:|---:|---:|---:|---:|
| `L0` (`RecordVec` + `SharedList`) | 293.60 MB | `1.00×` | 2,100,003 | 427.81 | 33.87 | `1.00×` |
| `L1` (`#1663` Struct-per-`Arc`) | 117.60 MB | `2.50×` | 1,300,003 | 167.66 | 24.26 | `1.40×` |
| `L2` (Isomer `PackListOfStruct` + `UnboxEnum`) | 70.40 MB | `4.17×` | **3** | 15.84 | 7.82 | `4.33×` |
| `L3` (Isomer `Pack` + `BoxColdFields`) | **46.40 MB** | **`6.33×`** | **3** | **11.13** | 5.72 | `5.92×` |
| `L4` (Columnar SoA) | **40.40 MB** | **`7.27×`** | 12 | 11.20 | **1.62** | **`20.91×`** |

**Hypothesis for `LAB-11`:** The toy layout study suggests an explanation for the `0.7%` RSS puzzle, not measured product attribution. Scalar dense lists alone touched <1% of XLD's retained heap; packing `Relocation` (`272 B → 40 B`), `Symbol` (`544 B → 88 B`), and `Section` (`432 B → 88 B`) eliminates **`6.33–7.27×`** of retained memory and **`700,000×`** of heap allocations.

### Part 2 — XTS Live 67-Field `Cursor` (`200k` Token Steps, `12.5%` Speculative Backtracks)
| Layout | Time (ms) | vs `C0` | Allocs | Alloc Traffic | Atomic RC Ops/Backtrack |
|---|---:|---:|---:|---:|---:|
| `C0` (`RecordVec` 67-field CoW) | 41.72 | `1.00×` | 50,039 | 68.00 MB | 37 + Vec copy |
| `C1` (Flat `#1663` 67-field struct, `464 B`) | 19.73 | `2.11×` | 0 | 0 MB | 37 |
| `C2` (Isomer `BoxColdFields`: `176 B` hot + `Arc<CursorCold>`) | **5.18** | **`8.05×`** (`3.81×` vs `C1`) | 1 | <0.01 MB | **1** (`37×` fewer!) |

### Part 3 — XTS Recursive AST (`200k` Nodes — Honest Negative Finding for Arena)
| Layout | Live Memory | vs `A0` | Allocs | Build (ms) | 10× Walk (ms) | vs `A0` Walk |
|---|---:|---:|---:|---:|---:|---:|
| `A0` (`Val::Tag` boxed) | 27.26 MB | `1.00×` | 524,286 | 28.17 | 156.16 | `1.00×` |
| `A1` (Native `Box<Enum>`) | **6.29 MB** | **`4.33×`** | 262,143 | 25.64 | **2.30** | **`67.90×`** |
| `A2` (`u32` Arena `Vec`) | 6.40 MB | `4.26×` | **2** | **18.78** | 12.48 | `12.51×` (**`5.43×` slower than `Box<Enum>`!**) |

**Conclusion (toy tree only):** Arena traversal was `5.43×` slower in this model. Bounds checks are a possible cause, not independently isolated. Do not generalize to whole XTS ASTs without a matched traversal and allocation workload.

### Mechanized Lean 4 Proof (`SPEC_PROVED` on Lean `v4.35.0`)
[`lab/singularity/proofs/LayoutAndBorrowLegality.lean`](../../lab/singularity/proofs/LayoutAndBorrowLegality.lean) was reported by the author to kernel-check with **zero `sorry`**, **zero `Lean.ofReduceBool`**, and only `[propext]` on `boxCold_faithful` (0 axioms on the other 7 theorems):
- `faithful_injective`, `compose_faithful`, `boxCold_faithful`, `packList_faithful` (Isomer v2 composable layout faithfulness).
- `move_sound_when_no_errdefer_read` & `move_sound_when_step_total` (legality preconditions in the one-slot model).
- `move_unsound_when_errdefer_reads` (**mechanized counterexample** proving Morphic's pure move rule is unsound in XSH when `errdefer` observes a moved local on `?` failure!).
- `borrow_sound_across_fallible_and_errdefer` (proves equality for the model's read-only borrow/clone traces (no alias mutation modeled), not whole runtime soundness).

---

## 5. Lane E — Compilation Economics & Partial-Shard Microfixture

### 5.1 Two Real $O(K^2)$ `rustc` MIR Drop-Elaboration Bombs Eliminated
Scaling `native-lex` to 565–591 real functions exposed two quadratic compile-time pathologies in generated Rust:
1. **`Image::new` struct-literal `?` field init:** `Ok(Self { constant0: rt.prepared(...)?, ..., constant289: ...? })` created `41,905+` unwind drop edges in one struct literal (`native-xts` timed out at **`>600 s`**). Switching to linear `Vec<V>::push` / `Vec<Requirement>::push` (`O(K)` drop flags) cut `native-xts` build time **`>16×` to `37.95 s`**!
2. **Dynamic `Expr::List` `vec![e0?, ..., e180?]`:** `xld/src/cli/table.xsh` built a 180-element list of fallible calls inside one `vec![...]` macro (`native-xld` timed out at **`>323 s`**). Switching dynamic `Expr::List` (`>4` items) to linear `Vec::with_capacity` + `push` cut `native-xld` build time **`>14×` to `23.09 s`**!

### 5.2 Standalone Build Economics & Break-Even Analysis
| Target | `package` (s) | `rustc+link` (s) | Total Build (s) | `compiled.rs` | Binary Size | Break-Even vs Cold | Break-Even vs Warm |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`native-xts`** (`565` funcs) | 11.21 | 37.95 | **49.16** | 996.0 KB | 115.55 MB | **`2` runs** | **`5` runs** |
| **`native-xld`** (`591` funcs) | 4.07 | 23.09 | **27.16** | 663.5 KB | 97.43 MB | **`4` runs** | **`73` runs** |

### 5.3 Seven-Scenario Partial-Shard Microfixture Matrix ([`phase4_inc/bench_inc.py`](../../lab/singularity/phase4_inc/bench_inc.py))
Sharded `277` real generated XTS functions into `16` `.rlib` crates + `xts_types.rlib` directly compiled via pinned `rustc` against prebuilt `libxsh.rlib` (`109.1 MB`):

| # | Scenario | Compile (ms) | Relink (ms) | Total (ms) | Arithmetic vs unrelated `37.95 s` full compile (not comparable speedup) | Key Architectural Finding |
|---|---|---:|---:|---:|---:|---|
| 1 | **Clean split (16 shards parallel)** | 28,053.6 | 434.8 | 28,488.4 | `1.33×` | Parallel 8-way `.rlib` build + `0.43 s` link! |
| 2 | **Unchanged no-op** | 1.27 | 0.0 | **1.27** | `29,882×` | In-process source hash check (`rebuilt=0`); no persisted cache admission. |
| 3a | **Edit one function (`-O2`)** | 2,043.6 | 438.2 | **2,481.8** | **`15.29×`** | Unlinked shard rebuilt + toy driver relink. |
| 3b | **Edit one function (`-O0` dev)** | 520.8 | 431.9 | **952.7** | **`39.83×`** | **Subsecond toy shard compile + two-shard link; edited code not linked.** |
| 4 | **Edit one module (shard #7, `-O2`)** | 1,819.7 | 424.7 | **2,244.4** | **`16.91×`** | Comment-only edit to an unlinked shard. |
| 5 | **Impl-only change (early cutoff)** | 1,745.1 | 443.4 | **2,188.5** | **`17.34×`** | **Rustc SVH discovery:** Direct `.rlib→.rlib` edges fail with `E0460` on impl-only edits; zero-`unsafe` trait/table indirection in `xts_types` achieves toy trait driver skips mod1 rebuild. |
| 6 | **Interface change (`Mod0Abi`)** | 7,952.1 | 456.7 | **8,408.8** | `4.51×` | `xts_types` + parallel `mod0 \|\| mod1` + relink; receipt says `abi_changed:false`, inconsistent with current harness. |
| 7 | **Stale-artifact refusal** | — | — | **Refused (`rc=3`)** | — | Tampered hard-coded `INTERFACE_HASH` rejected by toy driver; no stale cache replay. |

---

## 6. Lane F — OptiMuzz 3-Way Differential Validation ([`phase4_fuzz/run_optimuzz.py`](../../lab/singularity/phase4_fuzz/run_optimuzz.py))

Compiled `opti_suite.xsh` (`16 of 17` functions native; `eval_tree` cleanly refused as `Any as Int` rather than miscompiled!) and reported 31-case three-way agreement within the narrow comparison scope above across **(1) Ordinary Interpreter**, **(2) `XSH_INTERNAL_TEST_FORCE_FRAMES=1`**, and **(3) Standalone `native-opti`**:
- **Result:** **`31 / 31` cases PASSED (`0` mismatches)** covering:
  - `B1`: Self & mutual recursion depths `0..=500` crossing `MAX_NATIVE_STACK_DEPTH = 128` into transparent `call_interpreted` fallback (`frame_machine_depth <= 2` guard prevents `MAX_FRAME_MACHINE_DEPTH = 32` exhaustion!).
  - `B2`: `DenseList` native mutations (`Int` → `DenseOptInts` null promotion, `list_store`, `from_end`, `member`, `same`, negative/high OOB faults).
  - `B3`: `TagPayload` construction & recursive tree depth `140`.
  - `B4`: `LetRecord` & `ForRecord` flat/nested destructuring.
  - `B5`: All 9 `Int` bitwise methods + fault parity on shift `64`, shift `-1`, and negative `bit_and`.
  - `B6`: `i64::MAX + 1` overflow, div-by-zero, and recursive `Result` `?` failure propagation at depth `10` and `150`.
  - `B7`: `taken` record-handover aliasing snapshot preservation (snapshot untouched while callee mutates copy).
  - `B8`: `SIGTERM` sent after 80 ms without loop-entry handshake: Interpreter `rc=3`, `3.51 ms` stop latency vs Native `rc=3`, **`3.41 ms`** stop latency; `spin(500k)` `757.1 ms → 15.6 ms` (**`48.5×`** end-to-end).

---

## 7. Gated Self-Hosting Milestones (Separated from Full Compiler Self-Hosting)

| Milestone | Scope | Status (2026-12-26) | Gate / Blocker |
|---|---|---|---|
| **SH1** | Native XSH lexer (`dev/source_metrics.xsh::lex_scalars`) | **Reported GNU prototype (`24.90×`, `1,107` inputs `0` differ)** | Done on devbox; Linux musl/Crabc qualification owned by `xsh` captain. |
| **SH2** | Native XSH inventory/parser slice (`parse_repository`, XTS parser subset) | **In progress (`35.7%` XTS dynamic, `31.7%` XLD dynamic)** | Unlock `ValidatedType` unwrapping + typed enum field destructuring to reach `>85%` XTS/XLD dynamic coverage. |
| **SH3** | Reproducible native XSH frontend (lexer + parser + checker) compiled via **Rust + Forge** | **Gated on SH2 + `#1663` native records** | Explicitly labeled **Frontend Bootstrap** (still depends on Rust+Forge backend, NOT full self-hosting). |
| **SH4** | Stage-0 (Rust XSH) → Stage-1 (native XSH frontend) byte-identical IR equivalence | **Planned after SH3** | Requires identical `PreparedImage` digest parity. |
| **SH5–SH7** | Full self-hosted native backend / Stage-1 → Stage-2 reproducibility / DDC | **Parked** | Requires practical native coverage + subsecond incremental native builds (`SH1–SH4`) first. |

---

## 8. Sequenced Production Handoff (Zero Speculative Bloat)

1. **Historical production-window recommendation:** Land `#1677` → `#1657` → `#1697` in a serialized merge window.
2. **Tranche A (Independent bugfixes and compile economics):**
   - Port `DenseList` zero-alloc `R<'a>(Ref<'a>)` fix + `MethodArgs` fix (`runtime.rs:264,439`) to `xsh` master.
   - **Hold** embedded `ProofPolicy::Trust` sidecar; keep Full and require exact provenance plus stale/tamper negative controls.
   - Port the two $O(K^2)$ → $O(K)$ `rustc` MIR drop-elaboration fixes (`Image::new` Vec init + `Expr::List` Vec push) for `>14–16×` faster native compilation.
3. **Tranche B (Coverage + Unified Native Substrate — `LAB-12`):**
   - Land `TagPayload` + `TagFields`/`TagTest` + `LetRecord`/`ForRecord` + `Ty::Bytes` + `Int` bitwise methods + bounded recursion (`MAX_NATIVE_STACK_DEPTH=128`, `frame_machine_depth<=2`) + pure `call_interpreted` fallback.
   - Candidate next mechanisms toward the `>85%` target (not established sufficient): `ValidatedType` transparent unwrapping + typed enum payload field inference (eliminating `Any as Int` refusals) + `StmtMatch` + `Bytes` slicing/writing.
4. **Tranche C (Isomer + Morphic Native Representation):**
   - Merge `#1663` general native record structs, then add locally justified Isomer `BoxColdFields` (for large records like XTS's 67-field `Cursor` and XLD's `Relocation`/`Symbol`) and `PackListOfStruct` / `SoA` for read-dominant XLD tables, or borrow inference only after independently qualified real layout and effect-safety contracts (the proof is a model).
5. **Tranche D (Real incremental compiler qualification; microfixture only today):**
   - Emit per-module `.rlib` shards mediated by `xts_types` trait/table indirection (avoiding `rustc E0460` SVH cascades) with `-O0` dev / `-O2` verification profiles, exact body/provenance checks and actual full-workload linkage. No integration approval yet.

---

## 9. Artifacts & Reproducibility Index
- Unified native substrate patch (zero `unsafe`, against `xsh@cbfcff1791`): [`lab/singularity/patches-phase4/0001-phase4-unified-native-substrate.patch`](../../lab/singularity/patches-phase4/0001-phase4-unified-native-substrate.patch)
- Isomer + Morphic + Marmoset layout benchmark: [`lab/singularity/phase4_layout/`](../../lab/singularity/phase4_layout/)
- Kernel-checked Lean 4 formal model (`SPEC_PROVED`, Lean `v4.35.0`): [`lab/singularity/proofs/LayoutAndBorrowLegality.lean`](../../lab/singularity/proofs/LayoutAndBorrowLegality.lean)
- Lane E 7-scenario incremental build benchmark & JSON receipt: [`lab/singularity/phase4_inc/bench_inc.py`](../../lab/singularity/phase4_inc/bench_inc.py), [`results.json`](../../lab/singularity/phase4_inc/results.json)
- Lane F OptiMuzz 3-way differential validation harness & JSON receipt: [`lab/singularity/phase4_fuzz/run_optimuzz.py`](../../lab/singularity/phase4_fuzz/run_optimuzz.py), [`results.json`](../../lab/singularity/phase4_fuzz/results.json)
- Automated arithmetic & invariant receipt verifier: [`lab/singularity/phase4_verify/verify_receipts.py`](../../lab/singularity/phase4_verify/verify_receipts.py)
- Registered research task: [`docs/research/LAB-12-unified-native-substrate.md`](LAB-12-unified-native-substrate.md)
