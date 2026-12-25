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

Built offline from the pinned XSH ba7e3f2c archive (sha256
`85198f41b0915af4a8eb1076d6bb42bc36ec9dfa66b8d7779bd1ad410d9e1b13`) and
MLX-C 3a683463/MLX 0.32.5 (`make xinfer-native-build`; the pin moved from
5490e600 by 775dede and the patch moved with it). `shasum -a 256 -c built`
prints OK for every pinned file and binary, including `xinfer/glimmer.xsh`,
`xinfer/native/stage2*.xsh`, `stage2*.sh`, `stage2_oracle.py`,
`xinfer/reference/glimmer.py`, `check.sh` and `witness.xsh`:

```text
3d33658b203c19f7090b481d6881432d16256fb448fc3045f321e97800060434  xinfer/native/xsh.patch
49728d0ada99b53f7c0d4c1a18d32bcdcac91d118cff3fa68bc16df091b5c6d5  xinfer/glimmer.xsh
0e7f6054c1a530623ce0b535cdcdf688eae81c8cc87a6d1ad551706d78e078a1  xinfer/native/stage2.xsh
6704f473b108f96c3a8d65b473c3acd23908b74c0e92a2861ec5c989f52f5db6  xinfer/native/stage2_sealed.xsh
3e525b4328aaa7c7f167df9ada319d98a5b51f9651764469dc4c7944589728d3  xinfer/native/stage2_oracle.py
1202c01b6509e97771cbefd4720d4789a3249aabe89ab2597468de9889a3c26b  xinfer/reference/glimmer.py
27619d91d3f2a2b2f69ec0b4ccec93af90736406f2b129d3fd826863ba33dda5  xinfer/native/check.sh
eccf58ea0ea4539d56c68d0f6d66bbff1b291dd208052e049f538137b900a3fe  xinfer/native/witness.xsh
361f2883f25490f4741fd9834e1bfda6a77e06662f4e263456fc9ccf97b244df  xsh/target/debug/xsh
d0f7d35c749a6d6561853ce276cac2a823c67c611cbd052ee987df7ad4aa5171  xsh/target/debug/xsht
0b8158bf29ecac60049f9163dda9537aab10d6fd8aa3d7614c646c3e6f810750  mlx/lib/libmlx.dylib
94b91ccb496760bf0f72e0a8f766fadd020c2772ca8fc93105b1620f015fb11d  mlx/lib/libjaccl.dylib
```

Full gate logs on the ba7e3f2c pin (`.work/tmp/xinfer-native/gates_newpin.log`
`CHECK_RC=0`, `S1GPU_RC=0`, `S2GPU_RC=0`, `SEALGPU_RC=0`;
`sealed_more.log` `SEALED_MORE_RC=0`; after the final oracle and packing
fixes `gates_fix2.log` `CHECK_RC=0` `S1GPU_RC=0` `S2GPU_RC=0`
`SEALGPU_RC=0` `SEALCPU_RC=0`):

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
  scalar reference, argmax agreement checked where the reference margin
  exceeds twice the tolerance; `oracle: all groups passed`). Config includes
  donor `TextConfig` defaults when layer fields are omitted and accepts the
  pinned `quantization` metadata object (integer default bits plus per-module
  overrides).
- `stage2.sh gpu` (manual): `2/metal/reduced-graph passed` (same graph and
  fixtures on the explicit GPU stream).
- `make xinfer-native-check` includes `stage2_sealed.sh cpu` with fixed seed
  `LAB-2-XINF-2-SEALED`; `2/synthetic/sealed-shapes passed`.
- `stage2_sealed.sh gpu` (manual): `2/metal/sealed-shapes passed` on three
  fresh random valid shape sets after the registered magnitude-scaled Metal
  tolerance; `stage2_sealed.sh cpu` also passes four fresh random seeds
  (three extra seeds in `sealed_more.log` plus the fixed gate seed).

`make xinfer-check` replays all five fixture units; `make xinfer-preflight`
passes eight tests.

## Deviations and limits

- Tolerance deviations are recorded append-only in the
  [closing set](2026-12-25-xinfer-xinf2.md#deviation-register-append-only):
  fixed CPU fixtures `max(2e-5, 2e-5*abs)`, Metal graph
  `max(5e-2, 2e-2*abs)`, sealed CPU `max(2e-4, 5e-4*abs)`, sealed Metal
  `max(5e-2, 5e-3*tensor_max_abs, 2e-2*abs)`, all after measured
  fp32/transcendental/accumulation differences. The CPU graph is the tight
  oracle; Metal kernels are approximate at these tolerances only.
- Independent review findings resolved before acceptance: fixture affine
  codes are unsigned packed codes with an independent packing check; quant
  parsing uses the pinned metadata schema; config accepts donor defaults;
  named identities check `.attn` traces and layer-kind subsets; argmax margin
  rule is implemented; deterministic sealed CPU is in the default gate;
  `check.sh` and `witness.xsh` are pinned in the manifest; softcap uses donor
  division; lower-precision activation casts are declared untested until
  XINF-6.
- The scalar reference is offline Python tooling only; it never runs inside
  candidate execution. The synthetic configs are tiny and validate graph
  semantics, not real checkpoint weight loading or tokenizer behavior.
- No real checkpoint load, prompt token, generated token, inference minute,
  paid call, or performance measurement occurred. XINF-2 grants no native
  real-model credit; that requires XINF-6.
