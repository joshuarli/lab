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

## P0b prototype (2026-12-26)

Branch `exp/lab-p0b-iteration-borrow` `df7fc21db` on XSH master `803932977`;
patch `xld-perf/p0b/p0b-iteration-borrow.patch`; prototype README
`xld-perf/p0b/README.md`.

macOS aarch64 verification build, `for_loop_probe.xsh -- MODE 1000000`
(`xsht runtime-stats --json`, `XSH_PREPARED_CACHE=off`; JSON in
`xld-perf/p0b/`):

| Mode | build | peak bytes | alloc bytes | allocs | wall |
| --- | --- | ---: | ---: | ---: | ---: |
| len | master+#1669 | 33,561,052 | 33,565,056 | 126 | 0.25 s |
| for | master+#1669 | 65,559,932 | 65,565,449 | 131 | 0.41 s |
| len | P0b | 33,561,052 | 33,565,029 | 126 | 0.23 s |
| for | P0b | 33,561,052 | 33,565,422 | 130 | 0.35 s |

Native tests on the P0b build (shared-list, generic comprehension, typing
comprehensions, scalar iteration, root binding publication, negative index,
bound list arguments, inferred compound list append): 43 passed, 0 failed.

Paired xld fixture (xld main `ab69a58`, aarch64 closure 1,309 objects /
36,718,024 B from landed `prepare.sh`; base XSH `2e7444b0a` vs P0b `df7fc21db`
built verification-profile in `xsh-test:latest`; xld-lab
`89a7affcdcd18ad6`; alternating; container-local objects; raw
`xld-perf/p0b/results/raw-aarch64-p0b/`):

- 12/12 outputs identical (`f6adabb3016114fe...`), mold `d13d3ccd...`,
  compare equivalent for both builds, run stdout matches.
- Plain medians: wall 72,398 -> 56,244 ms, user 63,983 -> 53,037 ms, RSS
  539.5 -> 542.7 MB (host load varied 60-80 during the batch; timing is
  noisy and not attributed to the patch).
- Instrumented phase CPU (2 runs each): 42.17 -> 43.96 s (+1.79 s, within
  noise; emit 15.40 -> 15.66, merge 9.31 -> 9.79, select 7.91 -> 8.07).
- runtime-stats: exec alloc bytes 15,877,176,521 -> 15,787,980,151 (-89.2 MB,
  -0.56%); alloc count 92,540,517 -> 92,409,456 (-0.14%); exec peak unchanged
  (450.25 -> 450.25 MB); prep identical.
- Reading: P0b removes the reduced loop's +32 MB clone (2x peak), but on
  today's xld fixture it is a small allocation win (-0.6%) because P0 already
  removed the dominant row copies; it is the prerequisite for P1 dense-array
  iteration.
