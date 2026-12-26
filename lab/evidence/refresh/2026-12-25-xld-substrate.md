# XLD runtime-fixture substrate performance characterization (LAB-9)

Recorded 2026-12-25 (UTC evening), pinned xld `c6a59fe9fc57c0fefafcb3fb84653f55d077afa4`
and reported-commit `bd1980b`, XSH pair be6de066 in `xld-lab:89a7affcdcd18ad6`.
All links run natively in the lab image, no network. Raw outputs:
`xld-perf/results/raw-aarch64/` and `xld-perf/results/raw-x86/`; derived tables:
`xld-perf/results/{phases,profile-top,kernels,copy}.tsv`. Reproduce with
`xld-perf/README.md`.

RSS in this page is decimal MB (10^6 B) from `Status.usage().max_rss_bytes` or
from kernel `VmHWM_kB * 1024 / 10^6`; both are labelled.

## 1. Fixture reproduction (paired, same container)

Closure: aarch64 manifest `dev/runtime-fixture/inputs.tsv`, 1,309 objects,
36,718,024 B, SHA-256 `3fe693c4f32e23a331c904ed9937b65f331a015f9d5d9b6b608314ac5cdb84dc`.

| Run | linker | exit | wall ms | user ms | system ms | max RSS MB | output bytes | output SHA-256 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `bd1980b` (reported commit), 15:37 | mold | 0 | 515 | 0 | 2 | 36.17 | 6,827,608 | `d13d3ccd…` |
| `bd1980b` | xld | 0 | 40,890 | 39,535 | 495 | 356.84 | 7,607,320 | `f3d80590…` |
| `c6a59fe` fresh container, 15:16 | mold | 0 | 1,059 | 0 | 2 | 36.17 | 6,827,608 | `d13d3ccd…` |
| `c6a59fe` | xld | 0 | 43,724 | 41,092 | 471 | 471.20 | 6,848,720 | `14464501…` |
| `c6a59fe` later paired run, 15:54 | mold | 0 | 495 | 0 | 4 | 37.06 | 6,827,608 | `d13d3ccd…` |
| `c6a59fe` later paired run | xld | 0 | 44,722 | 43,090 | 475 | 462.24 | 6,848,720 | `14464501…` |

Both outputs pass `compare.xsh` and run to the expected stdout/exit 0.
The `bd1980b` xld run reproduces the fixture document's output bytes
(7,607,320) and SHA-256 exactly and its peak RSS within 0.2% (356.1 MB
reported, 356.8 MB here); wall and CPU differ from the reported 52.6 s / 28.2 s
because this host was shared at load 57-87 and CPU accounting varies between
runs. `c6a59fe` closed the `.gcc_except_table` section split, so xld's output
is only 21,112 B (+0.31%) larger than mold's here instead of +11.4%.

Host: Apple M5 Max (arm64, 18 cores, 48 GiB, macOS 27.3), Docker Desktop
linux/arm64, load average 57-87. `max_rss_bytes` of the xsh-hosted xld includes
the XSH interpreter; mold's reported user/system time is unusable (multithreaded,
near zero).

Same-harness x86_64 paired runs on threadripper (AMD Ryzen 9 9950X, 32 threads,
60 GiB, Linux 7.3.9, load 1.9-8.5), closure manifest
`xld-perf/fixture/inputs.x86_64.tsv` (1,218 objects, 35,143,112 B, SHA-256
`2ce04e6b…`), mold/xld on identical argv inside `xld-lab` amd64:

| Run | linker | exit | wall ms | user ms | system ms | max RSS MB | output bytes | output SHA-256 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | mold | 0 | 262 | 0 | 3 | 40.57 | 6,419,640 | `a714b5ae…` |
| 1 | xld | 0 | 43,572 | 43,310 | 162 | 419.21 | 6,420,024 | `e45f6f11…` |
| 2 | mold | 0 | 129 | 0 | 4 | 41.70 | 6,419,640 | `a714b5ae…` |
| 2 | xld | 0 | 44,318 | 44,036 | 184 | 415.32 | 6,420,024 | `e45f6f11…` |
| 3 | mold | 0 | 182 | 1 | 8 | 40.78 | 6,419,640 | `a714b5ae…` |
| 3 | xld | 0 | 51,536 | 51,135 | 244 | 417.60 | 6,420,024 | `e45f6f11…` |

All three runs pass `compare.xsh` (`segments 7 sections 39 symbols 2984 entry
2171456`) and the behavior oracle. xld/mold ratios: RSS 10.0-10.3×, xld CPU
43.3-51.1 s, output +384 B (+0.006%). The x86_64 cohere closure differs from the
aarch64 one (1,218 vs 1,309 objects), so cross-architecture comparisons are
paired within each architecture, not identical objects.

## 2. XSH process baseline and interpreter floors

`XSH_PREPARED_CACHE=off` unless noted; `xld --version` loads/checks all of xld's
source and exits before linking.

| Probe | host | wall ms | user ms | system ms | max RSS MB |
| --- | --- | ---: | ---: | ---: | ---: |
| `xsh --startup` | arm64 | 2-11 | 0 | 0-1 | 20.55 |
| `xsh --startup` | x86_64 | 0 | 0 | 0 | 23.66 |
| empty script | arm64 | 3-22 | 0-2 | 0-4 | 15.16-20.55 |
| empty script | x86_64 | 0-1 | 0 | 0-1 | 24.06 |
| `xld --version`, cold prepared cache | arm64 | 1,318 | 739 | 100 | 212.62 |
| `xld --version`, cache fill | arm64 | 1,432 | 818 | 140 | 213.44 |
| `xld --version`, cache hit | arm64 | 367 | 174 | 39 | 113.80 |
| `xld --version`, cold prepared cache | x86_64 | 751 | 693 | 55 | 213.49 |

`xsht runtime-stats` for `xld --version` cold: preparation lives 14.05 MB, peak
183.61 MB, 3,945,097 allocations and 1,017,890,825 bytes. The XSH runtime alone
therefore reaches 209-218 MB peak RSS just loading and checking xld: 5.8×
mold's entire link peak, and about half of xld's own full-link peak.

## 3. Full-link allocation traffic (`xsht runtime-stats --json`)

aarch64 `c6a59fe`, one full link (output SHA-256 `14464501…`, identical with
and without instrumentation):

| Segment | live bytes | peak bytes | allocations | allocated bytes |
| --- | ---: | ---: | ---: | ---: |
| preparation (parse/check/lower/install) | 14,245,296 | 183,830,777 | 3,949,090 | 1,018,568,818 |
| execution (the link) | 0 | 392,171,928 | 74,956,467 | 68,208,434,021 |
| controller | 13,286,801 | 14,248,016 | 4 | 2,720 |

Wall: preparation 1.192 s, execution 43.742 s, run 44.934 s. CPU: 0.860 s
preparation, 42.809 s execution, 43.669 s run. The link allocates 68.2 GB for
36.7 MB of inputs and a 6.85 MB output, 174× its own tracked peak (392 MB).

x86_64 `c6a59fe`, threadripper, runtime-stats run (output `e45f6f11…`):
preparation 3,951,421 allocations / 1,020,399,565 B / peak 183,977,249 B;
execution 91,053,759 allocations / 62,176,663,593 B / peak 350,521,854 B.
`runtime-stats` instrumentation raised wall time to 68.10 s execution CPU 65.49 s
(versus 50.40 s wall plain instrumented); allocation counts are the stable part.

## 4. Phase timing and peak live memory

The disposable instrumented copy prints `PHASE name monotonic_ns cpu_ticks
VmRSS_kB VmHWM_kB` (100 ticks/s) from `probes/instrument.py`; it is not a
production change and produces byte-identical output. aarch64 container-local
objects remove Docker Desktop bind-mount I/O stalls (36.7 MB read in 55 ms local
vs 8,945 ms bind; bind `load` wall 4.81 s vs local 0.06 s).

aarch64 `c6a59fe`, CPU seconds per phase (container-local / bind-mount objects),
CPU ticks are 0.01 s, run-to-run host noise is visible:

| Phase | what runs | CPU s local | CPU s bind | RSS after MB local | HWM MB local |
| --- | --- | ---: | ---: | ---: | ---: |
| startup (before `enter`) | XSH preparation (parse/check/lower xld) | 0.96 | 0.96 | 58.4 | 209.5 |
| load | `inputs.load_all`, version files | 0.07 | 0.36 | 105.8 | 209.5 |
| select | `select_with_roots` (parse all objects + selection) | 9.75 | 11.60 | 278.0 | 278.0 |
| prepass | comdat dedup, `--defsym`, provides, duplicate check | 0.88 | 0.95 | 289.5 | 289.5 |
| gc | debug strip, `symbols.resolve`, `gc.collect` | 1.16 | 1.89 | 319.6 | 319.6 |
| icf | `icf.fold` (off) | 0.00 | 0.00 | 319.6 | 319.6 |
| merge | `merge.merge`, `ehframe.construct`, `property.construct` | 3.09 | 3.54 | 414.6 | 417.1 |
| resolve | `symbols.resolve`, `versioning.apply` | 1.17 | 1.21 | 438.4 | 438.9 |
| dynamic | `got.slots`, `assemble.linker_object` | 0.44 | 0.48 | 426.5 | 438.9 |
| resolve2 | unresolved policy/checks | 0.17 | 0.20 | 427.3 | 438.9 |
| layout | `arrange.arrange` | 0.71 | 0.73 | 433.9 | 438.9 |
| emit | `image.image` (relocate + serialize) | 25.77 | 22.73 | 467.3 | 467.3 |
| stamp | build-id digest | 0.00 | 0.00 | 467.3 | 467.3 |
| publish | write output | 0.05 | 0.05 | 467.4 | 467.4 |
| **total** | | **44.2** | **44.7** | | |

Share of CPU (local run): emit 58.3%, select+parse 22.1%, merge 7.0%, resolve
2.6%, gc 2.6%, prep 2.2%, prepass 2.0%, layout 1.6%, dynamic 1.0%, load 0.2%,
resolve2 0.4%. Bind run: emit 50.9%, select 26.0%, merge 7.9%.

Peak RSS separates into: XSH process baseline 209.5-218.1 MB (preparation peak,
reached before the link starts and never freed), post-preparation live 58.4 MB
(local) to 121.1 MB (x86), then marginal linker memory growing to 462-471 MB
aarch64 / 415-419 MB x86. The link work adds ~345-410 MB over post-preparation
RSS; 45-52% of final peak was already reached by the interpreter alone.

x86_64 `c6a59fe` instrumented run (plain, quiet host, 50.40 s wall / 51.17 s CPU):

| Phase | CPU s | RSS after MB | HWM MB |
| --- | ---: | ---: | ---: |
| startup | 0.89 | 121.1 | 218.1 |
| load | 0.08 | 107.1 | 218.1 |
| select | 23.73 | 250.4 | 250.4 |
| prepass | 0.85 | 260.1 | 260.1 |
| gc | 1.53 | 291.5 | 291.5 |
| merge | 3.53 | 375.1 | 375.1 |
| resolve | 0.99 | 399.0 | 399.0 |
| dynamic | 0.65 | 387.3 | 396.5 |
| resolve2 | 0.24 | 387.9 | 396.5 |
| layout | 0.70 | 393.5 | 396.5 |
| emit | 17.91 | 423.5 | 423.5 |
| stamp+publish | 0.07 | 422.1 | 423.5 |
| **total** | **51.17** | | |

x86_64 share: select+parse 46.4%, emit 35.0%, merge 6.9%, gc 3.0%.

## 5. Where the allocation and CPU go (`xsht profile --json`)

aarch64 `c6a59fe`, 1,345 sites, output byte-identical. The table is
self-exclusive allocation bytes (children subtracted through call edges) and
self time; a site's allocation count/bytes are totals attributed to it.

| Function | file:line | calls | self allocs | self MB | self s | B/call |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `is_dead` | `tombstone.xsh:16` | 232,622 | 2,055,657 | 23,351.9 | 6.80 | 100,385 |
| `got_relaxation` | `apply.xsh:136` | 241,871 | 541,008 | 17,468.9 | 5.00 | 72,224 |
| `section_address` | `arrange.xsh:364` | 85,852 | 210,299 | 8,938.7 | 2.46 | 104,118 |
| `relocated` | `apply.xsh:183` | 5,716 | 6,729,177 | 1,400.7 | 7.08 | (incl 53,907.6 MB, 28.55 s) |
| `in_section` | `symbols.xsh:59` | 40,831 | 141,882 | 1,345.7 | 0.39 | 32,959 |
| `placed_in_file` | `symbols.xsh:52` | 42,575 | 85,150 | 1,094.8 | 0.31 | 25,715 |
| `rewrite` | `merge.xsh:216` | 1,619 | 6,380,962 | 864.9 | 1.65 | 534,156 |
| `fields.u32` (4 call sites) | `fields.xsh:18` | 344,276 each | 1,721,380 each | 683.0 each | 0.50-0.51 each | 1,984 |
| `fields.u64` (4 call sites) | `fields.xsh:26` | 344,276 each | 1,721,380 each | 683.0 each | 0.50-0.53 each | 1,984 |
| `redirected` | `comdat.xsh:32` | 160,184 | 1,601,840 | 636.9 | 0.39 | 3,976 |
| `encode` | `arm64.xsh:326` | 241,766 | 1,075,889 | 628.3 | 0.93 | 2,599 |
| `address_of` | `arrange.xsh:409` | 146,270 | 738,805 | 598.8 | 0.76 | 4,094 |
| `object_of` | `select.xsh:81` | 1,313 | 1,997,418 | 498.7 | 0.69 | 379,818 |
| `field_width` | `apply.xsh:21` | 241,766 | 967,076 | 462.3 | 0.63 | 1,912 |
| `encoded` | `apply.xsh:28` | 232,622 | 884,607 | 451.4 | 0.55 | 1,940 |
| `placement` | `symbols.xsh:71` | 33,019 | 202,351 | 417.6 | 0.20 | 12,647 |
| `parse` | `object.xsh:186` | 1,619 | 2,356,220 | 397.5 | 1.10 | (incl 5,965 MB, 8.41 s) |
| `decode` | `names.xsh:46` | 111,368 | 445,495 | 374.2 | 0.25 | 3,360 |
| `read_relocations` | `object.xsh:109` | 15,361 | 3,847,156 | 361.5 | 1.64 | (incl 3,137.8 MB, 3.78 s) |
| `collect` | `gc.xsh:138` | 1 | 1,720,216 | 315.6 | 0.43 | (incl 456.5 MB, 1.13 s) |
| `collect` | `merge.xsh:113` | 1 | 1,479,936 | 298.0 | 0.41 | (incl 355.5 MB, 0.65 s) |

Ten leaf functions that perform a handful of integer/boolean lookups account
for the bulk of the traffic: `is_dead` + `got_relaxation` + `section_address`
alone are 49.76 GB (73% of the 68.2 GB execution allocation) and 14.26 s self,
and `relocated` adds 7.08 s self inside the same phase. The `fields.u32/u64`
calls in `read_relocations` cost about 2.0 KB and 5 allocations for each
24-byte field read.

Inclusive phase attribution confirms the split: `image.image` 31.01 s incl /
22.65M allocations / 57.34 GB; `select_with_roots` 10.66 s incl / 25.45M /
6.12 GB; `merge.merge` 3.09 s / 11.01M / 1.48 GB; `symbols.build` 2.25 s /
3.97M / 3.32 GB; `gc.collect` 1.13 s / 2.49M / 456.5 MB; `ehframe.construct`
0.72 s / 1.96M / 354.8 MB; `arrange.arrange` 0.67 s / 1.89M / 463.6 MB;
`load_all` 1.43 s / 176.1 MB. Sum of self allocation bytes 69.6 GB agrees with
the 68.2 GB total within 2% (edge attribution), so no large cost is unattributed.

## 6. Reduced reproductions with Rust reference kernels

Synthetic data from `xld-perf/repro/gen_data.py` is shaped from the aarch64
closure (78,053 symbols, 3.32 MB string table, 311,448 relocations in 15,361
groups, 5,716 loaded sections of 6,827,608 B with 241,766 relocations). Rust
kernels use a counting global allocator and report internal `Instant` ns;
XSH kernels run under `xsht runtime-stats` (allocation counts) and `time.measure`
(floor wall). aarch64 runs were under host load 5-87; x86_64 runs on the quiet
threadripper (load ~2).

| Kernel | arch | XSH floor wall ms | XSH allocs | XSH MB | XSH peak MB | Rust ns (borrowed/owned/naive/positioned) | Rust allocs | Rust MB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| parse symbols | x86_64 | 771 | 2,263,883 | 159.68 | 41.65 | 3.64 ms borrowed / 10.95 ms owned | 12 / 78,064 | 8.32 / 12.19 |
| parse symbols | aarch64 | 1,081 | 2,263,883 | 159.68 | 41.65 | 60.6 ms borrowed / 71.3 ms owned | 12 / 78,064 | 8.32 / 12.19 |
| parse relocations | x86_64 | 2,459 | 7,363,347 | 482.73 | 87.27 | 9.98 ms | 15,370 | 15.44 |
| parse relocations | aarch64 | 2,463 | 7,363,347 | 482.73 | 87.27 | 103.8 ms | 15,370 | 15.44 |
| emit load (slice+reloc table) | x86_64 | 1,867 | 5,715,378 | 373.49 | 75.04 | 10.29 ms | 5,727 | 18.71 |
| emit load | aarch64 | 1,904 | 5,715,378 | 373.49 | 75.04 | 73.9 ms | 5,727 | 18.71 |
| emit relocate+concat | x86_64 | 2,682 | 7,855,342 | 587.11 | 75.04 | 38.83 ms naive / 10.71 ms positioned | 28,590 / 11,443 | 37.23 / 27.47 |
| emit relocate+concat | aarch64 | 2,146 | 7,855,342 | 587.11 | 75.04 | 150.6 ms naive / 98.6 ms positioned | 28,590 / 11,443 | 37.23 / 27.47 |
| copy probe | x86_64 | — | — | — | — | 2.02 ms borrowed / 344.2 ms cloning | 6,855 / 534,855 | 2.06 / 1,278.9 |
| copy probe | aarch64 | — | — | — | — | 2.44 ms borrowed / 889.3 ms cloning | 6,855 / 534,855 | 2.06 / 1,278.9 |

Ratios on quiet x86_64: parse symbols 212× Rust-borrowed wall (70× owned), 19×
Rust-borrowed bytes; parse relocations 246× wall, 479× allocations, 31× bytes;
emit load 181× wall, 998× allocations, 20× bytes; emit relocate+concat 69×
naive / 250× positioned wall, 686× positioned allocations, 21× bytes. On
aarch64 the same allocation ratios hold (allocation counts are
nearly architecture-independent, within 32 B per run) while wall ratios are
14-42× under the noisy host.
The Rust cloning kernel mirrors XSH's materialize-on-use value semantics: it
is 170× (x86_64) to 364× (aarch64) slower than borrowing and allocates 621×
the bytes.

Copy probes (`copy_probe2.xsh`, `copy_rules.xsh`, `modcopy/`, all `xsht
runtime-stats`; per call after subtracting the same-build baseline):

| Shape | allocs/call | bytes/call |
| --- | ---: | ---: |
| inline `layout.addresses[o][i]` / inline symbol field | 0.00 | 0.0 |
| `f_positions_len(t)` (length only) | 0.06 | 4.2 |
| `f_symbol_value(res, o, i)` / `f_obj_name` | 0.14 | 7.4 |
| `f_row(layout, o, i)` (List index through helper) | 1.06 | 77.0 |
| `f_bytes_unpack(b, at)` (Result-returning checked read) | 4.06 | 276.8 |
| is_dead-like, 130 / 650 / 1300 objects | 8.22 / 8.55 / 8.95 | 2,178 / 2,186 / 2,196 |
| xld-shaped `is_dead`, simple context, 130 / 1309 objects | 10.22 / 10.92 | 2,298 / 2,315 |
| xld-shaped `is_dead`, full xld `Place` enum, 130 / 1309 | 5.21 / 5.93 | 314 / 331 |
| xld-shaped `is_dead` in xld-like loop context, 1309 (200 syms, 40 secs) | 6.92 | 355 |
| xld-shaped `is_dead` in xld-like loop context, 1309 (60 syms, 40 secs) | 7.12 | 360 |
| `parts += [piece]` 1000 / 4000 pieces | 2,164 / 8,166 total | 148,505 / 558,809 |
| `parts = parts + [piece]` 1000 / 4000 pieces | 6,144 / 24,146 total | 318,425 / 1,222,745 |

Reading a field through a helper allocates 0.14-8.2 small values (7 B to 2.3 KB
per call) where the inline read allocates nothing; the number of allocations
per xld-shaped call (5-11) matches the 8.84 allocations/call measured in the
real xld `is_dead` profile, but the real 100 KB/call size follows the actual
closure's larger heterogeneous objects and lists, which the uniform synthetic
shapes do not reproduce. The controlled probes establish the copy rule and its
order; the xld profile establishes its real magnitude.

Appending to `List[Bytes]` with `+=` is linear (about 2 allocations and 140 B
per piece); `parts = parts + [piece]` costs about 6 allocations and 305 B per
append and 2.2× the bytes here, not quadratic in this probe.

## 7. Hypotheses and outcome

- **H1 (supported):** the memory and time gap is dominated by XSH substrate
  allocation/materalization in the generic evaluator, not by extra linker work.
  Evidence: 68.2 GB execution allocation for 36.7 MB inputs and 6.85 MB output;
  73% of allocated bytes and 14.3 s self in `is_dead`, `got_relaxation`,
  `section_address`; emit phase 51-58% of arm CPU and select 46% of x86 CPU.
- **H2 (supported on reduced kernels, unproven for xld):** a non-allocating
  borrowed aggregate read path plus flat typed arrays and positioned byte
  writes would cut the dominant costs without linker changes. Rust reference
  kernels are 15-31× fewer allocated bytes and 69-250× faster; a substrate
  prototype is needed to prove the xld-level effect.
- **H3 (rejected):** XSH process preparation baseline is negligible. It is
  209.5-218.1 MB peak RSS (45-52% of final peak) and 0.89-0.96 s CPU cold;
  warm prepared cache still uses 113.8 MB.
- **H4 (rejected for `parts = parts +`):** list concatenation is quadratic.
  Measured linear here; `+=` is the cheaper spelling.

## 8. Prioritized generic substrate proposals (no XSH changes made here)

Ranked by measured cost, representation first; all are generic (no linker
intrinsics), routed as upstream XSH proposals.

1. **P0 — Non-copying aggregate reads and calls in the generic evaluator**
   (borrowed/shared field and index access, argument passing without
   materializing aggregate values outside scalar-plan-fast sites).
   Evidence: 49.76 GB (73%) execution allocation bytes and 14.26 s self in
   three leaf functions in §5; 100 KB/call for a 4-lookup predicate; controlled
   copy probes §6; Rust borrow-vs-clone 170-364× and 621× bytes. Target: remove
   >90% of those 49.8 GB on the fixture. Disproof: a prototype that marks these
   fields borrowable still allocates them in the real xld shapes.
2. **P1 — Dense/flat typed arrays for homogeneous tables** (relocations,
   symbols, indices) instead of `List[Record]`/`List[List[Record]]` with one
   boxed Value per field. Evidence: parse relocations 7.36M allocations /
   482.7 MB vs Rust 15,370 / 15.4 MB; `read_relocations` 3.85M allocations /
   361.5 MB for 311,448 entries; emit load 5.72M / 373.5 MB vs Rust 5,727 /
   18.7 MB. Target: near Rust's bytes per record and packed loading.
3. **P2 — Zero-copy immutable byte views, positioned byte builders, and
   in-place integer field writes.** Evidence: `Bytes::slice` and
   `bytes.concat(List[Bytes])` cost 7.86M allocations / 587.1 MB for 5,716
   sections (1,374 allocations/section) and 2.4-2.7 s vs Rust positioned write
   10.7 ms / 27.5 MB; `encode` 241,766 calls allocate 1.08M values / 628.3 MB
   and `packed_64` a further 770k / 257.7 MB just to produce 8-byte fields.
   Target: `BytesView` (shared buffer, offset, length) with non-copying slice,
   a mutable builder with `write_at`/`copy_from` over a pre-sized buffer, and
   a write-integer primitive.
4. **P3 — Allocating-free checked scalar reads.** `fields.u32`/`u64` through
   `bytes.unpack_le` cost 5 allocations and ~2 KB per field (four call sites of
   344,276 calls each, 683 MB and 0.50 s per site) plus `bytes.unpack_le`
   2,189,266 calls at ~32 B each. A checked scalar reader returning an inline
   Option/Result without heap error values or boxed Results removes ~2.8 GB
   and ~2 s on the fixture. Also reduce `field_width`/`encoded` allocations
   (462/451 MB) similarly.
5. **P4 — Symbol/name interning and borrowed map keys.** 78,053 symbol names
   are decoded to fresh `Str` (`decode` 374.2 MB), `parse_symbols` 159.7 MB vs
   Rust borrowed 8.3 MB; `merge` `Map.get` 247,694 calls (122.2 MB attributed),
   `collect_entries` 1.96 s inclusive (265.2 MB), `at_of` 0.49 s. Intern names once and
   allow `&str`-like keys or byte-range keys in `Map`.
6. **P5 — Deterministic parallel reductions** across objects/sections for the
   50 s serial link on a 32-thread host; defer until P0-P2 reduce per-element
   traffic, since parallel copying would multiply allocation and memory costs
   and needs deterministic reduction order.
7. **P6 — Preparation memory and allocator telemetry.** XSH preparation alone
   peaks at 209-218 MB and 3.95M allocations (cold) and warm cache at 113.8 MB;
   `xsht runtime-stats` already gives allocation evidence; reducing prepared
   image live/peak memory and reporting peak memory alongside time belongs with
   the XSH-483/prepared-cache work (LAB-8).
8. **XLD-side proposal (not substrate):** an env-gated phase-timing hook
   (`XLD_TIMING` or `link.profile` entry point) around the boundaries marked
   in §4, keeping production CLI/schema untouched; and the x86_64 fixture
   parameterization patch (`xld-perf/fixture/xld-x86_64-fixture.patch`,
   `inputs.x86_64.tsv`). Both are offered to the XLD captain; no xld files were
   modified.

## 9. Deviations and limitations

- arm64 timings were taken on a shared host at load 57-87; phase CPU values
  move by ±15% between identical invocations (e.g. emit 22.73 vs 25.77 s,
  select 11.60 vs 9.75 s). Allocation counts and bytes are deterministic across
  runs and architectures (within 32 B on aarch64 vs x86_64 for the kernels).
- Docker Desktop bind-mounted object reads stall for seconds (virtiofs
  artifact, host CPU only 0.23 s); the `load` row from the bind run is not XSH
  and container-local numbers are reported for phases.
- `runtime-stats` adds allocation tracking; outputs are byte-identical, and
  wall time rises (x86_64 50.4 s plain vs 68.1 s tracked). Use plain
  instrumented runs for time and runtime-stats for allocations.
- mold's CPU time through `Status.usage` is near zero for its threads; do not
  compare CPU between mold and xld.
- Reduced kernels are synthetic uniform shapes, not real objects; they
  reproduce allocation order and ratios but not xld's exact per-record bytes.
  The xld-shaped modular reproduction matches the allocation count (5-11 vs
  8.84 per call) but not the 100 KB/call size; the real magnitude comes from
  the profile of xld itself.
- The full `xsh` application crate is excluded from the closure by compile
  budget (see the fixture doc); results describe the selected XSH runtime
  crate closure.
- The x86_64 closure was built by cross-compiling with the pinned image's
  x86_64 std; the pinned `xsh/test` digest `b95d844…` is not present on
  threadripper. Object counts differ between architectures (1,218 vs 1,309).
- No XSH substrate prototype was written; proposals are evidence-backed
  directions, not measured fixes.

## Addendum: landed x86_64 fixture on threadripper (2026-12-26)

xld main `9695f6c` (fixture target parameterization landed), pinned
`xld-lab:89a7affcdcd18ad6` image on threadripper (AMD Ryzen 9 9950X 16-core,
32 threads, Alpine 7.3.9), `TARGET=x86_64 sh dev/runtime-fixture/run.sh`, three
rounds. Manifest `inputs.x86_64.tsv` SHA-256 `8d6a5071…` (1,218 objects,
35,143,112 B), verify passes. Host load 54.67 -> 12.83 as an earlier score
refresh drained.

| Round | mold wall_ms / user_ms / RSS B | xld wall_ms / user_ms / RSS B |
| --- | --- | --- |
| 1 | 205 / 1 / 44,568,576 | 64,962 / 62,565 / 426,807,296 |
| 2 | 258 / 0 / 41,934,848 | 57,835 / 56,287 / 427,991,040 |
| 3 | 172 / 1 / 43,798,528 | 58,105 / 56,823 / 431,099,904 |

Mold output 6,419,640 B SHA-256 `a714b5ae…`; xld output 6,395,336 B SHA-256
`21156545…`; `compare` equivalent (segments 7, sections 39, symbols 2984,
entry 2171456); `behavior` status=match. Raw files:
`xld-perf/results/raw-x86-landed/`.
