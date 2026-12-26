# Dense-table element costs and shared-list iteration (LAB-11 baseline)

Recorded 2026-12-26 on the shared macOS aarch64 host with the XSH runtime at
master `1e120b4f4` + PR #1669 (`exp/lab9-noncopy-reads` `2cfb3b4a3`),
`verification` profile, `xsht runtime-stats --json`, `XSH_PREPARED_CACHE=off`.
Raw JSON: `xld-perf/p1/results/raw-aarch64/`; probes
`xld-perf/p1/{table_probe,table_probe2,for_loop_probe}.xsh`; table in
`xld-perf/p1/README.md`.

## Scalar element cost (P1 evidence)

| Probe | Shape | allocs | bytes | peak | per element |
| --- | --- | ---: | ---: | ---: | ---: |
| ints | 1M Int comprehension | 220 | 33,571,655 | 33,565,588 | 33.6 B |
| opts | 1M Int? comprehension (1/3 null) | 228 | 33,572,263 | 33,566,036 | 33.6 B |
| row_big | 100 x 4,000 Int? | 3,454 | 13,376,923 | 13,153,300 | 32.9 B |
| rows | 10k x 40 Int? comprehension | 252,053 | 46,371,377 | 24,546,836 | 61.4 B/cell |
| rows_append | 10k x 40 Int? with += | 470,204 | 34,539,949 | 21,415,968 | 53.5 B/cell |
| read_index | 100k row reads on 1k x 40 | 25,438 | 4,541,801 | 2,367,932 | 45 B/read |
| iter_rows | sum 10k x 40 by iteration | 272,024 | 59,765,430 | 24,029,372 | — |
| slice_row | 10k slices of 16 cells | 272,023 | 51,045,347 | 23,839,492 | — |
| mutate_rows | 10k cell writes | 272,162 | 47,529,447 | 23,839,116 | — |

`LoweredValue` is 32 B per scalar, so Int and Int? both cost 33.6 B/element in
a `Vec`. Dense i64 is 8 B and an Int? presence bitmap 1 bit (8.125 B/unit).

## Shared-list iteration clone (P0 follow-up)

| Probe | allocs | bytes | peak | wall |
| --- | ---: | ---: | ---: | ---: |
| len (construct 1M, xs.len()) | 126 | 33,565,056 | 33,561,052 | 0.25 s |
| for (same + for x in xs sum) | 131 | 65,565,449 | 65,559,932 | 0.41 s |

The loop adds 33.56 MB allocation bytes and 32.0 MB peak: `lowered_list_items`
clones a shared list (`clone_shared_items`) for `for` loops and comprehensions
when it cannot unwrap the Arc (P0 freed the values, not iteration). Candidate
P0b: hold the `Arc` with an index in `ForItems`/`CompIterator::Items`.
