# XTS Algorithmic Performance & Memory Economics Campaign

**Date:** 2026-12-30  
**Target:** `laputa-systems/xts` baseline `30a7cf86b62256e371e764435032f1cf397af259` → 6-patch donor stack `733fe1381f42243b24f318403837ebb5ec896adb` (`+1252/-768` LOC across 11 files in `src/`)  
**Pinned Runtime:** Shipping musl `xsh`/`xsht` `aeff83c035399a6307d40ce36be9f29fb9f8ff1a` (`x86_64-unknown-linux-musl`, informational; Linux `arm64` unavailable on this devbox)  
**Incumbents:** Official Bun `1.5.0` (`323303f7...`), Microsoft `tsc 7.1.2` (`f76823e3...`; differs from `dev/external/README.md` pin `0adaee78...`, both recorded in [provenance.json](provenance.json))  
**XSH / Translator Modifications:** None (strictly XTS consumer-side).

---

## 1. Executive Summary

We systematically profiled XTS's checker, parser, scanner, emitter, and linker on bounded scaling curves and 12 real fleet/external workloads, eliminated six distinct algorithmic and representation bottlenecks in XTS itself, and verified **zero semantic regressions**:

- **Correctness & Parity:**
  - `xsht check src dev tests bench`: **131/131 files clean** (`rc=0`).
  - Repository conformance (`buildlib.toml` `[profiles.conformance]` + `commonjs`): **45/45 PASS** ([conformance-733fe13.json](receipts/conformance-733fe13.json)).
  - Exact byte-for-byte output, exit-code, and emitted-artifact parity: **12/12 real consumers**, **15/15 scaling points**, and **10/10 XTS `#91` Bun-equivalent rows** (**37/37 PASS**).
  - `XTS_ENV_CACHE` v8 qualification: cross-revision v8 artifacts (`stdlib-env-*.json`, `stdlib-types-*.json`) are **byte-for-byte identical** between `30a7cf8` and `733fe13`; declaration mutation (`lib.dom.d.ts`) produces fresh cache keys cleanly.
  - Negative controls preserved: Stuff entry (`TS2322`) and linked coordinator (`TS2322`) controls match `tsc 7.1.2`; Tinyspy reconciled at `expected_exit=1` (4 strict `TS7009`, `unresolved=0`).
- **Headline Algorithmic Speedups & Allocation Reductions (Warm `XSH_PREPARED_CACHE`, `rounds=3`, all spreads `< 13%`):**
  - `check_body_spans` (`N=200` scaling): **`6,029.2 ms → 1,391.3 ms` exec (`4.33×` faster; `3.96×` wall)**, **`487.9 MB → 151.8 MB` (`-68.9%`)** — eliminated $O(N^2)$ binder re-tokenization and clean-path suggestion work, restoring linear $O(N)$ scaling.
  - `check_multi_module` (`N=8` scaling): **`1,723.6 ms → 877.1 ms` (`1.97×` faster)**, **`331.7 MB → 101.7 MB` (`-69.3%`)** — per-module allocation dropped **`13×`** (`33 MB → 2.5 MB/module`).
  - `voxl-worker-real-check` (`#89` real entry): **`12,009.8 ms → 4,498.5 ms` wall (`2.67×`, `3.31×` exec)**, **`2,628.3 MB → 465.2 MB` (`-82.3%`)**.
  - `voxl-page-real-check` (`#89` real entry): **`19,228.4 ms → 8,367.3 ms` wall (`2.30×`)**, **`3,227.0 MB → 1,287.0 MB` (`-60.1%`)**.
  - `stuff-check-clean`: **`25,180.0 ms → 13,496.9 ms` wall (`1.87×`)**, **`2,967.5 MB → 1,178.4 MB` (`-60.3%`)**; cold v8 cache miss also improved **`58.46 s → 49.11 s` (`-9.35 s`)**.
  - `stuff-catalog-bundle`: **`5,137.3 ms → 2,982.2 ms` wall (`1.72×`)**, **`1,271.7 MB → 288.0 MB` (`-77.4%`)** — eliminated 288k-call per-byte `linking.assigned()` loop via 4 native `Str.split()` passes.
  - `voxl-worklet-real-check`: **`3,106.4 ms → 1,919.9 ms` wall (`1.62×`)**, **`558.8 MB → 322.3 MB` (`-42.3%`)**.
- **Honest Ceiling Assessment:** Even after removing every super-linear XTS hotspot, warm-interpreted XTS remains **`~60×–110×` slower than `tsc 7.1.2`** on real checks and **`~50×–300×` slower than Bun `1.5.0`** on transpile/bundle workloads. Post-Slice-6 `xsht profile --json` receipts prove why: execution is now strictly linear $O(N)$ and dominated by XSH interpreter dispatch + `Arc`-record COW inside recursive-descent `parser.xsh:expression` (`16.5%–25.2%`), `scanner.xsh:scan` (`7.0%–15.6%`), and `checker.xsh:entry_*`. Closing the remaining two orders of magnitude requires XSH native compilation (`parser.expression`/`scanner.scan` 5-construct admission ladder + unboxed native records + `XSH-739` + Dot's musl/Crabc runtime kit).

---

## 2. Six-Patch Donor Stack & Upstream Handoff (`laputa-systems/xts`)

Push access to `laputa-systems/xts` from this VM returned `HTTP 403` (read-only token scope). All 6 commits are exported under `patches/` via `git format-patch 30a7cf8..733fe13` and verified to apply sequentially via `git am` onto `30a7cf8` producing exact tree `9b9b9ec3d9a8734f50ab6d9c5d0527124cab6e24`.

We also checked compatibility against live `laputa-systems/xts` `origin/main` (`ca65e6cb88f213a00456235acb3d174c1d4e03c5`), which landed `4297ec8`/`d2e917d` (root `.d.ts` caching), `a08514a`/`338fbef`/`f8654ef` (lib/env decode), `ee4abe2` (`xsh 72cf45b24`), and `#106` (Dot's installed native consumer kit):

| Patch | Commit | Summary | Files | Live `origin/main` (`ca65e6cb88`) |
|---|---|---|---|---|
| `0001` | `c483d25` | Eliminate $O(M \times L)$ `binder.xsh` re-tokenization & clean-path `suggest` work | `src/checker/{binder,checker,entry}.xsh` | **Applies cleanly** |
| `0002` | `6146440` | Share decoded global declaration cache (`shared_global_types`, `LibraryTypes.closed`) & insertion-ordered `HeadCollector` $O(1)$ BFS dedup + `narrowed_condition` short-circuit | `src/checker/checker.xsh` | **Applies cleanly** |
| `0003` | `3bf3e15` | Single-pass `parse_recorded_module` for linked `.ts` modules + root `.d.ts` cache + `library.transpile` `script` forwarding | `src/parser/parser.xsh`, `src/project/{program,library}.xsh` | **Rebase `program.xsh` only** over `4297ec8`/`d2e917d` (keep linked `.ts` single-pass + `library.xsh` forwarding) |
| `0004` | `534fcb9` | Gate dead `CursorContext` COW updates (`is_tsx`/`track_calls`/`has_await`/`track_post`/`track_scopes`/`track_value_names`), `value_name_set`, $O(1)$ `const Map[Bool]` keyword tables, `arrow_punct_follows` byte peek, single-spread restores | `src/parser/parser.xsh`, `src/scanner/scanner.xsh` | **Applies cleanly** |
| `0005` | `bc845f5` | Rewrite `names.xsh` to $O(1)$ `Map[Bool]` accumulation (`-25` net LOC), add `locations.locate` ASCII/LF `count_chars()` fast path, skip discarded VLQ maps, pass `known_free` from `linking.xsh` | `src/core/locations.xsh`, `src/emit/{names,printer}.xsh`, `src/project/{linking,library}.xsh` | **Applies cleanly** |
| `0006` | `733fe13` | Replace 288k-call per-byte `linking.assigned()` with 4 native `Str.split()` passes, cache `LibraryTypes.edges` + entry-word global seeding (`limit=1024`), short-circuit `settle_overload_decls`, revert regressive `static_punct` match | `src/project/linking.xsh`, `src/checker/checker.xsh`, `src/parser/parser.xsh`, `src/scanner/scanner.xsh` | **Applies cleanly atop `0002`+`0004`** |

---

## 3. Bounded Scaling Curves (4 Curves, 15 Points)

Receipts: [baseline-30a7cf8-scaling.json](receipts/baseline-30a7cf8-scaling.json) vs [optimized-733fe13-scaling.json](receipts/optimized-733fe13-scaling.json) (`rounds=3`, trusted warm `XSH_PREPARED_CACHE`).

| Curve | $N$ | Base Wall (spread) | Opt Wall (spread) | Wall Speedup | Base Exec | Opt Exec | Exec Speedup | Base Alloc | Opt Alloc | Alloc $\Delta$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `parse_calls_transpile` | 50 | 491.4 ms (5.4%) | 476.0 ms (2.2%) | 1.03× | 417.0 ms | 380.4 ms | 1.10× | 38.4 MB | 36.7 MB | -4.4% |
| `parse_calls_transpile` | 100 | 603.1 ms (2.0%) | 583.5 ms (8.0%) | 1.03× | 518.3 ms | 474.8 ms | 1.09× | 50.7 MB | 46.2 MB | -8.8% |
| `parse_calls_transpile` | 200 | 846.9 ms (6.3%) | 738.1 ms (5.7%) | 1.15× | 814.2 ms | 681.5 ms | 1.19× | 76.8 MB | 65.2 MB | -15.1% |
| `parse_calls_transpile` | 400 | 1,416.5 ms (11.9%) | 1,108.3 ms (3.9%) | **1.28×** | 1,365.8 ms | 1,091.0 ms | **1.25×** | 137.6 MB | 104.1 MB | **-24.4%** |
| `check_body_spans` | 25 | 613.7 ms (5.5%) | 551.4 ms (1.9%) | 1.11× | 557.0 ms | 477.0 ms | 1.17× | 54.2 MB | 49.8 MB | -8.0% |
| `check_body_spans` | 50 | 1,002.4 ms (4.2%) | 678.9 ms (7.7%) | 1.48× | 884.6 ms | 890.3 ms | 0.99× | 83.8 MB | 62.9 MB | -24.9% |
| `check_body_spans` | 100 | 1,857.0 ms (5.4%) | 856.7 ms (12.7%) | 2.17× | 1,816.9 ms | 816.5 ms | 2.23× | 175.4 MB | 90.6 MB | -48.3% |
| `check_body_spans` | 200 | 5,219.4 ms (4.7%) | 1,319.5 ms (5.2%) | **3.96×** | 6,029.2 ms | 1,391.3 ms | **4.33×** | 487.9 MB | 151.8 MB | **-68.9%** |
| `check_multi_module` | 1 | 769.2 ms (1.8%) | 731.6 ms (2.0%) | 1.05× | 808.5 ms | 678.6 ms | 1.19× | 101.6 MB | 84.3 MB | -17.0% |
| `check_multi_module` | 2 | 930.3 ms (1.7%) | 725.0 ms (4.7%) | 1.28× | 935.0 ms | 715.8 ms | 1.31× | 134.3 MB | 86.8 MB | -35.4% |
| `check_multi_module` | 4 | 1,188.8 ms (1.6%) | 773.5 ms (2.1%) | 1.54× | 1,188.0 ms | 760.1 ms | 1.56× | 200.0 MB | 91.8 MB | -54.1% |
| `check_multi_module` | 8 | 1,715.9 ms (0.7%) | 876.8 ms (5.1%) | **1.96×** | 1,723.6 ms | 877.1 ms | **1.97×** | 331.7 MB | 101.7 MB | **-69.3%** |
| `emit_sourcemap` | 100 | 463.4 ms (2.4%) | 482.3 ms (3.7%) | 0.96× | 421.4 ms | 372.3 ms | 1.13× | 34.7 MB | 35.2 MB | +1.4% |
| `emit_sourcemap` | 200 | 608.9 ms (7.1%) | 575.6 ms (6.4%) | 1.06× | 538.8 ms | 496.1 ms | 1.09× | 44.2 MB | 44.5 MB | +0.6% |
| `emit_sourcemap` | 400 | 810.1 ms (2.0%) | 753.7 ms (11.8%) | **1.07×** | 798.9 ms | 692.7 ms | **1.15×** | 63.8 MB | 63.7 MB | -0.2% |

**Complexity verification (`N=100 → 200` doubling ratios on `check_body_spans`):**
- Baseline: `3.32×` exec time, `2.78×` alloc bytes (clear super-linear / quadratic blowup).
- Optimized: `1.70×` exec time, `1.68×` alloc bytes (strictly sub-2× / linear $O(N)$ including constant overhead).

---

## 4. Real Consumer Performance Ledger (12 Workloads)

Receipts: [baseline-30a7cf8-consumers-a.json](receipts/baseline-30a7cf8-consumers-a.json), [baseline-30a7cf8-consumers-b.json](receipts/baseline-30a7cf8-consumers-b.json) vs [optimized-733fe13-consumers-a.json](receipts/optimized-733fe13-consumers-a.json), [optimized-733fe13-consumers-a-repeat.json](receipts/optimized-733fe13-consumers-a-repeat.json) (clean repeat for `tinyspy-check-clean` and `voxl-worker-real-check` after transient jitter on Batch A), and [optimized-733fe13-consumers-b.json](receipts/optimized-733fe13-consumers-b.json).

All 12 workloads match `baseline-30a7cf8` **100% byte-for-byte** on `exit_code`, `stdout_sha256`, and `artifacts_sha256`, with all multi-round spreads `< 12%`.

| Workload | Exit | Base Wall (spread) | Opt Wall (spread) | Wall Speedup | Base Exec | Opt Exec | Base Alloc | Opt Alloc | Alloc $\Delta$ | Peak RSS (Base → Opt) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `voxl-worker-real-check` | 0 | 12,009.8 ms (11.6%) | 4,498.5 ms (11.2%) | **2.67×** | 12,282.9 ms | 3,707.8 ms (**3.31×**) | 2,628.3 MB | 465.2 MB | **-82.3%** | 120.2 → 123.3 MiB (+3.1) |
| `voxl-page-real-check` | 0 | 19,228.4 ms (11.8%) | 8,367.3 ms (10.7%) | **2.30×** | 20,982.1 ms | 9,547.1 ms (2.20×) | 3,227.0 MB | 1,287.0 MB | **-60.1%** | 122.7 → 130.4 MiB (+7.7) |
| `stuff-check-clean` | 0 | 25,180.0 ms (9.0%) | 13,496.9 ms (8.9%) | **1.87×** | 25,542.3 ms | 15,580.2 ms (1.64×) | 2,967.5 MB | 1,178.4 MB | **-60.3%** | 120.9 → 126.0 MiB (+5.2) |
| `stuff-catalog-bundle` | 0 | 5,137.3 ms (3.0%) | 2,982.2 ms (4.5%) | **1.72×** | 5,311.7 ms | 5,250.2 ms* | 1,271.7 MB | 288.0 MB | **-77.4%** | 120.4 → 123.5 MiB (+3.1) |
| `voxl-worklet-real-check` | 0 | 3,106.4 ms (1.1%) | 1,919.9 ms (6.5%) | **1.62×** | 3,232.6 ms | 2,049.2 ms (1.58×) | 558.8 MB | 322.3 MB | **-42.3%** | 120.4 → 123.7 MiB (+3.2) |
| `stuff-dashboard-transpile` | 0 | 7,058.8 ms (4.1%) | 5,663.0 ms (1.3%) | **1.25×** | 7,351.0 ms | 6,242.5 ms (1.18×) | 558.9 MB | 493.3 MB | **-11.7%** | 120.2 → 123.4 MiB (+3.2) |
| `stuff-worker-transpile` | 0 | 4,949.9 ms (6.4%) | 4,242.1 ms (2.8%) | **1.17×** | 4,979.5 ms | 4,556.0 ms (1.09×) | 406.2 MB | 392.0 MB | -3.5% | 120.3 → 123.2 MiB (+2.9) |
| `voxl-bundle-client` | 0 | 3,792.4 ms (4.5%) | 3,297.2 ms (7.0%) | **1.15×** | 4,020.7 ms | 3,408.6 ms (1.18×) | 334.8 MB | 323.1 MB | -3.5% | 120.3 → 123.3 MiB (+3.0) |
| `tinyspy-check-clean` | 1 | 7,154.3 ms (4.7%) | 6,316.5 ms (3.5%) | **1.13×** | 7,810.5 ms | 6,849.6 ms (1.14×) | 817.1 MB | 930.8 MB | +13.9% | 120.2 → 128.7 MiB (+8.5) |
| `mitt-check-clean` | 0 | 1,334.1 ms (8.0%) | 1,261.2 ms (6.3%) | **1.06×** | 1,293.1 ms | 1,315.9 ms (0.98×) | 131.3 MB | 169.0 MB | +28.7% | 120.5 → 123.3 MiB (+2.9) |
| `stuff-check-entry-ctrl` | 1 | 22,059.3 ms (1r) | 19,774.7 ms (1r) | 1.12× | 24,348.6 ms | 13,207.6 ms (**1.84×**) | 2,966.9 MB | 1,176.7 MB | **-60.3%** | 121.0 → 125.4 MiB (+4.4) |
| `stuff-check-coord-ctrl` | 1 | 23,670.0 ms (1r) | 12,841.1 ms (1r) | **1.84×** | 32,078.3 ms | 14,064.8 ms (**2.28×**) | 2,973.7 MB | 1,176.9 MB | **-60.4%** | 120.8 → 125.7 MiB (+4.8) |

*\*Note: `xsht runtime-stats` single-shot `exec_wall_ms` on `stuff-catalog-bundle` experienced a transient CPU spike (`5,250 ms` vs `2,982 ms` 3-round wall median and `2,897 ms` `xsht profile` total exclusive time); its deterministic `exec_alloc_bytes` dropped `1,271.7 MB → 288.0 MB` (`-77.4%`).*

**Tinyspy Reconciliation:** Lab `#249` flagged a `tinyspy` expected-status failure (`expected=0`, got `1`). Reconciling against `dev/external/tinyspy-types.xsh` confirms `tinyspy` is checked under strict mode where XTS legitimately emits 4 `TS7009` diagnostics (`exit=1`, `unresolved=0`). Both baseline `30a7cf8` and optimized `733fe13` produce identical `exit=1`, identical `stdout_sha256`, and `unresolved=0`.

---

## 5. Incumbent Baselines: Official Bun `1.5.0` (`#91`) and `tsc 7.1.2`

### 5.1 XTS `#91` Bun `1.5.0` Equivalent-Work Matrix (`--only warm,startup --warmups 2`)

Receipts: [bun-equiv-baseline-30a7cf8.json](receipts/bun-equiv-baseline-30a7cf8.json) vs [bun-equiv-optimized-733fe13.json](receipts/bun-equiv-optimized-733fe13.json). Bun empty-file startup median: `4 ms` (`[4, 4, 4] ms`). All 10 rows verified **byte-for-byte identical** on XTS artifacts and stdout.

| Row (`#91`) | Base XTS Warm | Opt XTS Warm (spread) | XTS Allocs (Base → Opt) | XTS Bytes (Base → Opt) | Bun `1.5.0` | Opt XTS / Bun |
|---|---:|---:|---:|---:|---:|---:|
| `xts-emit-project` | 316 ms | 323 ms (8.0%) | 114,803 → 120,569 | 22.0 → 22.9 MB | 4 ms | 80.8× |
| `xts-emit-mitt` | 480 ms | 515 ms (49.7%, noisy†) | 232,481 → 234,033 | 41.5 → 41.7 MB | 5 ms | 103.0× |
| `xts-transpile-mitt` | 855 ms | **797 ms** (0.8%) | 416,024 → 405,396 | 81.2 → 78.3 MB | 6 ms | 132.8× |
| `xts-bundle-mitt` | 455 ms | 488 ms (5.1%) | 229,708 → 227,819 | 41.2 → 40.9 MB | 10 ms | 48.8× |
| `xts-emit-tinyspy` | 1,010 ms | **954 ms** (4.5%) | 472,249 → 462,740 | 89.4 → 88.0 MB | 6 ms | 159.0× |
| `xts-transpile-tinyspy` | 2,315 ms | **2,251 ms** (7.1%) | 1,039,596 → 989,381 | 223.5 → 203.1 MB | 8 ms | 281.4× |
| `xts-bundle-tinyspy` | 1,048 ms | **977 ms** (5.7%) | 492,557 → 479,718 | 94.5 → 92.8 MB | 10 ms | 97.7× |
| `stuff-dashboard-transpile` | 5,316 ms | **4,715 ms** (11.9%) | 1,970,413 → 1,749,903 | 434.3 → 387.6 MB | 10 ms | 471.5× |
| `stuff-worker-transpile` | 4,652 ms | **4,244 ms** (2.3%) | 1,906,726 → 1,833,558 | 409.4 → 395.5 MB | 9 ms | 471.6× |
| `voxl-bundles` | 6,064 ms | 6,441 ms (29.8%, noisy†) | 2,633,809 → 2,541,032 | 533.2 → 521.1 MB | 41 ms | 157.1× |

*†Flagged noisy (`spread > 20%` due to transient host load `load_after=1.0`); deterministic `exec_allocs`/`exec_bytes` improved on `voxl-bundles` (`-92.8k` allocs / `-12.1 MB`) and matched in our isolated `voxl-bundle-client` receipt (`3,792 ms → 3,297 ms`, `7.0%` spread). Note: an initial un-warmed run without `--warmups 2` suffered `+1.15 s` first-hit proof-verification contamination on sample 0 and was discarded and repeated with `--warmups 2`.*

### 5.2 Pinned `tsc 7.1.2` Incumbent on Matched Real Check Workloads

Receipt: [parity-cache-v8-and-tsc-733fe13.json](receipts/parity-cache-v8-and-tsc-733fe13.json).

| Workload | `tsc 7.1.2` Wall (spread) | `tsc` RSS | `tsc` Exit & Codes | Opt XTS Warm Wall | Opt XTS / `tsc` |
|---|---:|---:|---|---:|---:|
| `stuff-check-clean` | 123.8 ms (4.9%) | 52.9 MiB | `0` `[]` | 13,496.9 ms | 109.0× |
| `voxl-page-real-check` | 145.0 ms (15.8%) | 57.0 MiB | `0` `[]` | 8,367.3 ms | 57.7× |
| `voxl-worker-real-check` | 66.4 ms (7.2%) | 42.9 MiB | `0` `[]` | 4,498.5 ms | 67.7× |
| `stuff-check-entry-ctrl` | 134.2 ms (1r) | 52.9 MiB | `2` `['TS2322']` | 19,774.7 ms | matched `TS2322` |
| `stuff-check-coord-ctrl` | 124.6 ms (1r) | 53.1 MiB | `2` `['TS2322']` | 12,841.1 ms | matched `TS2322` |

*(For completeness, `parity-cache-v8-and-tsc-733fe13.json` also records `mitt`, `tinyspy`, and `voxl-worklet` under the XTS-staged scratch directory where `tsc` reports relative-path/ambient `TS2307`/`TS2306` differences because `dev/external/*-types.xsh` runs `tsc` against upstream `tsconfig.json` directly rather than XTS's relocated `main.ts` wrapper.)*

---

## 6. `XTS_ENV_CACHE` v8 Qualification (Stuff Worker, 59-File DOM Closure)

Receipt: [parity-cache-v8-and-tsc-733fe13.json](receipts/parity-cache-v8-and-tsc-733fe13.json).

| Mode | Revision | Wall Time | Peak RSS | Exit | Artifact / Behavior Verification |
|---|---|---:|---:|---:|---|
| Disabled (`XTS_ENV_CACHE=""`) | `733fe13` | 51,017.2 ms | 164.0 MiB | 0 | Exact `stdout_sha256` match |
| Cold miss (fresh dir) | `30a7cf8` | 58,460.6 ms | 162.8 MiB | 0 | Writes `stdlib-env-13e225...json` + `stdlib-types-13e225...json` |
| Cold miss (fresh dir) | `733fe13` | **49,106.4 ms** | 167.2 MiB | 0 | **`-9.35 s` cold speedup; cache files 100% byte-identical to `30a7cf8`!** |
| Warm hit (2nd run) | `733fe13` | **12,551.8 ms** | 127.1 MiB | 0 | **`3.91×` vs cold; cache dir unmodified** |
| Declaration mutation (`lib.dom.d.ts`) | `733fe13` | 50,040.1 ms | 167.4 MiB | 0 | Produces 2 new cache keys (`stdlib-env-09...` / `stdlib-types-09...`) |

---

## 7. XTS-Local Memory Economics (Pillar 3)

1. **RSS vs. Allocation Traffic Trade-Off:** Baseline warm-check peak RSS across all 12 consumers is tightly clustered at **`120.2–122.7 MiB`**, of which **`~76 MiB`** is XSH's own decoded IR heap (`XSH-739`, owned by XSH captain).
2. **Retained Cross-Module Caches Pay Off Massively:** Keeping `graph.module_contexts` live through `checker.audit` (eliminating 15/27 linked-module re-parses) plus sharing `shared_global_types` (`limit=1024`) with cached `LibraryTypes.edges` increases peak RSS by only **`+2.9` to `+7.7 MiB`** (`123.2–130.4 MiB` total) while eliminating **`-1.78 GB` to `-2.16 GB` (`-60.1%` to `-82.3%`)** of cumulative allocation traffic on `stuff-check-clean`, `voxl-page-real-check`, and `voxl-worker-real-check`.
3. **Honest Negative Trade-Off on Tiny Single-File Checks:** Eagerly seeding `shared_global_types` with 35 common ES/Fetch roots adds `+37.7 MB` (`+28.7%`) allocs on `mitt-check-clean` and `+113.7 MB` (`+13.9%`) on `tinyspy-check-clean` (`+8.5 MiB` RSS), even though both still improved in wall time (`1.06×` and `1.13×`). Making `shared_global_types` lazily populate only entry-referenced identifiers (omitting the fixed 35-root seed list for small/no-DOM projects) is the #1 XTS-local follow-up below.

---

## 8. Post-Slice-6 Source-Attributed Profiles (`xsht profile --json`)

Receipts: `receipts/profiles/slice6-*.json` (plus pre-Slice-6 `slice5-*.json` controls proving `linking.xsh:assigned` dropped from `2,380 ms / 986 MB` to `< 1%`).

| Workload | Total Excl. | #1 Function | #2 Function | #3 Function | #4 Function |
|---|---:|---|---|---|---|
| `stuff-check-clean` | 19,410.8 ms | `parser.xsh:expression` (16.9%) | `scanner.xsh:scan` (7.2%) | `checker.xsh:entry_expression` (4.1%) | `checker.xsh:entry_statement` (3.1%) |
| `voxl-page-real-check` | 9,833.6 ms | `parser.xsh:expression` (16.9%) | `scanner.xsh:scan` (7.0%) | `parser.xsh:function_statement` (4.0%) | `environment_codec.xsh:decode_type` (3.1%) |
| `stuff-catalog-bundle` | 2,897.5 ms | `parser.xsh:expression` (16.5%) | `scanner.xsh:scan` (13.8%) | `parser.xsh:function_statement` (3.6%) | `parser.xsh:parse_as` (2.8%) |
| `stuff-dashboard-transpile` | 5,869.3 ms | `parser.xsh:expression` (25.2%) | `scanner.xsh:scan` (15.6%) | `parser.xsh:function_statement` (5.8%) | `scanner.xsh:punct_at` (3.3%) |

**Takeaway:** Every super-linear checker/binder/linker/emitter bottleneck has been eliminated from the top profile. Across every workload—check, transpile, and bundle—the remaining cost is flat linear-time traversal inside `parser.xsh:expression`, `scanner.xsh:scan`, and `parser.xsh:function_statement`.

---

## 9. Shipping Qualification Status (Pillar 4)

- **Status:** **Held** pending Dot's revision-bound shipping musl/Crabc prebuilt runtime kit and an authorized Linux `arm64` host (note: upstream XTS `#106` merged Dot's first installed native consumer harness on `ca65e6c` while this campaign ran).
- **No production switchovers** or unauthorized releases were performed.

---

## 10. Ranked Remaining Roadmap

### A. XTS-Local Follow-Ups (Consumer Side)
1. **Lazy entry-word-only `shared_global_types` seeding (`src/checker/checker.xsh`):** Drop the eager 35-root ES/Fetch seed list when checking small/non-DOM projects to recover the `+38/+114 MB` allocation overhead on `mitt` and `tinyspy` while keeping the `60%–82%` DOM/WebWorker savings.
2. **Split `CursorContext` (114 fields) into hot parse state vs. cold checker/analysis side-table (`src/parser/parser.xsh`):** Even with dead COW updates gated (Patch `0004`), every active `CursorContext` spread clones a 114-field record. Splitting the ~8 hot parser fields from the ~106 checker-only fields will shrink per-statement record copy cost across both interpreted and native XTS.
3. **Rebase Patch `0003` (`src/project/program.xsh`) cleanly onto `ca65e6cb88`:** Drop the redundant root `.d.ts` cache hunk superseded by `4297ec8`/`d2e917d`, keeping single-pass linked `.ts` `parse_recorded_module` and `library.xsh` `script` forwarding.
4. **Drop `environment_codec.xsh:decode_type` repeated deserialization (`3.1%` on `voxl-page-real-check`):** Memoize decoded `TypeRef` entries by raw string inside `LibraryTypes` across calls to `global_library_with_cache`.

### B. XSH Compiler / Runtime Owner & Dot Handoffs (Where the 50×–300× Gap Lives)
1. **XSH Captain — Native Admission Ladder for `parser.xsh:expression`, `scanner.xsh:scan`, and `parser.xsh:function_statement`:** Together these three functions account for **27%–47% of exclusive execution time** across every real XTS workload. Admitting them natively (5-construct ladder) is the single highest-leverage path toward native `tsc`/`Bun` territory.
2. **XSH Captain — Unboxed Structural Records & In-Place Unique Record Updates (`XSH-737` / native structs):** `Cursor` (11 fields) and `CursorContext` (114 fields) are passed and returned linearly through thousands of recursive calls; eliminating `Arc` boxing and cloning on uniquely owned records directly attacks the dominant allocation traffic in `parser.expression`.
3. **XSH Captain — `XSH-739` Warm-Prepared IR Memory/Decode (`~76 MiB`):** Accounts for ~60% of XTS's `123–130 MiB` warm RSS floor (compared to `43–57 MiB` for `tsc 7.1.2`).
4. **Dot — Revision-Bound Shipping musl/Crabc Runtime Kit + ARM64 Qualification:** Once available on `x86_64` + `aarch64`, re-run this exact 12-consumer + 10-Bun + 4-scaling matrix across ordinary cold, trusted warm, native default, and native hybrid modes.
