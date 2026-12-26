# P1 dense typed arrays: baseline element-cost probe (`LAB-11`)

Reduced measurements behind the LAB-9/LAB-10 P1 proposal: what a scalar and
nullable scalar element costs today on the XSH runtime with P0 (#1669) applied
(master `1e120b4f4` + `exp/lab9-noncopy-reads` `2cfb3b4a3`), built as the
`verification` profile on the shared aarch64 host.

Probes (`table_probe.xsh`, `table_probe2.xsh`) run with
`xsht runtime-stats --json`; raw JSON in `results/raw-aarch64/`.

| Probe | Shape | Execution allocations | Execution bytes | Tracked peak | Bytes/element |
| --- | --- | ---: | ---: | ---: | ---: |
| `ints` | 1,000,000 `Int` comprehension | 220 | 33,571,655 | 33,565,588 | 33.6 B |
| `opts` | 1,000,000 `Int?` comprehension (1/3 null) | 228 | 33,572,263 | 33,566,036 | 33.6 B |
| `sum_ints` | 1,000,000 `Int`, created then summed | 212 | 65,571,039 | 65,564,844 | 65.6 B peak |
| `sum_opts` | 1,000,000 `Int?`, created then summed | 220 | 65,571,647 | 65,565,292 | 65.6 B peak |
| `row_big` | 100 rows × 4,000 `Int?` | 3,454 | 13,376,923 | 13,153,300 | 32.9 B |
| `rows` | 10,000 rows × 40 `Int?`, comprehension | 252,053 | 46,371,377 | 24,546,836 | 61.4 B/cell incl. rows |
| `rows_append` | same rows, built with `+=` | 470,204 | 34,539,949 | 21,415,968 | 53.5 B/cell |
| `iter_rows` | 10,000 × 40 cells summed by iteration | 272,024 | 59,765,430 | 24,029,372 | — |
| `slice_row` | 10,000 row slices `[4..20]` | 272,023 | 51,045,347 | 23,839,492 | — |
| `mutate_rows` | 10,000 single cell writes `rows[i][2] = k` | 272,162 | 47,529,447 | 23,839,116 | — |
| `read_index` | 100,000 row index reads on 1,000 × 40 | 25,438 | 4,541,801 | 2,367,932 | 45 B/read |
| `for_loop len` | 1,000,000 `Int` created, `xs.len()` | 126 | 33,565,056 | 33,561,052 | 33.6 B |
| `for_loop for` | same + `for x in xs { sum += x }` | 131 | 65,565,449 | 65,559,932 | 65.6 B peak (+32 MB clone) |

The `32 B` element is `LoweredValue` (tag + payload) inside a `Vec` buffer;
`Int?` costs the same as `Int` (in-place null vs int tag). Construction traffic
is about 2× the live vector because the vector grows while the comprehension
runs. P0 (#1669) already removed the row-copy cost on reads: `read_index`
allocates 45 B/read instead of the 128 KB/row of the pre-P0 build.

A separate P0 follow-up found by `for_loop_probe.xsh`: iterating a shared list
with `for x in xs` (and comprehension `for x in xs`) calls
`lowered_list_items`, which clones the whole shared vector when
`Arc::try_unwrap` fails; a 1M-element list adds +32.0 MB peak and +33.6 MB
allocation bytes for the loop. `ForItems`/`CompIterator::Items` holding the
`Arc` plus an index would remove it (candidate P0b branch, measured on the
same verification build).

Dense target for `List[Int]` / `List[Int?]` behind the existing type:
8 B per `Int` or `UInt`/`Float`, 1 bit null presence bitmap for `Int?`
(8.125 B/element), 1 B for `Bool` — 4× smaller live memory and construction
traffic than the current 32 B element for the same value semantics (COW like
`SharedList`). xld's layout tables (`List[List[Int?]]`, 47,308 sections over
1,309 objects) and the 391 MB tracked / 471 MB RSS fixture peak are the target.

## Commands

```sh
XSHT=target/aarch64-apple-darwin/verification/xsht   # master + #1669
export XSH_PREPARED_CACHE=off
for spec in "ints 1000000" "opts 1000000" "rows 10000" "rows_append 10000" \
            "row_big 100" "read_index 1000"; do
  set -- $spec
  $XSHT runtime-stats --json /tmp/p1-$1-$2.json xld-perf/p1/table_probe.xsh -- $1 $2
done
for spec in "sum_ints 1000000" "sum_opts 1000000" "iter_rows 10000" \
            "slice_row 10000" "mutate_rows 10000"; do
  set -- $spec
  $XSHT runtime-stats --json /tmp/p1-$1-$2.json xld-perf/p1/table_probe2.xsh -- $1 $2
done
```
