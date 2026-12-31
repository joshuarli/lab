# XTS frontend throughput & memory, Gen-2 donor stack: handoff

Status: PARTIAL. The donor stack and permanent controls are done. The full interleaved ratchet,
env-cache v8 qualification and the offline verifier were NOT run. Nothing here is a qualified result
until the ratchet in "Remaining work" is done.

Continues Lab #252. `laputa-systems/xts` is read-only for this VM (HTTP 403), so patches are published here.

## Pins
- XTS base: `ca65e6cb88` (origin/main when the work started; main may have moved).
- Locked XSH: `72cf45b24b4dbb02ef9ff7f34cef86637dbacdd2` (`tools.toml`); `aeff83c0` is a historical bridge only.
- Local XTS branch `perf/xts-frontend-gen2` (HEAD `1016151`) in worktree `/home/antigravity/w/xts/.work/wt/gen2-frontend`.
  Companion worktrees: `main-ca65e6c` (pristine) and `base-252-rebased` (`3e6899d`).
  The VM may not persist; the patches below are the durable copy.
- Incumbents: Bun 1.5.0, tsc 7.1.2 (digest `f76823e3…` differs from the `dev/external/README.md` pin `0adaee78…`; keep comparisons bounded).

## Patch stacks (`patches/`)
Both sequences apply cleanly with `git am` on detached `ca65e6cb88`.
Result tree is `b44146f83deb2ef3fcdabc67be7748fdd17d3217`, identical to the branch tree.
- `rebased-252/` (6): the #252 patches rebased on current main. Review patch 0003 (root declaration cache overlap).
- `gen2/` (7), in order:
  1. demand-driven global type/value memoization (no eager 35-root seeding)
  2. split the 114-field `CursorContext` into 7 hot/cold sub-records
  3. `Regex.find` batch token tape with LUT dispatch (zero-loop fast path, `tape_sync` resync)
  4. split hot paths in `expression`, `function_statement`, `variable_statement`, etc.
  5. `tests/frontend_throughput.xsh` (registered in `buildlib.toml` conformance)
  6. `dev/perf/frontend-throughput-probe.xsh`
  7. `dev/perf/xsh-bun-equivalent.xsh`: explicit exit and stderr hash on every XTS and Bun row

## Evidence so far (single runs, locked xsh, NOT the interleaved ratchet)
`stuff-dashboard-transpile` (receipts in `receipts/profiles/dashboard-transpile-*`):

| Stage | Exec ms | Alloc MB |
|---|---|---|
| base-252 | ~5903 | ~404 |
| inline byte scanner (rejected) | 5778 | 402 |
| tape + LUT | 4703 | 427 |
| + expression split | 3827 | 286 |
| final `74862c0` | 3743 | 280 |

- Demand-driven globals (RSS, MB): mitt 108.6→63.3, tinyspy 819.7→498.8, voxl-page 1181.4→1107.0. Stdout and exit are byte-identical on 5 consumers.
- `CursorContext` split cuts allocation traffic: stuff-check −39.7 MB, voxl-page −26.5, tinyspy −17.9.
- Conformance: 45/45 `buildlib.toml` conformance checks passed on `74862c0` (407 s).
  Commits after that add only the new test, the probe and the harness change. The new test passes standalone.
  The full 46-check profile has NOT been re-run on `1016151`.
- Differential control: the token/diagnostic digest `b638f0b4…` (6859 tokens, including parser-malformed spans) is identical on the pre-tape #252 base and on Gen-2.
  Tape vs bytewise streams, peeks and rewinds are asserted equal.
  No mutation-based negative control has been run yet.
- Probe on mitt `index.ts` (619 tokens): tokenize 47 ms/ktok at 3.4 KB allocated per token; parse 9.1 KB per token.

## Negative and caveat results
- Rejected: an inline byte scanner (scan 1447 ms) and a loop-based tape.
- The tape alone raised allocation traffic (404→427 MB) until the parser passes; only the net result is positive.
- Consumer wall times after the tape: voxl-page 8126→7811 ms, voxl-worker 3657→3452, tinyspy 5691→5455.
  The full consumer set has not been re-measured on `74862c0`.
- Small-project non-regression (mitt, tinyspy, worker wall and allocation) is NOT yet confirmed on the final stack.
- XSH rules found: `break`/`continue`/`return` inside a loop in a `pure` fn loses the zero-alloc plan (use flag loops).
  `.push` returns a new list; use `+=`. `Str.contains` is gone; use `in`.
  `xsht runtime-stats` takes `--` before script args.

## Ranked remaining bottlenecks
`scan` ~790 ms exclusive (33k calls, ~18 µs/token), `expression_tail` 384, `expression` 238, printer `expression_code` 190,
`variable_statement` 141, `expect` 140, `expression_primary_cold` 138, `argument_list` 132. `scan_template` is still byte-wise.
`scan_tape_slow` runs after every rewind or rescan.

## Remaining work (in order)
1. Re-run the 46-check conformance on `1016151`, plus `xsht check src dev tests bench`.
   Add a mutation negative control for `frontend_throughput` (break a LUT entry and confirm failure).
2. Ratchet on locked xsh. Compare `main-ca65e6c`, `base-252-rebased` and `gen2-frontend`.
   Use `xts_scaling_and_perf.py` (this directory): 12 consumers and 15 scaling points, ≥3 interleaved rounds with A/A and A/B, on quiet compute.
   Run `dev/perf/xsh-bun-equivalent.xsh --only warm,startup --warmups 2` from each tree for the 10 Bun rows (now with exit and stderr hashes).
   Record exit, stdout, stderr and artifact hashes, wall, cpu, RSS, alloc count and bytes, peak and live bytes.
   Verify small-project non-regression. Repeat contaminated samples. Do not change thresholds.
3. Env-cache v8 qualification: disabled, miss, hit, trusted warm, `lib.dom.d.ts` mutation, dependency mutation, failure path, cross-revision v8 byte identity.
   Check for a revision-bound native kit for `72cf45b24`; document the blocker if absent.
4. Write `RESULTS.md`, `REPRODUCE.md`, `provenance.json`, `RECEIPTS.sha256` and an offline `verify_receipts.py` (must print `ALL CHECKS PASSED`).
   Model them on `research/xts-algorithmic-performance`.
5. Next optimization targets: tokenizer per-token allocation (Cursor construction, tape build), `scan_template`, `expression_tail`, the printer.
6. Hand the integration to the XTS owner (read-only here); rebase the stacks onto the current XTS main.

## Housekeeping
- Temp files `/tmp/*.json` that are not copied into `receipts/` are disposable.
- No claims, releases or production switchovers were made. Scope is XTS-local only (no XSH, native kit, XSH-739 or profiler changes).
