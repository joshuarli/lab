# P1: dense scalar lists behind `List[Int]` / `List[Int?]`

Prototype branch: `laputa-systems/xsh` `exp/lab-p1-dense-list` `2cf296b2b` (rebased
on master `65cb98da1`; includes #1669 and P0b #1688) — measured on master
`197d3da62` (P0b) + the same patch; #1686 between them touches only path
accessors, not the runtime list code. Patch `dense-list.patch` here. Prototype only — sent to the XSH captain for API-shape review before it
is pushed or opened as a PR.

`DenseList { Ints(Arc<Vec<i64>>), OptInts(Arc<{values: Vec<i64>, present:
Vec<u64>}>) }` is an internal `LoweredValue` variant (no user-visible type
change) chosen when a comprehension or list literal builds 16+ `Int` or
`Int?` elements; `Int?` uses one presence bit per element (never a sentinel).
Copy-on-write via `Arc::make_mut`, like `SharedList`. All reads are
borrow-only: index/get/len/is_empty/first/last, slice (dense in, dense out),
equality, membership, iteration (`LoweredListItems::Dense`, index + value
lookup on P0b), `json.encode` (`CodecSequence::Dense`), pattern matching,
type checks (`has_null` without materializing), require schema, `+=`/push/
extend in place, and element assignment (degrades to `List` on a type change).
Non-scalar elements or splices degrade the builder to `Vec<LoweredValue>`.

## macOS aarch64 verification build (xsht runtime-stats, XSH_PREPARED_CACHE=off)

Raw JSON in `results/raw-aarch64/` (build on master `197d3da62` + this patch).
Baselines: `xld-perf/p1/results/raw-aarch64/` (master + #1669, before P0b).
Percent change is against that baseline; P0b alone removed the iteration
clone for `SharedList`.

| Probe | base peak | dense peak | peak | base alloc | dense alloc | alloc |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ints 1M | 33,565,588 | 8,399,764 | 4.00x | 33,571,655 | 8,406,226 | 3.99x |
| opts 1M (1/3 null) | 33,566,036 | 8,531,260 | 3.93x | 33,572,263 | 8,537,882 | 3.93x |
| rows 10k x 40 | 24,546,836 | 8,927,372 | 2.75x | 46,371,377 | 30,935,508 | 1.50x |
| rows_append 10k x 40 | 21,415,968 | 4,535,456 | 4.72x | 34,539,949 | 38,140,320 | 0.91x |
| row_big 100 x 4,000 | 13,153,300 | 3,373,860 | 3.90x | 13,376,923 | 3,601,030 | 3.71x |
| read_index 100k reads | 2,367,932 | 861,620 | 2.75x | 4,541,801 | 3,067,124 | 1.48x |
| sum_ints 1M | 65,564,844 | 8,400,228 | 7.81x | 65,571,039 | 8,405,615 | 7.80x |
| sum_opts 1M | 65,565,292 | 8,531,444 | 7.69x | 65,571,647 | 8,537,271 | 7.68x |
| iter_rows 10k x 40 | 24,029,372 | 8,795,916 | 2.73x | 59,765,430 | 31,922,758 | 1.87x |
| slice_row 10k slices | 23,839,492 | 8,796,116 | 2.71x | 51,045,347 | 32,802,675 | 1.56x |
| mutate_rows 10k writes | 23,839,116 | 8,796,092 | 2.71x | 47,529,447 | 32,803,751 | 1.45x |
| for_loop len 1M | 33,561,052 | 8,395,252 | 4.00x | 33,565,056 | 8,399,632 | 4.00x |
| for_loop for 1M | 65,559,932 | 8,395,252 | 7.81x | 65,565,449 | 8,400,025 | 7.81x |

Wall times on this host are noisy (load 45-60); the probe set is
deterministic on peak/allocation bytes. `rows_append` allocates 10% more
because the 10k row headers still live in a 32-byte `LoweredValue` vector and
each `+= [row]` copies the outer row list once per append (dense rows are
4.6 MB peak vs 21.4 MB).

## Tests

Targeted native subset on the P0b-rebased build: 14 files, 516 passed, 0
failed (`shared-list-values`, `list-argument-growth`, `list-assignment`,
`bound-list-arguments`, `generic-comprehension-list-builds`,
`list-append-aliasing`, `list-append-top-level-aliasing`,
`inferred-compound-list-append`, `json-decode-boundaries`,
`json-require-boundaries`, `decoder-pattern-coverage`,
`binding-publication-compact`, `full-inference-callable-lists`, `slicing`).
Rust unit tests (`held_value_tests`, `slice_tests`, `record_update...`) were
updated for dense storage; they were not re-run on this branch.

## Follow-ups before landing

- Exhaustive wildcard audit of `LoweredValue` matches (35-file list from the
  captain's review note); the prototype compiled against explicit
  non-exhaustive matches and passed the targeted subset, but a full `cargo
  test --lib` run is needed.
- Prepared-image tagged encoding for dense lists (currently serializes as a
  `List` through the existing alias, so warm cache decodes to `List` — a warm
  hit pays one materialization but stays correct). Malformed image rejection
  and image-size delta still to measure.
- `UInt`/`Float`/`Bool` dense variants; currently only `Int` and `Int?`.
