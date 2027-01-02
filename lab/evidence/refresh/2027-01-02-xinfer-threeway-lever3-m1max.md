# Xinfer three-way re-measure on m1-max with the lever-3 build, 128K perf arm, reliability re-run

January 2, 2027 (UTC). Request 8820dd83 (Xinfer captain; XINF-7). Follows
[lever 3](2027-01-02-xinfer-lever3-norm-parity.md). Host: m1-max (Apple M1 Max, 64 GB, macOS),
the only inference host. Build: `f7f0d7c9` (levers 1-3, norm parity) with the sentry-rebuilt
`xsh`/`xsht` (sha256 `94535a88…` / `48b9b41c…`) copied to
`.work/wt/xinfer-levers/.work/tmp/xinfer-native`; the checkpoint is the read-only
`xinfer-7/.work/tmp/x6/model` (5 shards) with metadata `x6/hf`; the oracle venv and vendored
oMLX `mlx_vlm` are `x6/{venv-oracle,vendor_mlx_vlm}`; oMLX 0.8.8 is
`~/.omlx/builds/5a4b2262…` (control arm). One GPU arm at a time, all through the queue script
`2027-01-02-xinfer-threeway-lever3-queue.sh` (start/end UTC and 1-min load per step in its
`queue.log`). Same `libmlx.dylib` (sha256 `0b8158bf…`) for all arms.

Window: 06:34-07:30Z. 1-min load 3.0-5.9 through the speed arms (quiet window); all steps
except where noted are single runs labelled as such.

## Three-way table (xinfer lever 3 / stock MLX BF16 / oMLX 0.8.8)

| front | measurement | xinfer lever 3 | stock MLX BF16 | oMLX 0.8.8 (same window) |
|---|---|---|---|---|
| prefill cold | tok/s, `real_speed` (chunk 64 / 512) | 2K 62.7 / 76.3; 16K 68.4 (c64); 32K 65.5 (c64); 128K 60.1 (c512, 2150 s) | 2K 73.4 / 81.8; 16K 75.2; 32K 72.3 | 16K 76.4 suffix-prefill (14313 re-prefilled in 187.4 s after 2048 cached); 2K cold TTFT 43.4 s (kernel warm-up, not a rate) |
| decode (probe, pipelined) | ms/token, zero-KV probe | 2K 66.8 (15.0 tok/s); 16K 71.6 (14.0) | pipelined 2K 60.4-61.4, 16K 64.6-65.3 | `generation_duration` 2K 0.94 s/15 = 62.7 ms (15.96 tok/s); 16K 0.99 s/15 = 66.0 ms (15.15) |
| decode (harness) | tok/s, `generation.resume` pipelined after real chunk-64 prefill, 32 tokens | 2K **14.82** (67.5 ms/token); 16K **13.67** (73.2 ms/token) | — | — |
| decode (serial harness) | tok/s, `real_speed` serial `forward_cached`, 32 tokens | 2K 12.58 / 11.57 (c64/c512); 16K 11.88; 32K 11.56; 128K 8.23 | 2K 15.25 / 14.04; 16K 14.42; 32K 13.43 | — |
| warm TTFT (HTTP, prefix cache) | s to first streamed token (cold -> warm) | block 64: 2K **1.34** (cold 43.10); 16K **3.74** (cold 252.95); block 512: 2K 4.12; 16K 9.37 | — | 2K **0.617** (cached 2259/2261); 16K **1.030** (cached 16359/16361) |
| concurrency (partial) | aggregate decode tok/s at n=1/2/4 (2K prompt, 8 tokens) | **11.9 / 14.3 / 20.0** (in-process `server.tick` probe, cold cache per case; first-token 34.4 / 64.8 / 129.5 s) | — | **25.8 / 17.1 / 42.5** (HTTP, warm prefix, coalesced SSE) |
| memory | peak footprint | `real_speed` peak RSS 19456 MB (2K/16K/32K), 21504 MB (128K); cap 24576 | 17.72 GB (`mx.get_peak_memory`) | footprint peak 23068672 KB = 22.0 GB |
| reliability | gates | stage4/5 GPU + http_transport pass; real_short decode/server/warm equivalence pass (logits.* host drift) | — | n/a |

### Notes on comparability

- **Prefill**: xinfer numbers are `real_speed` (chunked prefill then 32 greedy serial tokens,
  each case from an empty cache). The stock-MLX arm ran the same cases in the same window at
  identical prompts (prompts 2261 / 16361 / 32861 tokens, same `prompt_sha256`, same argmax
  328 and identical first tokens). xinfer prefill is 84-94% of stock MLX BF16; the residual is
  the per-chunk XSH build and the in-graph work, unchanged by levers 1-3 (decode path). The
  oMLX 0.8.8 same-window server arm (`omlx-speed-2k16k.json`) served 2K warm in 0.617 s (2259
  of 2261 cached) and 16K cold in 187.4 s for 14313 re-prefilled tokens = 76.4 tok/s suffix
  prefill (2048 cached), matching the earlier 76.3.
- **Decode**: the zero-KV probe (66.8 / 71.6 ms) isolates the decode token; the pipelined
  harness path (`generation.resume` -> `decode_pipelined`, after a real chunk-64 prefill)
  measures 67.5 ms/token at 2K (see decode-harness section; the serial `real_speed` loop is the
  old host-token path at 11.6-12.6 tok/s and is not the lever-3 number). oMLX's same-window
  `generation_duration` is 62.7 ms/token at 2K and 66.0 ms/token at 16K (15.96 / 15.15 tok/s;
  the earlier same-day 61.3 / 61.9 was a quieter moment; within noise of the probe's 60.4-61.4
  / 64.6-65.3 stock-MLX pipelined). Against oMLX, xinfer lever 3 is **~94% of oMLX at 2K
  (66.8 vs 62.7 ms) and ~92% at 16K (71.6 vs 66.0 ms)** of single-stream decode.
- **Warm TTFT over HTTP** (`serve_glimmer` + prefix cache v2, chunk 64, block 64 with 512
  blocks or block 512 with 64 blocks, guard floor 2048 MB; cold and warm in one process, 8
  tokens, `temperature=0`, first streamed delta; `warm-b64-2k.log`, `warm-b64-16k.log`,
  `warm-b512-2k.log`, `warm-b512-16k.log`): block 64 warm is **1.34 s at 2K** (cold 43.10 s)
  and **3.74 s at 16K** (cold 252.95 s); block 512 warm is 4.12 s at 2K and 9.37 s at 16K
  (fewer, larger blocks; larger suffix re-prefill). oMLX's same-window warm TTFT is **0.617 s
  at 2K and 1.030 s at 16K**, serving a cache hit from its 4 GB **hot (memory-resident) cache**
  with 2259/2261 and 16359/16361 prompt tokens cached — no SSD read and a 2-token suffix.
  xinfer's block store is SSD-only and re-prefills the suffix: the block-64 warm 2K gap is
  2.2x and 16K 3.6x. That is what LABS-16 (device-resident hot block cache) addresses.
- **Concurrency**: the xinfer probe drives the in-process server (`server.tick`, slice
  `decode_batch`, one token per lane per tick) from **cold** caches for every case: its n=1-4
  first-token times are 34.4 / 64.8 / 129.5 s (sequential cold prefills of the 2261-token
  prompt) and the aggregate decode rate is 11.9 / 14.3 / 20.0 tok/s. oMLX's conc harness warms
  the prefix first and streams over HTTP with burst coalescing (3-4 SSE deltas per 8-token
  request), so its rates (25.8 / 17.1 / 42.5 with n=2 lower than n=1 from coalescing noise)
  are warm-cache, client-side numbers, not matched to the xinfer arm. A matched concurrent
  comparison (same warm/cold state, same streaming accounting) is LABS-16's re-measure. These
  rows are marked **partial** until that matched run (not a final parity claim). Both were run
  at load 3.3-4.1.
- **Memory**: 19456 MB peak RSS for xinfer at 2K/16K/32K, 21504 MB at 128K (cap 24576 MB),
  stock MLX BF16 17.72 GB, oMLX 22.0 GB footprint peak.

## 128K perf arm (xinfer lever 3, real 129161-token prefill, chunk 512, 32 decode tokens)

m1-max, 07:18:30-07:54:32Z, 1-min load 3.66-4.55, `real_speed.sh xinfer` with
`SPEED_ONLY=128k` (raw `xinfer-speed-128k.jsonl`, log `xinfer-128k.log`):

- prompt 129161 tokens (the `glimmer_real_speed.py` 128k case, 8600 filler repeats);
- prefill (chunk 512): **2150.2 s = 60.07 tok/s** (35.8 min; 32K was 65.5 tok/s in the same
  day's chunk-64 run — the 13 full-attention layers still attend 128K keys at the last chunks,
  and the prefix-cache/MLX working set at 128K is ~21.5 GB);
- decode: **8.23 tok/s (121.5 ms/token)** for 32 greedy tokens through the harness's serial
  `forward_cached` loop (the pipelined `generation.resume` path was not measured at 128K;
  the zero-KV probe's lever gains at 2K/16K come from the pipelined build, so the 128K
  pipelined rate is expected higher; not claimed here);
- tokens [328, 19669, 200023, 5859] and argmax 328 match 2K/16K/32K and the stock-MLX arm;
- **peak RSS 21504 MB** (cap 24576 MB; 16K/32K were 19456 MB) — within the oMLX 22.0 GB peak;
- no ceiling, cache-shape or memory-guard failure; the run completed normally.

## Decode through the harness path (`generation.resume` -> `decode_pipelined`)

Probe `2027-01-02-xinfer-threeway-lever3-decode-harness.xsh`: one real chunk-64 prefill through
`forward_cached`, then 32 greedy tokens through `generation.resume` (the public path, which
runs the lever-1 pipelined loop `decode_pipelined`), same 2K/16K prompt as `real_speed`:

| prompt | prefill | prefill tok/s | decode ms/token | decode tok/s | first token |
|---|---|---|---|---|---|
| 2K (2261 tokens) | 36.8 s | 61.5 | **67.47** | **14.82** | 328 |
| 16K (16361 tokens) | 242.7 s | 67.4 | **73.16** | **13.67** | 328 |

This confirms the zero-KV probe through the harness path (67.5 vs 66.8 ms at 2K, 73.2 vs 71.6
ms at 16K; the small excess is the public loop's per-step host logits materialization).

## Reliability re-run (post-lever-3 build)

- Metal gates re-run by the queue (`queue.log` 07:54:32-07:54:45Z, load 4.6-5.1): stage4 gpu
  (native-loop, multi-turn) pass; stage5 gpu (server-restart, hot-equivalence, ssd-equivalence)
  pass; `http_transport_test.sh` pass (6/http/transport, 23 scenarios, 23 exact checks).
- `real_short.sh gpu` (07:54:45-07:57:29Z, `real-short.jsonl`): greedy tokens for qa / hi /
  window / tools_followup match the receipts exactly; tool server tokens (71) match; stream run
  tokens [328, 19669, 200023, 25181, 1941, 26, 74269, 24649] finish "length"; cancellation
  checks pass; `warm.equivalence` max diff 0.359375 <= 0.5 with the same argmax 328 (cold
  chunk-64 prefill vs warm 1-token ring decode). The 191 oracle failures are all `logits.*`
  rows (max_abs 1.15625, worst ratio 40.7): the documented sentry-receipt host drift on
  m1-max on the unchanged full-graph `glimmer.forward` path (prompts < 4096), not lever 3.

## Protected capacity (LABS-18): agent-admit finding

- `agent-admit` exists at `~/usr/bin/agent-admit` on sentry and m1-max (a symlink into
  `~/usr/dotfiles/base/.local/bin/agent-admit`); `agent-admit-stats` exists too. The tool
  documents a cgroup-tree leaf through `doas smolrunners-launcher` with `--memory-max`,
  `--wait`, and refusal codes 69/75/78 when a host declares limits in the fleet host registry
  (`tools/sync/hosts.json`); job lines go to `~/.local/state/agent-admit/jobs.tsv`.
- On m1-max (macOS) there is no `/sys/fs/cgroup` tree and the registry declares no limits
  (`null null`), so `agent-admit` takes its `direct()` path: it `exec`s the command unchanged,
  records no job and grants no exclusive/quiet window (verified: `agent-admit --name
  xinfer-admit-probe --memory-max 2G -- true` returned 0; `~/.local/state/agent-admit` does
  not exist on m1-max; `agent-admit-stats` prints nothing). The same holds on sentry.
- So on this fleet the only available quiet-window mechanism for m1-max is coordination
  through the CoS/xvmm message channel (which paused sentry CPU but does not own m1-max) and
  observing `sysctl -n vm.loadavg`; the queue recorded load at every step. No new orchestration
  was built. This measurement ran through `agent-admit --class agent --name xinfer-threeway
  --memory-max 64G -- sh queue.sh` (pass-through) at load 3.0-5.9, a quiet window without a
  grant. LABS-18's request path is documented here for the plan.

## LABS-17 workload design (sustained multi-agent coding through the HTTP server)

Short design for the next milestone, not built here:

- **Workload**: N (e.g. 4) concurrent streaming chat sessions against `serve_glimmer` over the
  OpenAI-compatible HTTP API, each a multi-turn agent loop with tool calls: fixed XSH coding
  tasks (one per session, sealed set from the XSH task corpus used for acceptance), tools =
  read_file/write_file/run (fixture workspace per session), reasoning effort low,
  `temperature=0`, fixed seeds; each turn streams to completion, client executes the tool
  call and sends the next turn with the prefix cached. Wall-clock budget per run (e.g. 20 min),
  per-turn `max_tokens` cap. Record per-request tokens, TTFT, decode rate, turns, completions,
  peak RSS, and restarts/recoveries.
- **Independent grader**: run the existing XSH task oracle/tests for each session's task on
  the produced workspace **outside** the engine (separate process, no engine self-report);
  score = accepted tasks per machine-hour (plus decode/prefill throughput, memory,
  reliability counts). Show the grader rejects an empty/broken workspace before the run.
- **oMLX control**: identical prompts/turns/tools over oMLX 0.8.8's OpenAI-compatible endpoint
  in the same protected window, same grader, same budget; compare accepted tasks/hour.
- **Dependency**: the warm-prefix path is LABS-16's hot device-resident block cache (and the
  HTTP hub path into it); the multi-turn prefix hit cost is what the sustained workload
  measures.
