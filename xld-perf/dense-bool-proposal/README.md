# Dense Bool scalar lists: baseline sizing for XSH-725

Proposed XSH follow-up (ticket XSH-725, filed by the XSH captain; not started).
Today `List[Bool]` stores 32-byte `LoweredValue`s per element; a dense bitmap
would be one bit per element at the same 16-element threshold as dense
`List[Int]`. XLD main `ff3598c` uses `List[Bool]` in 40 source lines
(`resolve/gc.xsh`, `resolve/comdat.xsh`, `resolve/icf.xsh`, `layout/thunks.xsh`,
`report/trace.xsh`, `linker/versioning.xsh`, `resolve/select.xsh`,
`layout/merge.xsh`, `version/pattern.xsh`, `version/assign.xsh`,
`resolve/needed.xsh`, `script/tokens.xsh`); `List[Float]` has 1 line and
`List[UInt]` none.

## Harness

`probe.xsh` (modes `XSH_DENSE_BOOL_MODE`, size `XSH_DENSE_BOOL_SIZE`), run with
the pinned release `xsht 0.0.1 (12ec751eb459b63b7dc98f3336f4f07507a530ba)` from
`xld/.work/tools`, `XSH_PREPARED_CACHE=off`, aarch64 macOS, dev profile, host
load ~35-40 (counters are deterministic):

```sh
XSH_PREPARED_CACHE=off XSH_DENSE_BOOL_MODE=0 XSH_DENSE_BOOL_SIZE=1000000 \
  xsht runtime-stats --json bools-1000000.json probe.xsh
```

Raw JSON: `results/`.

## Measured baseline (wide `List[Bool]`, 32 B per element)

| probe | mode | size | exec peak bytes | exec alloc bytes | exec alloc count |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bool comprehension build | 0 | 1,000,000 | 33,565,084 | 33,572,679 | 227 |
| Bool comprehension iterate | 1 | 1,000,000 | 33,565,084 | 33,572,791 | 228 |
| Int comprehension control (dense since #1693) | 4 | 1,000,000 | 8,399,260 | 8,406,855 | 226 |
| Bool rows (rows x 40 cells) | 2 | 10,000 | 23,761,308 | 45,130,299 | 262,163 |
| redirect-like list, build + indexed scan | 3 | 3,000 | 141,724 | 149,313 | 219 |
| redirect-like list, build + indexed scan | 3 | 100,000 | 4,204,956 | 4,212,549 | 224 |
| Bool literal (32 items) | 5 | 32 | 8,174 | 12,363 | 118 |

Readings:

- A 1,000,000-element `List[Bool]` peaks at 33.57 MB (32 B per element plus
  the ~0.3 MB fixed harness cost); the dense `List[Int]` control at the same
  size peaks at 8.40 MB (8 B per element), so wide Bool costs 4x the dense
  Int storage. A bitmap at one bit per element would be 125,000 B for the
  buffer (about 268x less than today's 33.57 MB, less the fixed harness
  cost).
- Iterating a big Bool list costs the same as building it (P0b borrowing
  already avoids the copy); the wide storage is the whole cost.
- A per-symbol `redirect`-like list of 3,000 booleans costs 96 KB of element
  storage (peak 141.7 KB with the harness); at 100,000 symbols it is 3.2 MB
  of element storage (peak 4.20 MB). Dense bitmaps for those would be 375 B
  and 12.5 KB; the per-symbol lists in `comdat.drop` and `gc` are the shapes
  that benefit most, while per-section flag lists in most objects fall below
  the 16-element threshold.
- `10,000 x 40` Bool rows peak at 23.76 MB (each 40-element inner list is
  wide); dense inner lists would shrink the inner storage by about 64x, with
  the outer row vector and per-list headers remaining.

These are baseline sizes only; the prototype (mirroring P1 and XSH-717) has
not been built. The projected dense figures are arithmetic on the bitmap
size, not measured.
