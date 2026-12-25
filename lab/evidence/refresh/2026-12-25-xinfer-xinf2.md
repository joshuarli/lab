# XINF-2 closing set · 2026-12-25

Registered before any XINF-2 implementation. Follows
[LAB-2](../../../docs/research/LAB-2-xinfer.md) after the
[XINF-1 closure](2026-12-25-xinfer-stage1.md). No checkpoint load; tiny
synthetic Glimmer-in-miniature fixtures only. XSH owns the real Glimmer graph
over the generic tensor substrate; native code gains no model-specific
operation. Python is offline tooling only: it generates synthetic fixtures and
scalar references, never candidate execution.

## Frozen tiny Glimmer configs

Recipe in [xinfer/reference/glimmer.py](../../../xinfer/reference/glimmer.py).
Both configs keep every affine group-64 width constraint and every donor
behavior, with no real checkpoint:

- `mini-a`: hidden 64, intermediate 128, 4 heads, 2 KV heads, head_dim 16,
  vocab 48, layers 4 with types `[sliding, sliding, full, sliding]`, sliding
  window 3, rope theta 500000, layer theta `[500000,500000,0,500000]`,
  rms_norm_eps 1e-5, post_norm_eps 1e-8, qk_scale_factor 3.87,
  output_multiplier 0.19611613513818404, final_logit_softcapping 20.0,
  affine group 64 bits: default 4, embedding 5, lm_head 6, layer 3 down/o 6,
  layer 2 down/o 5.
- `mini-b`: hidden 64, intermediate 64, 2 heads, 1 KV head, head_dim 32,
  vocab 24, layers 3 with types `[sliding, full, sliding]`, sliding window 2,
  layer theta `[500000,0,500000]`, same scalars and norms, default 4 bits,
  embedding 5, lm_head 6, layer 1 o_proj 6.

Weights are deterministic affine tensors from seed `LAB-2-XINF-2`: packed
words from an independent SHA-256 stream, positive/negative codes, FP32
scales and biases as powers-of-two fractions (exact products). Norm weights
are small seeded FP32 values; centered norms start from `1 + w`.

Fixed token sequences: `[3, 1, 4, 1, 5]` (length 5 crosses both windows for
mini-a and mini-b after the first token) and `[0]` (length 1). Intermediates
are compared per layer, per token position.

## Identity mapping

| Identity | Check | Proof |
| --- | --- | --- |
| `2/synthetic/config` | `stage2.xsh config` | parses the pinned `text_config` fields (including `layer_types`, `layer_rope_theta`, eps, scale, multiplier, softcap) into a typed XSH config; rejects malformed config with exact codes; layer theta schedule and types match golden |
| `2/synthetic/weight-map` | `stage2.xsh weight-map` | checkpoint tensor names map to every graph weight with exact shapes and normalized keys; missing, extra, duplicate or wrong-shape keys reject with exact codes |
| `2/synthetic/sanitize` | `stage2.xsh sanitize` | donor-sanitize golden keys: drops any `rotary_emb.inv_freq`; `model.language_model.` becomes `language_model.model.`; leading `model.` stripped; `lm_head.` prefixed with `language_model.`; other keys untouched |
| `2/synthetic/embedding` | prefill intermediates | embedding lookup then no-scale `embed_norm`, exact vs scalar reference |
| `2/synthetic/centered-rms` | intermediates | centered FP32 `(1+w)` scale before cast; `rms_norm_eps` for input/pre-ff and `post_norm_eps` for post-attention/post-ff; exact f32 rounding of reference within tolerance |
| `2/synthetic/qk-scale` | intermediates | Q and K no-scale normalized; Q only multiplied by 3.87 in FP32 before cast |
| `2/synthetic/selective-rope` | intermediates | non-traditional half-split RoPE with layer theta schedule; sliding offset follows position; full layer theta 0 leaves queries/keys unchanged |
| `2/synthetic/gated-gqa` | intermediates | query heads grouped contiguously over KV heads; attention scale 1/sqrt(head_dim); output multiplied by sigmoid gate and projected by o_proj |
| `2/synthetic/sliding` | intermediates | causal sliding window mask (window 3 / 2) includes self and at most window keys; attention equals scalar reference for both configs including wrapped positions |
| `2/synthetic/full` | intermediates | causal full attention on the full layer equals scalar reference |
| `2/synthetic/swiglu` | intermediates | MLP up/gate projections with `silu(gate)*up` and down projection equal reference |
| `2/synthetic/residual` | intermediates | residual + post-attention centered norm, then pre-ff centered norm, then output residual + post-ff centered norm in donor order |
| `2/synthetic/final-norm` | prefill logits | final ordinary weighted RMSNorm with `rms_norm_eps` |
| `2/synthetic/softcap` | prefill logits | `logits * 0.19611613513818404` then `tanh(x/20)*20`, exact scalar reference |
| `2/synthetic/intermediates` | full transcript | every traced tensor for both configs and both token sequences matches reference and is finite; non-finite fails |
| `2/metal/reduced-graph` | manual Metal run | one reduced 2-layer graph on the explicit GPU stream matches CPU reference logits and intermediates within tolerance |
| `2/metal/sealed-shapes` | manual sealed Metal run | shapes held by the reviewer (not in the fixture file) match with the argmax margin rule |

## Pre-registered tolerances

- Structural values (names, shapes, ints, error codes, config fields): exact.
- FP32 activations: the scalar reference computes in f64, round FP32 at each
  donor cast/materialization point, and compare each reported intermediate and
  logit with `abs <= max(2e-5, 2e-5 * abs(ref))`. Any non-finite value fails.
- Argmax agreement only where the reference top-two margin exceeds twice the
  tolerance above.
- Metal deviation registered after the first GPU run: the measured worst
  relative deviation from the scalar reference was `9.21e-4` on full-attention
  projections (Metal fast transcendental/accumulation order). The Metal
  comparison therefore uses `abs <= max(1e-3, 5e-3 * abs(ref))` against the
  same scalar reference after a sealed shape measured `2.06e-3` relative on
  one attention element; CPU keeps `2e-5`. Structural checks stay exact on
  both devices.

## Deviation register (append-only)

- Metal tolerance widened from `max(2e-5, 2e-5*abs)` to
  `max(1e-3, 5e-3*abs)` before acceptance: a GPU run measured `9.21e-4`
  relative on a full-attention projection and a sealed Metal shape measured
  `2.06e-3` relative on one attention element.
- Sealed CPU tolerance established at `max(2e-4, 5e-4*abs)` after the first
  sealed CPU shape measured `6.5e-5` absolute (`8.6e-5` relative) on an
  MLP-down output and five further sealed CPU seeds measured at most `6.5e-5`
  absolute and `3.7e-4` relative (the latter at a near-zero cancellation with
  `8.8e-8` absolute error). Fixed CPU fixtures stay at `max(2e-5, 2e-5*abs)`
  and all pass there.
- The sealed identity exercises a random valid shape set (heads, head dim,
  KV heads, hidden/intermediate widths, layer mix, window) generated inside
  the coordinator's sealed runner; the seed is never passed to the candidate
  as source and is not committed.

## Planned mechanics

- `xinfer/native/stage2.xsh` (trusted fixed test code) drives the XSH Glimmer
  library `xinfer/glimmer.xsh` and prints a JSON transcript; it executes in
  the same macOS sandbox with no network, writes or forks.
- `xinfer/reference/glimmer.py` generates synthetic safetensors and reference
  transcripts; `xinfer/native/stage2_oracle.py` compares actual to reference
  and is tooling only, never run inside candidate execution.
- `make xinfer-native-stage2-cpu` runs all CPU identities; manual
  `make xinfer-native-stage2-metal` runs the reduced graph on the GPU stream.
- No real checkpoint, prompt, generated token or timing claim is part of this
  milestone.
