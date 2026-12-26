# xinfer: release build, a real FX turn, 8K tokens and plain MLX

December 26, 2026. Design, written before the first measurement. Joshua approved these four steps.
They close gaps of [XINF-6](2026-12-25-xinfer-stage6-real.md#remaining-gaps-honest) and give one speed
comparison. Nothing is tuned here: XINF-7 stays closed.

**Why.** Every xinfer script ran a debug build of XSH. Its times say nothing about the engine, and a
real FX turn did not finish. A [new Metal engine](https://github.com/ricfulop/MIT-CBA-Glimmer15-Blood/tree/9b5b45ac594dc9455c0f19ea0555b62ea9a986d9)
raised the question whether xinfer should replace MLX kernels with its own.

| Step | Passes if |
| --- | --- |
| Release build | The build and `make xinfer-native-check` pass with `target/release` everywhere |
| FX turn | `real_fx.sh` ends with status 0 and an answer, with the timeouts of the daily settings |
| 8K prompt | Same prompt digest and first token as the pinned MLX reference, and all 64 probe logits within the XINF-6 tolerance |
| Speed | No pass or fail. `real_speed.sh` times three arms: `xinfer`, and plain MLX with the unquantized weights in BF16 and in FP32 as xinfer has them |

Speed runs two prompts (about 2K and 8K tokens) with chunks of 64 and 512 tokens and then 32 greedy tokens,
twice per arm, one GPU job at a time. Stop when memory pressure is above 1.

**What the speeds decide.**

- xinfer below 90% of FP32 MLX on decode: the loss is in the XSH graph and its calls. Work there first.
- Blood reports 25.43 tokens a second without speculation on 12.44 GB of weights, about 316 GB read a second.
  If BF16 MLX reads at least as much, Blood's kernels are no reason to leave MLX.
- Only if xinfer is at 90% or more and MLX reads less than Blood is a study of Metal kernels worth proposing.

**Limits known now.** Other sessions use the CPU of this host, so times are not clean. Blood's number is its
author's, on a Mac with 128 GB and other weights.

Nothing above this line changes after the first measurement.

## Results (2026-12-26, after the first measurement)

Host shared with other builds (load average 30-80 during runs), so wall times
below are upper bounds, not clean benchmarks. Release native kit
(`make xinfer-native-build`, `target/release/xsh`), pinned checkpoint
`mlx-community/Muse-Glimmer-1.5-30B-oQ4e` @ `a1db109e...` verified (13 files,
20,587,242,527 bytes) before every session; one GPU job at a time. Raw records:
`2026-12-26-xinfer-real-short.jsonl`, `2026-12-26-xinfer-real-manual.jsonl`,
`2026-12-26-xinfer-real-manual-memory.txt`, `2026-12-26-xinfer-real-fx.*`
(including `2026-12-26-xinfer-real-fx.log` with the console rc and seconds),
`2026-12-26-xinfer-speed-{xinfer.jsonl,mlx-bf16.json,mlx-f32.json}`,
`2026-12-26-xinfer-bf16-exactness.json` (tiny fixture, real trace, full-graph
window forward and chunked comparison numbers),
`2026-12-26-xinfer-donor-chunk.json`, `2026-12-26-xinfer-chunk-input.json`,
`2026-12-26-xinfer-chunk-xsh.json`, `2026-12-26-xinfer-chunk-compare.txt`,
`2026-12-26-xinfer-bf16-trace-compare.txt` and
`2026-12-26-xinfer-tiny-trace-{donor,candidate}.json`.
Runners: `xinfer/native/glimmer_real_trace.py` (donor/compare),
`xinfer/native/glimmer_real_trace.xsh` (XSH `forward_trace_last` emitter),
`xinfer/native/glimmer_real_chunk.py` (donor chunked rows, input file and
compare), `xinfer/native/glimmer_real_chunk_probe.xsh` (XSH chunked-32 probe
rows). The tiny BF16 fixture (`xinfer/fixtures/mini-a-bf16.*`) is a CPU
regression in `make xinfer-native-check` (`xinfer/native/glimmer_bf16_test.sh`,
48 logits at tolerance 1e-5, measured 5e-7).

### Release build — passes

`make xinfer-native-build` builds the release `xsh`/`xsht` kit and passes the
native tests; `make xinfer-native-check` passes all 66 offline checks
(boundary, stage1-5 CPU, HTTP replay, template, protocol, tokenizer and BF16
fixture) after the changes below. All scripts use `target/release` and the default FX
timeouts (no 90-minute overrides).

### Precision discrepancy — resolved for full-graph forwards (chunked prefill path remains)

The XINF-6 tolerance revision existed because XSH ran FP32 activations while
the pinned oMLX model runs BF16. The full-graph forward path now keeps the
checkpoint's dtype and matches the donor bit-for-bit (below). The chunked
prefill path (`generation.forward_cached`) matches the donor's chunked path
for `tools` but differs from it in the sliding-window truncation kernel path
(documented below), so the resolution is stated for full-graph forwards only:
new generic `tensor.sdpa` (`mlx_fast_scaled_dot_product_attention` with the
additive BF16 mask) and `tensor.rope` (`mlx_fast_rope`) primitives registered
in `xsh.patch` and `tensor.rs`; BF16 accepted by `quantized_matmul`,
`dequantize` and `scale`; BF16 rounding points equal to the donor (RMS norm in
FP32 then rounded; weighted norm rounds the normalized activation before the
weight; qk_scale FP32 then rounded; RoPE FP32 then rounded; softmax in FP32
with BF16 probabilities and BF16 context matmul inside fast attention);
`glimmer.prepare_weights` keeps BF16 weights native; the FP32 fixture path
keeps explicit-softmax attention because the CPU F32 oracle differs from the
fused kernel by 2e-5.

- Tiny BF16 fixture: the committed GPU traces
  (`2026-12-26-xinfer-tiny-trace-{donor,candidate}.json`) share 29 layer keys
  (embedding, layer0-3 `q`, `k`, `v`, `normed`, `attn`, `post_attn`, `out`)
  and equal the vendored donor at 0.0 on every one; the donor file has no
  logits row. The candidate's last-row logits match the committed CPU donor
  oracle at 5e-7 in the CPU gate (`glimmer_bf16_test.sh`, tolerance 1e-5);
  on GPU the candidate's last-row logits differ from that CPU oracle by up to
  1.5e-3, a device-kernel difference, and the GPU logits equality (4.9e-7)
  was measured only by an uncommitted scratch donor run, not by committed
  files. The real-model `hi` trace below is the committed logits evidence.
- Real model `hi` (153 tokens), GPU: full-forward trace equals the donor
  exactly at all 19 traced keys — embedding, layer0/1 `q`, `k`, `v`, `attn`,
  `post_attn`, `swiglu`, `mlp`, `out`, the final norm and all 202,048 logits
  (0.0 difference at every point,
  `2026-12-26-xinfer-bf16-trace-compare.txt`; donor fresh run equals the
  receipts). Both traces come from the committed runners
  (`glimmer_real_trace.py donor`, `glimmer_real_trace.xsh`).
- Release `real-short`: 0 failures, 1053 points, max_abs 0.0 (worst 5e-7
  receipt rounding) under the **original pre-registered tolerance
  `max(2e-2, 2e-2*abs)`**, restored in the oracles. Window full-graph logits
  (2261 tokens) match the receipt at 0.0 (standalone forward 20.2 s, 4.4 GB
  RSS; 332 s once in-session under host load). Timings (host-loaded): load
  tokenizer 6.1 s, model 7.2 s, qa 34.8 s, qa_forced 3.4 s, hi 15.9 s,
  code_forced 1.6 s, tools 39.9 s, window 331.8 s; greedy tokens equal
  receipts; 8-token SSE stream and cancellation unchanged.
- Release `real-manual`: 0 failures, 243 points, max_abs 0.0 (worst 5e-7)
  under `max(2e-2, 2e-2*abs)`. Timings: long-context 40.8 s (2261-token
  chunked-32 prefill + 2 decode), mixed-lanes 17.6 s, ssd-restart 45.6 s
  (block 54,529,801 bytes, matched 512, restored 1, tokens `[328,19669]`),
  sealed full-graph logits exact; peak RSS 9906 MB, swap +706 MB, 76% free at
  end. Fixed on the way: `prefix_cache.restore` now casts F32 block payloads
  back to the config activation dtype (lossless for BF16; block format
  unchanged), the prefix identity version is bumped from 2 to 3 so blocks
  written by the previous FP32-activation graph are invalidated instead of
  silently rounded on restore, and the sealed loop compares full-graph
  forwards.
- Chunked prefill execution-shape drift (donor itself is not bit-stable across
  shapes; see `2026-12-26-xinfer-donor-chunk.json`): donor chunked-32 versus
  its own full forward differs by probe max 0.25 / top max 0.53 / row max 0.66
  on `hi`, by probe max 1.5 / RMS 0.499 / top max 1.94 / row max 2.73 on the
  2261-token window prompt, and by 0.125 on `tools`; cold chunked-32 versus
  warm 153-prefill plus one-token decode drifts 0.25. XSH chunked-32 equals
  donor chunked-32 exactly for `hi` and `tools` (probe max 0.0, 0 of 64
  probes differ) and on the 2261-token window prompt differs from donor
  chunked by 0.5625 (probe max, 52 of 64 probes;
  `2026-12-26-xinfer-chunk-compare.txt`, reproduced by the committed runners
  and inputs): XSH applies an
  additive BF16 array mask over 2080 stored keys where the donor passes
  `causal` with `window_size=2048` over its 2079-key RotatingKVCache layout
  (same visible key sets); `tensor.sdpa` currently exposes only the additive
  mask mode, so XSH cannot issue the donor's windowed-causal call. This is an
  open gap, not a resolution. The cold-warm limit is set to 0.5 with the
  donor's measured 0.25 drift recorded; XSH reproduces 0.25.

### FX turn (`6/real-manual/fx`) — passes in release

`sh xinfer/native/real_fx.sh gpu`: `fx rc=0 seconds=274`, answer `ok`
(`2026-12-26-xinfer-real-fx.out`), server `DONE chats=1 steps=180`, empty
server stderr. The pinned FX 0.0.20 client sent its real 7368-token prompt
(chat template, tools and runtime context) against `serve_glimmer.xsh` with
the real tokenizer/weights on Metal. The debug build's `incomplete stream`
failure at 387 s did not reproduce and is attributed to the debug build.

### 8K context spot check and plain MLX speed

Prompts are the tokenized chat-template requests: 2261 tokens ("2k") and 8261
tokens ("8k"); 32 greedy decode tokens after each prefill, chunk 64 and chunk
512, one run per arm. The pinned MLX arms run the vendored oMLX model (BF16,
or FP32 for the unquantized parameters). Numbers are tok/s (prefill / decode):

| case | xinfer prefill | MLX BF16 prefill | MLX F32 prefill | xinfer decode | MLX BF16 decode | MLX F32 decode | probe max vs BF16 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2k/64 | 127.1 | 192.4 | 73.3 | 5.5 | 19.7 | 16.4 | 0.562 |
| 2k/512 | 110.7 | 525.3 | 344.8 | 5.0 | 16.0 | 9.8 | 1.188 |
| 8k/64 | 156.7 | 389.8 | 255.6 | 1.4 | 3.9 | 1.0 | 1.188 |
| 8k/512 | 77.9 | 636.8 | 100.0 | 1.6 | 18.7 | 0.7 | 1.000 |

- 8261-token prompt: same prompt digest and argmax (`328`) as plain MLX BF16
  in all four runs; greedy token prefixes agree 32/32 (2k/64, 8k/512), 26/32
  (2k/512) and 4/32 (8k/64); probe logits agree within 0.562 / 1.188 / 1.188 /
  1.000 on the four runs. The 8K criterion in the registered design requires
  the 64 probes within the XINF-6 tolerance, now restored to
  `max(2e-2, 2e-2*abs)`. `glimmer_real_speed.py compare` now enforces that
  bound: **the 8K logits criterion is not met on the chunked path**. Measured
  worst probe ratios against the bound: 2.83x at 2k/64 (probe 37185, diff
  0.5625 vs bound 0.1988), 5.56x at 2k/512 (probe 108746, 0.6562 vs 0.1181),
  6.55x at 8k/64 (probe 108746, 1.0312 vs 0.1575) and 5.10x at 8k/512 (probe
  138813, 0.9375 vs 0.1837)
  (`2026-12-26-xinfer-speed-compare.txt`). Prompt digest, argmax and first
  token pass in all four runs; greedy prefixes agree 32/32, 26/32, 4/32 and
  32/32 (only 8k/64 is under 26/32). The difference is the chunked
  sliding-window kernel path above; the full-graph path is bit-exact.
- Against the pinned F32 MLX arm, probes differ up to 2.92 (8k/512;
  1.86/1.70/2.27/2.92) because xinfer now runs BF16 like the checkpoint.
- Loading: xinfer 0.2 s model load (release, native BF16 weights),
  MLX 6.0-6.7 s; first xinfer forward 2.6 s. Weight bytes 16.71 GB (BF16) /
  18.46 GB (FP32 arm); MLX peak memory 17.8-20.1 GB.
- Protocol deviation (append-only): the registered design runs each case
  twice per arm; the committed arms hold one run per case per arm because
  shared-host load made each arm take 15 minutes or more. `real_speed.sh` now
  checks `vm.memory_pressure` (stop above 1) and logs `memory_pressure`
  before a run; the stop rule was not triggered (`vm.memory_pressure` 0 at
  check time). Single runs are upper bounds on a loaded host.
- Decision per the registered rules: on both 2k rows xinfer decode is about
  one third of FP32 MLX (5.5 vs 16.4 tok/s at chunk 64; 5.0 vs 9.8 at chunk
  512; BF16 MLX 19.7 and 16.0). Prefill is mixed: faster than FP32 MLX at
  2k/64 (127.1 vs 73.3 tok/s) but 3.1x slower than FP32 MLX at 2k/512
  (110.7 vs 344.8; 4.7x slower than BF16 MLX 525.3), and 1.5-8.2x slower than
  BF16 MLX across the four rows (mask construction and per-op XSH calls
  dominate, e.g. chunk 512 mask lists). At 8k, xinfer decode is 1.4-1.6 tok/s
  against FP32 MLX 1.0-0.7 and BF16 MLX 3.9-18.7; prefill is 156.7/77.9
  against FP32 255.6/100.0 and BF16 389.8/636.8. **The decode loss is in the
  XSH graph and its calls; work there first (XINF-7).** BF16 MLX at 19.7
  decode tok/s over 16.71 GB of weights reads about 329 GB/s, at least
  Blood's reported ~316 GB/s, so custom Metal kernels are not indicated.
  XINF-7 stays unstarted until the principal accepts XINF-6.

### Remaining gaps after this follow-up

- The 131072-token ceiling is unqualified; real context tested up to 8261
  tokens (max prompt 7368 in the FX turn, 8261 in the speed arm).
- No in-server memory guard; memory is host-sampled for one session.
- Feeding a real tool result back for a second turn was not run.
- The `ssd-restart` transcript still does not assert the pending token count
  directly (matched/restored/tokens do).
- Chunked-prefill sliding-window truncation uses an explicit mask rather than
  the donor's windowed-causal kernel path (0.5625 drift on the 2261-token
  window prompt, 1.0-1.19 in the 8K speed runs); visible key sets are
  identical and the full-graph path is exact, but the 8K probe-logit criterion
  is not met under the restored `max(2e-2, 2e-2*abs)` tolerance on the
  chunked path.
- Legacy KV blocks from the previous FP32-activation build are invalidated by
  the prefix identity version bump (2 to 3); `identity_of` still hashes only
  model/config/quant text, with the activation dtype implied by the bumped
  identity version.
- The speed arms were run once per case per arm (design says twice); see the
  protocol deviation above.
- `real_short.xsh` switches from the full graph to chunked prefill only above
  4096 tokens; every committed real-short case is 2261 tokens or fewer, so
  that branch has no committed transcript (chunked prefill is qualified by
  the warm/cold check, `real_speed` and `real_manual`).
- Timings come from a loaded shared host; XINF-7 optimization is not started.
