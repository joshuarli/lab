# Interpreter-to-native boundary call-count sweep (aarch64, XSH ad9f3655c)

Recorded 2026-12-27 for XLD's request (native-coverage lane). Harness and
reproduction: `xld-perf/native-boundary/` (`leaf.xsh`, `measure.py`,
`summarize.py`, raw `results/raw-aarch64*.tsv`, derived
`results/boundary-aarch64.tsv`).

Build: XSH master `ad9f3655c` in a scratch worktree, `cargo build --locked
--profile verification --features native-lex --bin native-lex --bin xsh`
(16m09s cold under load), `native-lex package leaf.xsh DIR` (`compiled: 1 of
2 functions`: `locate` compiled, `main` refused for `captured variable args,
StmtPrint`), then `XSH_NATIVE_PROGRAM=DIR cargo build --locked --profile
verification --features native-lex --bin native-program` (17 s link). Host:
macOS aarch64, shared, load 44.8-49.0 for every round; user CPU time is the
comparison figure.

`leaf.xsh` calls `pure locate(starts: List[Int], size: Int, value: Int) ->
Int` (a binary search over a 256-entry list) `count` times from an
interpreted `main` loop. Both arms print the same checksum at every count
(`0`, `99`, `127041`, `12746972`, `127497688`), and the native counter reports
`calls == count` exactly.

| count | interpreted user ms | native user ms | boundary ns/call |
| ---: | ---: | ---: | ---: |
| 1 | 5.2 | 5.0 | first crossing 2.7-146 µs |
| 10 | 4.8 | 4.3 | 242 |
| 1,000 | 8.6 | 5.1 | 54.1 |
| 100,000 | 337.2 | 62.0 | 57.7 |
| 1,000,000 | 3,312.1 | 581.4 | 132.1 |

Medians over 3 rounds of 1..1,000,000 plus 3 extra rounds of 100,000 and
1,000,000.

- User-time slopes, 100,000 → 1,000,000 calls: interpreted 3,305 ns/call,
  native 577 ns/call. The compiled leaf saves **2,728 ns/call (-82.5%)** end
  to end. Both arms share the interpreted `main` loop (~519 ns/call: native
  slope minus the crossing cost); the interpreted leaf's own work is
  ~2,786 ns/call and the crossing + native body is ~58 ns/call (≈48×
  cheaper than interpreted).
- The boundary counter (`xsh-native-boundary calls=.. ns=..`, XSH #1738)
  times the whole `Entry::run`: argument and result passing and native body
  included. Steady state is **54-58 ns/call** at 1,000 and 100,000 calls. At
  1,000,000 calls it reads 94-157 ns/call (median 132) because it is wall
  time and a preemption inside a crossing inflates it over the ~2 s loaded
  run; the 1,000/100,000 figure is the steady-state crossing cost.
- Startup is comparable: 4.3-4.8 ms user at count 10 (interpreted with
  `XSH_PREPARED_CACHE=off` re-prepares the script; the native executable
  verifies its embedded image). The single crossing at count 1 varies
  2.7-146 µs with host noise and page faults.
- Wall times were load-dominated (native 1M median 1,892 ms against 581 ms
  user; interpreted 1M median 10,468 ms against 3,312 ms user) and are not
  used for the slopes; a quiet-window rerun would tighten them.
