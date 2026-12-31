# XSH Singularity — Native Startup Economics & Current XTS (`2a38f87`) Production Qualification

**Date:** 2026-12-29  
**Host / Profile Class:** 4-vCPU GNU Linux x86-64 devbox (`Linux 6.18.65`, `rustc 1.100.0`, Cargo `--locked --profile verification`)  
**Qualification Boundary:** All timings and binary sizes below are **GNU verification-profile devbox** measurements. They do **not** qualify shipping musl/Crabc static PIE artifacts; shipping qualification remains blocked on Dot's current revision-bound runtime kit (§3).

---

## 0. Grounding, Pinned Revisions & `#248` Reconciliation

| Repository / Tool | Pinned Revision / Version | Notes |
|---|---|---|
| `laputa-systems/xts` | `2a38f877116e6481f5c525f75a7c9a00d875db9a` | Includes PRs `#83`–`#87` (`check --json` numeric observer + checker rounds) |
| `laputa-systems/xsh` | `0a7fcdc96024a503284df6a764bdc32c0b067d33` | Includes `#1793` hybrid calls, `#1796` defaults/nested stores, `#1798`/`#1806`, `#1810` |
| `laputa-systems/stuff` | `2979593b82cc7280888c4ec5305a23d3bee3ba47` | Dashboard (`134 KiB` TS) + Catalog (`MiniSearch` web bundle) fixtures |
| `joshuarli/usr` | `ff0a4f49f9e034311eed4eb7e3ae725cce5cce78` | Fleet orchestration & commit conventions |
| `voxl` fixture | `11102c1` | Page/worker/worklet check projects + 4 web IIFE bundles |
| `tsc` / `bun` / `node` | `7.1.2` (`f76823e3...`) / `1.2.14` (`d8ba3e2f...`) / `v22.23.5` | Pinned matched incumbents (`provenance.json`) |
| Historical control | `joshuarli/lab#248` (`xts@3b56d5c8`, `xsh@93c3c830`) | Preserved; labels tightened in commit `21044326` (`--help` = wall-time floor, not isolated execution; ordinary profile admission != native CPU coverage) |

**Upstream unresolved-observer reconciliation:** On `xts@2a38f87`, all **6/6 core external check projects** now report **`unresolved: 0`** via native `xts check --json` (`receipts/census-2a38f87-batch-{stuff,rest}.json`). All 5 earlier Stuff Worker unresolved operations and both earlier Tinyspy unresolved operations from `#248` (`xts@3b56d5c8`) are closed upstream. (`tinyspy-check-clean` exits `1` with 4 real strict `TS7009` diagnostics and `unresolved: 0` identically across ordinary `xsh`, `native_default`, and `native_hybrid`.)

> **Small `xts` upstream observation:** `xts/dev/external/{stuff,mitt,tinyspy,voxl}-types.xsh` pin the `linux-x64` `tsc 7.1.2` binary SHA-256 as `0adaee78a80a...` (`darwin-arm64`: `e3da09cd5f0d...`), whereas the npm `@typescript/native-preview` `linux-x64` `tsc 7.1.2` binary staged on this devbox has SHA-256 `f76823e3c40a8aa7536129bb806afdc6d5c4ecde6d59cf5f275940ad5bc9176f`.

---

## 1. Primary Engineering Finding: Native Startup Latency, Image-Loading Economics & Embedded-Proof Donor

### 1.1 Build, Packaging & Artifact Economics (`xts@2a38f87` on `xsh@0a7fcdc9`)

| Build Target (`--profile verification`) | Functions Compiled | `compiled.rs` | `image` | `proof` | `sources` | `package` Wall | `cargo build` Wall | Unchanged Rebuild | Binary Size |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `native_default` (`0a7fcdc9`) | `677 / 1,804` (`37.53%`) | `1,077,053 B` | `43,572,878 B` | — | `2,127,565 B` | `65.86 s` | `45.77 s` | `0.30 s` | `203.69 MB` (`194.3 MiB`) |
| `native_hybrid` (`0a7fcdc9`) | `854 / 1,804` (`47.34%`, `257` boundary sites / `142` fns) | `1,525,493 B` | `43,572,878 B` | — | `2,127,565 B` | `56.82 s` | `64.80 s` | `0.33 s` | `205.03 MB` (`195.5 MiB`) |
| `native_hybrid_proof` (donor patch) | `854 / 1,804` (`47.34%`) | `1,525,493 B` | `43,572,878 B` | `1,410,696 B` (`3.2%` of image) | `2,127,565 B` | `51.66 s` | `59.33 s` | `0.29 s` | `209.38 MB` (`199.7 MiB`) |

*(Baseline `xsh` binary: `65.24 MB`; `native-lex` binary: `65.78 MB`. Full SHA-256 digests in `provenance.json`.)*

### 1.2 Direct In-Process Startup Phase Attribution (Setup vs. Execution — No `--help` Subtraction)

Using an opt-in instrumented build (`CountingAllocator`, `ClockId::ProcessCPUTime`, `/proc/self/status` `VmRSS`/`VmHWM`, and per-column `RawFullRows::take_image` hooks; receipts in `receipts/attr/startup-attr-*.json`), we separated setup from `entry_dispatch_run` directly in-process:

**Baseline `native_hybrid` (`--help`, `outer=1,515.31 ms`, `setup=1,456.54 ms`, `exec=25.97 ms`, `total_alloc=527.07 MB`, `peak_live=275.04 MB`, `VmHWM=316,544 KiB`):**

| Phase | Wall (ms) | Process CPU (ms) | Allocs | Alloc Bytes | Live Heap End | Peak Heap After | `VmHWM` After | Share of Setup |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `image_map_fault_in` | `5.19` | `4.78` | `0` | `0` | `8.7 KB` | `8.7 KB` | `50,896 KiB` | `0.4%` |
| `restore_sources` | `2.82` | `2.70` | `251` | `2.13 MB` | `2.14 MB` | `2.14 MB` | `53,660 KiB` | `0.2%` |
| `source_digests` | `1.21` | `1.21` | `33` | `3.2 KB` | `2.14 MB` | `2.14 MB` | `54,184 KiB` | `0.1%` |
| `image_blake3` | `25.16` | `22.81` | `0` | `0` | `2.14 MB` | `2.14 MB` | `54,192 KiB` | `1.7%` |
| `decode_image` (all `117` cols + spans + syms) | `135.75` | `134.69` | `57,806` | `95.37 MB` | `92.74 MB` | `93.16 MB` | `121,192 KiB` | `9.3%` |
| `verify_structure` | `13.51` | `13.51` | `1` | `32 B` | `92.74 MB` | `93.16 MB` | `121,348 KiB` | `0.9%` |
| **`verify_full_semantic` (`ProofPolicy::Full`)** | **`1,253.65`** | **`1,237.91`** | **`2,021,923`** | **`417.48 MB`** | `99.33 MB` | **`275.04 MB`** | **`312,200 KiB`** | **`86.1%`** |
| `preinitialize_tables` + `verify_script_driver` | `3.19` | `3.19` | `840` | `1.90 MB` | `100.42 MB` | `275.04 MB` | `313,648 KiB` | `0.2%` |
| `evaluator_setup` + `install_prepared_image` | `0.07` | `0.07` | `38` | `6.4 KB` | `100.42 MB` | `275.04 MB` | `314,036 KiB` | `0.0%` |
| `install_native` (`13.12 ms` / `9.59 MB` in boundaries) | `15.08` | `15.04` | `108,436` | `10.13 MB` | `101.55 MB` | `275.04 MB` | `314,940 KiB` | `1.0%` |
| **`entry_dispatch_run` (`--help` execution)** | **`25.97`** | **`25.63`** | `4` | `2.7 KB` | `99.41 MB` | `275.04 MB` | `316,544 KiB` | *(exec)* |

**Direct in-process `entry_dispatch_run` comparison (`receipts/attr/startup-attr-summary.json`):**

| Workload | `xsh_warm_prep` Setup / Exec | `native_default` Setup / Exec | `native_hybrid` Setup / Exec | Isolated Exec Speedup (`hybrid` vs `warm_prep`) |
|---|---:|---:|---:|---:|
| `--help` | `219.5 ms` / `23.4 ms` | `1,470.2 ms` / `38.3 ms` | `1,456.5 ms` / `26.0 ms` | `0.90×` |
| `mitt-check` | `227.6 ms` / `1,462.1 ms` | `1,466.2 ms` / `1,072.4 ms` | `1,437.3 ms` / `1,123.7 ms` | **`1.30×`** |
| `voxl-bundle-client` | `222.0 ms` / `4,904.5 ms` | `1,568.7 ms` / `3,190.4 ms` | `1,536.6 ms` / `2,997.4 ms` | **`1.64×`** |
| `stuff-check` | `224.2 ms` / `51,511.7 ms` | `1,552.7 ms` / `28,414.4 ms` | `1,526.0 ms` / `27,126.4 ms` | **`1.90×`** |

**Root cause proven:** `experiments/native-lex/start.rs` unconditionally passed `ProofPolicy::Full` to `PreparedImage::load`, paying **`1,253.7 ms` (86.1% of setup)**, **`417.5 MB` (`2.02M` allocations)**, and **`+190.9 MiB` transient `VmHWM` (`121.3 → 312.2 MiB`)** on every invocation even though the image is compiled into the binary's own `.rodata`!

### 1.3 Column-Level `decode_image` Attribution (Quantifying `XSH-739` on XTS)

Across all `117` wire columns in `decode_raw_full_rows` (`39,693,871 B` wire, `108.17 ms` wall, `+86,820,546 B` retained live heap):

| Wire Column | Wire Bytes | Wire Share | Decode Wall (ms) | Decode Share | Retained Live Heap |
|---|---:|---:|---:|---:|---:|
| `scheme_schema_expectations` | `23,453,254 B` | **`59.1%`** | `62.69 ms` | **`58.0%`** | **`+64,870,144 B`** |
| `scheme_schema_children` | `6,043,204 B` | **`15.2%`** | `17.13 ms` | **`15.8%`** | `+6,043,200 B` |
| `schema_identities` | `255,416 B` | `0.6%` | `6.54 ms` | `6.0%` | `+4,163,280 B` |
| `scheme_schema_instances` | `1,193,896 B` | `3.0%` | `2.13 ms` | `2.0%` | `+1,193,892 B` |
| **Subtotal (`scheme_schema_*` + `schema_identities`)** | **`30,945,770 B`** | **`78.0%`** | **`88.49 ms`** | **`81.8%`** | **`+76,270,516 B` (`87.8%`)** |
| All other `113` columns combined (`extra`, `blocks`, `data`, `runtime_ops`, etc.) | `8,748,101 B` | `22.0%` | `19.68 ms` | `18.2%` | `+10,550,030 B` (`12.2%`) |

**Takeaway for `XSH-739` (owned by XSH captain):** Once `verify_full_semantic` is eliminated via our embedded-proof donor below, `scheme_schema_*` + `schema_identities` represent **~36% of total residual native startup wall time (`~88.5 ms / 245 ms`)**, **~55% of total native startup RSS (`~76 MB / 138 MiB`)**, and **71% of the `43.6 MB` embedded image**. We do not duplicate `XSH-739`; this attribution directly quantifies its payoff on XTS for both trusted warm-prepared `xsh` and native executables.

### 1.4 Disjoint Embedded-Proof Startup Donor (`patches/0001-perf-native-lex-embed-verified-XSH-483-proof-for-nat.patch`)

**Prospective acceptance thresholds (fixed prior to measurement):**
1. `--help` wall median `< 300 ms` (at or below freshly measured trusted warm-prepared `xsh`).
2. Peak startup RSS reduction `≥ 40%` vs baseline `native_hybrid`.
3. Zero weakened load-time checks: `verify_structure`, `ProofBounds::check` + DAG acyclicity, `blake3(image)`, `source_digests`, `verify_program_boundaries`, `XSH_PREPARED_CACHE_VERIFY=full`, and `XSH_PREPARED_CACHE_ORACLE=1` remain active; 1-bit tampered `proof` or 1-bit tampered `image` must fail closed at load time (`exit 2`, empty stdout).

**Implementation (3 files in `experiments/native-lex/{start.rs,main.rs,program.rs}`, ~40 production LOC + load-time tampering unit test; zero edits to `FullVerifier`, `prepared_cache`, or `program_image`):**
- `native_program::package()` derives and round-trip-verifies (`oracle: true`) an `XSHPRF01` proof bound to `(xsh-native-embedded:<version_line>, blake3(image))` and emits `proof` (`1.35 MiB`).
- `Embedded::prepare()` loads via `ProofPolicy::Trust` (respecting `XSH_PREPARED_CACHE_VERIFY` and `XSH_PREPARED_CACHE_ORACLE` with the exact semantics of `src/prepared_cache.rs:113-117`) and **requires `ImageProof::Trusted`** (fail-closed `exit 2` on any mismatch or tampering).

**Safety Controls (`receipts/embedded-proof-safety-controls.json`):**
- Valid probe binary: `exit 0`, stdout `"42\n"`.
- `XSH_PREPARED_CACHE_ORACLE=1` on `xts-native-2a38f87-hybrid-proof --help`: **PASS** (`exit 0`, full verifier proof bit-identical to embedded proof).
- `XSH_PREPARED_CACHE_VERIFY=full` on `xts-native-2a38f87-hybrid-proof --help`: **PASS** (`exit 0`, `1,416.8 ms`).
- 1-bit flip in embedded `proof`: **REFUSED at load time** (`exit 2`, empty stdout, stderr: `"its embedded proof does not verify"`).
- 1-bit flip in embedded `image`: **REFUSED at load time** (`exit 2`, empty stdout, stderr: `"its embedded proof does not verify"`).

**Measured Outcome on `--help` (`receipts/ab-2a38f87-batch-a.json`, 3-round quiet alternating A/B):**
- **`244.89 ms` wall** (`137,880 KiB` peak RSS) vs **`1,419.97 ms`** (`316,096 KiB`) baseline `native_hybrid` = **`5.80×` faster startup, `-56.4%` peak RSS**, beating trusted warm-prepared `xsh` (`256.04 ms`, `1.05×` faster) and clearing the `< 300 ms` threshold (`A/A ratio = 0.952`).

---

## 2. Current `xts@2a38f87` Production Qualification (Default, Hybrid & Hybrid+Proof)

### 2.1 Functional Parity & Named Native Dispatch (12/12 Real Workloads)

- **12/12 byte-identical parity** (`exit_code`, `stdout_sha256`, `stderr_sha256`, emitted JS bytes, and `unresolved: 0` on all 6 check projects) across `ordinary xsh@0a7fcdc9`, `native_default`, and `native_hybrid` (`receipts/parity-2a38f87-default-hybrid-batch-{stuff,rest}.json`).
- **Named native dispatch verified (`receipts/dispatch-2a38f87-{default,hybrid}-batch-{stuff,rest}.txt`):**
  - `stuff-check-clean`: `269` unique named native functions dispatched (`default`), `347` (`hybrid`).
  - `batch-rest` (9 workloads): `354` (`default`), `443` (`hybrid`).
  - **Boundary stats (`XSH_NATIVE_BOUNDARY_STATS=1`) on `stuff-check-clean` (`hybrid`):** `704,067` native boundary calls, `18.24 s` inclusive boundary time, of which **`17.00 s` (`93.2%`) was spent inside `45,811` interpreted callbacks** (pure bridge overhead is not the dominant bottleneck; uncompiled recursive parser/checker bodies are).

### 2.2 Quiet Alternating A/B Matrix & Matched Native-Incumbent References

All `interp_warm_prep` runs verified `lookup=hit, store=none, proof=trusted` on the third warm-up before timed rounds (`receipts/ab-2a38f87-batch-{a,b-stuff,b-tinyspy}.json`, `receipts/incumbent-references.json`). Any arm with `wall_spread_pct > 20%` is explicitly flagged `[NOISY]` and treated as directional rather than clean-gate evidence:

| Workload | `interp_warm_prep` (`proof=trusted`) | `native_default` (`677/1804`) | `native_hybrid` (`854/1804`) | **`native_hybrid_proof`** (donor) | `proof` vs `warm_prep` | `proof` vs `hybrid` | `proof` Peak RSS (vs `hybrid`) | Matched Incumbent (`tsc`/`bun`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `help` | `256.0 ms` (`9.8%`) | `1,566.8 ms` (`16.2%`) | `1,420.0 ms` (`4.0%`) | **`244.9 ms`** (`20.0%`, A/A `0.952`) | **`1.05×`** | **`5.80×`** | `134.6 MiB` (`-56.4%`) | — |
| `mitt-check-clean` | `1,620.7 ms` (`3.5%`) | `2,377.7 ms` (`3.0%`) | `2,400.3 ms` (`3.6%`) | **`1,182.9 ms`** (`2.3%`, A/A `1.005`) | **`1.37×`** *(flips loss→win!)* | **`2.03×`** | `151.6 MiB` (`-51.2%`) | — |
| `voxl-bundle-client` | `4,740.9 ms` (`2.8%`) | `4,159.4 ms` (`2.7%`) | `4,023.8 ms` (`13.2%`) | `2,901.6 ms` `[NOISY 42.8%]` (A/A `1.032`) | `1.63×*` | `1.39×*` | `142.8 MiB` (`-54.0%`) | `bun 1.2.14`: `17.1 ms` (`41.1 MiB`) |
| `stuff-catalog-bundle` | `7,285.2 ms` (`6.5%`) | `3,980.6 ms` (`3.3%`) | `4,033.4 ms` (`4.8%`) | **`2,679.6 ms`** (`3.7%`, A/A `1.015`) | **`2.72×`** *(clears ≥2×!)* | **`1.51×`** | `143.4 MiB` (`-53.9%`) | `bun 1.2.14`: `21.7 ms` (`111.4 MiB`) |
| `stuff-worker-transpile` | `8,004.0 ms` (`1.3%`) | `5,500.7 ms` (`6.9%`) | `5,276.7 ms` (`3.9%`) | `4,132.8 ms` (`4.2%`; A/A `[NOISY 29.7%]`) | `1.94×*` | `1.28×*` | `144.7 MiB` (`-53.2%`) | — |
| `stuff-dashboard-transpile` (`134 KiB`) | `13,219.2 ms` (`19.2%`) | `7,479.1 ms` (`4.8%`) | `7,487.5 ms` (`8.5%`) | `6,261.3 ms` `[NOISY 30.1%]` (A/A `1.007`) | `2.11×*` | `1.20×*` | `146.6 MiB` (`-52.5%`) | — |
| `tinyspy-check-clean` *(cold: `31,432.7 ms`, `1.45 GiB`)* | `14,377.2 ms` (`4.6%`) | `9,796.2 ms` (`8.2%`) | `9,616.2 ms` (`19.1%`) | `8,520.1 ms` `[NOISY 26.0%]` (`3.69×` vs cold) | `1.69×*` | `1.13×*` | `155.2 MiB` (`-50.0%`) | — |
| `stuff-check-clean` | `48,979.2 ms` (`7.1%`) | `25,565.0 ms` (`2.8%`) | `25,628.3 ms` (`2.0%`) | **`25,469.4 ms`** (`9.0%`) | **`1.92×`** | `1.01×` | `159.9 MiB` (`-48.6%`) | `tsc 7.1.2`: `148.1 ms` wall / `336.8 ms` CPU (`44.7 MiB`) |

**Key A/B conclusions:**
1. **`native_hybrid_proof` beats trusted warm-prepared `xsh` on ALL 8/8 workloads** (including flipping small `mitt-check-clean` from a `0.68×` loss into a clean `1.37×` win!) and cuts peak RSS by **`-48.6%` to `-56.4%`** on every workload.
2. **Honest incumbent gap:** Even after eliminating startup overhead, `native_hybrid_proof` on `stuff-check-clean` (`25.47 s` wall / `24.93 s` CPU) remains **`172×` slower in wall time (`74×` CPU) than `tsc 7.1.2` (`148.1 ms` wall / `336.8 ms` CPU)**, and `stuff-catalog-bundle` (`2.68 s`) remains **`123×` slower than `bun 1.2.14` (`21.7 ms`)**. Closing that gap requires unlocking the remaining `~59%` of uncompiled hot functions below + representation/runtime optimizations.

### 2.3 Profile-Weighted Admission & Ranked Captain Blocker Queue (`xts@2a38f87`)

> **Metric Label Caveat:** Computed from `xsht profile --json` (`xsht-profile/1`) on `xts@2a38f87`. This measures **ordinary interpreter elapsed exclusive time**, **NOT native CPU coverage** (which awaits XSH owner's `XSH-738` unified profiler). Cross-checked against official `native-lex coverage --json` (`xsh-native-coverage/1`) with **`0.000%` discrepancy and `0` unmatched sites** across all three workloads (`receipts/coverage/coverage-2a38f87-default-vs-hybrid.json`).

| Workload | Default Admission (`677/1,804`) | Hybrid Admission (`854/1,804`) | Hybrid Delta (`+177` fns) | #1 Uncovered Hotspot |
|---|---:|---:|---:|---|
| `stuff-check-clean` | `40.82%` | `41.19%` | `+0.37pp` | `parser/parser.xsh.expression` (`13.10%`, `7,012` calls) |
| `voxl-bundle-client` | `37.74%` | `38.07%` | `+0.33pp` | `parser/parser.xsh.expression` (`23.05%`, `3,286` calls) |
| `stuff-dashboard-transpile` | `39.98%` | `40.13%` | `+0.15pp` | `parser/parser.xsh.expression` (`25.74%`, `6,662` calls) |

**Why `--hybrid` (`+177` fns) only moved wall time `0.99×–1.04×`:** Those 177 newly admitted functions account for just **`0.15–0.37%`** of profiled exclusive time, while the hot parser/checker/emitter functions remain blocked by their own local constructs.

**Ranked 5-Construct Captain Blocker Queue (Hybrid Greedy Unlock Ladder — SAME 5 constructs cross `92.5%–96.4%` on ALL 3 workloads):**

| Rank | Construct | `stuff-check-clean` Unlock | `voxl-bundle-client` Unlock | `stuff-dashboard-transpile` Unlock | Key Hotspots Unlocked |
|---:|---|---:|---:|---:|---|
| 1 | `a condition with a pattern` (`if let`) | `+15.29pp` (`426` fns → `56.48%`) | `+6.47pp` (`426` fns → `44.54%`) | `+6.39pp` (`426` fns → `46.52%`) | `checker.heads_in_type` (`2.64%`), `checker.entry_expression` (`2.28%`), `parser.variable_statement` |
| 2 | `ExprSelfCall` | `+8.87pp` (`63` fns → `65.35%`) | `+12.82pp` (`63` fns → `57.35%`) | `+12.12pp` (`63` fns → `58.64%`) | `environment_codec.decode_type` (`3.87%`, `84.8k` calls), `parser.function_statement` (`5.7%`), `emit/printer.expression_code` |
| 3 | `recursion` (mutual) | `+8.52pp` (`145` fns → `73.87%`) | `+5.76pp` (`145` fns → `63.12%`) | `+5.39pp` (`145` fns → `64.03%`) | `parser.argument_list` (`2.56%`), mutual checker/parser cycles |
| 4 | `a record target in a let` (`let {a, b} = ...`) | `+15.27pp` (`11` fns → `93.16%`*) | `+2.56pp` (`8` fns → `65.68%`) | `+2.37pp` (`8` fns → `66.40%`) | **`parser.expression` (`13.1%–25.7%`!)** + checker core |
| 5 | `ExprListBuild` | `+4.02pp` (`40` fns → `77.89%`*) | `+26.83pp` (`43` fns → `92.51%`) | `+29.95pp` (`43` fns → `96.35%`) | `parser.function_block`, AST/emitter list builders |
| **Total (5 constructs)** | **Combined (hypothesis — requires translator implementation & native CPU re-measurement)** | **`93.16%`** (`+51.97pp`) | **`92.51%`** (`+54.44pp`) | **`96.35%`** (`+56.22pp`) | — |

*\*On `stuff-check-clean`, the greedy step order places `ExprListBuild` (`+4.02pp → 77.89%`) right before `a record target in a let` (`+15.27pp → 93.16%`); both are required together to unlock `parser.expression` + `function_block`.*

### 2.4 Environment Cache Qualification (`format_version = 8` on `xts@2a38f87`)

> **Format-version discovery:** Live inspection of `xts@2a38f87` (`src/checker/environment_cache.xsh:16`) revealed that upstream bumped `XTS_ENV_CACHE` from `format_version = 7` to **`format_version = 8`** (never reusing old v7 receipts). Both `XSH_PREPARED_CACHE` and `XTS_ENV_CACHE` were kept strictly separated (`receipts/cache-v8-2a38f87-native-hybrid-proof.json`, `receipts/cache-v8-2a38f87-cross-engine-parity.json`).

| Engine (`xts@2a38f87`, `check --json` on Stuff clean) | Disabled | Cold Miss (writes v8) | Warm Hit (untouched v8) | Warm vs Cold | v8 Artifacts (`format = 8`) |
|---|---:|---:|---:|---:|---|
| `native_hybrid_proof` (`10/10` checks PASS) | `71,608.9 ms` | `73,233.9 ms` | **`24,238.8 ms`** | **`3.02×`** (`2.95×` vs disabled) | `stdlib-env-13e2254a...json` (`269,713 B`, `f283736d...`) + `stdlib-types-13e2254a...json` (`2,106,007 B`, `2c6076b1...`) |
| `ordinary xsh@0a7fcdc9` (separate warmed `XSH_PREPARED_CACHE`) | — | `183,722.0 ms` | `53,287.0 ms` | `3.45×` | **Byte-identical** v8 artifacts (`f283736d...`, `2c6076b1...`) + byte-identical stdout! |

All 10/10 qualification checks passed on `native_hybrid_proof`:
- **Warm-hit immutability:** Both `stdlib-env` and `stdlib-types` keep identical `sha256` and `mtime_ns` on warm hit.
- **Source-edit parity under warm cache:** Both `entry.ts` and `src/coordinator.ts` `TS2322` controls exit `1` with byte-identical JSON output warm vs disabled.
- **Declaration-change invalidation:** Mutating `Math.floor(x: number): number` → `string` in `lib.es5.d.ts` creates new `format = 8` key `bbdb516c2620...` (`stdlib-env` + `stdlib-types`) and flips the probe from `exit 0` to `exit 1` (`TS2322`).
- **Cross-engine parity:** `native_hybrid_proof` runs `2.51×` faster than `ordinary xsh` on cold cache population (`73.2 s` vs `183.7 s`) and `2.20×` faster on warm hit (`24.2 s` vs `53.3 s`), emitting byte-identical v8 cache files.

---

## 3. Shipping Native XTS & Runtime-Kit Graduation (Blocked — Explicitly Separated)

- **Status:** **BLOCKED** awaiting Dot's current revision-bound musl/Crabc prebuilt runtime kit (`xsh@0a7fcdc9+`).
- **What is ready the instant the kit lands:** `xts_census_and_parity.py`, `xts_startup_and_ab.py`, `xts_downstream_oracles.py`, and `xts_cache_v7_qual.py` are self-contained and revision-agnostic; once the offline consumer kit is supplied, we will verify offline build (no source checkout / Cargo registry / network), artifact digest & target identity, refusal controls, actual named native dispatch, and the full shipping musl/Crabc x86-64 / aarch64 matrix separately from this GNU verification-profile receipt set.

---

## 4. Milestone C — Downstream Product Closure (`receipts/milestone-c-downstream-oracles.json`)

Executed on `xts-native-2a38f87-hybrid` (`all_passed: true`) with live Node `v22.23.5` / `bun 1.2.14` oracles and deliberate negative controls:

| Downstream Product | Workload | Oracle Check | Negative Control | Result |
|---|---|---|---|---|
| **Stuff Dashboard** | 6 TS files (`133.9 KiB` source: `app`, `atlas`, `lines`, `search`, `stack`, `weight`) | `xts transpile --script` emits valid JS (`99.0 KiB` vs `131.9 KiB` committed `tsrs` JS), 6/6 pass Node syntax check | Corrupted JS syntax rejected | **PASS** |
| **Stuff Catalog (`MiniSearch`)** | `crates/stuff-catalog/web/entry.ts` IIFE bundle (`37.1 KiB` vs `bun` `45.7 KiB`) | Executed live DOM search queries (`"ser"` → `["serde","serde_json"]`, `"rustix"` → `["rustix"]`, `"zzzznope"` → `[]`) under Node vs `bun 1.2.14` bundle — **identical behavior** | Mutating `prefix: true → false` flips `"ser"` search output and is caught by oracle | **PASS** |
| **Stuff Worker (ESM)** | 7 TS modules (`entry.ts` + `src/*.ts`) with `--rewriteRelativeImportExtensions` | 7/7 pass Node `--input-type=module --check` (`70.6 KiB` emitted ESM) | Corrupted ESM syntax rejected | **PASS** |
| **Voxl Web + Source Maps** | 4 IIFE bundles (`client`, `worker`, `audio`, `mic`) + `xts emit` VLQ v3 `.js.map` | 4/4 syntax-valid vs `bun 1.2.14`; VLQ v3 decoder verifies exact line mappings (`function add` → L0, `const answer` → L3) | Shifted-line corrupted `.js.map` rejected (`out-of-range source line 10`) | **PASS** |

*Production builds (`tsrs` / `esbuild`) remain untouched pending separate rollout authorization.*

---

## 5. Retained Memory & Portable Preparation Boundary (§5)

1. **Quantified Retained Memory Elimination (Shipped in Donor Patch):** Direct phase attribution separated two distinct memory layers in native startup:
   - **Transient peak spike (`+182.3 MB` heap, `+190.9 MiB` `VmHWM`):** Caused entirely by `verify_full_semantic` (`92.7 → 275.0 MB` peak live heap, `121.3 → 312.2 MiB` `VmHWM`). **Eliminated by our embedded-proof donor**, cutting actual process peak RSS by **`-48.6%` to `-56.4%`** across all 8 workloads.
   - **Residual retained live heap (`92.7 MB` after `decode_image`):** `76.27 MB` (**87.8%**) lives in `scheme_schema_expectations` (`64.87 MB`), `scheme_schema_children` (`6.04 MB`), `schema_identities` (`4.16 MB`), and `scheme_schema_instances` (`1.19 MB`). This directly hands the XSH owner exact XTS numbers for **`XSH-739`** (skipping/compacting unused scheme schemas on hit/embedded-proof loads) without duplicating their work.
2. **Portable Cross-Worktree Preparation (`LAB-28`/`36`/`41`):** Not re-implemented here so we avoid colliding with `XSH-739` and prepared-unit ownership. Native embedded-proof binaries already sidestep the `LAB-28` worktree-cache miss penalty (`~6.9 s` on XTS) completely because the verified image and proof are self-contained inside the executable.

---

## 6. Explicit Dispositions & Highest-Value Next Experiments

| Workstream | Disposition | Rationale |
|---|---|---|
| Embedded `XSH-483` proof donor (`patches/0001-...patch`) | **ADVANCE** (owner review on `laputa-systems/xsh`) | ~40 prod LOC, `5.80×` startup speedup (`1,420 → 245 ms`), `-49% to -56%` peak RSS, beats trusted warm-prep on all 8 workloads, all load-time tampering controls PASS. |
| `xts@2a38f87` 5-construct blocker queue (`if let`, `ExprSelfCall`, `recursion`, `let {record}`, `ExprListBuild`) | **HANDOFF** to XSH translator captain | Cross-checked (`0.000%` diff) greedy unlock reaches `92.5%–96.4%` ordinary profiled share across checker, bundler, and transpiler; `parser.expression` alone is `13.1%–25.7%`. |
| `scheme_schema_*` retention data (`76.3 MB` / `88.5 ms`) | **HANDOFF** to XSH `XSH-739` owner | Independently quantifies the exact remaining `~90 ms` / `~76 MiB` win on both warm-prep and native-proof XTS. |
| Shipping musl/Crabc offline runtime-kit qualification | **HOLD (BLOCKED)** | Awaiting Dot's current revision-bound runtime kit. |
| Milestone C Stuff/Voxl production switchover (`tsrs`/`esbuild`) | **HOLD** | Functional/runtime/source-map oracles pass; rollout requires shipping-kit qualification + explicit owner authorization. |
| Duplicate translator / runtime kit / profiler | **REJECT** | Preserves single-owner boundaries (`XSH-738`, `XSH-739`, Dot runtime kit). |

**Highest-value next experiments once upstream changes land:**
1. Re-run `xts_startup_and_ab.py` + `xts_cache_v7_qual.py` on Dot's shipping musl/Crabc runtime kit (x86-64 & aarch64) with `0001-...patch` + `XSH-739` landed (projected native `--help` `< 150 ms` and `< 70 MiB` RSS!).
2. Re-measure XTS coverage with `XSH-738` true native CPU attribution once `if let` + `ExprSelfCall` + `let {record}` unlock `parser.expression` and `environment_codec.decode_type`.
3. Add a dedicated Stuff Dashboard runtime-behavior harness (exercising `xts/dev/external/stuff-dashboard/harness.mjs`) alongside our existing Stuff Catalog live DOM oracle.
