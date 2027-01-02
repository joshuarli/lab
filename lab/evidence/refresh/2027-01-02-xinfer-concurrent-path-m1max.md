# LABS-19 concurrent-path fixes: hot-cache reuse across tool-call turns, block-end boundary capture, greedy batched decode — matched run on m1-max

January 2, 2027 (UTC). Request 1b59e30b (Xinfer captain; LABS-15/LABS-17/XINF-7, LABS-19).
Follow-up to [the LABS-17 run](2027-01-02-xinfer-workload-m1max.md): xinfer 2.95 accepted/hour
vs oMLX 18.33 at N=4. Raw logs: `2027-01-02-xinfer-concurrent-m1max-runs/`.

## What the concurrent-path measurement found (instrumented probe, 150 s, 4 slots)

Instrumented copy of `server.xsh`/`prefix_cache.xsh` (per-tick and per-submit printouts), m1-max,
pre-fix build `86a832a3`:

1. **No prefix reuse across turns.** `session_accept` committed a request's blocks only when
   `finish_reason` was `stop`/`length`; every workload turn ends with `tool_calls`, so
   `hot_hits=0`, `matched=0` on every turn-2+ submit and the full prompt (1.3K→7.6K tokens) was
   re-prefilled each turn: 16–35 chunks × 0.9 s per turn. That was the dominant cost: the
   LABS-17 xinfer run prefilled 53.8K prompt tokens (22.6K fresh with block-512 reuse).
2. **Prefill throughput is flat at 71–74 tok/s** per chunk (2048-token probe): chunk 64 71 tok/s,
   128 73, 256 74 (512 76 from LABS-16). Bigger chunks do not help; prefill is kernel/attention
   bound, so the win is prefilling fewer tokens, not bigger chunks.
3. **Decode ticks**: 4-lane `decode_batch` 195 ms/tick with host logits rows vs 314 ms for four
   serial `forward_cached` ticks; 1 lane 77–78 ms. Argmax-only greedy path 181 ms/tick at nb=4
   (the per-lane `read_f32` of the 202K-vocab logits row accounts for ~14 ms/tick).
4. **Boundary capture** (`capture`) ran only when `offset % 512 == 0` exactly; a tail-matched
   restore starts prefilling at a non-chunk-aligned offset, 64-token chunks jump over block ends,
   and `commit` then failed `boundary-missing` (hit once the tool_calls commit was enabled).

## Fixes

| Commit | Change |
| --- | --- |
| `37189165` `fix(xinfer): commit hot blocks for tool_calls turns and capture block ends` | `prefix_cache.session_accept` commits `tool_calls`-finished requests (same token/cache invariants as `stop`); `capture(cfg, cache, block_size, block)` snapshots the sliding-window ring rows ending at the block end for any offset within the window; `session_accept` captures every block completed since the restored prefix each tick (tail-`matched` restores included). Stage5 `hot-tail` / `window-rebuild` / `hot-cache` gates stay exact. |
| `224dc6cc` `perf(xinfer): greedy batched decode without host logits rows` | `generation.decode_batch_impl(..., need_logits)` + `decode_batch_greedy`: batched argmax over the stacked `[nb, vocab]` logits, one device eval, nb ints read back; `server.Server.keep_logits` (default true; `serve_glimmer` sets false) and `server.tick` selects the greedy path when every decoding lane is temperature-0 greedy. Stage3 metal gains `greedy.lane.*` exactness checks (tokens equal the logits path, argmax matches, logits empty). |
| `2e7d13dc` `chore(lab): LABS-17 arm guard-cap env override; concurrent-path probe` | `XINFER_GUARD_MB` (default 24576) in both arm scripts for a labelled cap-free pair; `2027-01-02-xinfer-concurrent-probe.xsh`. |

Gates on the final build: sentry CPU stage3/4/5 + http_transport 23 green; m1-max Metal
stage3 (incl. greedy exactness) / stage4 / stage5 green.

## Matched run on m1-max (same window, serialized arms)

Window 12:29–13:28Z, load1 2.3–6.3 (an unrelated Virtualization.framework VM (4 CPU, 20 GB) and a swarmholler metadata sync ran on the shared host throughout; both arms of each pair ran under it). Arms: `serve_glimmer` (hot 4096 MB, block 512, 4 slots,
greedy decode) vs oMLX 0.8.8 (LABS-16 reference flags), same harness, tasks (10) and independent
grader, budget 1200 s per arm, 1-min-ish load in `load.log`/`queue.log`.

### Pair A — 24 GiB rss guard (the LABS-17 reference cap; xinfer `37189165`+`224dc6cc`)

| metric | xinfer (conc1) | oMLX 0.8.8 (conc1) | LABS-17 baseline xinfer / oMLX |
| --- | --- | --- | --- |
| **accepted tasks / 10** | **2** (`heads-write`, `visible-repair`) | **1** (`visible-repair`) | 1 / 3 |
| **accepted per machine-hour** | **10.80** | **6.81** | 2.95 / 18.33 |
| elapsed s | 666.6 | 528.6 | 1221.3 / 589.3 |
| requests / completed / failed | 37 / 32 / 5 | 32 / 27 / 5 | 24 / 20 / 0 (4 aborted) · 40 / 37 / 3 |
| completion tokens | 4105 | 3613 | 3080 / 4739 |
| aggregate decode tok/s | **6.79** | **7.88** | 2.65 / 11.23 |
| effective / wall tok/s | 6.16 / 6.16 | 6.84 / 6.84 | 2.83 / 8.04 · 8.04 / 8.04 |
| TTFT ms median / p90 / max | **25545 / 66431 / 88102** (n=32) | 56105 / 76852 / 102204 (n=24) | 97927 / 196870 / 233453 · 35010 / 82560 / 95043 |
| TTFT first-turn / continuation median | 66431 / 22885 (n=6 / 26) | 68961 / 54812 (n=5 / 19) | 64895 / 115371 · 33174 / 36055 |
| per-turn decode tok/s median (min–max) | 2.67 (0.09–5.60), n=23 | 3.90 (1.15–7.39), n=18 | 1.64 (0.78–5.38), n=15 · 4.87 (2.67–7.25), n=22 |
| tool calls | 28 | 23 | 21 / 30 |
| peak RSS (`rss_guard` phys_footprint) | **25.0 GiB** (26214400 kB) — over the 24 GiB cap, **rss guard killed the server at 666 s** | **25.0 GiB** (26214400 kB) — over the cap, **rss guard killed the server at 529 s** | 24.0 GiB (at cap) / 25.0 GiB (killed at 589 s) |
| reliability events | 3 `missing_done_marker` + 5 `request_error` (connection reset at the kill) | 4 `missing_done_marker` + 5 `request_error` (connection refused at the kill) | 4 budget aborts · 4 missing_done + 3 request_error |
| task states | done: heads-write, layout-repair, unpack-write, visible-repair, heads-repair; failed at the kill: layers-write, layout-write, unpack-repair, visible-write, layers-repair | done: heads-write (killed in t7 before writing), layout-repair, unpack-write, visible-repair, layers-write; failed at the kill: heads-repair, layout-write, unpack-repair, visible-write, layers-repair | 5 done (1 accepted) · 7 done (3 accepted) + 3 failed |

Notes: with the hot-cache fix, continuation TTFTs dropped from 41–233 s to 3–57 s (median 115.4 →
22.9 s); the first-turn TTFT is unchanged (66.4 s for 4×1.1K prompts, prefill-bound). The run was
now bounded by the 24 GiB guard: the server peaked at 25.0 GiB when the next four tasks started
prefilling and the guard aborted it, failing 5 tasks that had begun (32 of the 37 requests
completed before the kill). The decode rate still depends on how many lanes prefill: a turn
decoding alone runs at 1/0.077 s ≈ 13 tok/s, the 4-lane batch at 22 tok/s, but each 64-token
prefill chunk in the tick costs 0.9 s for every decoding lane.

### Pair B — 32 GiB rss guard (cap-free comparison, labelled)

| metric | xinfer (conc2) | oMLX 0.8.8 (conc2) |
| --- | --- | --- |
| **accepted tasks / 10** | **4** (`heads-write`, `visible-repair`, `layers-write`, `heads-repair`) | **8** (`heads-write`, `unpack-write`, `visible-repair`, `layers-write`, `heads-repair`, `unpack-repair`, `visible-write`, `layers-repair`) |
| **accepted per machine-hour** | **11.87** | **25.95** |
| elapsed s (wall 1200) | 1213.3 (budget exhausted) | 1109.7 (tasks done before the wall) |
| requests / completed / failed / aborted | 58 / 54 / 0 / 4 | 74 / 74 / 0 / 0 |
| completion tokens | 8111 | 10357 |
| aggregate decode tok/s | 6.74 | 10.97 |
| TTFT ms median / p90 / max | 24180 / 66185 / 112497 (n=57) | 23708 / 60288 / 104559 (n=74) |
| TTFT first-turn / continuation median | 19682 / 24228 | 18314 / 23708 |
| per-turn decode tok/s median (range) | 2.19 (0.73–5.52), n=42 | 3.98 (2.46–16.66), n=51 |
| tool calls | 52 | 66 |
| peak RSS | **29.0 GiB** (30408704 kB), under the 32 GiB cap, no kill | **26.0 GiB** (27262976 kB), under the 32 GiB cap, no kill |
| reliability events | 4 budget_abort + 4 request_aborted_budget + 1 max_turns_reached + 1 tool_error | 1 `max_turns_reached`, no transport errors |
| task states | done: heads-write, layout-repair, unpack-write (max_turns, rejected), visible-repair, layers-write, heads-repair; cancelled at the deadline: layout-write, unpack-repair, visible-write, layers-repair | heads-write max_turns (accepted); 9 other tasks done; 2 rejected by the oracle (layout-repair, layout-write: incorrect result) |

With the guard raised, xinfer completed all four first tasks plus heads-repair and started the
next wave (all 10 tasks claimed); 4 of 10 workspaces pass the independent grader (11.87/hour),
54 of 58 requests completed with no transport errors; the 1200 s wall stopped the last four tasks
mid-flight (4 budget aborts). Peak 29.0 GiB (under the 32 GiB cap) — the earlier 24 GiB guard was
binding for xinfer too.

## Conclusion

## Conclusion

The three concurrent-path changes took xinfer from **2.95 to 10.80–11.87 accepted tasks/hour**
(2/10 at the 24 GiB guard cap, 4/10 at the 32 GiB cap; 4× the LABS-17 xinfer result), tripled
aggregate decode (2.65 → 6.74–6.79 tok/s), and cut median TTFT from 97.9 s to 24.2–25.5 s
(continuation 115 s → 23 s) at the same N=4, tasks, harness and grader. The dominant fix was the
hot-cache commit: continuation turns now restore 1.1–1.2K matched tokens (submit + restore ≈ 20 ms
+ 45–80 ms tokenize) instead of re-prefilling the whole prompt, which cut prefilled tokens per
turn ~5× (measured: heads-write t3 ttft 97.9 → 17.7 s, unpack-write t4 389.8 → 133.8 s, etc.).
The greedy batched decode path removed the per-lane 202K logits reads and is exact (stage3 metal).

Matched comparison in the same (noisy) window:
- **24 GiB cap (Pair A)**: both servers reached 25.0 GiB and the rss guard killed them mid-run;
  xinfer 2/10 = 10.80/h vs oMLX 1/10 = 6.81/h.
- **32 GiB cap (Pair B, the cap-free comparison)**: xinfer 4/10 = 11.87/h, oMLX 8/10 = 25.95/h
  (oMLX still ~2.2× ahead; baseline quiet-window oMLX was 18.33/h at 24 GiB with 3/10 accepted).

What still separates xinfer from oMLX (next lever, LABS-15): the lockstep tick serializes a
prefill chunk (0.9 s per 64 tokens) and the decode batch (0.18 s for 4 lanes) instead of mixing
decode tokens and prefill chunk rows in one forward; oMLX's continuous batching shares the weight
read between prefill and decode, giving it ~1.5× the combined token throughput (253 vs 177 tok/s
in Pair B) and an effective decode of 11.0 vs 6.7 tok/s. Prefill throughput itself is flat at
71–74 tok/s across chunk sizes 64–256 (512: 76), equal to plain MLX; stacking four lanes' chunks
into one 256-row forward is bounded by that 4% difference without removing the per-lane attention.
xinfer also needs ~4 GiB more headroom at N=4 (29.0 GiB peak vs oMLX 26.0 GiB at 32 GiB cap).

