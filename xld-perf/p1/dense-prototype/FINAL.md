# P1 dense scalar lists: final prototype state (XSH `exp/lab-p1-dense-list` `9e6627846`)

Branch `exp/lab-p1-dense-list` at `9e6627846` on XSH master `2be6974b1`
(includes #1669, P0b #1688, #1686 byte paths, #1689, #1690 SmallVec arguments,
#1691 in-place bytes, #1692); patch `dense-list.patch` here (23 files, +1038/-74 on
master). Pushed to `laputa-systems/xsh` for the XSH captain's PR after review.

## What changed from the first prototype

- Rebased onto P0b iteration borrowing: `LoweredListItems::Dense { items,
  position }` and `get_owned` read dense elements by index with no
  materialization; P0b's `for` loop and comprehensions therefore stay dense.
  Strict typed int-list indexing (`typed_int_list_index`) reads dense lists.
- Exhaustive `LoweredValue` match audit for `Int`/`Int?` dense lists:
  `lowered_sum_values`, list argument consumers (`lowered_str_list_arg`,
  `lowered_str_or_path_list_arg`, both `lowered_path_list_arg`, `splice`,
  `set.from`, `shlex.join`), command environment lists, sqlite parameters,
  pipeline item count, membership without materialization, assertion rendering,
  prepared-value evidence (`NonEmpty`, `prepared_constant_data_work`),
  value materialization (converts dense to `List` before rewriting children),
  and `lend_root_slots`.
- `held_value_tests`, `slice_tests`, `record_update_freezes_large_list_replacements`
  updated for dense storage; layout test asserts `size_of::<LoweredValue>() == 32`.
- Prepared-image round trip for a dense list through the plain `List` alias is
  covered by `dense_lists_encode_through_the_plain_list_image_alias` and
  `test_dense_list_prepared_cache_round_trip` (cold miss, warm hit, equal
  output). The tagged dense encoding and malformed rejection are filed as
  XSH-717 in `TODO.md` (Next bumped to 718).

## Verification on `9e6627846` (macOS aarch64)

- `cargo test --locked -p xsh --lib`: 3735 passed, 0 failed, 15 ignored.
- `cargo test --locked --profile verification --target aarch64-apple-darwin
  --test integration`: `scalar_list_comprehensions_use_dense_storage`,
  `for_and_comprehension_iteration_borrow_shared_lists`,
  `comprehension_and_literal_list_reads_do_not_copy_rows` all pass.
- Native subset (15 files: new `tests/xsh/dense-list-values.xsh` plus
  shared-list, list growth/assignment, bound list arguments, generic
  comprehension list builds, append aliasing, inferred compound append, JSON
  decode/require boundaries, decoder patterns, compact binding publication,
  callable lists, slicing): 123 passed, 0 failed.
- `xsht check --summary .`: 2,408 files, no diagnostics.

Re-verified after the rebase onto master `2be6974b1` (`9e6627846`):
`cargo build --profile verification --target aarch64-apple-darwin` succeeds;
the three integration ratchets above pass (`scalar_list_comprehensions_use_dense_storage`
1.48 s, `for_and_comprehension_iteration_borrow_shared_lists` 0.62 s,
`comprehension_and_literal_list_reads_do_not_copy_rows` 0.16 s) and
`xsht check --summary .` reports 2,408 files with no diagnostics. The lib
suite and native subset were run on the previous head `ccb8da891` (3735 / 123
passing); the rebase only picked up #1692's module-graph commits.

## Final reduced-kernel numbers (new fixture, master `2be6974b1` + patch)

`tests/fixtures/runtime/dense-list-scalar-scaling.xsh`, `xsht runtime-stats`,
`XSH_PREPARED_CACHE=off`, raw JSON in
`results/raw-aarch64-final/`; baseline `xld-perf/p1/results/raw-aarch64/`.

| Mode | base peak | dense peak | peak | base alloc | dense alloc | alloc |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1M `Int` comprehension | 33,565,588 | 8,396,844 | 4.00x | 33,571,655 | 8,403,630 | 3.99x |
| 1M `Int?` (1/3 null) | 33,566,036 | 8,524,612 | 3.94x | 33,572,263 | 8,531,312 | 3.94x |
| 10k x 40 `Int?` rows | 24,546,836 | 8,789,060 | 2.79x | 46,371,377 | 30,316,724 | 1.53x |

The `sum_ints` / `for` / `iter_rows` / slice / mutate numbers from
`README.md` were measured on the previous head (`2cf296b2b`, master
`197d3da62` + patch) and are unchanged in shape: 7.8x for sum/for over a dense
list with P0b, 2.7x peak / 1.5x alloc for row slices, reads and writes.


## Merged and paired runtime-only fixture measurement (2026-12-26)

PR #1693 merged to XSH master at `96ab6516f` (runtime `ee2b34894`, docs
`c32310f42`; includes the quadratic-append fix: dense lists in
`list_sum_overwrites_left`, `ImmediateRow::AssignSum`,
`take_consumed_receiver` root branch, `take_consumed_list_operand`,
`lowered_shares_backing`, `lowered_sum_values` push_scalar and the
`from_list_items` pre-check). Paired runtime-only aarch64 run of the xld
runtime fixture (xld `f64114f` unchanged, no adoption): base XSH `2be6974b1` vs
p1 `c32310f42` (runtime identical to merged `96ab6516f`) — see `FIXTURE.md`
and `results/raw-aarch64-fixture/`. Result: exec peak 452.05 → 448.52 MB
(−0.78%), exec alloc bytes +0.02% (flat), count −0.15%, prep identical,
12/12 outputs byte-identical (`f6adabb3…`), compare equivalent vs mold;
timing within shared-host noise. The 4× reduced-kernel win applies to large
scalar lists; xld's dense-eligible tables total ~190k cells (~3 MB live), so
the real xld gain needs xld-side API adoption (P2/P3 byte APIs, table shape).
