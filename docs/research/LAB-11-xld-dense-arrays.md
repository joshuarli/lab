# LAB-11: Dense scalar lists and non-copying iteration for the XLD runtime fixture
Status: landed (merged XSH #1693); runtime-only fixture measured
Priority: P1
Effort: M

## Summary
Measure the per-element cost of scalar lists in the XSH runtime after P0 and
specify an internal dense representation for `List[Int] / List[UInt] /
List[Float] / List[Bool] / List[Int?]` behind the existing types, plus a
non-copying iteration fix for shared lists. Basis for an upstream XSH proposal
and prototype; keeps XLD's peak RSS target (391 MB tracked / 471 MB RSS on the
fixture) in view. Evidence:
[2026-12-26-xld-p1-baseline](../lab/evidence/refresh/2026-12-26-xld-p1-baseline.md),
kernels `xld-perf/p1/`.

## Motivation
- LAB-9 measured the xld fixture at 391 MB tracked peak / ~471 MB RSS and
  attributed 49.76 GB of execution allocation to three leaf functions; P0
  (#1669) removed 76% of execution allocation bytes and 27% of CPU but left
  RSS unchanged.
- Element cost today (master + #1669): 33.6 B per `Int` or `Int?` (a
  32-byte `LoweredValue` in a Vec); xld's `List[List[Int?]]` layout tables and
  `List[Record]` tables hold most of the live data.
- Iteration over a shared list clones it: a `for x in xs` loop over 1M ints
  adds 33.6 MB allocation and 32 MB peak.

## Proposal shape (sent to XSH captain)
- Internal `DenseList(Arc<DenseVec>)` behind existing scalar list types (no
  user-visible type change): `DenseVec::{Int(Vec<i64>), UInt(Vec<u64>),
  Float(Vec<f64>), Bool(Vec<bool>), OptInt(Vec<i64> + bitmap)}`; 8 B/element,
  8.125 B for `Int?`; COW like `SharedList`; same value semantics, prepared
  image tags, checker views; non-scalar/mixed lists stay `SharedList`.
- P0b: `ForItems`/`CompIterator::Items` hold `Arc<Vec<LoweredValue>>` + index
  instead of cloning into `Vec::into_iter()`.

## Measurements so far
See the evidence page: 33.6 B/element scalar; 61.4 B/cell rows (incl. row
headers); 45 B per row read after P0; for-loop clone +32 MB peak per 1M list.

## Decision
Measure first on reduced row/table kernels with a prototype branch disjoint
from #1669, then paired xld fixture; route through XSH captain.

### Addendum (2026-12-26): P0b iteration borrowing measured

The P0b prototype (`xld-perf/p0b/`, branch `exp/lab-p0b-iteration-borrow`
`df7fc21db` on XSH master `803932977`) keeps a shared list as `Arc` plus an
index while `ForItems`/`CompIterator::Items` iterate instead of cloning through
`lowered_list_items`.

- Reduced probe (macOS aarch64 verification build, `for_loop_probe.xsh`, 1M
  Int): `len` 33.56 MB peak / 33.57 MB alloc; `for` was 65.56 MB / 65.57 MB;
  P0b `for` is 33.56 MB / 33.57 MB (the +32 MB clone is gone), 43/43 native
  tests pass.
- Paired xld fixture (xld main `ab69a58`, base XSH `2e7444b0a` vs P0b
  `df7fc21db`, aarch64 closure, xld-lab, alternating 3 plain + 2 instrumented
  + 1 runtime-stats each, `XSH_PREPARED_CACHE=off`): outputs byte-identical
  (12/12 `f6adabb3...`, compare equivalent vs mold, run stdout matches).
  Execution allocation bytes 15,877,176,521 -> 15,787,980,151 (-89.2 MB,
  -0.56%); alloc count 92,540,517 -> 92,409,456 (-0.14%); tracked peak
  450.25 -> 450.25 MB; plain wall median 72,398 -> 56,244 ms and user median
  63,983 -> 53,037 ms (host load rose during the batch, so timing is noisy;
  phase CPU 42.17 -> 43.96 s is within noise, emit 15.40 -> 15.66 s).
  So on the current xld fixture P0b is a small allocation win (-0.6%), not a
  timing lever — P0 already removed the row-copy cost — while the reduced
  loop probe shows the 2x peak for loops over a shared list. It is still the
  right base for P1 (dense iteration must stay borrow-only).

### Addendum (2026-12-26): P1 dense-scalar-list prototype measured

Prototype branch `laputa-systems/xsh` `exp/lab-p1-dense-list` `2cf296b2b` on
master `65cb98da1` (includes #1669 and P0b #1688), patch
`xld-perf/p1/dense-prototype/dense-list.patch`. Internal `DenseList` behind
`List[Int]` / `List[Int?]` (i64 vector; `Int?` adds a 1-bit presence
bitmap), copy-on-write, chosen by comprehensions/literals at 16+ scalar
elements; all reads borrow-only (iteration through P0b's
`LoweredListItems::Dense`), `push`/`extend`/`+=` and element assignment stay
dense until a type change degrades to `List`. Evidence:
[2026-12-26-xld-p1-dense-prototype](lab/evidence/refresh/2026-12-26-xld-p1-dense-prototype.md).

Reduced kernels (macOS aarch64 verification build, `xsht runtime-stats`,
`XSH_PREPARED_CACHE=off`, raw JSON in
`xld-perf/p1/dense-prototype/results/raw-aarch64/`): 1M `Int` comprehension
peak 33.57 -> 8.40 MB (4.00x) and alloc 33.57 -> 8.41 MB (3.99x); 1M `Int?`
3.93x / 3.93x; 10k x 40 `Int?` rows peak 24.55 -> 8.93 MB (2.75x), alloc
1.50x; `sum_ints` 7.81x peak and 7.80x alloc (P0b removed the iteration
clone); `iter_rows` 2.73x / 1.87x; `slice_row` 2.71x / 1.56x; `mutate_rows`
2.71x / 1.45x; `read_index` 2.75x / 1.48x; `row_big` 3.90x / 3.71x.
Targeted native tests on the rebased build: 14 files, 516 passed, 0 failed.

Not ready to land: full `LoweredValue` wildcard audit + `cargo test --lib`,
prepared-image dense tag (currently aliases to `List`), `UInt`/`Float`/`Bool`
variants, and paired xld fixture measurement after it lands.

### Addendum (2026-12-26): P1 branch ready for review (XSH `9e6627846`)

`exp/lab-p1-dense-list` rebased on XSH master `2be6974b1` (`9e6627846`,
includes #1669, P0b #1688, #1686, #1689, #1690, #1691, #1692); patch
`xld-perf/p1/dense-prototype/dense-list.patch`; summary
`xld-perf/p1/dense-prototype/FINAL.md`. Review fixes from the XSH captain:
dense iteration through P0b's `LoweredListItems::Dense`, exhaustive
`LoweredValue` audit for Int/Int? consumers, Rust unit tests updated,
`size_of::<LoweredValue>() == 32` asserted, native `tests/xsh/dense-list-values.xsh`
(5 tests: aliasing, equality/JSON, require/patterns, slices/nested rows,
prepared-cache cold-to-warm round trip), Rust dense image round-trip test and
`tests/runtime/collections.rs::scalar_list_comprehensions_use_dense_storage`
ratchet with `tests/fixtures/runtime/dense-list-scalar-scaling.xsh`. Tagged
dense image encoding + malformed rejection filed as XSH-717 in `TODO.md`.

Verification on aarch64: `cargo test -p xsh --lib` 3735 passed / 0 failed /
15 ignored; three integration ratchets pass; 15 native files 123 passed;
`xsht check --summary .` 2408 files clean. Final kernels (master `2be6974b1` +
patch): 1M `Int` peak 4.00x / alloc 3.99x; 1M `Int?` 3.94x / 3.94x; 10k x 40
`Int?` rows peak 2.79x / alloc 1.53x.


### Addendum (2026-12-26): P1 merged at XSH `96ab6516f`; runtime-only fixture pair

XSH PR #1693 merged at master `96ab6516f` (runtime `ee2b34894`, docs
`c32310f42`), with the captain's quadratic-append fix (dense lists in
`list_sum_overwrites_left`, `ImmediateRow::AssignSum`,
`take_consumed_receiver` root branch, `take_consumed_list_operand`,
`lowered_shares_backing`, `lowered_sum_values` push_scalar, `from_list_items`
pre-check) and lint fixes. Paired runtime-only aarch64 xld fixture (xld
`f64114f` unchanged, no xld-side adoption; base XSH `2be6974b1` vs p1
`c32310f42` whose runtime equals merged `96ab6516f`; verification profile,
1,309-object closure, `xld-lab`, `XSH_PREPARED_CACHE=off`, alternating 3
plain + 2 `XLD_TIMING` + 1 `runtime-stats`; raw
`xld-perf/p1/dense-prototype/results/raw-aarch64-fixture/`, summary
`xld-perf/p1/dense-prototype/FIXTURE.md`):

- exec alloc bytes 14,994,764,453 → 14,998,283,729 (+0.02%, flat); alloc
  count −0.15%; exec peak 452,045,456 → 448,516,638 B (−0.78%); plain max RSS
  median 538.6 → 534.7 MB (−0.7%); prep identical; 12/12 outputs
  `f6adabb3…` byte-identical, compare equivalent vs mold.
- Timing was within host-load scatter (load 2.5–4.7): per-pair user deltas
  +4.5%, −20.5%, +31.1%; phase CPU totals 91.85/101.38 vs 86.51/119.82 s.
- Dense storage confirmed active on the Linux p1 build: 10k × 40 `Int?` rows
  probe peak 23.11 → 8.07 MB (2.86×), alloc 43.60 → 28.79 MB (1.51×); 1M
  scalar kernels remain 4.00× peak / 3.99× alloc from the prototype record.
- Reading: runtime-only P1 saves ~3.5 MB live on the fixture because xld's
  dense-eligible tables are its two 47,308-cell `List[List[Int?]]` layout
  tables (~3 MB at 32 B/cell); the 452 MB peak is records (symbols,
  relocations) and emit buffers. The xld lever is P2/P3 relocation-side
  byte APIs and xld-side table adoption, not runtime-only dense lists.

### Addendum (2026-12-27): XSH-717 dense image landings

XSH PR #1741 merged at master `ad9f3655c` (branch `3484bf323`):
`LoweredValue::DenseList` is a tagged prepared-image value
(`FullValueTag::DenseList = 20`, kind-tagged `DenseListPayload` with an
8-byte width word and a presence-bitmap length that decode, `verify` and
the structural pass refuse when wrong; prepared-constant tags 15/16 carry
the same checks), and `lower_prepared_literal` builds 16+ element `Int` /
`Int?` constant literals dense through `lowered_constant_list`. Old images
(plain `List` alias) still decode as lists. Measured in the counting-allocator
test over 20,000 cells: a 20,000-`Int` constant image is 160,009 B dense
against 180,005 B plain (−11.1%) and decodes into 160,040 B against
720,040 B (4.5× less); 500 × 40 `Int?` rows (one third null) are 170,505 B
against 129,169 B (+32.0%) and decode into 212,040 B against 678,472 B
(3.2× less). The reviewer kept the dense encoding for `OptInts` as well: the
image is a write-once cache artifact and warm-hit decode allocation and
retained memory are the figures that matter. Evidence:
`lab/evidence/refresh/2026-12-27-xsh717-dense-image.md`.

### Proposed follow-up (2026-12-28): dense `Bool` scalar lists

Not started; proposed to the XSH captain for a queue slot. XSH `TODO.md` has
no dense `UInt`/`Float`/`Bool` ticket. XLD main `ff3598c` uses `List[Bool]`
in 40 source lines: `resolve/gc.xsh` (per-object section `flags` and
`live: List[List[Bool]]`), `resolve/comdat.xsh` (`gone` per section,
`redirect` per symbol), `resolve/icf.xsh`, `layout/thunks.xsh`,
`report/trace.xsh`, `linker/versioning.xsh`, `resolve/select.xsh`,
`layout/merge.xsh`, `version/pattern.xsh`, `version/assign.xsh`,
`resolve/needed.xsh`, `script/tokens.xsh` (`List[Float]` has 1 line,
`List[UInt]` none). Today a `List[Bool]` element is a 32-byte `LoweredValue`,
so a per-symbol `redirect` list of a few thousand symbols is ~100 KB against
~1 bit per element dense. The follow-up would mirror P1/XSH-717: a
`DenseList::Bools` variant with a bitmap (or byte) buffer at the same
16-element threshold, the same copy-on-write and borrow-only read rules, the
same tagged image row and width/bitmap-length validation, and dense-Bool
affinity kernels on the reduced-kernel harness; expected to matter for the
per-symbol lists more than the per-section ones (many objects have fewer
than 16 sections). The XSH captain queued it as XSH-725 (P2, after the native-lex admission
campaign). Baseline sizing on pinned release `12ec751eb` (`xld-perf/dense-bool-proposal/`):
a 1,000,000-element `List[Bool]` comprehension peaks at 33,565,084 B and
allocates 33,572,679 B (32 B per element), against 8,399,260 B for the dense
`List[Int]` control; iterating it costs the same as building it. A per-symbol
`redirect`-like list costs 96 KB at 3,000 elements and 3.2 MB at 100,000;
10,000 x 40 Bool rows peak at 23,761,308 B. A bitmap at one bit per element
would be 125,000 B for the 1M buffer (about 268x less); the dense figures are
projections, not measurements, and the prototype is not built.

## Lab substrate lane handoff (2026-12-30, final wind-down)

- **Main SHA at handoff:** lab master `53c6be7d` (plus the commit adding this
  section). All of this lane's records are merged in lab master; nothing is
  uncommitted or on a branch.
- **Shipped (merged upstream):**
  - XSH #1669 at `2e7444b0a`: shared/frozen lists from comprehensions and
    literals (xld fixture allocation bytes 47.69 → 15.88 GB, CPU −18.4%).
  - XSH #1688 at `197d3da62`: iteration borrows shared lists (P0b).
  - XSH #1686, #1689, #1690, #1691, #1696: byte-native path accessors,
    `bytes.read_le`/`read_be`, inline method args, copy-on-write
    `bytes.with_le`/`with_be`/`with_bytes`, optional-fallback inlining.
  - XSH #1693 at `96ab6516f`: dense scalar lists (`Ints`, `OptInts`) with
    copy-on-write and borrow-only reads (1M `Int` 4.0× less peak/allocation).
  - **XSH #1741 at `ad9f3655c` (XSH-717):** tagged `FullValueTag::DenseList =
    20` image row with `DenseListPayload` (kind 0 Ints / 1 OptInts, 8-byte
    width word, count, element pairs; optional lists add the presence-bitmap
    word count and words), width/bitmap validation in `FullCodec::decode`/
    `verify` and the structural pass `verify_dense_value`, prepared-constant
    image tags 15/16 with the same checks, `lowered_constant_list` building
    16+ element `Int`/`Int?` `List` constants dense; old images still decode
    through the plain `List` alias. 20k-`Int` constant image 160,009 B dense
    vs 180,005 B plain (−11.1%), decode allocation 160,040 vs 720,040 B
    (4.5×); 500×40 `Int?` rows image 170,505 vs 129,169 B (+32.0%), decode
    allocation 212,040 vs 678,472 B (3.2×); warm-hit cache decode 0.47 ms.
    Evidence: `lab/evidence/refresh/2026-12-27-xsh717-dense-image.md`.
  - Interpreter-to-native boundary call-count sweep for XLD's native-coverage
    lane (XSH `ad9f3655c`, `XSH_NATIVE_BOUNDARY_STATS=1`): interpreted user
    slope 3,305 ns/call vs native 577 ns/call (−2,728 ns/call, −82.5%);
    boundary crossing 54–58 ns/call steady state; interpreted leaf ≈ 2,786
    ns/call. Harness `xld-perf/native-boundary/`, evidence
    `lab/evidence/refresh/2026-12-27-native-boundary-sweep.md`; folded into
    XLD `evaluation/native/README.md`.
  - Aarch64 xld fixture baseline re-recorded in a quiet window at xld
    `9eadfc7` (pin `release-12ec751eb`, image `xld-lab:933e2970f881ea6a`):
    xld wall 16.3–16.5 s (was 36.4 s under load), phase CPU ticks ~1,630 (was
    3,717), exec alloc bytes 7,604,246,965, output `f6adabb3…` unchanged,
    ratchet clean (`conformance/perf.tsv` aarch64 rows).
  - Threadripper scratch convention: `xld-perf/README.md` mounts
    `"$PWD/.work/tmp/xld-perf/..."`; no staged trees under `/home/josh`.
- **In flight:** none. Nothing is running on sentry, threadripper or m1-max
  from this lane; no worktrees, branches, containers or processes of the lane
  remain.
- **Queued / not started:** **XSH-725** (P2, open in `laputa-systems/xsh`
  `work/tickets/XSH-725.json`), dense `Bool` scalar lists for `DenseList`
  (`DenseList::Bools` bitmap/byte buffer at the 16-element threshold,
  copy-on-write, borrow-only reads, tagged image row with width/bitmap-length
  validation). XLD main uses `List[Bool]` in 40 source lines (gc, comdat,
  icf, thunks, trace, versioning, select, merge, pattern, assign, needed,
  tokens). Baseline sizing in `xld-perf/dense-bool-proposal/`
  (`lab/evidence/refresh/2026-12-28-dense-bool-baseline.md`): a 1M `List[Bool]`
  comprehension peaks at 33,565,084 B (32 B/element) against 8,399,260 B for
  the dense `List[Int]` control (4.0×); a redirect-like list costs 96 KB at
  3,000 and 3.2 MB at 100,000 elements; a 1-bit bitmap projects to 125,000 B
  for the 1M buffer (projection, not measured). Priority after the XSH
  native-lex admission campaign; no in-tree code until a slot is given.
- **Blocked:** nothing. XSH-725 waits on an XSH captain slot; xld-side
  P2/P3 adoption measurement waits on XLD asking for a paired run.
- **Next step:** when the XSH captain opens an XSH-725 slot, prototype
  `DenseList::Bools` mirroring P1 + XSH-717 (bitmap buffer, threshold 16,
  `Arc::make_mut`, borrow-only reads, image row with width/bitmap checks),
  then measure on the reduced-kernel harness (`xld-perf/dense-bool-proposal/
  probe.xsh` modes) against the wide baseline above and hand the branch to
  the XSH captain for review.
- **How to resume:** work on sentry (`~/repos/lab` master; `git fetch` first
  — the shared checkout lags origin while other lanes push). Rebuild what a
  run needs: `xld-lab:*` images build on demand through `sh dev/lab.sh` in
  `~/repos/laputa-systems/xld` (use `DOCKER_CONTEXT=ctrs`; start the engine
  with `~/.local/bin/ctrs engine start` if stopped); the aarch64 fixture is
  `sh dev/perf.sh --target aarch64 --rounds 3` (objects re-prepare from xld
  `dev/runtime-fixture/prepare.sh`); the threadripper fixture objects are
  regenerated per `xld-perf/README.md` (staging under
  `.work/tmp/xld-perf`). m1-max is retired; threadripper scratch belongs
  under the owning repo's `.work/tmp/<lane>/` only.
