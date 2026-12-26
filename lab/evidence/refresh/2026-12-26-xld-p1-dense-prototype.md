# Dense scalar-list prototype measurements (LAB-11 P1)

Recorded 2026-12-26 on the shared macOS aarch64 host, `verification` profile,
`xsht runtime-stats --json`, `XSH_PREPARED_CACHE=off`. Prototype branch
`laputa-systems/xsh` `exp/lab-p1-dense-list` `2cf296b2b` (rebased on master
`65cb98da1`; includes #1669 at `2e7444b0a` and P0b #1688 at `197d3da62`),
measured on `197d3da62` + the same patch; patch
`xld-perf/p1/dense-prototype/dense-list.patch`; raw JSON
`xld-perf/p1/dense-prototype/results/raw-aarch64/`; baseline
`xld-perf/p1/results/raw-aarch64/`; table and notes in
`xld-perf/p1/dense-prototype/README.md`.

## Shape

Internal `DenseList` behind existing `List[Int]` / `List[Int?]` (no
user-visible type change): `Ints(Arc<Vec<i64>>)` 8 B/element, `OptInts(Arc<{
values: Vec<i64>, present: Vec<u64>}>)` 8 B + 1 bit/element, copy-on-write via
`Arc::make_mut`. Chosen by the list builder (comprehension and literals) at
16+ scalar elements; non-scalar or spliced elements degrade to the ordinary
`Vec<LoweredValue>`. Reads are borrow-only (index, get, len, first/last,
slice, equality, membership, `for`/comprehension iteration via P0b's
`LoweredListItems`, `json.encode`, patterns, type checks, schema require);
`push`/`extend`/`+=` and element assignment stay in dense storage until a
type-changing write degrades the list.

## Reduced kernels vs baseline

Peak tracked bytes and execution allocation bytes (baseline: master + #1669;
dense: with P0b + prototype):

| Probe | base peak | dense peak | ratio | base alloc | dense alloc | ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ints 1M | 33,565,588 | 8,399,764 | 4.00x | 33,571,655 | 8,406,226 | 3.99x |
| opts 1M | 33,566,036 | 8,531,260 | 3.93x | 33,572,263 | 8,537,882 | 3.93x |
| rows 10k x 40 | 24,546,836 | 8,927,372 | 2.75x | 46,371,377 | 30,935,508 | 1.50x |
| rows_append | 21,415,968 | 4,535,456 | 4.72x | 34,539,949 | 38,140,320 | 0.91x |
| row_big | 13,153,300 | 3,373,860 | 3.90x | 13,376,923 | 3,601,030 | 3.71x |
| read_index | 2,367,932 | 861,620 | 2.75x | 4,541,801 | 3,067,124 | 1.48x |
| sum_ints 1M | 65,564,844 | 8,400,228 | 7.81x | 65,571,039 | 8,405,615 | 7.80x |
| sum_opts 1M | 65,565,292 | 8,531,444 | 7.69x | 65,571,647 | 8,537,271 | 7.68x |
| iter_rows | 24,029,372 | 8,795,916 | 2.73x | 59,765,430 | 31,922,758 | 1.87x |
| slice_row | 23,839,492 | 8,796,116 | 2.71x | 51,045,347 | 32,802,675 | 1.56x |
| mutate_rows | 23,839,116 | 8,796,092 | 2.71x | 47,529,447 | 32,803,751 | 1.45x |
| for_loop len 1M | 33,561,052 | 8,395,252 | 4.00x | 33,565,056 | 8,399,632 | 4.00x |
| for_loop for 1M | 65,559,932 | 8,395,252 | 7.81x | 65,565,449 | 8,400,025 | 7.81x |

`sum_ints` / `sum_opts` / `for_loop for` reach 7.7-7.8x now that iteration
borrows dense storage through P0b; before P0b they were 1.6x because the loop
materialized 32-byte elements.

## Tests

Targeted native files (shared-list, list growth/assignment, bound list
arguments, generic comprehension list builds, append aliasing, inferred
compound append, JSON decode/require boundaries, decoder patterns, compact
binding publication, callable lists, slicing): 14 files, 516 passed, 0 failed.
Rust unit tests updated for dense storage were not re-run on this branch.

## Open before landing

- Exhaustive `LoweredValue` match audit and full `cargo test --lib` run.
- Prepared-image dense tag (currently aliased to `List`; warm-hit decode
  materializes but is correct); malformed image rejection and image delta.
- `UInt` / `Float` / `Bool` dense variants.


## Merged P1 and paired runtime-only xld fixture (2026-12-26)

XSH PR #1693 merged at master `96ab6516f` (runtime `ee2b34894` + docs
`c32310f42`). Paired runtime-only aarch64 xld fixture (xld `f64114f`
unmodified, so this is the runtime-only baseline the principal asked to
separate from xld-side adoption): base XSH `2be6974b1` vs p1 `c32310f42`
(runtime identical to merged master; #1695 between them touches only
`xsh-archive` and dev tests), both `verification` profile in `xsh-test`
image, 1,309-object closure verified, `xld-lab`, alternating 3 plain + 2
`XLD_TIMING` + 1 `runtime-stats` each, `XSH_PREPARED_CACHE=off`, host load
2.5–4.7. Raw: `xld-perf/p1/dense-prototype/results/raw-aarch64-fixture/`;
summary `xld-perf/p1/dense-prototype/FIXTURE.md`.

| Metric | base `2be6974b1` | p1 `c32310f42` | delta |
| --- | ---: | ---: | ---: |
| exec alloc bytes | 14,994,764,453 | 14,998,283,729 | +0.02% |
| exec alloc count | 72,651,461 | 72,541,814 | −0.15% |
| exec peak bytes | 452,045,456 | 448,516,638 | −0.78% |
| prep alloc bytes / count | 1,755,592,596 / 6,083,067 | identical | — |
| plain max RSS median | 538.6 MB | 534.7 MB | −0.7% |
| outputs (12/12) | `f6adabb3…` | `f6adabb3…` | identical |

Timing is within noise (plain user deltas +4.5%, −20.5%, +31.1% by pair;
instrumented phase totals 91.85/101.38 vs 86.51/119.82 s). Dense storage is
active on this Linux `xsht-p1` build (rows probe 10k × 40: peak 23.11 → 8.07
MB, 2.86×; alloc 43.60 → 28.79 MB, 1.51×). On the fixture the saved live
memory is ~3.5 MB because xld's dense-eligible tables are its two 47,308-cell
layout tables (~3 MB at 32 B/cell) and the 452 MB peak is dominated by
records (symbols, relocations) and emit buffers; the 4× win needs large scalar
lists or xld-side adoption.
