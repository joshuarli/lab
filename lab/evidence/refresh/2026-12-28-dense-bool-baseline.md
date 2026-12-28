# Dense Bool scalar lists baseline (XSH-725 proposal)

Recorded 2026-12-28 on the shared macOS aarch64 host, pinned release
`xsht 0.0.1 (12ec751eb459b63b7dc98f3336f4f07507a530ba)` (has dense
`List[Int]` from #1693), dev profile, `XSH_PREPARED_CACHE=off`, host load
~35-40 (allocation counters are deterministic). Harness and raw JSON:
`xld-perf/dense-bool-proposal/`.

| probe | size | exec peak bytes | exec alloc bytes |
| --- | ---: | ---: | ---: |
| Bool comprehension build | 1,000,000 | 33,565,084 | 33,572,679 |
| Bool comprehension iterate | 1,000,000 | 33,565,084 | 33,572,791 |
| Int comprehension control (dense) | 1,000,000 | 8,399,260 | 8,406,855 |
| Bool rows (rows x 40) | 10,000 | 23,761,308 | 45,130,299 |
| redirect-like build + scan | 3,000 | 141,724 | 149,313 |
| redirect-like build + scan | 100,000 | 4,204,956 | 4,212,549 |

A `List[Bool]` element is 32 B today; one bit per element would be 125,000 B
for the 1M buffer (about 268x less, 4x less than dense `List[Int]`). The
per-symbol lists in XLD `comdat.drop` and `gc` (3,000-100,000 entries) are
the shapes dense Bool would help; per-section flag lists in most objects are
below the 16-element threshold. XSH-725 is queued by the XSH captain after
the native-lex admission campaign; prototype not built.
