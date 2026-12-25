# XINF-3 stateful generation · 2026-12-25

Follows [LAB-2](../../../docs/research/LAB-2-xinfer.md) and the
[registered XINF-3 closing set](2026-12-25-xinfer-xinf3.md), after the
[XINF-2 closure](2026-12-25-xinfer-stage2.md). No real checkpoint, prompt,
generated token or timing claim; synthetic fixtures and the tiny `mini-a`
Glimmer config only.

## Delivered

- `xinfer/tokenizer.xsh`: synthetic byte-level BPE policy over a parsed
  fixture (`parse_tokenizer`, `vocab_size`, `is_special`, `segment`, `encode`,
  `decode`), exact rejection codes `tokenizer-json`, `tokenizer-schema`,
  `tokenizer-type`, `tokenizer-vocab`, `tokenizer-merge`, `tokenizer-special`,
  `tokenizer-char`, `tokenizer-id`, and the streaming detokenizer
  (`Detok`, `detok_add`) that strips one leading space off the first segment.
- `xinfer/generation.xsh`: XSH owns the frozen channel template policy
  (`render_chat`), the donor channel splitter (`channel_new`, `channel_feed`,
  `channel_finish`), per-layer KV caches (`cache_empty`, `forward_cached` with
  full and rotating sliding-window layers), deterministic sampling
  (`rng_new`, `sample`, `validate_sampler`, `argmax_index`), the stateful
  generation loop with stops and teacher forcing (`generate`, `resume`,
  `validate_gen_options`), two-lane batch decode (`decode_batch`) and the
  compact JSON grammar automaton with constrained greedy decoding
  (`grammar_start`, `grammar_step`, `grammar_allowed`, `grammar_apply`,
  `constrained_greedy`).
- `xinfer/glimmer.xsh`: exports the graph building blocks used by the cached
  path (`linear`, `rms_core`, `centered_norm`, `weighted_norm`, `rope` with an
  absolute start position, `must_get`, `ones_list`, `theta_float`); no
  model-specific native operation was added.
- `xinfer/reference/tokenizer.py`: `tok-gen` (48 tokens sized to the mini-a
  vocab) and `tok-full` fixtures with the independent BPE oracle, negative
  tokenizer fixtures and the streaming reference.
- `xinfer/native/stage3.xsh`, `stage3.sh`, `stage3_oracle.py`: fixed trusted
  transcript and independent Python oracle (scalar cached `ReferenceModel`
  verified bit-exact against `glimmer.py forward`, template renderer, channel
  splitter port, xorshift64/sampling, JSON grammar recognizer, generation
  pipeline). Candidate execution runs inside the same macOS sandbox with
  network, writes and forks denied.

## Results · passed

Built offline from the pinned XSH ba7e3f2c and MLX-C 3a683463/MLX 0.32.5
pair (`make xinfer-native-build`); `shasum -a 256 -c built` prints OK for
every pinned file and binary, including `xinfer/tokenizer.xsh`,
`xinfer/generation.xsh`, `xinfer/native/stage3*.xsh`, `stage3.sh`,
`stage3_oracle.py` and `xinfer/reference/tokenizer.py`:

```text
ce9fb6c1da305f294c487960398f7f01cbca314f1a9c1b6b48e5a9ed568a48f6  xinfer/glimmer.xsh
e4aa7947f152b4fe834101838399319b0ef8e4541f636ddd3718f731befd49d9  xinfer/tokenizer.xsh
4be4a08b4078f73a39a6a79a12278fcbd8ed1872593638f64c76053786b38bff  xinfer/generation.xsh
847ce2621d98cc986a19977bae44bdaface75fa07fc64c064b6772a3d69d9d21  xinfer/native/stage3.xsh
7946ba29727c119524e480b52af30b588117a870d75450be280118c37036a21a  xinfer/native/stage3.sh
f29d403d3140888ce23bd593ce2c66f3ba7184762ac936991cc2e3d7f409728d  xinfer/native/stage3_oracle.py
1202c01b6509e97771cbefd4720d4789a3249aabe89ab2597468de9889a3c26b  xinfer/reference/glimmer.py
ffa8104aebbf752ec427be7954173b51b27489ec0bfefdb5fc99bdfc4982a824  xinfer/reference/tokenizer.py
361f2883f25490f4741fd9834e1bfda6a77e06662f4e263456fc9ccf97b244df  xsh/target/debug/xsh
d0f7d35c749a6d6561853ce276cac2a823c67c611cbd052ee987df7ad4aa5171  xsh/target/debug/xsht
```

Gate logs on the ba7e3f2c pin:

Full gate logs (`.work/tmp/xinfer-native/gates_x3.log` before the review
fixes; `gates_x3b.log` after them; `CHECK_RC=0` `S3GPU_RC=0`, plus
`S1GPU_RC=0` `S2GPU_RC=0` `SEALGPU_RC=0`):

- `make xinfer-native-check`: boundary gate (`0/boundary/mlx-c-link`,
  `0/boundary/xsh-tensor-lifetime`), XINF-1 CPU (10 identities, 117 cases),
  XINF-2 CPU (15 synthetic identities plus the fixed sealed CPU shape) and
  XINF-3 CPU: all 13 `3/synthetic/*` identities passed (`tokenizer`,
  `template`, `thinking`, `greedy`, `sampling`, `stops`, `grammar`,
  `prefill`, `chunking`, `decode`, `offsets`, `wraparound`,
  `cancel-restart`; `oracle: all groups passed`).
- `stage3.sh gpu` (manual): `3/metal/cached-equivalence passed` and
  `3/metal/batched-equivalence passed`.
- `stage1.sh gpu`, `stage2.sh gpu`, `stage2_sealed.sh gpu` unchanged and
  passing on the same build.

The CPU transcript is judged by `stage3_oracle.py`: exact string/id/mask/
reason/offset comparisons against the Python tokenizer, template, channel,
grammar and generation pipeline oracles, and logits/cache values within the
registered `max(2e-5, 2e-5*abs)` tolerance against the scalar cached
`ReferenceModel`; the oracle asserts `ReferenceModel` matches `glimmer.py
forward` bit-exactly, and the prefill identity cross-checks the XSH
`glimmer.forward` logits against the same scalar reference.

## Deviations and limits

- Registered tolerances apply unchanged: CPU synthetic logits and read-back
  values `max(2e-5, 2e-5*abs)` against the scalar reference, Metal
  `max(5e-2, 2e-2*abs)`. The measured cached-vs-reference and
  chunked-vs-one-shot CPU differences are below `1e-7`; Metal batch lanes are
  compared both to the scalar reference and to full one-shot GPU prefill per
  lane at the registered Metal tolerance. No tolerance was widened for XINF-3.
- Independent review corrections are recorded append-only in the
  [closing set](2026-12-25-xinfer-xinf3.md): sampling `top_p == 1.0` now keeps
  every candidate; stop fixtures reach `stop-string`, `reasoning-stop`,
  `<|eom|>` and `<|end_of_text|>` boundaries with asserted reasons/texts;
  chunking, prefill and wraparound check cache tensors and logits against the
  scalar reference; the Python channel splitter retries after an empty `to=`;
  the Metal batch identity compares against full one-shot GPU prefill; cache,
  batch and grammar rejection codes are exercised; and the oracle asserts
  `ReferenceModel` matches `glimmer.py forward` bit-exactly.
- The tokenizer and template are synthetic policies shaped like the donor;
  the real pinned `chat_template.jinja`, real tokenizer, and real checkpoint
  weight loading stay XINF-6 qualification items.
- The grammar primitive is a fixed compact JSON schema automaton, not a
  general schema compiler or an xgrammar backend; it exists to prove
  constrained decoding over the generic token mask interface.
- Cancellation is cooperative and deterministic at chunk (prefill) and
  committed-token (decode) boundaries; it is not an asynchronous interrupt.
- The xorshift64 PRNG and sampling order are a fixed deterministic policy for
  reproducible fixtures, not a statistical quality claim.
- No real checkpoint load, prompt token, generated token, inference minute,
  paid call, or performance measurement occurred.
