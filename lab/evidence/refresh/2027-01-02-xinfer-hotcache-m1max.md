# Xinfer device-resident hot prefix cache (LABS-16): warm TTFT, matched concurrency, memory

January 2, 2027 (UTC). Request 90b0021b (Xinfer captain; LABS-16, XINF-7). Follows the
[three-way re-measure](2027-01-02-xinfer-threeway-lever3-m1max.md). Host: m1-max (Apple M1 Max,
64 GB, macOS), checkpoint `xinfer-7/.work/tmp/x6/model` (5 shards) with metadata `x6/hf`;
oMLX 0.8.8 is `~/.omlx/builds/5a4b2262…` (4 GB hot cache, max-concurrent 4). Build on m1-max:
`63e7461f` (sentry kit copied; `built` manifest refreshed), one GPU arm at a time through the
queue scripts, 1-min load per step in the `*-queue.log` files.

## What landed

- **Device-resident hot block cache** (`b48ad085`,`0aba9bc3`): a bounded LRU layer in
  `prefix_cache.Store` (`HotCache`/`HotBlock`/`HotLayer`) holding each block's KV as resident
  tensors in the layouts generation uses — full layers head-first `[kv_heads, block_size, dim]`,
  sliding layers head-first temporal rows `[kv_heads, positions, dim]` — plus positions and byte
  size. Commit fills it from live cache slices (full) and the captured block payload decoded
  once (sliding); restore concatenates hot tensors directly with no bytes decode/encode or
  transposes, decodes disk blocks per block and promotes them, and allows mixed hot/cold
  restores. Disk eviction drops hot entries; entries are snapshot copies so in-place cache
  appends cannot mutate them. Disk write-through and the v2 block format are unchanged.
  `serve_glimmer` takes `cache_hot_mb` (argv 9, default 4096, 0 disables) and sets the budget.
- **Hot partial-block tail** (`3417dc1a`): block-64 matching leaves up to 63 prompt tokens
  after the last full block, and that suffix prefill dominated warm TTFT. Commit also keeps the
  committed sequence's trailing rows past the last full block in the hot cache only (full
  `[kv_heads, r, dim]`, sliding last `min(r, window)` rows, tokens, parent hash, bytes).
  `session_submit` matches the prompt continuation against the tail tokens and restores up to
  `prompt_len - 1` tokens (one pending token for the first logits). `restore` accepts
  `matched = blocks * block_size + tail tokens`; sliding coverage requires the kept rows to
  cover the matched tail positions (window < block size only allows a full-tail match), and the
  tail counts toward the hot budget. Cached blocks and tail are restored into padded
  full-attention buffers (`kv_capacity(matched + 1)`) so the first continuation token appends in
  place.
- **Request enqueue** (`63e7461f`): `submit_parsed` / `submit_restored_parsed` let the prefix
  session enqueue the request and prompt it already parsed and tokenized instead of parsing a
  16K prompt twice (one tokenization ~0.3 s).

Gates: stage5 CPU/Metal groups `5/synthetic/hot-cache`, `5/synthetic/hot-tail`,
`5/metal/hot-cache`, `5/metal/hot-tail` (hot==disk restore digest equality, reopen promotion,
tiny-budget LRU eviction with mixed restore, tail restore to `prompt_len-1` with tokens equal to
cold and rows within 1e-4/1e-4); `http_transport` cache-hub scenario asserts the warm restore
hits the hot cache and that window 2 < block 64 leaves the tail unmatched. Metal on m1-max
(stage3/4/5 gpu) and sentry CPU gates (check, stage1-4, stage5, http_transport 23 scenarios,
template 42, bf16, sdpa, memory_guard, ceiling) pass; glimmer protocol/tokenizer tests need the
pinned metadata that sentry does not carry.

## Warm TTFT over HTTP (block 64 and 512, hot 4096 MB vs hot off vs oMLX 0.8.8)

`serve_glimmer` cold -> warm -> warm2 (three identical streaming requests, 8 tokens,
`temperature=0`, first streamed delta; warm = first continuation after commit filled the hot
cache, warm2 = steady state after the one-time first-warm kernel compiles). 2K prompt 2261
tokens, 16K prompt 16361 tokens. m1-max 09:30-09:49Z, 1-min load 3.5-5.7.

| config | cold TTFT s | warm TTFT s | warm2 TTFT s | matched tokens |
|---|---|---|---|---|
| b64 hot 4096 2K | 34.98 | **1.029** | 0.739 | 2260/2261 (99.96%) |
| b64 hot 4096 16K | 249.67 | **2.877** | 3.241 | 16360/16361 (99.99%) |
| b512 hot 4096 2K | 34.07 | **0.707** | 0.708 | 2260/2261 |
| b512 hot 4096 16K | 244.63 | **1.320** | 1.032 | 16360/16361 |
| b64 hot 0 2K (no hot) | 34.97 | 1.326 | 1.299 | 2240/2261 (99.07%) |
| b64 hot 0 16K (no hot) | 249.66 | 2.694 | 3.498 | 16320/16361 (99.75%) |
| oMLX 0.8.8 2K (same window, 09:48) | 23.89 (SSD cache persisted) | **0.751** | — | 2259/2261 |
| oMLX 0.8.8 16K (same window, 09:48) | 1.64 | **0.896** | — | 16359/16361 |
| oMLX 0.8.8 2K / 16K (09:53 rerun) | 14.33 / 0.94 | 0.421 / 0.643 | — | same |

oMLX warm TTFT varies 0.42-0.75 s at 2K and 0.64-0.90 s at 16K across two runs four minutes
apart in this window (0.617 / 1.030 in the earlier quiet window). Against the adjacent 09:48 run:
block 64 2K **1.37x** oMLX (within 2x), block 512 2K **0.94x**; block 512 16K **1.47x** (steady
1.15x), block 64 16K **3.21x**.

**16K block-64 decomposition** (m1-max debug probe, 16K, same build, load ~4): 1.05 s submit
(parse/tokenize ~0.65 s before the single-parse change, lookup + restore build ~0.35 s for 255
blocks; hot restore eval itself 79-143 ms), 0.47-0.68 s first tick (1-token prefill: one
forward ~0.16 s + first-warm kernel compile ~0.25 s + restore eval), 3-4 decode ticks at
0.17-0.20 s each before the first visible delta (~0.7-0.8 s; the server decodes through
`forward_cached`, which materializes host logits every token, against the 71.6 ms pipelined
probe), and hub/guard overhead ~35 ms/tick. Block 512 cuts the block count from 255 to 31
(restore build, lookup touch and per-block loops shrink ~8x) and lands at 1.32/1.03 s. The
residual gap is server-side per-request and per-decode-tick cost, not SSD or hot data movement;
it is the same lever the next decode/throughput work targets (LABS-15/LABS-17).

## Matched concurrency 1/2/4 (HTTP, 2K prompt, 8 output tokens per request)

Both servers launched with the same script (`2027-01-02-xinfer-hotcache-conc.py`): one
non-streaming 1-token warmup request fills the prefix cache, then n=1/2/4 concurrent streaming
completions (delta timestamps and per-request first-delta latency), then n=1/2/4 non-streaming
completions (server-reported `usage.completion_tokens`, client wall time). m1-max 09:49-09:55Z,
1-min load 3.1-7.2.

Counting: SSE deltas are visible pieces only (xinfer 5 deltas for 8 usage tokens; oMLX 3-5
deltas for 8 completion tokens and no usage without `stream_options`), so streaming token counts
are not comparable across servers. The matched throughput number is the **non-streaming**
completion (usage tokens / client wall); first-token latency is the streaming first-delta time
and does not depend on delta count.

| engine (load) | streaming TTFT ms n=1 | n=2 | n=4 | plain wall ms n=1/2/4 | plain agg tok/s n=1/2/4 |
|---|---|---|---|---|---|
| xinfer hot 4096 (3.1-4.2) | 930 | 970 / 1729 | 2270 / 1498 / 3037 / 3818 | 1107 / 2117 / 4245 | **7.22 / 7.56 / 7.54** |
| xinfer hot 0 (5.7-7.2) | 1443 | 1593 / 2930 | 2321 / 5039 / 3691 / 6388 | 1651 / 3273 / 6771 | 4.85 / 4.89 / 4.73 |
| oMLX 0.8.8 (4.9-5.7) | 395 | 836 / 728 | 1616 / 1324 / 1203 / 1492 | 666 / 1293 / 2239 | **12.01 / 12.38 / 14.30** |

Hot cache + tail cuts xinfer end-to-end latency 1.5x (n=1 1651→1107 ms, n=2 3273→2117, n=4
6771→4245) and raises aggregate throughput 1.5-1.6x; xinfer is 55-63% of oMLX aggregate tok/s
and its first-token latency is 2.1-2.4x oMLX. Streaming delta-window aggregate for xinfer hot
((tokens - n)/(wall - ttft_max)) is 20.1 / 41.3 / 79.4 tok/s, but that formula excludes the
first-token time and oMLX's delta count under-reports tokens, so it is not a matched figure. One
first run of the hot-4096 arm showed a 37 s first-request stall (not reproduced in the rerun
that produced these numbers; kept as `…-conc-xinfer-hot4096-firstrun.json`).

## Memory (16K, hot cache on)

`rss_guard` `phys_footprint` peak at 16K: xinfer **20480 MB (20.0 GB)** for block-64 hot 4096
(hot resident 831 MiB = 255 blocks + tail), block-512 hot 4096 and block-64 hot off alike; cap
24576 MB; oMLX same window 22020096 KB (**21.0 GB**). Budget note: the 4 GB hot budget is
accounted in the process; at 16K the prompt's blocks occupy 0.83 GB; a 128K context (no-hot
peak 21.5 GB) must pass `cache_hot_mb <= 2048` (or 0) to stay under the 24.576 GB cap.

## Handoff

The remaining warm/concurrency gap is in the server request/decode path (host-logit
`forward_cached` per decode tick, per-tick hub/guard overhead, per-block restore build at block
64). Device-resident restore itself is 79-143 ms at 16K and the tail removes the suffix prefill.
Next: LABS-17 sustained multi-agent workload through the HTTP server (design noted in the
three-way evidence).
