# Xinfer server request/decode path (LABS-16 residual): block-512 default, pipelined server tick trial, m1-max re-measure

January 2, 2027 (UTC). Request c8dc36b2 (Xinfer captain; LABS-16 residual / LABS-15). Follows
[the hot-cache record](2027-01-02-xinfer-hotcache-m1max.md). Host: m1-max (Apple M1 Max, 64 GB),
the same checkpoint (`xinfer-7/.work/tmp/x6/model`), oMLX 0.8.8 control (`~/.omlx/builds/5a4b2262…`).
Build on m1-max: `ef34b3fc` (sentry kit copied, `built` manifest refreshed). 1-min load per step
in the queue logs.

## What changed

- **Block 512 is the `serve_glimmer` default when the hot cache is on** (`ef34b3fc`, argv 7 still
  selects block 64; with `cache_hot_mb` 0 the default stays block 64). The 16K warm TTFT gap at
  block 64 was dominated by the per-request restore build, not data movement
  (`submit-debug` probe at 16K block 64, m1-max: parse 0 ms, **tokenize 342 ms**, lookup 21 ms
  (hash chain 15 ms for 255 blocks), **restore 217 ms** (255 blocks x 52 layers: hot snapshot
  scan + concat + ring rebuild), submit_restored 22 ms, total 602 ms; first tick incl. first-warm
  kernel compile 1176 ms). Block 512 cuts 255 blocks to 31 and keeps the hot tail, restoring to
  `prompt_len - 1` as before.
- **Pipelined single-lane server decode was implemented and then reverted** (`26ef4a5f`, reverted
  by `e8276ff2`). `generation.step_from_token/step_from_argmax/step_argmax/step_logits/
  step_release` (built on `forward_step_device` + `async_eval`) let a single greedy lane keep its
  step on the device across ticks and store the logits tensor in the slot, exposing
  `server.slot_logits` for the row. It was exact (stage3/4/5 CPU and Metal, http_transport green
  on it: same tokens, same per-step rows) and faster inside `server.tick` — in-process 2K warm
  tick 83-85 ms -> 67-69 ms (build 66-69 ms, wait_argmax 0-1 ms), 16K tick ~0.17-0.20 s ->
  0.15-0.18 s — **but end-to-end HTTP warm TTFT got worse in the same-window A/B** (m1-max load
  1.5-3.0, 2K prompt, block 64, hot 4096): old server (`a39a95b1`) warm 971 ms / warm2 733 ms vs
  new (`26ef4a5f`) warm 1426 ms / warm2 1181 ms. The pipelined tick holds the GPU step pending
  across ticks and defers host materialization, which lengthens the time to the first visible
  delta. Reverted; the negative result is recorded here so the lever is not retried blind.
- **Hub/guard per-tick overhead** (`instrument-tick2/4/5` probes): `session_accept` 1-2 ms,
  `retire_replaced` 0-1 ms, `tick` apply loop 1-14 ms; on macOS `system.memory()` returns zero
  available/free/swap, so the guard samples cost nothing and never limit (`memory.xsh`
  `over_limit` stays false). The ~35 ms/tick not spent in decode is hub framing/emit and host
  logits read (3 ms `read_f32`) plus per-tick record work; no large guard cost to trim.

## Warm TTFT over HTTP (block default/512/64, hot 4096 vs hot off, oMLX same window)

Window: 10:58-11:25Z (m1-max post-reboot), load 1.5-5.2. Probe: cold/warm/warm2 identical
streaming requests, 8 tokens, `temperature=0`, first streamed delta; warm = first continuation
after commit, warm2 = steady state.

| config (build ef34b3fc) | cold TTFT s | warm TTFT s | warm2 TTFT s |
|---|---|---|---|
| default (block 512, hot 4096) 2K | 32.92 | **0.679** | 0.689 |
| default (block 512, hot 4096) 16K | 242.83 | **1.176** | 1.033 |
| block 64, hot 4096, 2K | 33.50 | 1.038 | 0.729 |
| block 64, hot 4096, 16K | 248.05 | 3.324 | 3.313 |
| block 64, hot 0 (no hot), 2K | — | 1.303 | 1.323 |
| block 64, hot 0 (no hot), 16K | 248.23 | 2.525 | 3.392 |
| oMLX 0.8.8 same window 2K / 16K | — | **0.399 / 0.552** (server TTFT 0.21 / 0.32; cached 2259/2261, 16359/16361) | — |

Reference from the earlier LABS-16 window (09:30-09:49Z): default block 512 hot 4096 2K 0.707 /
16K 1.320 (warm2 1.032), block 64 2K 1.029 / 16K 2.877; oMLX 0.751 / 0.896 (rerun 0.421 / 0.643).
Block 512 hot 4096 now lands 2K 0.679 s (1.70x oMLX's 0.399 in the same quiet window; 0.94-1.1x
of its earlier 0.42-0.75 range) and 16K 1.176 s (2.13x oMLX 0.552; 1.15-1.47x of earlier
0.64-0.90). Block 64 is unchanged at 1.04 / 3.32 s. With the hot cache off, block 512 loses the
tail and re-prefills up to 511 tokens, so hot off drops to 1.30 s (2K) and 2.53 s (16K) at block
64; block 512 is only the default with hot on.

## Matched concurrency 1/2/4 (HTTP, 2K prompt, 8 tokens)

Same probe as the LABS-16 window: one 1-token non-streaming warmup, then n=1/2/4 concurrent
streaming (delta timestamps, first-delta latency) and n=1/2/4 non-streaming completions (usage
tokens / client wall). Window load in the queue log; numbers in the JSON.

| engine (load) | streaming TTFT ms n=1 | n=2 | n=4 | non-streaming wall ms n=1/2/4 | agg tok/s n=1/2/4 |
|---|---|---|---|---|---|
| xinfer default 512 hot 4096 (3.0-4.0) | 737 | 897 / 1662 | 1343 / 3606 / 2097 / 2853 | 1039 / 2012 / 3920 | **7.70 / 7.95 / 8.16** |
| xinfer 512 hot 0 (3.0-4.0) | 3984 | 4255 / 8377 | 4711 / 8815 / 12863 / 16964 | 4322 / 8674 / 17478 | 1.85 / 1.84 / 1.83 |
| xinfer 64 hot 4096 (2.8-4.0) | 987 | 950 / 1729 | 1395 / 2178 / 2965 / 3746 | 1070 / 2064 / 4140 | 7.47 / 7.75 / 7.73 |
| oMLX 0.8.8 (2.7-3.6) | 402 | 776 / 885 | 1373 / 1506 / 1681 / 1817 | 692 / 1417 / 2625 | **11.57 / 11.29 / 12.19** |

Block-512 default hot lands 7.70 / 7.95 / 8.16 agg tok/s vs 7.47 / 7.75 / 7.73 at block 64 and
11.57 / 11.29 / 12.19 for oMLX = 66-67% of oMLX non-streaming aggregate (up from 55-63% in the
LABS-16 window); first-delta latency at n=1 is 737 ms vs oMLX 402 ms (1.8x, was 930 ms / 2.4x).
With the hot cache off block 512 is much slower (1.8 tok/s, first delta 4.0-17.0 s) because the
larger block re-prefills up to 511 suffix tokens; block 64 hot off is the better no-hot shape.
Memory: warm runs peak 20.0 GB (20480 MB), concurrency runs 19.0 GB (19456 MB), oMLX same
window 21.0 GB (22020096 KB), cap 24.6 GB.

## Gates

- sentry CPU (final build `ef34b3fc`): check (0/boundary), stage1-5 CPU (incl.
  `5/synthetic/hot-cache`, `5/synthetic/hot-tail`), http_transport 23 scenarios, template 42,
  glimmer_bf16, tensor_sdpa, memory_guard, ceiling all pass (11:00-11:01Z).
- m1-max Metal: stage3/4/5 gpu pass (incl. `5/metal/hot-cache`, `5/metal/hot-tail`) on the
  reverted-to-same server code (`a39a95b1`/`ef34b3fc` server.xsh identical; the reverted
  pipelined build also passed them before revert).
- Not run on sentry: glimmer protocol/tokenizer (need pinned metadata staged only on m1-max).

## Handoff

The server-side spatial cost at block 64 was the restore build + tokenize; block 512 + hot tail
is the default now and lands 2K ~0.68-0.71 s (oMLX 0.42-0.75 s) and 16K ~1.03-1.32 s (oMLX
0.64-0.90 s). The pipelined device-step decode is faster in-tick but slower to first delta
end-to-end; don't repeat it without measuring end-to-end. Remaining warm time is tokenize (~0.1 s
at 2K after single-parse), restore build, first tick (~0.23-0.3 s at 2K warm) and framing.
