# LAB-9: Where does executing a fleet-scale linker in XSH spend its memory and CPU, and which generic substrate costs dominate?
Status: completed
Priority: P2 (assumed)
Effort: M

## Summary
Measure the XLD runtime-fixture link (1,309 independently compiled XSH runtime
objects, 36.7 MB, aarch64, and the x86_64 parameterization) inside the pinned
XSH lab, attribute wall/CPU, peak RSS, allocation traffic, byte copying,
collection/representation overhead and process baseline to phases, and reduce
the dominant costs to standalone XSH reproductions with equivalent Rust
reference kernels. Decide which generic XSH substrate improvements to propose
upstream, representation and algorithmic complexity first. Receiving owners:
XSH runtime/prepared-image owners (substrate proposals), XLD campaign owner
(fixture parameterization and timing hook). Evidence:
[2026-12-25-xld-substrate](../lab/evidence/refresh/2026-12-25-xld-substrate.md);
harness and raw results: `xld-perf/`.

## Motivation
- The runtime fixture ([xld docs/runtime-fixture.md](https://github.com/laputa-systems/xld/blob/c6a59fe9fc57c0fefafcb3fb84653f55d077afa4/docs/runtime-fixture.md))
  links the selected XSH runtime crate closure with `xld` and mold. Reported on
  2026-12-25: xld peak RSS 356.1 MB vs mold 36 MB (9.9×), wall 52.57 s vs
  3.13 s; no phase breakdown, no allocator attribution.
- The xld roadmap lists potential substrate gaps (checked arithmetic/bit ops,
  zero-copy immutable byte ranges, bounded mutable byte builders/positioned
  writes, compact typed arrays, symbol interning, deterministic parallel
  reductions, allocator telemetry) without measurements.
- Principal direction (2026-12-25): do not interrupt the correctness campaign;
  start a parallel lab characterization lane using the existing fixture;
  separate XSH process baseline from marginal linker memory; reproduce dominant
  costs in standalone XSH with Rust reference kernels; prioritize generic data
  representation and algorithmic proposals, no linker-specific intrinsics, no
  PGO, no premature linker optimization.

## Design
- **Hypotheses and disproof.**
  - H1: the gap is dominated by XSH substrate allocation/materialization in the
    generic evaluator, not by extra linker work. Disproved if allocation bytes
    sit in non-copying algorithmic loops or if xld's instruction work is
    comparable to mold's.
  - H2: non-allocating aggregate reads plus flat typed arrays and positioned
    byte writes would remove most of the cost without linker changes.
    Disproved if reduced Rust kernels are within 2× of XSH bytes/time, or if a
    substrate prototype leaves the fixture cost unchanged.
  - H3: the XSH process/preparation baseline is negligible. Disproved by
    measuring the interpreter and cold/warm prepared-cache floors.
  - H4: list concatenation (`parts + [piece]`) is quadratic. Tested directly.
- **Scope and non-goals.** Read-only measurement of the pinned xld tree
  (`c6a59fe`, reported-commit `bd1980b`) in the pinned lab image
  (`xld-lab:89a7affcdcd18ad6`); disposable instrumented copy only. No changes
  to xld, XSH, the linker algorithm, default linker, or system. No PGO, no
  linker-specific native intrinsics. x86_64 is measured paired on threadripper
  with a parameterized fixture proposal, not an xld repo change.
- **Inputs.** xld `c6a59fe9fc57c0fefafcb3fb84653f55d077afa4` and `bd1980b`;
  aarch64 fixture manifest SHA-256 `3fe693c4…` (1,309 objects, 36,718,024 B);
  XSH closure source `8f648bcc`; pinned runtime pair be6de066 (`xsh`
  `693c4a…`, `xsht` `a5e320…`), mold `8293c8b`; `inputs.x86_64.tsv` SHA-256
  `2ce04e6b…` (1,218 objects, 35,143,112 B); synthetic kernel data from
  `xld-perf/repro/gen_data.py` with pinned image SHA-256s (see evidence page
  §1-§6).
- **Method.** (1) Paired mold/xld fixture runs (same argv, same container) and
  floor probes (`--startup`, empty script, `xld --version` cold/warm). (2)
  `xsht runtime-stats --json` totals and `xsht profile --json` self/exclusive
  attribution. (3) Disposable copy with phase marks (monotonic ns, `/proc`
  cpu ticks, VmRSS/VmHWM) at each pipeline boundary, from both the bind mount
  and container-local objects. (4) Reduced standalone XSH kernels for parse,
  emit and copy shapes with equivalent Rust reference kernels compiled by the
  pinned toolchain and run on the same synthetic data. (5) x86_64 closure
  build, paired runs and instrumented/runtime-stats on threadripper.
- **Must hold.** Outputs byte-identical for unmodified vs instrumented vs
  runtime-stats xld (checked SHA-256); semantic and behavior checks pass for
  all fixture pairs; no network in containers; no production CLI/schema change
  in xld; no XSH repository change; raw evidence committed under
  `xld-perf/results/`.
- **Budget and stops.** CPU only, zero model spend; bounded per-run batches;
  stop when phases, allocations, reduced reproductions and prioritized
  proposals are recorded and reproducible; no substrate prototype in this
  task.
- **Decision rule.** Adopt P0-P4 as upstream proposals if the dominant sites
  are generic representation/copying costs with reduced-kernel evidence; defer
  parallel reductions until representation work; report baseline share; file a
  fixture patch and timing-hook proposal for xld; record limitations.

## Alternatives considered
- Reading mold's phase profile as the target: mold is multithreaded, its
  `getrusage` CPU is near zero here and its work is the same algorithm; the
  paired wall/RSS gap and XSH allocation attribution are the discriminating
  measurement.
- Tuning the interpreter (dispatch, inline caches): the profile shows the
  cost is allocated bytes and copies (68.2 GB for 36.7 MB input), not
  instruction dispatch; representation changes have larger, more direct
  leverage.
- Optimizing xld's linker code first (e.g. caching `is_dead` results): would
  mask generic substrate costs and add linker-specific work; the principal
  asked for generic proposals first.

## Open questions
- The exact runtime rule that chooses the optimized scalar-plan/in-place path
  versus the copying generic path was not isolated: the reduced modular
  reproduction matches the per-call allocation count (5-11 vs 8.84) but not
  the real 100 KB/call size; the trigger appears to depend on record shapes /
  call contexts in the real closure. A substrate prototype remains the
  decisive test for H2.
- Whether deterministic parallel reductions pay off after representation
  changes is unmeasured.

## Decision
**Completed and adopt P0-P4 as generic upstream XSH proposals; defer P5;
report P6 (preparation memory) to the prepared-cache work; deliver an xld
fixture x86_64 patch and timing-hook proposal to the XLD captain.** No XSH or
xld repository file was changed. Numbers and raw outputs:
[evidence](../lab/evidence/refresh/2026-12-25-xld-substrate.md) and
`xld-perf/results/`.

### Measured facts
- **Reproduction.** `bd1980b` reproduces the reported output bytes (7,607,320)
  and SHA-256 exactly and peak RSS within 0.2% (356.8 MB vs 356.1 MB); wall/CPU
  vary with shared-host load (our 40.9 s wall / 39.5 s user vs reported
  52.6 s / 28.2 s). `c6a59fe` closes the `.gcc_except_table` split (output
  6,848,720 B, +0.31% over mold) and links with 471.2 MB peak RSS / 43.7 s wall
  / 41.1 s user vs mold 36.2 MB / 1.06 s wall on aarch64. x86_64 (quiet
  threadripper) paired: xld 415-419 MB / 43.3-51.1 s user vs mold 40.6-41.7 MB
  / 0.13-0.26 s wall, 3/3 runs pass, output +384 B.
- **XSH baseline.** Interpreter startup 20.6 MB (arm64) / 23.7 MB (x86_64).
  Cold `xld --version` preparation peaks at 209-218 MB RSS (0.89-0.96 s CPU,
  3.95M allocations / 1.02 GB) — 45-52% of the full-link peak and 5.8× mold's
  entire peak; warm prepared-cache hit is still 113.8 MB / 0.17 s user.
- **Allocation traffic.** Full link execution: 74,956,467 allocations /
  68,208,434,021 B (arm64), 392.2 MB tracked peak, 42.8 s CPU; x86_64
  91,053,759 / 62,176,663,593 B. 174× peak-to-traffic churn. Profile self
  attribution: `is_dead` 23,351.9 MB (232,622 calls, 100 KB/call, 6.80 s self),
  `got_relaxation` 17,468.9 MB (241,871 calls, 72 KB/call, 5.00 s),
  `section_address` 8,938.7 MB (85,852 calls, 104 KB/call, 2.46 s); the three
  leaf functions are 49.76 GB (73%) of execution allocation and 14.26 s self.
  `relocated` inclusive 53.9 GB / 28.55 s; `image.image` 57.34 GB / 31.01 s;
  `select_with_roots` 6.12 GB / 10.66 s; `parse` 5.97 GB / 8.41 s.
  `fields.u32`/`u64` cost ~2 KB and 5 allocations per 24-byte field read across
  four call sites in `read_relocations`.
- **Phase CPU and memory.** aarch64 (local objects, 44.2 s CPU): emit 58.3%
  (25.77 s), select+parse 22.1% (9.75 s), merge 7.0%, resolve 2.6%, gc 2.6%,
  prep 2.2%, prepass 2.0%, layout 1.6%, dynamic 1.0%. RSS after phases: 58 MB
  at link start, 278 MB after select, 320 after gc, 415 after merge, 438 after
  resolve, 467 at emit. x86_64 (50.4 s wall / 51.2 s CPU): select 46.4%, emit
  35.0%, merge 6.9%, gc 3.0%; peak 423.5 MB HWM.
- **Reduced kernels (quiet x86_64, XSH wall vs Rust internal; bytes XSH vs
  Rust).** Parse symbols 771 ms / 159.68 MB / 2.26M allocations vs Rust
  borrowed 3.64 ms / 8.32 MB / 12 allocations (212× wall, 19× bytes) and owned
  10.95 ms / 12.19 MB; parse relocations 2,459 ms / 482.73 MB / 7.36M vs
  9.98 ms / 15.44 MB / 15,370 (246× wall, 479× allocations, 31× bytes); emit
  load 1,867 ms / 373.49 MB / 5.72M vs 10.29 ms / 18.71 MB / 5,727; emit
  relocate+concat 2,682 ms / 587.11 MB / 7.86M vs Rust naïve 38.8 ms / 37.23
  MB and positioned 10.7 ms / 27.47 MB (250× wall vs positioned, 686×
  allocations, 21× bytes). aarch64 allocation counts identical; wall 15-42×
  under host load 5-87. Rust cloning mirror (copy semantics) is 170-364×
  slower and 621× bytes than borrowing. Copy probes: inline reads allocate 0;
  helper reads allocate 0.06-8.2 small allocations (4 B-2.3 KB) per call.
- **Hypotheses.** H1 supported; H2 supported on reduced kernels, unproven for
  xld; H3 rejected (preparation is ~half the peak); H4 rejected (both append
  forms linear here; `+=` cheaper at ~140 B/append vs ~305 B).

### Prioritized generic proposals (routed upstream; nothing merged)
1. **P0 Non-copying aggregate reads and calls** in the generic evaluator
   (borrowed/shared field and index reads, argument passing without
   materializing Lists/Bytes/records outside scalar-plan sites). Targets the
   49.76 GB / 14.26 s leaf cost. Evidence: profile §5, copy probes §6,
   borrow-vs-clone ratio. Disproof: a substrate prototype that still allocates
   these shapes in xld.
2. **P1 Dense/flat typed arrays** for homogeneous tables (relocations,
   symbols, index maps) instead of `List[Record]`/`List[List[Record]]` with
   boxed Values; 31× lower allocation bytes and 479× fewer allocations in
   equivalent Rust.
3. **P2 Zero-copy immutable byte views, positioned mutable byte builders, and
   in-place integer field writes.** Bytes slices/concats cost 7.86M
   allocations and 587 MB for 5,716 sections (1,374/section); `encode` +
   packing allocate ~886 MB for 241,766 8-byte fields; Rust positioned write
   is 10.7 ms vs 2,682 ms.
4. **P3 Allocation-free checked scalar reads** (fields.u32/u64 and
   `bytes.unpack_le` currently cost ~2 KB per read; ~2.8 GB and ~2 s).
5. **P4 Symbol/name interning and borrowed map keys** (`decode` 374 MB for
   111k names; parse symbols 20× Rust borrowed bytes; `merge` `Map.get`
   247,694 calls (122.2 MB), `collect_entries` 1.96 s inclusive).
6. **P5 Deterministic parallel reductions** — defer until P0-P2 reduce
   per-element allocation traffic.
7. **P6 Preparation memory telemetry/reduction** — route to XSH-483/prepared
   cache work (LAB-8): 209-218 MB cold, 113.8 MB warm.
8. **XLD-side:** env-gated `XLD_TIMING`/`link.profile` phase marks (production
   CLI/schema untouched) and the x86_64 fixture parameterization patch
   `xld-perf/fixture/xld-x86_64-fixture.patch` with `inputs.x86_64.tsv`.

### Limitations
Shared-host arm64 timing noise (load 5-87); Docker Desktop bind-mount I/O
stalls; runtime-stats adds allocation instrumentation (outputs byte-identical);
mold CPU accounting unreliable; reduced kernels are synthetic shapes, matching
allocation counts but not the real per-call byte size; full `xsh` application
crate excluded from the closure; x86_64 object set differs from aarch64; no
substrate prototype measured. Reopen the question when an XSH prototype of P0
or P1 is available to rerun the fixture, or when a new workload shows a
different cost distribution.

### Addendum (2026-12-25): P0 prototype measured

The P0 prototype (freezing comprehension- and literal-built lists at
construction as copy-on-write shared lists) is recorded in
[LAB-10](LAB-10-xld-substrate-prototype.md) with the paired xld fixture
measurements before/after. The patch is an isolated experimental XSH branch
and draft PR; xld and XSH master were not changed.

### Addendum (2026-12-26): x86_64 fixture parameterization landed and verified

The XLD captain landed the parameterization on xld main at `9695f6c`
(`TARGET=aarch64|x86_64 sh dev/runtime-fixture/run.sh`, committed
`inputs.x86_64.tsv` SHA-256
`8d6a5071c5fe09ef91e41bc625f2b012d03bda9d550cdd8b5b3ac69ed55d7ca0`, 1,218
objects, 35,143,112 B; header aligned to `# rustc ..., target
x86_64-unknown-linux-musl`). Running the landed script end to end on
threadripper (AMD Ryzen 9 9950X 16-core, 32 threads, Alpine 7.3.9, pinned
`xld-lab:89a7affcdcd18ad6` image; host load 55 -> 13 while a score refresh
finished) gives 3 paired rounds, all passing verify, compare and behavior:

| Round | mold wall ms / RSS MB | xld wall ms / user ms / RSS MB | output B (xld vs mold) |
| --- | --- | --- | --- |
| 1 (pre load 54.7) | 205 / 44.6 | 64,962 / 62,565 / 426.8 | 6,395,336 vs 6,419,640 |
| 2 (pre load 20.0) | 258 / 41.9 | 57,835 / 56,287 / 428.0 | same |
| 3 (pre load 12.8) | 172 / 43.8 | 58,105 / 56,823 / 431.1 | same |

xld output SHA-256 `21156545…`, mold `a714b5ae…`; `compare.xsh` reports
`equivalent semantics: segments 7 sections 39 symbols 2984 entry 2171456`;
both outputs print the expected runtime line. The x86_64 closure is 3.4%
smaller in output and xld's output is now 24,304 B (-0.38%) below mold's
(LAB-9 measured +384 B at xld `c6a59fe`). Peak RSS ratio xld/mold is
9.6-10.2x, consistent with LAB-9's 415-419 MB on the same host at lower load.
The fixture's x86_64 path is reproducible from the landed xld script
(`xld-perf/results/raw-x86-landed/`); this run used the pinned release pair
(no P0 prototype), so it is the pre-prototype x86_64 baseline.
