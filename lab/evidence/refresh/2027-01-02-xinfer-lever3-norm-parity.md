# Lever 3: norm parity — fast RMSNorm and fused MLP-input/finish closures (XINF-7)

January 2, 2027 (UTC). Request 25e5e832 (Xinfer captain, XINF-7 decode parity). Follows
[lever 2](2027-01-02-xinfer-lever2-rotating-kv.md). This record covers the norm path only.

## Change

oMLX 0.8.8's decode path uses `mx.fast.rms_norm` for the weightless q/k/embedding norms and the
final weighted norm, plus two `@mx.compile` closures per layer (`_prepare_mlp_input`:
residual + post-attention centered norm and pre-feedforward centered norm in one call;
`_finish_mlp`: post-feedforward centered norm + residual add). xinfer used four separate
compiled `centered_rms_norm` calls, two compiled closure calls for q/k (`rms_norm` over a
manual f32 chain), and an uncompiled f32 `weighted_norm` for the final norm.

- `tensor.rs` / `xsh.patch`:
  - `mlx_fast_rms_norm` bound; two ops: `tensor.rms_norm_fast(input, eps)` (no weight, q/k/embed
    norms) and `tensor.rms_norm_fast_weighted(input, weight, eps)` (final norm). Weight must
    match the input dtype and shape `[last]`; bf16 input keeps weightless and weighted results
    bit-equal to the previous f32 chain on both CPU and GPU (verified numerically on m1-max:
    maxdiff 0.0 with bf16; f32 GPU differs at 4.8e-7 only, a path not used by the bf16 model).
  - `tensor.prepare_mlp_input(residual, attn, post_w, pre_w, ones, post_eps, pre_eps)` returns
    `[residual + centered(attn), centered(first)]`; `tensor.finish_mlp(residual, mlp_out, post_w,
    ones, eps)` returns `residual + centered(mlp_out)`. Both run as one `mlx_compile` closure on
    GPU (the same f32 op sequence as the existing `centered_rms_norm_arrays`, so bf16-identical)
    and as the direct f32 chain on CPU (MLX CPU compile shells out to g++).
- `glimmer.xsh`: `rms_core` -> `tensor.rms_norm_fast`, `weighted_norm` ->
  `tensor.rms_norm_fast_weighted`; the full-graph `graph` uses the fused prepare/finish ops.
  Dead `rms_core_f32` helper removed.
- `generation.xsh`: `forward_core` and `decode_batch` use `tensor.prepare_mlp_input` and
  `tensor.finish_mlp` in place of the two centered-norm calls plus add per layer.

## Same-host A/B (m1-max, Glimmer 1.5 30B oQ4e, 3 interleaved rounds, steady steps)

Driver `2027-01-02-xinfer-lever3-ab.sh`; lever 2 and lever 3 each run their own serial reference
and pipelined decode from the same zero-filled cache at the target offset; stock MLX pipelined
as the control. 1-min load 4.9-6.5 during the windows.

| arm (ms/token) | 2K offset (rounds) | 16K offset (rounds) | median 2K / 16K |
|---|---|---|---|
| xinfer lever 2 (separate compiled norms + uncompiled final norm), pipelined | 69.95, 69.80, 70.11 | 73.57, 73.91, 77.77* | 69.95 / 73.91 |
| xinfer lever 3 (fast RMSNorm + fused prepare/finish), pipelined | **66.77, 67.45, 66.65** | **71.44, 71.56, 71.67** | **66.77 / 71.56** |
| xinfer lever 3, serial reference | 78.19, 78.95, 77.99 | 82.67, 82.02, 81.56 | 78.19 / 82.02 |
| stock MLX pipelined | 60.38, 60.62, 60.60 | 63.85, 64.31, 64.20 | 60.60 / 64.20 |

\* round 3 seed/allocator outlier; single probes and the other rounds put lever 2 at 73.6-73.9.

Median lever 2 -> lever 3: **70.0 -> 66.8 ms/token at 2K (-3.3 ms, -4.6%)** and **73.9 -> 71.6
ms/token at 16K (-2.4 ms, -3.2%)**. Exactness: real-weight 16K decode (6 greedy steps from a
zero-filled cache, full 202048-value logits row) is **bit-identical** between lever 2 and lever 3
(`cmp` of the emitted token and logits records); in-process serial vs pipelined runs are also
bit-identical (max diff 0.0) at both offsets, same tokens.

## Gates

- sentry CPU (kit rebuilt with the regenerated `xsh.patch` and `tensor.rs`; manifest refreshed):
  xsht check glimmer/generation/prefix_cache/server; check.sh; stage1, stage2 and stage2_sealed
  CPU; stage3/4/5 CPU (all groups passed, including the norm-sensitive exactness groups and the
  greedy/cancel/stop paths through the pipeline); glimmer_bf16 (0 failures, max diff 5e-7);
  tensor_sdpa (0 failures, 536 values); memory_guard; ceiling (21 checks); http_transport;
  template vectors. protocol/tokenizer tests need the pinned metadata staged only on m1-max.
- m1-max Metal (kit-norm): stage3.sh gpu (cached-equivalence, batched-equivalence), stage4.sh gpu
  (native-loop, multi-turn), stage5.sh gpu (server-restart, hot-equivalence, ssd-equivalence),
  stage4/5 CPU.
- m1-max real-weight short session (`real_short.sh gpu` with the read-only xinfer-7 checkpoint):
  all decode-side checks pass — greedy tokens for qa/hi/window/tools_followup and the tool
  server tokens match the receipts, `warm.equivalence` max diff 0.359375 <= 0.5 with the same
  argmax 328, stream and cancellation checks pass. The 191 oracle failures are all `logits.*`
  probe rows from the unchanged full-graph `glimmer.forward` (prompts < 4096), the documented
  sentry-receipts host drift on m1-max (max_abs 1.15625), not lever 3.
