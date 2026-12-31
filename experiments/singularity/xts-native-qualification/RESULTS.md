# Native XTS Real-Product Qualification (Milestones A & B)

Date: 2026-12-29 (UTC)
Campaign: XSH Singularity — consumer-side native XTS qualification (`laputa-systems/xts` + `laputa-systems/xsh`)
Status: **Historical control baseline** (`xts@3b56d5c8`, `xsh@93c3c830`); superseded for live engineering by `xts#83+` (`2a38f87`) and `xsh@0a7fcdc9+`.
Claimant: `agent:170610e221a91957:a513dc70eebe51f7`

## 1. Exact Pins & Qualification Environment

| Component | Pin / Artifact | SHA-256 / Notes |
| --- | --- | --- |
| `laputa-systems/xts` | `3b56d5c8b70bda657be2e2af2ca005edd715d965` (`main`) | Unmodified for all native builds & baselines |
| `laputa-systems/xts` observer patch | Local branch `feat/native-xts-qualification` (`58ba4e5`) | Exported in `patches/0001-feat-checker-add-typed-unresolved-observer-and-check.patch` |
| `laputa-systems/xsh` | `93c3c8301446b4137618ece5aa8d296d49145a2a` (`master`) | `--locked --profile verification -p xsh --features native-lex` |
| `xts` pinned ordinary `xsh` / `xsht` | `aeff83c035399a6307d40ce36be9f29fb9f8ff1a` (`x86_64-unknown-linux-musl`) | `xsh`: `15d58b7e...9acbc`; `xsht`: `860d94a3...d9a7` |
| `tsc` oracle | Microsoft TypeScript `7.1.2` (`linux-x64`) | Tarball `aebf2043...8e866`; binary `f76823e3...76f` |
| `bun` reference | Bun `1.2.14` (`linux-x64`) | `receipts/provenance.json` |
| `voxl` fixture | `11102c1988737199b3320958dabb30046d66a815` | Detached worktree; page / worker / worklet + IIFE bundles |
| Stdlib closures | ES2022/DOM/DOM.Iterable (59 files), ESNext (100), WebWorker (58) | Digests recorded in `receipts/provenance.json` |

> **Profile & host caveat:** This cloud devbox runs Linux x86-64 (4 vCPU Xeon with `avx2`/`bmi2`, without `adx`). The pinned `aeff83c0` ordinary `xsh`/`xsht` tools are official `x86_64-unknown-linux-musl` release binaries, whereas the `xsh@93c3c830` interpreter and `xts-native-unmodified` executable were built locally with `--profile verification` on GNU Linux. All native timing comparisons use **matched** `xsh@93c3c830` verification-profile arms (`interp_cold`, `interp_warm_prep`, `native`); these measurements qualify product behavior and expose architectural bottlenecks, and are **not** shipping musl/Crabc release-product numbers.

---

## 2. Milestone A — Unresolved-Semantics Observer Audit & Fix

### Live Discrepancy Confirmed on `xts@3b56d5c8`
- `docs/roadmap.md:77` and `dev/external/README.md:178` (from `9d6afea`) claimed external type-check gates enforced `unresolved == 0` via `xts check --json` and a typed `UnresolvedOp` observer.
- Live inspection of `xts@3b56d5c8` confirmed that `UnresolvedOp`, `xts check --json`, and external `unresolved == 0` checks were **absent** from `src/` and `dev/external/`.
- Additionally, all six `dev/external/{mitt,mitt-types,stuff-types,tinyspy,tinyspy-types,voxl-types}.xsh` harnesses omitted the official `linux-x64` `tsc 7.1.2` binary digest (`f76823e3...`), listing only `darwin-arm64` and `linux-arm64`.

### Narrowly Scoped Implementation (`patches/0001-...patch`, commit `58ba4e5`)
- Added `model.UnresolvedOp` (`file`, `span`, `kind`, `detail`) and internal `Category.Unresolved` (stripped before public diagnostics / directive handling).
- Added `checker.check_observed()` recording silent `any` fallbacks (`member-unknown-global-type`, `value-unknown-global`, `opaque-object-literal`) and wired it through `program.ResultSet`.
- Implemented `xts check --json PROJECT` returning `{"diagnostics": [...], "unresolved": N, "unresolved_ops": [...]}` while preserving default text output and exit codes.
- Updated `dev/external/*-types.xsh` to require valid `check --json` output with `unresolved == 0` (missing/malformed observer output fails qualification) and added the official `linux-x64` `tsc 7.1.2` SHA-256 across all six external harnesses.
- Verified on pinned `aeff83c0`: `xsht check src dev tests bench` (all 130 files, exit 0), `xsht lint` (0 errors, 0 new warnings), `dev/smoke.xsh` (exit 0), `tests/unresolved_observer.xsh` (`ok`), `tests/environment_cache.xsh` (`passed`).

### Real-Consumer Unresolved-Ops Census (`receipts/unresolved-ops-census.json`)

| Project | Exit | Diagnostics | Unresolved Ops | Breakdown |
| --- | ---: | ---: | ---: | --- |
| `mitt-clean` | 0 | 0 | **0** | `mitt-types.xsh` passes `verdict: qualified` across all 4 cases (`clean`, `blanked`, `unused-marker`, `single-marker-removed`) |
| `voxl-page-clean` | 0 | 0 | **0** | Clean |
| `voxl-worker-clean` | 0 | 0 | **0** | Clean |
| `voxl-worklet-clean` | 0 | 0 | **0** | Clean |
| `stuff-worker-clean` | 0 | 0 | **5** | All 5 are `member-unknown-global-type` on stdlib generic type aliases (`IteratorResult.value` at `main.ts:327:13`, `ReadableStreamReadResult.{done,value}` at `main.ts:427–429`); `entry_member` does not yet expand stdlib aliases via `environment_cache.alias_named`. `tsc 7.1.2` oracle matched `clean` (`0`), `entry-control` (`TS2322` `1179:14`), `module-control` (`TS2322` `416:14`), and `--tamper` rejected (`exit 1`). |
| `tinyspy-clean` | 0 | 0 | **2** | Both `opaque-object-literal` (`computed property key` at `main.ts:656:9` and `668:9`). |

This directly validates the Milestone A rule ("missing or unsupported observer output is not zero"): exposing the real observer immediately surfaced 7 hidden `any` fallbacks across Stuff Worker and Tinyspy while confirming 0 across Mitt and all three Voxl projects.

---

## 3. Milestone A — Cache v7 (`XTS_ENV_CACHE`, Format Version 7) Qualification

Executed `xts_cache_v7_qual.py` on Stuff Worker (19 pinned files + 59-file ES2022/DOM/DOM.Iterable closure) for **both** pinned ordinary `xsh@aeff83c0` (`receipts/cache-v7-ordinary-aeff83c0.json`) and compiled `xts-native-unmodified` (`receipts/cache-v7-native-unmodified.json`).

- **All 10/10 qualification checks passed on both engines**, including:
  - Disabled, actual cold miss (`format: 7`), and actual warm hit produce byte-identical outputs (`exit 0`).
  - Both `stdlib-env-0d751a69...json` (`266,929 B`) and `stdlib-types-0d751a69...json` (`2,106,007 B`) are untouched (`sha256` + `mtime_ns`) on warm hit.
  - Warm cache preserves exact parity on meaningful source mutations (`stuff-entry-control`, `stuff-coord-control`, both `TS2322`, `exit 1`).
  - Mutating `lib.es5.d.ts` (`Math.floor(x: number): number;` -> `string;`) generates a brand-new v7 key (`16648046...` vs `0d751a69...`) and flips the module probe from clean (`exit 0`) to `TS2322` (`exit 1`).
  - **Cross-engine artifact identity:** Both ordinary `aeff83c0` and compiled native `xsh@93c3c830` emitted **byte-for-byte identical** v7 cache JSON artifacts on both clean (`0d751a69...`) and mutated (`16648046...`) closures.

| Arm (Stuff Worker 59-file closure) | Ordinary `aeff83c0` (musl) | Native `xsh@93c3c830` (verif) | Parity |
| --- | ---: | ---: | --- |
| `stuff_clean_disabled` | 73,862 ms | 48,570 ms | `True` |
| `stuff_clean_cold_miss` | 75,041 ms | 45,960 ms | `True` |
| `stuff_clean_warm_hit` | 31,454 ms (`2.35×` vs disabled) | 13,688 ms (`3.55×` vs disabled) | `True` |
| `stuff_entry_control_warm` (`TS2322`) | 32,726 ms | 13,555 ms | `True` |
| `stuff_coord_control_warm` (`TS2322`) | 31,447 ms | 14,114 ms | `True` |
| `decl_probe_before_edit_warm` (`exit 0`) | 14,476 ms | 1,942 ms | `True` |
| `decl_probe_after_lib_edit_miss` (`TS2322`) | 52,861 ms | 35,596 ms | `True` |

---

## 4. Milestone B — Genuine Installed Native XTS Qualification

### Build Provenance (Unmodified `xts@3b56d5c8` + `xsh@93c3c830`)
- `native-lex package`: `44.2 s` wall; emitted `compiled.rs` (`839,586 B`), embedded `image` (`41,949,952 B`), `sources` (`2.0 MB`).
- Admission: **`566 / 1,768`** functions compiled (`32.01%` raw), `1,202` interpreted.
- `cargo build --locked --profile verification -p xsh --features native-lex --bin native-program`: `234.4 s` wall; binary size `198,274,160 B` (`189.1 MiB`), SHA-256 `940b9e4819d9f88fb80cda2002cf84c726dfc2158b37c24587cb497e7b29600f`.

### 8/8 Real-Workload Parity & Named Native Dispatch (`receipts/native-unmodified-parity.json`)
Every real-consumer workload passed with **100% byte-identical stdout, stderr, exit codes, and emitted JS artifacts** against matched `xsh@93c3c830`, with **256 distinct named native functions** confirmed dispatched via separate `XSH_NATIVE_TEST_DISPATCH=1` + `XSH_NATIVE_BOUNDARY_STATS=1` passes:

| Workload | Exit | Parity | Named Native Fns Dispatched | Boundary Calls |
| --- | ---: | --- | ---: | ---: |
| `stuff-check-clean` | 0 | `True` | 203 | 741,887 (`940 ms`) |
| `stuff-check-entry-control` | 1 | `True` | 204 | 742,004 |
| `stuff-check-module-control` | 1 | `True` | 204 | 742,009 |
| `mitt-check-clean` | 0 | `True` | 145 | 15,272 |
| `tinyspy-check-clean` | 0 | `True` | 182 | 172,568 |
| `stuff-worker-transpile` | 0 | `True` | 105 | 221,835 |
| `voxl-bundle-client` | 0 | `True` | 103 | 156,791 |
| `voxl-bundle-worker` | 0 | `True` | 101 | 34,187 |

### Quiet Alternating 3-Round A/B Benchmarks (`receipts/native-unmodified-ab-{check,emit}.json`)
All three arms ran on matched `xsh@93c3c830` (`verification` profile) with pre-warmed Cache v7 (`XTS_ENV_CACHE`). The `interp_warm_prep` arm verified `XSH_PREPARED_CACHE` (`0o700` private dir) reached `lookup=hit, proof=trusted` via `XSH_PREPARED_CACHE_RECEIPT` before timing.

| Workload | `interp_cold` median (spread) | `interp_warm_prep` (`proof=trusted`) median (spread) | `native` median (spread) | Native vs Cold | Native vs Warm-Prep | Wall Delta Ratio Above `--help` Floor (heuristic) | Ordinary-Profile Ceiling (`1/(1-adm)`) | RSS Cold / Warm / Native (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `stuff-check-clean` | 34,812 ms (7.6%) | 18,493 ms (9.9%) | **13,946 ms** (1.8%) | **2.50×** | **1.33×** | **1.45×** | 1.48× (`32.6%`) | 1,441 / 126 / 300 |
| `tinyspy-check-clean` | 22,578 ms (1.7%) | 6,353 ms (11.1%) | **5,888 ms** (2.5%) | **3.83×** | **1.08×** | **1.35×** | 1.46× (`31.5%`) | 1,440 / 124 / 300 |
| `mitt-check-clean` | 17,537 ms (9.0%) | **1,195 ms** (4.8%) | 2,214 ms (2.8%) | **7.92×** | **0.54×** | **1.12×** | — | 1,441 / 123 / 300 |
| `stuff-worker-transpile` | 23,838 ms (9.2%) | **5,839 ms** (2.8%) | 6,111 ms (**26.4%** †) | **3.90×** | **0.96×** | **1.18×** | 1.20× (`16.6%`) | 1,439 / 124 / 299 |
| `voxl-bundle-client` | 22,604 ms (4.4%) | **5,153 ms** (4.1%) | 5,691 ms (12.2%) | **3.97×** | **0.91×** | **1.14×** | 1.20× (`16.4%`) | 1,439 / 123 / 299 |

† `stuff-worker-transpile` native arm had one outlier run (`[5962, 6111, 7573]` ms, spread `26.36% > 20%`); treat its exact median margin vs `interp_warm_prep` (`0.96×`) as noisy/inconclusive, though the qualitative tie is consistent with its `16.60%` weighted coverage and `1,389 ms` startup floor.

### Key Architectural Findings from the A/B + Startup Floor Decomposition
1. **Startup floor (`receipts/native-unmodified-startup-floor.json`, `--help`, 3 runs):**
   - `interp_warm_prep` (`proof=trusted`): **`268.7 ms`** (`123–126 MiB` RSS)
   - `native-program`: **`1,388.7 ms`** (`299–300 MiB` RSS) — **`+1,120 ms` fixed startup penalty** (`5.17×` slower startup) and **`2.4×` higher RSS** than trusted warm-prepared `xsh` because `native-program` decodes/verifies the embedded 40 MB prepared image on every invocation!
   - Against cold `xsh` (`1,440 MiB` RSS), native still slashes peak RSS by **`79.2%`** (`4.8×` reduction) and runs **`2.50×–7.92×` faster**.
2. **Wall-time delta above `--help` floor (heuristic, not isolated phase execution):**
   - `--help` timing measures an end-to-end process wall-time floor, not isolated per-phase startup vs execution time (subcommands may execute different preparation/driver paths).
   - As an approximate upper-bound sanity check only, subtracting each engine's `--help` median gives wall-delta ratios of `1.45×` (Stuff check), `1.35×` (Tinyspy check), `1.18×` (Stuff transpile), and `1.14×` (Voxl bundle), tracking the ordinary-interpreter elapsed-time weighted admission ceiling `1 / (1 - adm)` within 2–7%. True startup-vs-execution separation requires direct in-process phase attribution.
3. **Native incumbent gap (honest competitive anchor):**
   - `tsc 7.1.2` on Stuff Worker clean: **`132.6 ms`** wall (`308 ms` CPU, `44.8 MiB` RSS) — native XTS (`13,946 ms`) is currently **`105.2×` slower** (`6.7×` RSS).
   - `bun 1.2.14` on Voxl IIFE client bundle: **`28.2 ms`** wall (`15.6 MiB` RSS) — native XTS (`5,691 ms`) is currently **`201.6×` slower** (`19.2×` RSS).
   - Compilation economics: `278.6 s` total build (`44.2 s` package + `234.4 s` Cargo) amortizes in ~`61` Stuff-Worker checks vs trusted warm-prepared `xsh` (`4.55 s` saved/run), or ~`13` cold checks (`20.87 s` saved/run).

---

## 5. Profile-Weighted Coverage & Optimization Queue for XSH Native-Program Captain

Using `xsht profile --json` (`aeff83c0`) joined with `compiled.rs` + `native-lex package` refusal ledger (`xts_coverage.py`, `receipts/coverage-*.json`, `receipts/coverage-unlock-ladder.json`):

> **Metric label note:** The percentages below weight native translator admission by **ordinary interpreter exclusive elapsed time** (`xsht profile --json` on `aeff83c0`). This is ordinary profile-weighted admission, **not** native CPU coverage (which requires native stack/CPU sampling, e.g. `XSH-738`).

### Current Ordinary-Profile-Weighted Admission
- `stuff-check-clean`: **`32.56%`** compiled (`32.37%` dispatched, `0 ns` unmatched, `14.55%` callee-only blocked)
- `tinyspy-check-clean`: **`31.48%`** compiled (`31.32%` dispatched, `0 ns` unmatched, `12.03%` callee-only blocked)
- `stuff-worker-transpile`: **`16.60%`** compiled (`16.13%` dispatched, `0.04%` unmatched entry procs, `22.85%` callee-only blocked)
- `voxl-bundle-client`: **`16.35%`** compiled (`15.87%` dispatched, `0.01%` unmatched entry procs, `21.38%` callee-only blocked)

### Cumulative Transitive Unlock Ladder (Exact Fixpoint Simulation)

| Priority Step (Native Translator Feature) | Admitted Fns | Stuff Check | Tinyspy Check | Stuff Transpile | Voxl Bundle | Key Unlocked Hotspots |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| **0. Baseline (`xsh@93c3c830`)** | 566 / 1,768 (32.0%) | 32.56% | 31.48% | 16.60% | 16.35% | `binder.identifier_tokens`, `identifier_byte`, leaf scanner helpers |
| **1. + `a checked or compound store`** | 666 (37.7%) | **45.73%** (+13.2%) | **42.44%** (+11.0%) | **41.39%** (+24.8%) | **39.08%** (+22.7%) | **ONE site** (`src/scanner/scanner.xsh:695` `s.context.escaped_keywords += 1`) unlocks all 7 remaining scanner fns (`scan`, `scan_slow`, `scan_word`, `scan_number`, `peek*`) + ~93 parser callers! |
| **2. + `a condition with a pattern` (`if let`)** | 1,120 (63.3%) | **58.86%** (+13.1%) | **57.43%** (+15.0%) | **49.00%** (+7.6%) | **45.35%** (+6.3%) | +454 fns (`checker.heads_in_type`, `eval_type`, `entry_expression`, `parser.variable_statement`, `primary_type`) |
| **3. + `ExprSelfCall`** | 1,196 (67.6%) | **68.38%** (+9.5%) | **65.02%** (+7.6%) | **59.47%** (+10.5%) | **58.17%** (+12.8%) | `environment_codec.decode_type/member`, `parser.union_or_intersection`, `function_statement` |
| **4. + `recursion`** | 1,340 (75.8%) | **76.20%** (+7.8%) | **69.77%** (+4.8%) | **61.02%** (+1.6%) | **59.70%** (+1.5%) | `environment_codec.decode_parameter/signature/parameters`, recursive parser helpers |
| **5. + `StmtLetRecord` + `ExprListBuild`** | 1,397 (79.0%) | **92.85%** (+16.7%) | **90.62%** (+20.9%) | **89.64%** (+28.6%) | **87.24%** (+27.5%) | **`parser.expression`** (#1 hotspot: 12.1%–23.4% of total exclusive time!) — **crosses 90% canonical target on both check workloads!** |
| **6. + `parser.fail_token` computed default** | 1,434 (81.1%) | **95.30%** (+2.5%) | **94.39%** (+3.8%) | **94.51%** (+4.9%) | **91.84%** (+4.6%) | `parser.argument_list`, `binding_name`, `expect_token` — **>91.8% on all 4 workloads!** |
| **7. + `ExprMapComp` + `Tag in List`** | 1,465 (82.9%) | **97.31%** (+2.0%) | **96.96%** (+2.6%) | **97.78%** (+3.3%) | **96.31%** (+4.5%) | `parser.parse_as`, `arrow_follows` |

**Secondary platform priority for `native-program`:** Reduce the **`1,389 ms` / `300 MiB`** embedded-image startup floor (currently `5.17×` slower and `2.4×` heavier than trusted warm-prepared `xsh`), otherwise fast CLI runs (`mitt`, incremental checks, short transpiles) remain startup-bound even after crossing 90% coverage.

---

## 6. Decisions

- **Advance:**
  1. Merge the exported XTS observer + `check --json` + `linux-x64` `tsc` digest patch (`patches/0001-...patch`) into `laputa-systems/xts` (blocked only by this VM token's 403 read-only scope on `laputa-systems/xts`).
  2. Hand off the ranked 6-construct transitive unlock ladder (starting with `a checked or compound store` + `a condition with a pattern`) and the `1,389 ms` `native-program` startup-floor finding to the XSH native-program captain.
  3. Expand stdlib generic type-alias member resolution in `xts` (`entry_member` via `environment_cache.alias_named`) to clear Stuff Worker's 5 real unresolved ops (`IteratorResult.value`, `ReadableStreamReadResult.{done,value}`), then re-run `stuff-types.xsh` to `verdict: qualified`.
- **Hold:**
  - Shipping-product performance claims for native XTS until the relocated musl/Crabc prebuilt runtime kit lands and is qualified on native Linux musl/Crabc (Dot's track) AND weighted coverage advances beyond the current `16–33%`.
  - Milestone C downstream rollout (Stuff/stats/extensions production builds) until native XTS beats trusted warm-prepared `xsh` end-to-end across check, transpile, and bundle workloads and passes executable source-map / emitted-runtime oracles.
- **Reject:**
  - Any claim that `xts@3b56d5c8` currently enforces zero unresolved operations in external harnesses (disproved; fixed in `58ba4e5`).
  - Treating raw admitted-function percentage (`32.0%`) or cold-vs-native ratios alone as whole-program native readiness without measuring trusted warm-prepared `xsh`, startup floor, and profile-weighted exclusive coverage.
