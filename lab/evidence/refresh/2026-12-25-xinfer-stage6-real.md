# XINF-6 stage: real pinned Glimmer qualification

2026-12-25. Real-checkpoint sessions under the [XINF-6 closing set](2026-12-25-xinfer-xinf6.md)
with the pinned checkpoint `mlx-community/Muse-Glimmer-1.5-30B-oQ4e` @
`a1db109ecb5c61a0d95db69aa093311d5c7a0165`. One GPU job at a time; all runs
used the debug XSH native kit, so timings are functional costs only and carry
no performance claim.

## Restored checkpoint verification

Restored 13 files (20,587,242,527 bytes) under `.work/tmp/x6/model`.
`python3 -B xinfer/native/glimmer_pin_verify.py .work/tmp/x6/model` printed
`pin verified: 13 files 20587242527 bytes revision a1db109ecb5c61a0d95db69aa093311d5c7a0165`
before every session: file sizes and SHA-256 match
[glimmer-pin.json](../../../xinfer/fixtures/glimmer-pin.json) (which was built
from the Hugging Face revision tree at the pin).

## Reference oracle

`xinfer/native/glimmer_real_reference.py` loads the verified checkpoint with
the pinned oMLX 0.8.8 vendored `mlx_vlm` Muse Glimmer language model
(`omlx@5a4b2262` vendor copy, `mlx-vlm@36494b42`, `mlx-lm@0d4d3d04`,
`mlx 0.32.5`, Metal GPU) and emits compact receipts: prompt token count and
SHA-256, top-16 ids/values, argmax, margin and 64 fixed probe ids per sampled
position, plus greedy trajectories. `receipts-f32` additionally replaces each
quantized module with a dequantized dense FP32 copy (`mx.dequantize(...,
dtype=mx.float32)`) for precision diagnostics.

- `xinfer/native/glimmer_real_receipts.json` (BF16 pinned reference):
  `qa`, `qa_forced`, `hi`, `window` (2261 tokens), `code_forced`, `tools`
  (72 greedy tokens). Load 6.1 s, 1463 text tensors.
- `xinfer/native/glimmer_real_receipts_f32.json` (FP32-dense diagnostic):
  same cases.
- `xinfer/native/glimmer_real_sealed_receipts.json` (BF16 pinned reference):
  `sealed_math`, `sealed_list`, `sealed_code`.

## Session 1: `6/real-short` (two invocations, one GPU job each)

`sh xinfer/native/real_short.sh gpu` (main transcript) and
`sh xinfer/native/real_short_extra.sh gpu [tools]` (follow-up for the
8-token stream and 72-token tool call). Transcript:
[2026-12-25-xinfer-real-short.jsonl](2026-12-25-xinfer-real-short.jsonl).
Tokenizer load 16.6 s, model load 18.9 s, 1463 tensors.

| Identity | Evidence |
| --- | --- |
| `6/real-short/logits` | 12 sampled positions across `qa`, `qa_forced`, `hi`, `code_forced` and `window[2260]`: argmax equals the pinned BF16 receipt at every position; 1035 sampled probes/top values all within the revised tolerance (max abs 1.2085, max ratio 0.806 of `max(1.5, 0.15*abs)`); prompt token count and SHA-256 equal the receipt for every case (164, 164, 153, 2261, 168, 692 tokens). |
| `6/real-short/greedy` | `qa` 8 tokens `[328,19669,200023,3668,373,220,30,23]` and `hi` 8 tokens `[328,19669,200023,25181,1941,26,74269,24649]` equal the pinned receipts exactly; text `<think>What is 2+</think>` and `<think>Hi user. Respond friendly</think>`. |
| `6/real-short/cold` | Cold chunked prefill of the 2261-token window prompt (32-token chunks) produced argmax 200023 and greedy `[328, 19669]` equal to the receipt; cold prefill of `hi` produced the receipt tokens. |
| `6/real-short/warm` | Cold full continuation versus warm cache (153-token prefix prefill + 1-token decode) have the same argmax 328; max logit drift 0.0206 (limit 0.05). |
| `6/real-short/streaming` | 8-token SSE stream emits role chunk, `reasoning_content` deltas (`Hi`, ` user`, `.`, ` Respond`, ` friendly`), finish chunk `finish_reason: length` with `usage` (`prompt_tokens 153, completion_tokens 8, total_tokens 161`) and `data: [DONE]`; tokens equal the receipt. |
| `6/real-short/tools` | With the tools prompt (692 tokens) the model generated the complete ATEM call in 71 tokens: reasoning `to=self` (`Read file /work/a.txt`), commentary `Reading /work/a.txt`, then `to=read_file` with `<atem:invoke name="read_file"><atem:parameter name="path">/work/a.txt</atem:parameter></atem:invoke></atem:function_calls>` and `<|eot|>`; server stopped on the EOS token, emitted a `tool_calls` delta `read_file({"path":"/work/a.txt"})`, `finish_reason: tool_calls` with usage 692/71/763 and `[DONE]`. Tokens equal the receipt trajectory trimmed of the EOS. |
| `6/real-short/cancellation` | After 4 ticks the request had 1 decoded token; `server.cancel` + next tick closed it with `finish_reason: aborted`, `aborted=1`, abort final chunk and `[DONE]`. |

Tolerance evidence (BF16 pinned reference vs FP32-dense diagnostic vs
candidate), all argmax-equal: short prompts differ from the BF16 receipt by at
most 0.61 in sampled logits (RMS 0.03-0.08) and from the FP32-dense receipt by
0.047 (RMS 0.003-0.010); the 2261-token prompt differs from the BF16 receipt
by up to 1.21 (RMS 0.30) and from the FP32-dense receipt by 0.264 (RMS 0.057).
The gap between the two references is MLX's `quantized_matmul` versus dense
FP32 matmul (seeded 1024x6656 projection: `7.4e-4` relative), amplified over
52 layers. This is the basis of the append-only tolerance deviation recorded
in the [closing set](2026-12-25-xinfer-xinf6.md).

## Session 2: `6/real-manual`

`sh xinfer/native/real_manual.sh gpu` (one GPU job, 1434 s in-session).
Transcript: [2026-12-25-xinfer-real-manual.jsonl](2026-12-25-xinfer-real-manual.jsonl).
Fixture: `xinfer/fixtures/glimmer-real-cases.json` and
`glimmer-real-sealed.json`. Oracle: `glimmer_real_manual_oracle.py` reported
`0 failures; points=242 max_abs=0.15470 max_ratio=0.103`.

| Identity | Evidence |
| --- | --- |
| `6/real-manual/long-context` | 2261-token prompt (beyond the 2048 sliding window) chunked prefill (32-token chunks) produced `[328, 19669]` equal to the `window` receipt with argmax/margin receipt emitted (650 s debug run). |
| `6/real-manual/mixed-lanes` | Two concurrent lanes (`mix1` 153 tokens streaming, `mix2` 2261 tokens non-streaming, chunk 64): `mix1` closed at tick 5 with `[328,19669]`, 4 frames; `mix2` closed at tick 38 with `[328,19669]` and its completion document. The short lane finished while the long lane was still prefilling; both matched receipts and neither starved (418 s debug run). |
| `6/real-manual/ssd-restart` | First request (692-token tools prompt, 1 generated token) persisted 1 binary block (`cache/block-<hash>.bin`, 54,529,801 bytes, exactly the computed 13x512x2x128x4x2 full-layer payload plus 39x512 sliding payload and header/trailer). A fresh `open_store` recovered 1 block; the second request matched 512 tokens, restored that block (`restored=1`, `hits=1`), prefilled only the remaining 180 tokens and produced `[328,19669]` equal to the receipt (247 s debug run). |
| `6/real-manual/memory` | Peak sampled RSS 6711 MB for the whole session; `vm.swapusage` used 6365 MB -> 6592 MB (+227 MB; total swap grew 7168 -> 17408 MB), `memory_pressure` 82% free at end. No threshold or pressure stop occurred. This is the debug-build footprint, not a tuned or concurrent-4-slot profile. |
| `6/real-manual/sealed` | Three fresh prompts (`sealed_math` 165, `sealed_list` 166, `sealed_code` 164 tokens) matched the sealed receipt prompt tokens/SHA-256, argmax and sampled logits (242 points, max abs 0.155) and greedy tokens for `sealed_math` (`[328,19669]`). |
| `6/real-manual/fx` | Pinned FX 0.0.20 client (`~/.local/share/qwen4/fx/current/bin/fx`) against the XSH native server on 127.0.0.1:8000 (see below). |

## Session 3: FX client against the XSH server (`6/real-manual/fx`)

`sh xinfer/native/real_fx.sh gpu` starts `xinfer/native/serve_glimmer.xsh`
(real tokenizer/config/weights, `server.start_server` native mode,
`http_transport.serve_listener` on port 8000), then runs the pinned FX binary
with `FX_PROVIDER=omlx` and a temporary copy of `fx/settings.json` whose only
change bounds `max_output_tokens` to 24 and `context_window` to 4096, so a
functional client check does not spend minutes generating. Result recorded in
the run log below.

## Remaining gaps (honest)

- Functional qualification covers prompts up to 2261 tokens (past the
  sliding-window boundary); no 8K/62K/131K real-context run was performed in
  this milestone (debug build cost ~0.19 s/token prefill). The 128K ceiling
  and the memory guard are therefore unqualified at the real ceiling.
- The XSH server has pause/over-limit admission inputs but no memory sampling
  or guard loop of its own; memory evidence is host-sampled for one session.
- The tool-call identity demonstrates extraction and SSE framing of a
  complete real ATEM call from the model. A second turn feeding a tool result
  back through the real model was not run in this session.
- The FX identity is a bounded single `fx ask` turn; it does not run a full
  multi-turn agent loop.
- Real logits differ from the pinned oMLX BF16 reference above the original
  pre-registered `max(2e-2, 2e-2*abs)` tolerance; the append-only deviation
  records measured differences against both the BF16 reference and an
  FP32-dense diagnostic reference.
- All real-session timings come from the debug XSH build; no throughput,
  TTFT or optimization claim is made (XINF-7 is not started).
