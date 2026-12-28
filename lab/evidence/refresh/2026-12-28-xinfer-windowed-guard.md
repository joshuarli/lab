# xinfer: windowed-causal attention, memory guard, follow-up turn and 16K context (m1-max)

December 28, 2026. Closes the XINF-6 close-out obligations under the owner's steering (2026-12-26
decision on XINF-6, request 14a027a4) and the unpause restricted to the m1-max host. XINF-7 is not
started.

## What changed

- **Generic windowed-causal SDPA.** `tensor.sdpa_windowed(q, k, v, scale, window)` calls
  `mlx_fast_scaled_dot_product_attention` with `mask="causal"` and `window_size=window` and
  materializes no mask tensor. `window >= 1` keeps the last `window` keys per query; `window == -1`
  is causal attention without a window limit (the donor's full-attention call). Additive-mask
  `tensor.sdpa` is unchanged. `xinfer/native/tensor_sdpa_test.xsh` covers small shapes, window
  boundaries, `-1`, and invalid inputs against the additive-mask scalar reference (536 values;
  max scalar diff 4.993e-06, windowed-vs-additive pair diff 0.0).
- **BF16 attention paths.** `glimmer.graph` (full-graph forward) and `generation.forward_cached`
  (chunked prefill and decode) call `tensor.sdpa_windowed` for every BF16 layer: sliding layers
  pass `window=2048` over the stored keys (the RotatingKVCache layout keeps 2048 keys, 2079
  visible at chunk boundaries), full layers pass `-1`. No XSH mask list is built on the BF16 path.
  The FP32 fixture path keeps the additive-mask attention.
- **In-server memory guard.** `xinfer/policy/memory.xsh` is a pure guard state (sample every N
  ticks, 25% hysteresis above the floor); `server.tick_guarded`/`guard_observe` sample
  `system.memory().available` and drive the scheduler `paused`/`over_limit` inputs;
  `http_transport.serve_listener_guarded` runs the guarded loop and reports `guard_samples` and
  `guard_limited`; `serve_glimmer.xsh` takes the floor in MB (argv 5, default 2048) and sample
  period in ticks (argv 6, default 8). `xinfer/native/memory_guard_test.sh` covers the policy and
  one guarded tick loop (0 failures, ticks=6, policy=8).
- **Harness RSS guard.** `xinfer/native/rss_guard.sh` samples the child RSS every 0.5 s, aborts
  over the cap and records the peak; `real_short.sh`, `real_manual.sh`, `real_speed.sh` and
  `real_fx.sh` run under it (`XINFER_RSS_CAP_MB`, default 24576 MB). The guarded runs need
  `/usr/bin/env DYLD_LIBRARY_PATH=...` because the m1-max system shell drops `DYLD_*` from child
  shells. `XINFER_GLIMMER_RECEIPTS` and `XINFER_GLIMMER_SEALED_RECEIPTS` select host-paired
  reference receipts.
- **Multi-turn tool use.** The real cases gain `tools_followup` (the tools prompt plus the
  assistant's tool call and a real tool result; 765 tokens); the pinned donor receipts were
  regenerated (`glimmer_real_receipts.json`, original cases unchanged, `tools_followup` adds 16
  greedy tokens). The short and manual oracles accept a near-tie greedy divergence only where the
  reference margin is 0.0 (the `tools_followup` step 6 receipt has margin 0.0 between 5430 and
  97013; the candidate picks 97013) and print it.
- **SSD pending assertion.** `real_manual.xsh` emits `prompt_len` and `prefill_tokens` for the
  restored `ssd.second` request; the oracle asserts `prefill_tokens == 692 - 512 == 180`, so a
  server that ignores the restored prefix fails.
- **Context ceiling.** `server.submit` (fresh and restored) rejects prompts longer than
  `max_position_embeddings` with `context-length`, and decode stops at the ceiling; the offline
  `ceiling_test` checks the boundary at 131072 (0 failures, 6 checks).

## Host and the 2026-12-26 memory incident

On 2026-12-26 the 16K xinfer speed arm on sentry spiked to 30+ GB RSS and nearly exhausted the
48 GB shared host; the CoS killed it. Cause: explicit additive attention masks for a 16K prompt
were materialized as XSH float lists (16K x 16K = 268M cells; ~2 GB per mask at the P1 dense 8 B
per element, ~9 GB before it). The windowed-causal path removes the n x n list entirely. Measured
after the change (release build, m1-max, RSS guard): 16K chunked probe peak 16301 MB, 8K chunked
probe peak 16295 MB, 16K real-context arm peak 16335 MB (cap 16384/24576 MB). The owner unpaused
Xinfer on m1-max only (roadmap 49f3fe4), 64 GB unified memory.

## Results (m1-max, release build ca767e51, guarded)

Host: m1-max (Apple M1 Max, 64 GB). `make xinfer-native-check` on m1-max passes all 65 checks
(boundary, stage1-5 CPU, HTTP replay, template, protocol, tokenizer, BF16 fixture, tensor-sdpa
536 values, memory-guard, ceiling), 0 failures.

Reference receipts are host-paired: regenerating the pinned oMLX reference receipts on m1-max for
the same prompts and model changes the BF16 probe logits by up to 0.9375 (0.125-0.9375) against
the receipts generated on sentry, so the m1-max runs compare against m1-max receipts
(`2026-12-28-xinfer-receipts-m1max.json`, `2026-12-28-xinfer-sealed-receipts-m1max.json`).

### Chunked prefill probes against plain MLX BF16 on the same host

| case | xinfer worst ratio vs bound | probe max diff | argmax | xinfer prefill s | MLX BF16 prefill s | xinfer peak RSS MB |
| --- | --- | --- | --- | --- | --- | --- |
| 2k/64 (2261 tokens) | 0.0 | 0.0000 | 328 | 35.4 | 30.1 | 16298 |
| 2k/512 | 0.0 | 0.0000 | 328 | 29.8 | 27.5 | 16298 |
| 8k/64 (8261 tokens) | 0.0 | 0.0000 | 328 | 172.2 | 106.8 | 16295 |
| 8k/512 | 0.0 | 0.0000 | 328 | 128.1 | 101.4 | 16295 |
| 16k/64 (16361 tokens) | 0.0 | 0.0000 | 328 | 260.7 | 217.4 | 16301 |

Tolerance is the restored `max(2e-2, 2e-2*abs)`. Before the `window=-1` fix the last small chunk of
a full-attention layer used `window_size=len_all` and differed up to 0.375 (8k/64) and 1.875
(16k/64, 8.99x the bound) from MLX; plain causal (`-1`) is exact.

### 16K real-context run (`real_speed.xsh`, chunk 64 + 32 greedy decode)

`2026-12-28-xinfer-speed16k-xinfer-m1max.jsonl` against `2026-12-28-xinfer-speed16k-mlx-bf16-m1max.json`:
prompt 16361 tokens equal (digest equal), argmax 328 equal, all 64 probes within the bound
(largest difference 0.000, `compare` rc=0), 15/32 greedy tokens equal, prefill 63.6 tok/s against
MLX BF16 75.2, decode 2.0 tok/s against 14.6, xinfer peak RSS 16335 MB against MLX peak 17.3 GB.
This qualifies real context to 16361 tokens (was 8261).

### Real-model sessions and FX turn (m1-max, host-paired receipts)

- `real-short`: 0 failures, 1134 points, max_abs 0.0 under `max(2e-2, 2e-2*abs)`
  (`2026-12-28-xinfer-real-short-m1max.jsonl`), peak RSS 16430 MB (cap 24576).
- `real-manual`: 0 failures, 243 points, max_abs 0.0
  (`2026-12-28-xinfer-real-manual-m1max.jsonl`), peak RSS 16690 MB (cap 24576), swap
  used 1664.5 -> 1648.5 MB (no growth). The tool-result follow-up turn ran through
  the real model (`tools.followup`: prompt 765 tokens, 16 completion tokens); the SSD
  restart transcript asserts `prompt_len 692, matched 512, prefill_tokens 180`.
- FX turn: not repeated on m1-max. The pinned FX 0.0.20 release binary is built for
  the M5 Max host and dies with SIGILL on M1 Max (exit 132); the FX turn remains
  qualified by the 2026-12-26 release run on sentry (`fx rc=0 seconds=434`, answer
  `ok`, guarded server) recorded in the [release record](2026-12-26-xinfer-release.md).

## Remaining gaps

- The 131072-token ceiling is enforced and unit-tested (`context-length` on submit/restore and
  decode stop), but no 131072-token real run was attempted: real context is qualified to 16361
  tokens. A 131K run would take hours of GPU time here (prefill scales roughly quadratically on
  the 13 full-attention layers; extrapolating the 16K prefill 260.7 s and full-attention cost
  gives a multi-hour prefill) and is left for the owner.
- Donor BF16 logits differ by host (up to 0.9375); the committed receipts were generated on
  sentry, the m1-max runs use m1-max receipts. Oracle comparisons are only meaningful against
  receipts made on the same host.
- `real_short.xsh` uses chunked prefill only above 4096 tokens; committed real-short cases are
  shorter (the 16K run covers chunked prefill at length).
- Speed arms are single-run upper bounds; XINF-7 optimization is not started.
