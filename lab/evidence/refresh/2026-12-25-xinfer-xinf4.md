# XINF-4 closing set · 2026-12-25 (registered)

Registered after the XINF-3 independent review approval and before opening
XINF-4. Follows [LAB-2](../../../docs/research/LAB-2-xinfer.md) and the
[XINF-3 closure](2026-12-25-xinfer-xinf3.md). No real checkpoint load; the
tiny `mini-a` config and the new tiny `mini-s` config, the `tok-full`
tokenizer fixture and deterministic fake logits only. XSH owns the request
state machine, bounded queue, admission, continuous batching, fairness,
streaming framing, tool-call extraction and the FX request/response contract.
Native code gains no model-specific operation; Python stays offline tooling.

## Scope

- **Request document and options (FX/OpenAI chat contract).**
  `server.parse_chat_request` parses the JSON body FX sends to
  `http://127.0.0.1:8000/v1/chat/completions`: `model`, `messages`, `stream`,
  `max_tokens`, `temperature`, `top_p`, `top_k`, `seed`, `stop`,
  `reasoning_effort`, `preserve_thinking`, `enable_thinking`, `tools`. Optional
  fields take frozen defaults (`stream false`, `max_tokens 64`, `temperature
  0.0`, `top_p 1.0`, `top_k 0`, `seed 1`, `stop []`, `reasoning_effort
  "high"`, `preserve_thinking false`, `enable_thinking true`, `tools []`).
  Rejections: `request-json`, `request-schema`, `request-empty-messages`,
  `request-max-tokens`, `request-effort`, `request-tools`, plus the sampling
  codes from `generation.validate_sampler` (`sampling-temperature`,
  `sampling-top-k`, `sampling-top-p`, `sampling-seed`). The server rejects a
  body whose `model` differs from its configured model with `request-model`.
  The prompt is rendered by `generation.render_chat` (template-* errors
  propagate) and tokenized with the server tokenizer (tokenizer-* errors
  propagate).
- **Admission and bounded queue.** The accepted `xinfer/policy/admission.xsh`
  module is adopted as the server's admission policy: FIFO queue bounded by
  `max(4 * slots, 32)`, `exists`/`queue-full`/`empty-prompt` submit codes,
  `abort` recorded and applied on the next tick, admission stops with active
  requests when `paused` or `over_limit`, `prefilled`/`finish` transitions and
  `fail_all`. The server exposes `submit`, `cancel` (client disconnect),
  `fail_all`, `tick(paused, over_limit)` and per-request states `waiting`,
  `prefilling`, `running`, `completed`, `aborted`, `failed`.
- **Continuous batching.** Each tick: apply aborts; advance every `prefilling`
  request by one prefill chunk (chunk size fixed at server start) and mark it
  `prefilled` when the prompt is consumed; then advance every `running`
  request by exactly one token in one batched decode call over all running
  lanes (`generation.decode_batch` in native mode; one scripted logits vector
  per lane per step in fake mode). Every active request progresses every tick
  (no starvation), and admission is strictly first come, first served.
- **Streaming and finalization.** SSE frames with `data: <json>\n\n` and a
  final `data: [DONE]\n\n`: a role chunk on admission, `reasoning_content`
  deltas for text inside `<think>...</think>` and `content` deltas outside,
  a tool_calls delta when ATEM invokes are parsed at finalize, a final chunk
  carrying `finish_reason` (`stop`, `length`, `tool_calls`) and `usage` on
  the final chunk, and `{"choices":[],"error":...}`-free error frames for
  aborted requests. Non-stream requests return one
  `{"id","object":"chat.completion","model","choices":[{"index","message":
  {"role","content","reasoning_content","tool_calls"},"finish_reason"}],
  "usage":{"prompt_tokens","completion_tokens","total_tokens"}}` document.
  Rejected requests return `{"error":{"type":"invalid_request_error",
  "message":"<code>"}}` with the exact code. Tool calls are extracted from
  the raw generated text: messages whose header recipient is neither `self`
  nor `user`, `<atem:invoke name="N"> ... <atem:parameter name="K">V
  </atem:parameter> ... </atem:invoke>`, parameter coercion by the tool's
  JSON schema (`string` keeps raw, `boolean`/`integer`/`number` coerce when
  parseable else keep raw), arguments keys sorted (XSH map order), emitted
  as `{"name":...,"arguments":"<json text>"}` at finalize; body text from
  tool channels is suppressed from the visible stream.
- **Deterministic fake time/logits and the tiny native model.** Fake mode
  consumes `Map[Str, List[List[Float]]]` (one logits vector per request per
  step) so protocol churn is deterministic without tensors. Native mode uses
  the registered `mini-s` config (vocab 152 sized to `tok-full`, hidden 64,
  intermediate 64, 2 heads, 1 KV head, head_dim 32, 2 layers
  `[sliding, full]`, window 2, theta `[500000, 0]`, `rms_norm_eps 1e-5`,
  `post_norm_eps 1e-8`, `qk_scale_factor 3.87`,
  `output_multiplier 0.19611613513818404`, `final_logit_softcapping 20.0`,
  default affine 4 bits, embedding 5, lm_head 6, weights seeded
  `LAB-2-XINF-4`) and `tok-full`, with dropped-connection, stop, template,
  and tool behavior verified against the independent Python oracle.

## Identity mapping

| Identity | Check | Proof |
| --- | --- | --- |
| `4/synthetic/request` | `stage4.xsh request` | golden parses (defaults, stream, tools, stop list, reasoning options) equal the oracle; every parse rejection code exact |
| `4/synthetic/admission` | `stage4.xsh admission` | fixed scripted admission trace through the adopted `admission` module equals the independent Python model; `start` slots error, submit order, abort before submit, abort ordering, queue-full bound, paused/over_limit single admission, prefilled/finish errors, fail_all |
| `4/synthetic/bounds` | `stage4.xsh bounds` | server submit rejects `exists`, `queue-full` at the `max(4*slots,32)` bound, `request-model`, invalid bodies with exact error frames; cancel of waiting and running requests; fail_all emits an error frame per active request and clears queues |
| `4/synthetic/scheduler` | `stage4.xsh scheduler` | scripted fake-logits arrivals across ticks: per-tick rows match the oracle (admitted order, prefilling/running sets, tokens per lane, completion order, finish reasons); every running lane advances each tick; slots never exceeded; FIFO order |
| `4/synthetic/streaming` | `stage4.xsh streaming` | SSE frame sequence for reasoning+content+`<|eot|>` requests matches the oracle event list (role, reasoning_content, content, final finish_reason `stop`, `[DONE]`), `<|eom|>` continues, stop token and max_tokens (`length`) and stop-string truncation produce exact final text and events; non-stream document exact |
| `4/synthetic/tools` | `stage4.xsh tools` | tool-channel ATEM invokes suppressed from streamed text and emitted as tool_calls at finalize with schema coercion (string/integer/boolean/number, sorted keys, finish_reason `tool_calls`); ATEM blocks in reasoning or text channels are not parsed; arguments and empty/multiple invokes exact |
| `4/synthetic/fx-contract` | `stage4.xsh fx-contract` | a full FX-shaped request (tools + `reasoning_effort` low + `preserve_thinking` true + max_tokens/temperature/top_p/top_k) renders the frozen template prompt and produces the OpenAI-compatible stream and non-stream documents with every required field and value types |
| `4/synthetic/native-loop` | `stage4.xsh native-loop` | tiny native `mini-s` model on CPU: scripted arrivals through chunked prefill and batched decode produce the oracle token sequence, text and SSE events for greedy and sampled requests, with stop tokens and tool extraction |
| `4/metal/native-loop` | manual Metal run | the same two-lane native `mini-s` loop on the GPU stream matches the oracle tokens/text and logits within the registered XINF-2/3 Metal tolerance |

## Pre-registered tolerances

- Request documents, error codes, state transitions, tick rows, SSE event
  JSON values, token ids, text, tool calls, usage counters and finish
  reasons: exact.
- Native logits read back for the two-lane loop must match the scalar
  `ReferenceModel` at the registered Metal tolerance `max(5e-2, 2e-2*abs)` on
  GPU. CPU logits stay covered by XINF-3's oracle; `native-loop` compares
  emitted tokens/text, which are exact when the oracle argmax margins exceed
  twice the registered CPU tolerance.
- Fake-logits requests are labelled as protocol policy fixtures; they earn no
  real-model or Metal proof. The `native-loop` identity is the tiny native
  model check.

## Planned mechanics

- `xinfer/server.xsh` (XSH library: request parsing, server state, `submit`,
  `tick`, `cancel`, `fail_all`, `take_events`, SSE and document formatting,
  ATEM tool extraction).
- `xinfer/native/stage4.xsh`, `stage4.sh`, `stage4_oracle.py` (trusted
  transcript and independent Python oracle: admission model, request
  parser/renderer/tokenizer/ReferenceModel/generation pipeline reused from
  stage3 oracles, SSE event model, tool parser).
- `make xinfer-native-stage4-cpu` and manual
  `make xinfer-native-stage4-metal`; `make xinfer-native-check` includes the
  CPU stage.
- No real checkpoint, prompt, generated token or timing claim.

## Deviation register (append-only)

- (empty at registration)
- Implementation notes registered before review (append-only):
  - Stream requests emit a role chunk on admission, then content/reasoning
    deltas, optionally one tool_calls delta at finalize, a final chunk that
    also carries `usage` (`prompt_tokens`, `completion_tokens`,
    `total_tokens`), and `data: [DONE]`. Non-stream requests emit one
    completion document only; their reasoning is split out of the visible
    text into `reasoning_content` (null when empty) and `tool_calls` is null
    when there are none.
  - Aborted stream requests emit a final chunk with `finish_reason
    "aborted"` and `[DONE]`; aborted non-stream requests emit
    `{"error":{"message":"aborted","type":"server_error"}}`. Failed requests
    (`fail_all`) emit `data: {"error":{"message":"server-error","type":
    "server_error"}}` then `[DONE]` for streams and the same error document
    for non-stream. Both count as completed and failed in the server counters
    while aborts count as aborted.
  - A missing `model` field parses to `""` and is rejected with
    `request-model`; `temperature`/`top_p` sent as JSON integers fail the
    schema (`request-schema`), matching the strict `Float?` field contract.
  - `server.submit` errors are the parse codes, `request-model`, template
    codes, tokenizer codes, and admission `exists`/`queue-full`/`empty-prompt`.
  - The tool `arguments` JSON object sorts its keys (XSH map order); the
    oracle matches this frozen order.
  - `mini-s` is the tiny native config for XINF-4/5: hidden 64, intermediate
    64, 2 attention heads, 1 KV head, head_dim 32, vocab 152, layers
    `[sliding, full]`, thetas `[500000, 0]`, window 2, default affine bits 4
    with embedding 5 and lm_head 6, seeded `LAB-2-XINF-4`.
- Independent review corrections after XINF-4 registration (append-only):
  - `tick` now snapshots the running lanes before the prefilling pass, so a
    lane that finishes its last prefill chunk decodes starting the next tick
    (prefill and first decode are not combined in one tick). This is the
    scheduler policy the Metal step-logits recording relies on.
  - A request closed while still in `prefilling` or `waiting` (for example a
    `server-error` on a missing fake-logits script) is removed from every
    admission queue in `finish_admission` instead of staying in `prefilling`;
    the oracle mirrors this, asserts no closed request stays in any queue
    after each tick, and the bounds identity checks the drained queues.
  - The admission identity runs two traces: `basic` (slots 2) covers
    prefilling, running and waiting aborts (including prefilling+waiting and
    running+waiting pairs aborted in one tick), `exists`, `empty-prompt`,
    `not-prefilling`, `not-running`, and paused/over_limit single admission;
    `wide` (slots 9, 36 waiting) exercises the `4 * slots` queue bound,
    reaches `queue-full`, and fails all with waiting, prefilling and running
    occupied. Oracle assertions require queue-full, a multi-abort tick, both
    a prefilling and a running abort, and a three-queue fail_all to occur
    across the pair. `server.submit` cannot produce `empty-prompt` (the
    rendered prompt always has at least the generation prompt), so that code
    is stated as an `admission.submit` code only; rejected submissions return
    exact codes from `server.submit` and the harness formats them with
    `error_document`, not as outbox frames.
  - Fake-logits scripts are aligned with the fake prefill: one fake prefill
    step consumes exactly one script entry regardless of chunk size, so
    scripts now hold one logits vector per sampled step with no chunk
    padding. The scheduler scripts reach their intended tokens and EOS
    (`r1`/`r2` finish `stop`, `r3`/`r4` finish `length`), and the oracle
    asserts finishes and usage/token counts instead of only comparing to a
    mirror.
  - `native-loop` on CPU now asserts greedy margins above twice the CPU
    tolerance and covers chunked prefill, decode, sampled decode and
    `max_tokens` `length` stops on the tiny `mini-s` model; stop-token, stop
    string, `<|eom|>` and tool-call extraction stay covered by the fake
    logits `streaming`/`tools` identities, not by native mode. The
    `4/metal/native-loop` check is tolerance-consistent: the harness records
    each sampler-step logits row after each tick; the oracle compares every
    row to `ReferenceModel` stepped along the candidate's own token sequence
    at the registered Metal tolerance, checks each token is the deterministic
    sampler output of those rows with the request's seed/params, checks the
    final row decides the stop/`length` finish, and validates the emitted
    documents/stream structurally. GPU tokens are therefore not required to
    equal the CPU trajectory.
  - Oracle independence wording: `admission` has an independent Python model,
    and the emitted logits/logits-derived tokens are judged by the
    independently tested stage3 tokenizer/template/channel/sampling/
    `ReferenceModel` oracles and structural validators; the request parser,
    frame builders, tool extraction and `PyServer` loop are a second Python
    implementation of the same frozen policy. They catch cross-language
    divergence and drift, not a misreading shared by both. The per-tick
    native decode calls `decode_batch`, which loops lanes (no cross-lane
    tensor batch).

## XINF-7 addendum (append-only, 2027-01-01): `4/metal/multi-turn` delivered

`stage4.sh gpu` now also runs the multi-turn Metal identity on the GPU native `mini-s` server:
turn 1 generates a reply on the GPU stream; turn 2 sends the same conversation with that decoded
reply as the assistant turn and a follow-up user message. The oracle rebuilds the turn-2 prompt
independently from the turn-1 text and checks the prompt ids, compares every step's logits with
the reference along the candidate's own tokens within the registered Metal tolerance (2e-2
relative, 5e-2 absolute), checks the greedy picks, and validates the completion document.
Output on sentry (M5 Max, release kit, 2027-01-01): `4/metal/native-loop passed`,
`4/metal/multi-turn passed`, `oracle: all groups passed`.

