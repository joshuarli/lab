# XINF-6 stage: offline production integration gaps

2026-12-25. Owner-authorized XINF-6 work under the [closing set](2026-12-25-xinfer-xinf6.md).
Everything here ran CPU-only against pinned metadata (no checkpoint weights
in the CPU gates). Pinned metadata was fetched from
`mlx-community/Muse-Glimmer-1.5-30B-oQ4e` @
`a1db109ecb5c61a0d95db69aa093311d5c7a0165`; digests and sizes are in
[glimmer-pin.json](../../../xinfer/fixtures/glimmer-pin.json).

## Delivered surface

- **Tokenizer parity** (`xinfer/tokenizer.xsh`, `xinfer/glimmer_unicode.xsh`):
  `parse_glimmer_tokenizer` loads the pinned 28 MB `tokenizer.json`
  (200000 BPE entries, 439802 merges, 2048 added tokens, `ignore_merges`,
  regex pre-tokenizer with generated Unicode class ranges, ByteLevel decode)
  and the pinned mlx-lm streaming detokenizer; `detok_finalize` added.
- **Chat template parity** (`xinfer/glimmer_template.xsh`): pure-XSH renderer
  of the pinned `chat_template.jinja`, order-preserving JSON re-emission with
  Python `json.dumps` formatting, ATEM invoke rendering, deferred tools,
  namespaces, response_format, reasoning strength map/dedup and escaping.
- **Wire request path** (`xinfer/wire_json.xsh`, `xinfer/server.xsh`):
  `parse_wire_chat_request` accepts the FX/OpenAI body shape (nested tools,
  `chat_template_kwargs`, `response_format`, tool_call argument strings,
  content parts), keeps tool schema order from the raw body, and
  `request_prompt` uses the real template renderer + real tokenizer for real
  requests. `set_today` pins the rendered date.
- **HTTP/SSE transport** (`xinfer/http_transport.xsh`): HTTP/1.1 framing over
  the net module, `/v1/chat/completions` (SSE and completion JSON),
  `/v1/models`, `/health`, status-coded JSON errors, keep-alive, cooperative
  hub with concurrent lanes and a live loopback server entry point.
- **Weight layout** (`xinfer/glimmer.xsh`, `xinfer/reference/glimmer.py`,
  `xinfer/fixtures/glimmer-pin.json`, `glimmer-tensors.json`): vision tensors
  dropped in `sanitize`, BF16 scales/biases/norms accepted in `validate`, and
  `to_f32` casts them through the generic tensor substrate before the graph.
- **Binary KV persistence** (`xinfer/prefix_cache.xsh`,
  `xinfer/native/stage5.*`): typed binary block files replacing JSON, with the
  format implemented independently in `stage5_oracle.py`.
- **Ledger** (`xinfer/cases.txt`): reconciled with the delivered closing sets.
  Every original required identity is preserved alongside the delivered
  names: the old `4/replay/*` identities are executed as the delivered
  `4/synthetic/*` identities (plus `4/synthetic/native-loop`), the
  `5/replay/*` identities as the delivered `5/synthetic/*` identities, and
  `5/metal/restart-equivalence` as `5/metal/server-restart`. The original
  `4/metal/tiny-server` and `4/metal/tools` obligations correspond to the
  synthetic server identities and `4/metal/native-loop`; `4/metal/multi-turn`,
  `5/metal/hot-equivalence` and `5/metal/ssd-equivalence` remain outstanding
  obligations, and the delivered identities `5/synthetic/disk-failure` and
  `5/synthetic/pressure` plus the `6/offline/*` and real-session lines are
  added.

## Offline gate results

Run from the clean integrated checkout with the debug native kit; all CPU-only
inside the gate sandboxes (network, forks and writes denied except the run
directory):

| Check | Command | Result |
| --- | --- | --- |
| tokenizer vectors | `sh xinfer/native/glimmer_tokenizer_test.sh` | `check ok encode=42 segment=385 decode=62 detok=61` |
| tokenizer fuzz | `sh xinfer/native/glimmer_tokenizer_test.sh fuzz 777 500` | 500 random texts matched pinned tokenizers |
| template vectors | `sh xinfer/native/glimmer_template_test.sh` | `42 passed, 0 failed` |
| protocol vectors | `sh xinfer/native/glimmer_protocol_test.sh` | `13 passed, 0 failed` (compact FX-style bodies, integer temperature, server state after tick) |
| HTTP replay | `sh xinfer/native/http_transport_test.sh` | `6/http/transport passed (23 scenarios, 23 exact checks, 1 semantic suite)` |
| HTTP live smoke | `python3 xinfer/native/http_live_smoke.py` | loopback server served health/models + concurrent SSE |
| stage 2 CPU | `sh xinfer/native/stage2.sh cpu` | all `2/synthetic/*` groups passed (includes BF16 and vision fixtures) |
| stage 3 CPU | `sh xinfer/native/stage3.sh cpu` | all `3/synthetic/*` groups passed |
| stage 4 CPU | `sh xinfer/native/stage4.sh cpu` | all `4/synthetic/*` groups passed with the wire path |
| stage 5 CPU | `sh xinfer/native/stage5.sh cpu` | all eight `5/synthetic/*` groups passed (binary block files, disk-failure, pressure) |

The stage gates require the pinned metadata files (`config.json`,
`tokenizer.json`, ...) at `.work/tmp/x6/hf` (override with
`XINFER_GLIMMER_TOKENIZER` / `XINFER_GLIMMER_METADATA`).
`python3 xinfer/native/glimmer_metadata_fetch.py .work/tmp/x6/hf` fetches and
verifies only those metadata files against `glimmer-pin.json` (no weights) so
the offline gates are reproducible from a clean checkout.

## Real checkpoint verification

The pinned checkpoint was restored under `.work/tmp/x6/model` (20,587,242,527
bytes across 13 files). Every file was checked against the SHA-256 and size in
[glimmer-pin.json](../../../xinfer/fixtures/glimmer-pin.json) before any load
(`verified 13 files ... OK`).

## Real short session (Metal)

See the [real stage record](2026-12-25-xinfer-stage6-real.md).
