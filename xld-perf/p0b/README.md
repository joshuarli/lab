# P0b: borrow shared lists during `for` and comprehension iteration

Prototype branch: `laputa-systems/xsh` `exp/lab-p0b-iteration-borrow`
`df7fc21db` on master `803932977` (includes #1669 at `2e7444b0a`); patch
`p0b-iteration-borrow.patch` here. A `for` loop or comprehension over a shared
list called `lowered_list_items`, which cloned the whole vector whenever
`Arc::try_unwrap` failed. The prototype keeps the list as an owned vector or
the shared `Arc` (`LoweredListItems`) and reads items by index in
`FrameWork::ForItems` and `CompIterator::Items`; pipeline/collect callers keep
`lowered_list_items`.

## macOS aarch64 verification build (xsht runtime-stats, XSH_PREPARED_CACHE=off)

Probe `xld-perf/p1/for_loop_probe.xsh -- MODE 1000000` (raw JSON here):

| Mode | peak bytes | alloc bytes | allocs | wall |
| --- | ---: | ---: | ---: | ---: |
| len (master+#1669 baseline) | 33,561,052 | 33,565,056 | 126 | 0.25 s |
| for (master+#1669 baseline) | 65,559,932 | 65,565,449 | 131 | 0.41 s |
| len (P0b) | 33,561,052 | 33,565,029 | 126 | 0.23 s |
| for (P0b) | 33,561,052 | 33,565,422 | 130 | 0.35 s |

The loop's +32.0 MB peak / +33.6 MB allocation clone is gone (len == for).
Native tests on the P0b build: 8 files, 43 passed / 0 failed.

## Linux paired xld fixture (base 2e7444b0a vs P0b df7fc21db)

See `results/raw-aarch64-p0b/` and the LAB-11 addendum once landed.
