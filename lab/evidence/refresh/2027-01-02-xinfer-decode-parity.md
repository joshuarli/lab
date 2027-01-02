# xinfer decode parity on m1-max: per-op split, oMLX 0.8.8's decode path, ranked levers

January 2, 2027 (UTC). Request f5bb5e74 (Xinfer captain, XINF-7 primary milestone: oMLX 0.8.8 parity
on Glimmer 1.5 30B oQ4e). Host: m1-max (Apple M1 Max, 64 GB, macOS 26.x), mlx 0.32.5. The xinfer native
kit, the oracle venv and the oMLX 0.8.8 install all link the same `libmlx.dylib`
(sha256 `0b8158bf29ecac60049f9163dda9537aab10d6fd8aa3d7614c646c3e6f810750`), so the arms share one MLX
build and one set of Metal kernels.

## Bottom line

- **The 2x gap is not 2x.** oMLX 0.8.8's own server accounting on m1-max is
  `generation_duration` **0.98 s / 16 tokens = 61.3 ms/token (16.4 tok/s) at 2K and 0.99 s / 16 =
  61.9 ms/token (16.1 tok/s) at 16K** (re-measured 2027-01-02 19:52-19:55 UTC; the 2027-01-01
  18:37-18:41 run gave 0.94 s / 17.0 tok/s and 0.98 s / 16.3 tok/s). That matches the in-process
  stock-MLX pipelined arm measured in the same window (**60.4-61.4 ms/token at 2K, 64.6-65.3
  ms/token at 16K**). The earlier "~19-20 tok/s" oMLX figure was the client
  first-to-last-delta estimate with burst coalescing (5 SSE chunks for 16 tokens): 15 tok /
  0.754-0.794 s = 18.9-19.9 tok/s drops the ~0.1-0.2 s of decode the first coalesced chunk
  absorbs.
- **xinfer decodes at 82.9 ms/token at 2K and 85.0 ms/token at 16K** in the same quiet window
  (load 1-min 7.4-10.3): ~12 tok/s, 1.30x slower than stock MLX serial (64.0 / 68.0 ms) and 1.36x
  slower than stock MLX pipelined (60.8 / 65.0 ms).
- The 19-21 ms gap splits into **~13-15 ms of serial XSH graph build** (stock MLX's Python build
  is 1.9 ms and its pipeline hides it; xinfer's ~15 ms build is serialized with the GPU) plus
  **~5-6 ms of extra GPU work**: ~6 ms of sliding-window KV copies/transposes (concat + slice +
  transpose for 39 layers, vs oMLX's in-place rotating buffer) and ~4 ms of norms (4 separate
  compiled centered norms + compiled q/k RMSNorm closures vs oMLX's `mx.fast.rms_norm` and
  compiled `_prepare_mlp_input`/`_finish_mlp`), with the quantized matmuls at stock parity
  (heavy shapes 1.04-1.11x, the rest within chain dispatch noise).
- oMLX runs **no custom decode kernels** for Glimmer: its custom `affine_q{4,5,6,8}_qmm_t` native
  kernels are routed only for prefill (>= 2048 rows) by its Muse Glimmer prefill patch; decode rows
  fall through to stock `mx.quantized_matmul`, and `nn.QuantizedLinear` custom routes
  (`batched_decode_qmm`) need >= 6 rows. DFlash/MTP/SpecPrefill are disabled in the m1-max model
  settings.

## Method

All numbers on m1-max, quiet window (load 1-min 7.4-10.3 from other agents' CPU builds), same
real Glimmer oQ4e checkpoint (`xinfer-7/.work/tmp/x6/model`, 5 shards, 16.715 GB of quantized
weights + bf16 scales/biases; 14.971 GB weight bytes + 1.741 GB scales/biases), zero-filled KV
caches at the target offset (shapes and lengths only, no prefill), `temperature=0` style greedy
argmax. Probe sources: `2027-01-02-xinfer-decode-parity-xsh.xsh` (xinfer via the existing
`glimmer.linear` / `generation` code paths) and `2027-01-02-xinfer-decode-parity-py.py` (stock MLX
through the oMLX 0.8.8 vendored `mlx_vlm.models.muse_glimmer` code). Whole-step runs: xinfer
`generation.forward_cached` (build + eval + read of the argmax/logits row), stock MLX
`lm(tok, cache).logits` then `mx.eval` (serial), and a `GenerationBatch._step`-style 2-in-flight
`mx.async_eval` pipeline (pipelined). Per-op rows are chains of one op over the real per-layer
weights / real layer modules with a single `mx.eval`, ms per call: XSH numbers include ~8 us/op
of XSH dispatch and Python ~2 us/op, so small-op ratios are upper bounds; the chain sums overstate
each arm's eval time (1.66x for xinfer, 1.24x for stock MLX) and are scaled per arm below.

## Whole decode step (ms per token, steady steps, interleaved rounds)

| arm | 2K offset | 16K offset | tok/s (2K / 16K) |
|---|---|---|---|
| xinfer `forward_cached` (build ~15 + eval/read) | **82.9** (81.5-83.9, 2 rounds) | **85.0** (84.4-85.6) | 12.1 / 11.8 |
| stock MLX serial (build 1.8-2.0 + eval/read 61.8-62.9) | 64.0-65.8 | 68.0-69.1 | 15.2 / 14.5 |
| stock MLX pipelined (`mx.async_eval`, GenerationBatch style) | **60.4-61.4** | **64.6-65.3** | 16.4 / 15.4 |
| oMLX 0.8.8 server, `generation_duration` (see oMLX section) | 61.3 (16.4 tok/s) | 61.9 (16.1 tok/s) | 16.4 / 16.1 |

The build/eval split of the xinfer step is from the instrumented `generation.xsh` run
(`2027-01-02-xinfer-decprof-fast.xsh`, load ~20: build 14-15 ms, eval+read 75-111 ms). At load
~9 the clean whole step is 82.9 ms, i.e. eval+read ~68 ms; the 6-7 ms above stock MLX's 61.8 ms
eval is the GPU-side delta below. The 14-15 ms build is the XSH interpreter dispatch of ~1900
tensor ops (~8 us/op); stock MLX's Python build is 1.9 ms and its pipeline hides even that.

## Per-op numbers (ms per call, 2K offset unless noted)

| op (count per token) | xinfer XSH | stock MLX | note |
|---|---|---|---|
| q_proj 4096x6656 (52) | 0.102-0.106 | 0.0818 (2D: 0.0864) | mixed 4/5-bit, stock at parity + XSH chain dispatch |
| k_proj 256x6656 (52) | 0.053-0.055 | 0.029-0.031 | 4-bit |
| v_proj 256x6656 (52) | 0.055 | 0.0296-0.0309 | 4/5/6-bit |
| gate_proj attn 4096x6656 (52) | 0.098-0.099 | 0.077-0.079 | |
| o_proj 6656x4096 (52) | 0.097-0.101 | 0.076-0.078 | |
| up_proj 19968x6656 (52) | 0.275-0.281 | 0.254-0.256 | bandwidth-dominant |
| gate_proj mlp 19968x6656 (52) | 0.280 | 0.253-0.255 | |
| down_proj 6656x19968 (52) | 0.315-0.323 | 0.291-0.292 | |
| lm_head 202048x6656 6-bit (1) | 3.77-3.83 | 3.62-3.68 | |
| centered_rms_norm input/post_attn/pre_ff/post_ff (208) | 0.040-0.051 | 0.024 (1x) + `_prepare_mlp_input` 0.030 (2 norms+add) + `_finish_mlp` 0.018-0.038 (norm+add) | oMLX does 3 calls/layer, xinfer 4 + 2 adds |
| rms_core q + k (104) | 0.038-0.046 | 0.010-0.016 (`mx.fast.rms_norm`) | 3-4x: compiled closure vs fused kernel |
| sdpa sliding 2048 keys (39) | 0.094 (16K: 0.091) | 0.074-0.076 | window=2048, mask="causal" both |
| sdpa full (13) | 0.121-0.130 (16K: **0.471**) | 0.082-0.108 (16K: **0.346**) | full layers at 16K are 1.36x |
| sliding KV: concat K/V (78) | 0.044-0.049 | 0.022-0.045 (not needed; rotating in-place store 0.011-0.019) | xinfer copies 1 MB per op per layer |
| sliding KV: slice stored K/V (78) | 0.032-0.034 | slice view 0.018 | |
| sliding KV: transpose K/V (78) | 0.041-0.090 | 0.020-0.022 (not needed) | head-first rotating buffer |
| full KV in-place append (26) | `kv_append` 0.026-0.028 | `KVCache` slice store 0.031 (16K: 0.069) | parity |
| qk_scale f32 round trip (104) | 0.041-0.044 | 0.016-0.020 | same 3-op formula both |
| rope q (52) | 0.022-0.024 | 0.010 | same `mx.fast.rope` |
| gate sigmoid * joined (52) | 0.030-0.032 | 0.012-0.013 | |
| swiglu (52) | 0.034-0.040 | 0.010-0.012 | |
| final norm (`weighted_norm`, uncompiled) (1) | 0.38-0.56 | 0.203-0.212 (`mx.fast.rms_norm`) | |
| softcap (1) | 0.38-0.52 | 0.27-0.31 | |
| argmax + read_f32 row (1) | 1.17-1.25 | logsumexp 0.29 + argmax 0.30 | xinfer reads the full f32 row (0.8 MB) |

Chain sums (ms per token, 2K, raw chains): xinfer 113 ms vs stock MLX 77 ms, against whole steps
of 82.8 (incl. build, eval/read ~68) and 61.8. Chains over-count by 1.66x (xinfer) and 1.24x
(stock), so scaling each arm's chains by its own eval share (0.602 / 0.805) gives:

| component | xinfer eval | stock eval | delta |
|---|---|---|---|
| 8 qmm x 52 + lm_head | 42.6 | 48.6 | -6.0 (chain overhead; real kernels at parity) |
| norms (centered + qk) | 8.8 | 5.0 | +3.8 |
| sliding KV copies (concat/slice/transpose) | 6.4 | 0.7 (rotating store) | +5.7 |
| sdpa sliding + full | 3.2 | 3.2 | 0.0 |
| full KV append / store | 0.4 | 0.6 | -0.2 |
| qk_scale + rope + gate + swiglu | 3.7 | 2.3 | +1.4 |
| final norm + softcap + argmax/read | 1.0 | 0.9 | +0.1 |
| **total** | **66.1** | **61.3** | **+4.8** |

The negative qmm row is the chain artifact: the heavy projection kernels measure 1.04-1.11x
(up/gate/down/lm_head) and small ones 1.1-1.3x, within the ~8 us/op XSH dispatch included in
every timed chain (104 ops = 0.8 ms per qmm family). The 16K full-layer SDPA (0.471 vs 0.346
ms/layer, 1.36x) is the one real kernel-side residual.

## oMLX 0.8.8's observed decode path (build 5a4b2262, read-only)

Read at `/Users/josh/.omlx/builds/5a4b22628d5b209bab020c29ee951bf2add16c44/lib/python3.11/site-packages`.
The op sequence below is read from that code and the load log (no Metal frame capture was
taken); `~/.omlx/logs/server.log` (2027-01-01 18:37-18:41 and 2027-01-02 19:51-19:55) and
`~/.omlx/model_settings.json` show which patches load for `Muse-Glimmer-1.5-30B-oQ4e`:
`mlx_vlm_muse_glimmer_compat` (vendored `mlx_vlm/models/muse_glimmer/language.py`),
`Muse Glimmer quantized prefill patch applied (variant=8, min_tokens=2048, q8_min_tokens=16384)`
and the model-independent `batched_decode_qmm` (MIN_ROWS=6). `dflash_enabled/mtp_enabled/
specprefill_enabled` are false; no speculative decode. `burst_decode_mode: balanced`
(64 steps / 0.1 s) only coalesces SSE output.

Per decode token (vendored `muse_glimmer/language.py`, `mlx_lm.generate.GenerationBatch._step`):

- `CenteredRMSNorm` -> `@mx.compile _centered_rms_norm` (f32 mean/square/rsqrt, (1+w), cast back).
- Attention: `q/k/v/gate_proj` are `nn.QuantizedLinear` -> stock `mx.quantized_matmul(...,
  transpose=True, group_size=64, bits=<per-module>, mode="affine")` (bf16 scales/biases, bf16 x).
  `qk_norm` -> `mx.fast.rms_norm(q, None, eps)` (fused, weightless). qk scale ->
  `(q.astype(f32) * qk_scale_factor).astype(bf16)`. Head-first transpose, `mx.fast.rope`
  (`nn.RoPE`, base 500000 on sliding layers, skipped where `layer_rope_theta` is 0, i.e. the 13
  full layers). Cache: `KVCache.update_and_fetch` (preallocated [1,2,cap,128], in-place slice
  store, view of filled prefix) for 13 full layers; `RotatingKVCache(max_size=2048)` in-place
  rotating store for 39 sliding layers (no concat/slice/transpose). `_attention_sdpa`:
  sliding -> `mx.fast.scaled_dot_product_attention(q,k,v,scale=1/sqrt(128),mask="causal",
  window_size=2048)`, full -> the same with `mask=None` (T=1). Output gated by
  `output * mx.sigmoid(gate_proj(x))`, then `o_proj`.
- `@mx.compile _prepare_mlp_input`: `residual + _centered_rms_norm(attn, post_w, post_eps)` and
  `_centered_rms_norm(hidden, pre_ff_w, eps)` in one compiled call; MLP `up_proj`, `gate_proj`,
  `swiglu(gate, up)` = `silu(gate) * up`, `down_proj`; `@mx.compile _finish_mlp`: `residual +
  _centered_rms_norm(mlp_out, post_ff_w, post_eps)`.
- `TextModel.norm` -> `mx.fast.rms_norm(x, weight, eps)`; `lm_head` quantized linear
  (202048x6656, 6-bit); `* output_multiplier`; `mx.tanh(logits / 20) * 20`.
- Decode loop (`mlx_lm/generate.py`, `GenerationBatch._step`): `logits = model(inputs[:,None],
  cache)`; `logprobs = logits - logsumexp(logits)`; sampler; `mx.async_eval(next_tokens,
  next_logprobs)`; `mx.eval(inputs, current_logprobs)` - one step ahead in flight, next token
  stays a device array fed straight into the next embedding gather.
- Its native kernels (`custom_kernels/quant_matmul/omlx_quant_matmul_kernels*.metallib`,
  `affine_q{4,5,6,8}_qmm_t`, NAX variants) are not on the Glimmer decode path: the prefill patch
  requires `length >= 2048` tokens and bails below it; the classic extension kernels are for
  prefill GEMMs, `batched_decode_qmm` needs >= 6 rows, and verify kernels need armed speculative
  verify. On M1 Max (`is_nax_available()` false) the NAX skinny-qmm path is not compiled in play
  either.

## oMLX client-side matched measurement (m1-max, 2027-01-02 19:51:46-19:55:52 UTC)

Fresh `omlx serve` (headless, port 8010, same flags as the 2027-01-01 run) + `omlx_speed.py`
(2K and 16K prompts, 16 completion tokens, streaming, temperature 0, burst_decode balanced),
server log and client JSON in `2027-01-02-xinfer-decode-parity-omlx-2k16k.json`. Host load
1-min 7.0-14.7 during the window.

| request | client TTFT | client total | client first-to-last / deltas | server `generation_duration` | server tok/s | ms/token |
|---|---|---|---|---|---|---|
| 2K cold | 53.8 s (kernel warm-up) | 54.6 s | 793 ms / 5 | 1.79 s | 8.94 | — |
| 2K warm (2259/2261 cached) | 801 ms | 1587 ms | 778 ms / 5 | **0.98 s** | **16.4** | **61.3** |
| 16K cold (2048 cached, 14313 re-prefilled in 187.24 s = 76.4 tok/s) | 187.5 s | 188.3 s | 799 ms / 5 | 1.01 s | 15.86 | 63.1 |
| 16K warm (16359/16361 cached) | 1154 ms | 1949 ms | 794 ms / 5 | **0.99 s** | **16.14** | **61.9** |

Peak footprint 22.0 GB. The earlier 2027-01-01 18:37-18:41 run with the same procedure gave
`generation_duration` 0.94 s / 16 = 17.0 tok/s at 2K and 0.98 s / 16 = 16.3 tok/s at 16K
(16K suffix prefill 76.3 tok/s at load 15-40). The naive client estimate
`(16 - 1) / first_to_last` reads 19.3 tok/s (2K) and 18.9 tok/s (16K) here, and 19.9 / 19.1 in
the 18:37 run: with `burst_decode_mode: balanced` the stream coalesces 16 tokens into 5 SSE
chunks (~0.1 s budget per hand-off), so the first delta already carries ~2 tokens and the
remaining 0.1-0.2 s of decode before it is dropped from the interval. The server's own
`generation_duration` (token 1 to token 16, after TTFT) is the matched figure:
**16.1-16.4 tok/s (61-62 ms/token) at both 2K and 16K**, equal to the in-process stock-MLX
pipelined arm at 2K (60.4-61.4 ms) and within 5% of it at 16K (64.6-65.3 ms; the host was at
load 7.4 for the probe and 7.0-14.7 here).

## Ranked levers (expected gain per token, m1-max 16K)

1. **Decode-step pipelining (async eval; next token stays a device array).** Amortize/hide the
   ~14-15 ms serial XSH graph build and overlap MLX eval dispatch with GPU work, as stock MLX's
   `GenerationBatch._step` does (`mx.async_eval` of next-token/logprobs, wait on the previous
   step). Stock MLX measured 64.0 -> 60.8 ms at 2K and 68.0 -> 65.0 ms at 16K from pipelining
   alone because its build is only 1.9 ms; xinfer's build is 15 ms, so the ceiling is ~14-15 ms
   (85 -> ~70 ms, 11.8 -> ~14.3 tok/s, +18-20%). Needs in `tensor.rs`: `async_eval` (or an
   eval that does not synchronize) and a GPU-row embedding gather (take rows by a u32 device
   array instead of slicing with a host token), plus `forward_cached` taking the token as a
   device array and returning lazy argmax/logits. Highest value; medium risk (cache in-place
   updates across in-flight steps are already how MLX pipelines).
2. **In-place rotating sliding-window KV cache (head-first ring buffer).** Keep the 39 sliding
   layers' KV as [kv_heads, window, dim] and update in place at a wrapping index, as oMLX's
   `RotatingKVCache` does, removing per-step concat(2048+1), slice, and head-first transpose
   (~7 ms isolated, ~6-7 ms projected; ~8-9%). Touches `generation.xsh` (decode + chunked
   prefill mask: a chunk of n rows needs the rotating index in the mask), `prefix_cache.xsh`
   (cache format v2) and stage gates; medium risk.
3. **Norm parity.** Bind `mx_fast_rms_norm` for the q/k weightless norms (0.042 -> 0.010 ms per
   call, ~3 ms) and add compiled fused norm+residual closures mirroring oMLX's
   `_prepare_mlp_input` (post_attn norm + add + pre_ff norm) and `_finish_mlp` (post_ff norm +
   add), plus compile `weighted_norm` (~2-3 ms more). ~5 ms total (~6-7%), but f32 rounding of
   the fast kernel must be proven against the exactness gates (stage2/3/4/5 and 16K probe
   logits 0.000).
4. **qmm / call-path parity.** Verify with a counter whether the 1.1-1.3x on small projections
   is real or chain dispatch; heavy shapes are already 1.04-1.11x. ~1-3 ms (~2-4%).
5. **Elementwise fusion** (compiled qk_scale, sigmoid*mul) and 16K full-layer SDPA (0.471 vs
   0.346 ms/layer). ~1-2 ms context-dependent.

Proposed next step: implement lever 1 in `tensor.rs` + `generation.xsh` (async eval + device-row
embedding gather) with the stage gates and a same-host A/B against stock MLX pipelined, then
lever 2. No xinfer/tensor.rs change was made here: the top lever is a generation-loop/interface
change (not small/safe), and the small ones alone (norms) are ~5 ms behind exactness gates that
need the full stage3/4/5 and GPU runs.

## Reproduction

Probe sources are committed beside this record:
`2027-01-02-xinfer-decode-parity-xsh.xsh`, `2027-01-02-xinfer-decode-parity-py.py`, raw outputs
`2027-01-02-xinfer-decode-parity-{2k,16k}-{xsh,py}.log`, and the oMLX client JSON
`2027-01-02-xinfer-decode-parity-omlx-2k16k.json`. Run on m1-max from a directory holding the
xinfer modules (`glimmer.xsh`, `generation.xsh`, `tokenizer.xsh`, `glimmer_unicode.xsh`,
`glimmer_template.xsh`, `wire_json.xsh`, `policy/`), the xsh binary + `mlx/lib` from
`.work/tmp/xinfer-native`, the model at `xinfer-7/.work/tmp/x6/model` and the oracle venv plus
vendored mlx_vlm at `xinfer-7/.work/tmp/x6/{venv-oracle,vendor_mlx_vlm}`:

```
env DYLD_LIBRARY_PATH=$KIT/mlx/lib XSH_PREPARED_CACHE=off \
  $KIT/xsh/target/release/xsh <xsh probe> gpu $X6/model $X6/model 2048|16384
XINFER_OMLX_VENDOR=$X6/vendor_mlx_vlm $X6/venv-oracle/bin/python <py probe> $X6/model 2048|16384
```

oMLX: `omlx serve --base-path ~/.omlx --model-dir ~/.omlx/models --host 127.0.0.1 --port 8010
--memory-guard-gb 64 --max-concurrent-requests 4 --hot-cache-max-size 4GB --paged-ssd-cache-dir
~/.omlx/cache --paged-ssd-cache-max-size 32GB --headless --no-hf-cache`, then
`xinfer/native/omlx_speed.py http://127.0.0.1:8010 Muse-Glimmer-1.5-30B-oQ4e <pid> 2k,16k 16 out.json`
and read the server log's `Chat completion` lines and the response `usage.generation_duration`.
The probe scripts accept any offset; the KV caches are zero-filled at that offset (no prefill),
so the numbers are per decode step with real weights and real attention shapes.
