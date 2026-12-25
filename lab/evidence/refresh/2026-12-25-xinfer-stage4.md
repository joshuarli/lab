# XINF-4 request state machine, batching and FX contract · 2026-12-25

Follows [LAB-2](../../../docs/research/LAB-2-xinfer.md) and the
[registered XINF-4 closing set](2026-12-25-xinfer-xinf4.md), after the
[XINF-3 closure](2026-12-25-xinfer-stage3.md). No real checkpoint, prompt or
timing claim; fake logits and the tiny `mini-s` config only.

## Delivered

- `xinfer/server.xsh`: `parse_chat_request` and `request_prompt` for the
  FX/OpenAI chat body with frozen defaults and exact rejection codes;
  `start_server`, `submit`, `cancel`, `tick`, `fail_all`, `take_events`;
  the adopted [admission.xsh](../policy/admission.xsh) as bounded FIFO
  admission policy; continuous batching (one prefill chunk per prefilling
  lane, one batched decode per running lane per tick via
  `generation.decode_batch`); SSE frames for role/reasoning/content/tool
  deltas, final chunk with `finish_reason` and `usage`, and `[DONE]`;
  non-stream completion documents; error documents; ATEM tool-call
  extraction with schema coercion; the `<think>` reasoning splitter; abort
  and server-error paths.
- `xinfer/native/stage4.xsh`, `stage4.sh`, `stage4_oracle.py`: trusted
  transcript and Python oracle. `admission` and the block/request independent
  parts use a separate Python admission model; logits-derived behavior is
  judged by the independently tested stage3 tokenizer/template/channel/
  sampling/ReferenceModel oracles and structural validators; the request
  parser, frame builders, tool extraction and `PyServer` loop are a parallel
  Python implementation of the same frozen policy (catching cross-language
  divergence and drift, not a shared misreading). Fixtures include fake-logits
  scripts (one logits vector per sampler step) for streaming, tools, bounds,
  FX and the scheduler trace, plus the tiny `mini-s` model (vocab 152 sized to
  `tok-full`, two layers, seeded `LAB-2-XINF-4`).
- Makefile `xinfer-native-stage4-cpu`/`-metal`, `xinfer-native-check` now
  includes stage4 CPU; `build.sh` pins `server.xsh`, `admission.xsh` and the
  stage4 files; README updated.

## Results · passed

Built offline from the pinned XSH ba7e3f2c and MLX-C 3a683463/MLX 0.32.5
pair; `shasum -a 256 -c built` prints OK for the pinned files:

```text
bea10b002380952582253d1a94d57cbfdbd8e41bceddf8c15963611243dae4da  xinfer/server.xsh
66aa0c26ff16c275f7f35f1b0730297e4c9a6fdc6311b7f16f35c2035e081fc4  xinfer/policy/admission.xsh
ba5fd6a832fa8e694e91d1837ec9f27e56f98b92613fc84cb9e6ff43f2470406  xinfer/native/stage4.xsh
d5fa2411947bf12fc681011f9a48b060c448b36da0300d83c927d6ff00b56344  xinfer/native/stage4.sh
c29057ba5f130829901e4096f2e9898afd67cf1ca3d2f30e69ffb911d48a78b8  xinfer/native/stage4_oracle.py
ce9fb6c1da305f294c487960398f7f01cbca314f1a9c1b6b48e5a9ed568a48f6  xinfer/glimmer.xsh
e4aa7947f152b4fe834101838399319b0ef8e4541f636ddd3718f731befd49d9  xinfer/tokenizer.xsh
4be4a08b4078f73a39a6a79a12278fcbd8ed1872593638f64c76053786b38bff  xinfer/generation.xsh
361f2883f25490f4741fd9834e1bfda6a77e06662f4e263456fc9ccf97b244df  xsh/target/debug/xsh
d0f7d35c749a6d6561853ce276cac2a823c67c611cbd052ee987df7ad4aa5171  xsh/target/debug/xsht
```

Gate logs:

Full gate logs (`.work/tmp/xinfer-native/gates_x4.log` before the review
fixes; `gates_x4b.log` after them; `CHECK_RC=0` `S4GPU_RC=0`):

- `make xinfer-native-check`: boundary gate, XINF-1 CPU (10 identities, 117
  cases), XINF-2 CPU (15 synthetic identities plus fixed sealed CPU shape),
  XINF-3 CPU (13 synthetic identities), XINF-4 CPU (all eight
  `4/synthetic/*` identities: `request`, `admission`, `bounds`, `scheduler`,
  `streaming`, `tools`, `fx-contract`, `native-loop`;
  `oracle: all groups passed`).
- `stage4.sh gpu` (manual): `4/metal/native-loop passed`.

The CPU transcript is judged by `stage4_oracle.py`: exact structured
comparison of parsed request views and codes, admission rows, per-tick
active rows/events/counters (with no closed request left in any admission
queue), SSE frames and completion documents (normalized to parsed JSON with
SSE framing rules), tokens, finish reasons and counters against the Python
request parser, the separate Python admission model, the `PyServer` parallel
implementation, the stage3 tokenizer/template/channel/sampling/ReferenceModel
oracles and structural validators. On GPU the native identity is
tolerance-consistent as described in the closing set: step logits rows versus
`ReferenceModel` at `max(5e-2, 2e-2*abs)` plus exact sampler self-consistency
and document validation.

- `make xinfer-native-check` runs the boundary gate, XINF-1/2/3 CPU
  identities and the eight `4/synthetic/*` identities: `request`,
  `admission` (two traces, queue-full, multi-abort, fail-all across queues),
  `bounds`, `scheduler` (reaches `stop` and `length` finishes),
  `streaming`, `tools`, `fx-contract`, `native-loop` (chunked prefill,
  sampled decode, `length` stops, greedy margins checked; `oracle: all groups
  passed`).
- `stage4.sh gpu` (manual): `4/metal/native-loop passed` — each sampler-step
  logits row is compared to `ReferenceModel` along the candidate's tokens at
  the registered Metal tolerance, each token is checked as the deterministic
  sampler output of those rows, and documents/streams are validated
  structurally.

## Deviations and limits

- Fake-logits identities are protocol policy fixtures labelled as such; they
  earn no real-model proof. `native-loop`/`metal native-loop` run the tiny
  `mini-s` native model through chunked prefill and batched decode.
- No tolerance was widened: native CPU tokens/text/events must match the
  scalar oracle exactly; Metal compares tokens/text/events exactly and final
  logits at the registered `max(5e-2, 2e-2*abs)` tolerance.
- The server is a pure XSH state machine with no sockets, threads or real
  clock; time is tick-driven and the transport is the fixture harness. No
  HTTP listener is implemented here; that stays an integration concern for
  XINF-5/6/8.
- Tool coercion, argument key ordering (sorted), abort/server-error framing
  and stream `usage` on the final chunk are frozen policy details recorded in
  the closing set, not donor byte-for-byte parity.
- No real checkpoint load, prompt token, generated token outside the tiny
  synthetic config, or performance measurement occurred.
