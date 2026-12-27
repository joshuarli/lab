# LAB-194 — independent recovery review of the wide-helper frontier

2026-12-27. [Research target](../../../docs/research/LAB-194-wide-library-coverage.md).
This qualifies a bounded donor census and prospective target, **not a compiler
extension or a complete library acceptance**. One common convergence author
may implement after LAB-186 is independently qualified; no shared compiler,
native or production changes are included here.

The [exact packet](../../lab194-wide-library/) includes the donor source,
generators, frozen case manifests, actual program results, reference receipts,
and [preregistered next extension](../../lab194-wide-library/PREREG.md).
The author-local freeze precedes each respective run; no claim of remote prior
registration. The independent recovery review checked 35 packet files
(34 entries in [FILES.sha256](../../lab194-wide-library/FILES.sha256), manifest
SHA256 `d88a3680266baae5d4eaab95c24bbbfa4852ba8119421fa8c14d08f6b8b4ba90`).
All 11 [source blobs](../../lab194-wide-library/SOURCES.tsv) matched exact
remote revisions: Lab `3c6cdecb6aca12a5df4953a96a2e4d95ab67af91`;
XSH `4201fdd5ccafb958839a81aa25558a671ed31d9c` Linux x86-64 Crabc.
Local pair hashes matched xsh
`67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d` and xsht
`07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`.
All local donor Git blob hashes matched. Every one of the 34 ordinary
whole-family and 4 false-control sources contains the unchanged seven-function
3,133-byte contiguous region, SHA256
`276d07a9c9cf5b734b607a5a59462cf9332d8fdf925d81ad170f01e466e6cbac`,
and both exact nominal declarations.

| Frozen screen | Product default + forced reference rows | Canonical compiler baseline |
|---|---:|---|
| Initial donor closure census, 35 cases | 70 exact | 18 admitted exact; 17 empty-program refusals (7 header, 10 statement), both routes |
| Feature witnesses, 13 | 26 exact | 3 admitted exact; 10 explicit refusals, both routes |
| Whole-family ordinary wrappers, 34 | 68 exact | 34 header refusals, both routes |
| Whole-family false observer controls, 4 | 8 exact false | 4 header refusals, both routes |
| Alternative donor scopes, 2 | 4 exact | two default-only explicit refusals; forced mini baseline not run |

Total 176 product observations; all expected typed values and exact paired
stdout/stderr confirmed by strict recursive JSON type checks, independently
distinguishing integer and Boolean values. The admitted 21 mini baseline rows
also match those typed values. Four false controls each change only one
expected equality line (overflow/null, leading-zero limbs, decimal maximum,
decimal zero). Independent review ran only the archived receipt checks,
source/hash and strict type/pair audit, not product or mini-compiler runtimes:
LAB-186 held the active resource slot.

Recheck the durable original receipts from the checkout:

```sh
cd lab/lab194-wide-library
sha256sum -c FILES.sha256
python3 check_receipts.py
```

Actual independent execution returned exit 0, all 34 manifest hashes OK and
`all receipts exact`. See [RESULTS.md](../../lab194-wide-library/RESULTS.md)
for detailed actual counts, reference commands and scope. The whole-family
corpus was never admitted by the mini-compiler. Re-pin the post-LAB186
compiler before implementation; require all four modes and unchanged old
corpus/holds, independently derived output/error oracles, internal virtual
fuel consistency (not an external product oracle), and new malformed/type/
control negative and positive controls before any candidate. It is a useful
closed helper-family target, not the entire shuf applet, unrestricted
argument domain, full XSH, native speed or production qualification.
