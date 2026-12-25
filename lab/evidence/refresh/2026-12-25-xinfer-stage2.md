# XINF-2 real Glimmer graph · 2026-12-25

Follows [LAB-2](../../../docs/research/LAB-2-xinfer.md) and the
[registered XINF-2 closing set](2026-12-25-xinfer-xinf2.md), after the
[XINF-1 closure](2026-12-25-xinfer-stage1.md). No real checkpoint, prompt,
generated token or timing claim; synthetic Glimmer-in-miniature fixtures only.

## Delivered

- `xinfer/glimmer.xsh`: XSH owns the full Glimmer 1.5 text graph and policy:
  pinned `text_config` projection (`Config`) and quantization policy
  (`Quant`) parsing with exact rejection codes; donor sanitize rules
  (`rotary_emb.inv_freq` dropped, `model.language_model.` ->
  `language_model.model.`, `model.` stripped, `lm_head.` prefixed with
  `language_model.`); canonical weight validation for every module shape,
  dtype and quant bits; embedding gather and affine dequantize; no-scale
  `embed_norm`; centered FP32 norm `(1+w)` with separate `rms_norm_eps`
  and `post_norm_eps`; Q/K no-scale normalization with Q-only 3.87 FP32
  scaling; non-traditional half-split selective RoPE (layer theta schedule,
  skipped where theta is zero); contiguous GQA head grouping with
  `repeat`; causal sliding/full attention masks with `1/sqrt(head_dim)`
  scale, max-shifted softmax and sigmoid gate; SwiGLU; both residuals;
  final weighted RMSNorm; `output_multiplier` and tanh softcap; `forward`
  returns lazy logits and `forward_trace` returns logits plus every traced
  activation.
- Native bridge additions are generic only: `tensor.rsqrt` and
  `tensor.repeat(axis, repeats)` (MLX-C `mlx_rsqrt`, `mlx_repeat_axis`).
- `xinfer/reference/glimmer.py`: offline scalar reference and synthetic
  affine weight/fixture generator (two registered tiny configs, negative
  containers, donor raw checkpoint keys with an `inv_freq` entry).
- `xinfer/native/stage2.xsh`, `stage2_sealed.xsh`, `stage2.sh`,
  `stage2_sealed.sh`, `stage2_oracle.py`: fixed trusted test code and
  independent scalar comparison. All five run inside the macOS sandbox with
  network, writes and forks denied; `stage2_sealed.sh` generates a random
  valid shape set from a coordinator-only seed.

## Results · passed

Built offline from the pinned XSH 5490e600 and MLX-C 3a683463/MLX 0.32.5
pair (`make xinfer-native-build`); `shasum -a 256 -c built` prints OK for
every pinned file and binary, including `xinfer/glimmer.xsh`,
`xinfer/native/stage2*.xsh`, `stage2*.sh`, `stage2_oracle.py` and
`xinfer/reference/glimmer.py`:

```text
4fe26b191c6f8f5e5069cf7184d1009dd8303307b3dd1b68e963e883bcf87d61  xinfer/glimmer.xsh
e04bf4186a34bc95d79522665fedb41b7cc6f7178352391238a779ce5c028591  xinfer/native/stage2.xsh
6704f473b108f96c3a8d65b473c3acd23908b74c0e92a2861ec5c989f52f5db6  xinfer/native/stage2_sealed.xsh
6b2475d62019d5f0cabab3cd9e28346ea84e6ba57e6eec30fd143dcc8e649dc3  xinfer/native/stage2_oracle.py
9c6d0a1847920e50b71b6b5e0ee27ecf24b5c4eb4bdcd0e7896acac5e3a3cc23  xinfer/reference/glimmer.py
27c3b71697072bd7f6d5ff4b914d5bf40243c06b67ca665357508526d3f1e761  target/debug/xsh
bf4b9baffe727533446c94ab3c1cf525530bb8c91d2f88733dfb32b4392b4d09  target/debug/xsht
```

Full gate log (`.work/tmp/xinfer-native/gates_final.log`, `GATES_RC=0`):

- `make xinfer-native-check` / `check.sh`: `0/boundary/mlx-c-link passed`,
  `0/boundary/xsh-tensor-lifetime passed`.
- `stage1.sh cpu`: all 10 XINF-1 CPU identities passed (117 cases).
- `stage1.sh gpu` (manual): all 6 Metal identities passed (118 cases).
- `stage2.sh cpu`: all 15 XINF-2 synthetic identities passed —
  `2/synthetic/config`, `weight-map`, `sanitize`, `embedding`,
  `centered-rms`, `qk-scale`, `selective-rope`, `gated-gqa`, `sliding`,
  `full`, `swiglu`, `residual`, `final-norm`, `softcap`, `intermediates`
  (both `mini-a` and `mini-b`, token sequences `[3,1,4,1,5]` and `[0]`,
  every traced tensor and logits compared exact-within-tolerance against the
  scalar reference; `oracle: all groups passed`).
- `stage2.sh gpu` (manual): `2/metal/reduced-graph passed` (same graph and
  fixtures on the explicit GPU stream).
- `stage2_sealed.sh cpu` and `stage2_sealed.sh gpu` (manual):
  `2/synthetic/sealed-shapes passed` and `2/metal/sealed-shapes passed` with
  fresh random valid shapes. Three additional sealed CPU seeds passed.

`make xinfer-check` replays all five fixture units; `make xinfer-preflight`
passes eight tests.

## Deviations and limits

- Tolerance deviations are recorded append-only in the
  [closing set](2026-12-25-xinfer-xinf2.md#deviation-register-append-only):
  Metal `max(1e-3, 5e-3*abs)` and sealed CPU `max(2e-4, 5e-4*abs)` after
  measured fp32/transcendental/accumulation differences; fixed CPU fixtures
  stay at `max(2e-5, 2e-5*abs)`.
- The scalar reference is offline Python tooling only; it never runs inside
  candidate execution. The synthetic configs are tiny and validate graph
  semantics, not real checkpoint weight loading or tokenizer behavior.
- No real checkpoint load, prompt token, generated token, inference minute,
  paid call, or performance measurement occurred. XINF-2 grants no native
  real-model credit; that requires XINF-6.
