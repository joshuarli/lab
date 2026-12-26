# P0 prototype measurements (LAB-10)

Experimental, isolated prototype of LAB-9 proposal P0: stop copying large
aggregate values on reads in the XSH generic evaluator. Nothing here changes
the xld repository; the XSH change lives on the isolated branch
`exp/lab9-noncopy-reads` and as `xsh-p0.patch` for review.

## What the patch does

The LAB-9 profile attributed 49.76 GB of xld's 68.2 GB execution allocation
(73%) to `is_dead`, `got_relaxation` and `section_address`. Those functions
read `layout.addresses[o][i]` and `layout.positions[o][i]`, where the rows were
built by XSH list comprehensions (`[[null for _ in section_count] for _ in
objects]`, xld `src/layout/arrange.xsh:264`). The indexed evaluator already
shares large lists (`LoweredValue::SharedList(Arc<Vec<LoweredValue>>)`, frozen
by `lowered_held_value` when a list enters a record or list literal element)
and implements copy-on-write for mutation, but list comprehensions and final
list literals returned plain `Vec` lists. Every row read then deep-cloned the
row (`32 B * sections`, ~128 KB for a 4000-section row), which is the measured
100 KB/call average.

`xsh-p0.patch` (7 added, 2 changed lines in
`src/runtime/eval/lowered_run/indexed_run/explicit_run.rs`) applies
`lowered_held_value` to:

- each value delivered into a list or map comprehension accumulator;
- the list or map a comprehension finishes with;
- the list a list literal finishes with.

Lists of 16 or more elements are now built as `SharedList` at construction,
so field reads, index reads and argument passing clone an `Arc` (constant
time, zero element copies) while existing `Arc::make_mut` / `store_list_item`
copy-on-write paths keep XSH value semantics. Small lists (<16) are unchanged.
The patch applies to both the pinned XSH release commit `be6de066` and current
XSH master (`5a4fd4e33`).

The accompanying native test
`tests/xsh/shared-list-values.xsh::test_comprehension_lists_share_until_written`
covers aliasing and mutation of comprehension rows and nested records.

## Measurements

All runs use the xld-lab aarch64 container (`xld-lab:89a7affcdcd18ad6`,
network none) with xld `c6a59fe` and the aarch64 runtime fixture (1,309
objects, 36.7 MB). The base and patched XSH binaries are built from the same
pinned XSH commit `be6de066` in the pinned `xsh/test` image with the pinned
Rust nightly and the same flags (`verification` profile: opt-level 2, no LTO,
64 codegen units), so the only difference is `xsh-p0.patch`. They are run
paired, alternating order, on the same host.

- `measure.sh`: xld fixture link (plain timing ×3 rounds each, instrumented
  xld copy phase marks ×2, `xsht runtime-stats` allocations, semantic
  comparison and native run of the outputs).
- `probe.sh`: reduced `repro/row_read_probe.xsh` (xld's comprehension-built
  rows and `is_dead` shape) under both runtimes.
- `summarize.py`: writes `results/{plain,plain-summary,phases,phase-totals,rs,rows}.tsv`
  from the raw results in `results/`.

Recorded results (base vs p0, paired xld fixture link): execution allocation
bytes 68.21 GB -> 16.45 GB (-75.9%), total CPU 50.26 -> 36.71 s (-27.0%, emit
-49.6%), plain wall mean 65.32 -> 50.26 s (-23.1%, per-pair -14% to -29%),
peak RSS unchanged (471.8 -> 472.3 MB median), outputs byte-identical.
Upstream draft PR: https://github.com/laputa-systems/xsh/pull/1669.

See `docs/research/LAB-10-xld-substrate-prototype.md` in the lab repository
for the record and `lab/evidence/refresh/2026-12-25-xld-p0-prototype.md` for
the evidence log.
