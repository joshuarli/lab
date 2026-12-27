# Interpreter-to-native boundary sweep (call-count sweep over one compiled leaf)

XLD asked the lab substrate lane for a call-count sweep that separates the
interpreter-to-native boundary overhead from the work of a compiled leaf:
a tiny compiled pure function called 1, 10, 1,000, 100,000 and 1,000,000
times per process, interpreted (`xsh`) against a `native-program` executable
built from the same tree, with the `XSH_NATIVE_BOUNDARY_STATS=1` counter
(XSH #1738, master `ad9f3655c`) reading calls and wall nanoseconds around
each boundary crossing.

## Harness

- `leaf.xsh`: `pure locate(starts: List[Int], size: Int, value: Int) -> Int`
  (a binary search over a 256-entry list, the `kernel_harness.xsh` shape)
  called from a `while` loop in `proc main` that also prints the checksum.
  `main` is refused by the translator (`captured variable args, StmtPrint`),
  so the loop is interpreted and every `locate` call crosses the boundary
  once: `compiled: 1 of 2 functions`.
- `measure.py`: alternates interpreted and native per count and round,
  records wall, child user/sys CPU time, host load1, printed checksum and the
  `xsh-native-boundary calls=.. ns=..` stderr line.
- `summarize.py`: medians per engine and count, user/wall slopes between
  counts, boundary ns per call.

## Build (macOS aarch64, XSH master `ad9f3655c`)

```sh
# in a worktree of laputa-systems/xsh at ad9f3655c
cargo build --locked --profile verification --features native-lex --bin native-lex --bin xsh
./target/verification/native-lex package $LAB/xld-perf/native-boundary/leaf.xsh .work/tmp/native-boundary-package
XSH_NATIVE_PROGRAM=$PWD/.work/tmp/native-boundary-package \
  cargo build --locked --profile verification --features native-lex --bin native-program
python3 xld-perf/native-boundary/measure.py --xsh target/verification/xsh \
  --native target/verification/native-program --script $LAB/xld-perf/native-boundary/leaf.xsh \
  --counts 1,10,1000,100000,1000000 --rounds 3 --out xld-perf/native-boundary/results/raw-aarch64.tsv
```

The verification build takes 16 minutes from a cold target dir under a busy
host (16m09s), then 17 s to link `native-program`.

## Measurements (verification profile, aarch64 mac, load 44.8-49.0)

Raw: `results/raw-aarch64.tsv` (3 rounds of 1..1,000,000 calls) and
`results/raw-aarch64-long.tsv` (3 more rounds of 100,000 and 1,000,000);
derived rows: `results/boundary-aarch64.tsv`. Outputs are identical at every
count (`0`, `99`, `127041`, `12746972`, `127497688`); the boundary counter
reports `calls == count` exactly.

| count | interpreted user ms (median) | native user ms (median) | boundary ns/call (median) |
| ---: | ---: | ---: | ---: |
| 1 | 5.2 | 5.0 | first crossing 2.7-146 µs |
| 10 | 4.8 | 4.3 | 242 |
| 1,000 | 8.6 | 5.1 | 54.1 |
| 100,000 | 337.2 | 62.0 | 57.7 |
| 1,000,000 | 3,312.1 | 581.4 | 132.1 |

- **Slopes, 100,000 to 1,000,000 calls (user CPU time).** Interpreted
  3,305 ns/call; native 577 ns/call; the compiled leaf saves 2,728 ns/call
  (-82.5%) end to end. Both arms run the same interpreted `main` loop, so the
  native slope is the interpreted loop (~519 ns/call, native slope minus the
  crossing cost) plus the crossing and native body (~58 ns/call); the
  interpreted leaf's own work is ~2,786 ns/call. The crossing plus native
  body is ~48× cheaper than the interpreted leaf.
- **Boundary cost.** 54-58 ns/call at 1,000 and 100,000 calls, including
  argument and result passing and the native body (the counter times the
  whole `Entry::run`). At 1,000,000 calls the wall-clock counter reads
  94-157 ns/call (median 132): the counter is wall time, so a preemption
  inside a crossing inflates it over a ~2 s loaded run; the 1,000/100,000
  figure is the steady-state crossing cost.
- **Startup is comparable.** At count 10 both arms spend 4.3-4.8 ms user
  (interpreted with `XSH_PREPARED_CACHE=off` re-prepares the script; the
  native executable verifies its embedded image). The first crossing in a
  process is 2.7 µs to 146 µs depending on host noise and page faults.
- Wall times (1,817-10,468 ms medians) are load-dominated at load ~46 and
  are recorded but not used for the slope.

The caveat: the host was shared (load 44.8-49.0 from other lanes) for every
round, so user CPU time slopes are the comparison figure and the 1M boundary
counter is inflated; a quiet-window rerun would tighten the wall numbers.
