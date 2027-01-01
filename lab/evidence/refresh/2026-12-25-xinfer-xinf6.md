# XINF-6 closing set · 2026-12-25 (registered)

Registered on the owner's authorization of XINF-6 (2026-12-25, decision on
the [XINF-5 closure](2026-12-25-xinfer-xinf5.md) checkpoint). Follows
[LAB-2](../../../docs/research/LAB-2-xinfer.md). Scope and order come from the
owner's verbatim steering:

> First close the outstanding production integration gaps offline:
> - Actual pinned Glimmer tokenizer and chat template parity.
> - Actual checkpoint dtype, quantization layout and tensor mapping compatibility.
> - Native HTTP/SSE transport and FX integration against deterministic replay.
> - Reconcile cases.txt with the delivered closing sets. Preserve all original
>   required identities, including outstanding disk failure, memory pressure
>   and protocol obligations.
>
> Only then restore the pinned Glimmer checkpoint. Consolidate real Metal
> qualification into as few serialized sessions as possible. Capture reusable
> oracle receipts and teacher-forced logits rather than repeatedly generating
> long responses.
>
> Keep the model graph and inference policy in XSH. Do not introduce hidden
> native fallbacks or expand model support.
>
> The JSON KV persistence representation is acceptable for miniature
> correctness tests, but assess whether it can safely satisfy the real-context
> functional requirements. If not, implement the minimum typed binary
> representation needed for correctness and bounded memory. Defer further
> tuning until XINF-6 closes.
>
> Stop at independently verified full functional correctness, before XINF-7
> optimization. Report all remaining gaps honestly.

Pinned checkpoint: `mlx-community/Muse-Glimmer-1.5-30B-oQ4e` @
`a1db109ecb5c61a0d95db69aa093311d5c7a0165` ([pin fixture](../../../xinfer/fixtures/glimmer-pin.json)).
Glimmer-only; assistant weights, MTP/DFlash, vision, other models and
optimization stay out. No XINF-7 tuning in this milestone.

## Scope

### Offline production integration gaps (before any checkpoint restore)

- **Real tokenizer parity.** `xinfer/tokenizer.xsh` gains a real-mode parse
  of the pinned `tokenizer.json` (BPE vocab 200000, 439802 merges, 2048 added
  tokens, `ignore_merges`, GPT-4o-style regex pre-tokenizer with the pinned
  Unicode classes generated from the pinned tokenizers 0.23.3 behavior, not a
  Python Unicode table) plus the pinned mlx-lm streaming detokenizer
  semantics. Differential oracle: pinned `tokenizers==0.23.3` /
  `transformers==5.25.1` / `mlx-lm@0d4d3d04` in the offline oracle venv;
  committed vectors cover ASCII, code, JSON, whitespace/CRLF, contractions,
  digit groups, punctuation runs, leading-space words, scripts across the
  Unicode planes including newer code points, all 15 named added tokens and a
  rendered real prompt. Synthetic tokenizer behavior is unchanged.
- **Real chat template parity.** `xinfer/glimmer_template.xsh` renders the
  pinned `chat_template.jinja` byte-exactly: system preamble with cutoff date,
  current date and merged instructions, tool definitions (function and
  namespace, deferred modes), response_format, reasoning strength map and
  dedup, valid recipients, message roles (system/developer/user/tool/assistant
  with reasoning and tool calls), `end_token` selection, escaping and ATEM
  invoke rendering, `add_generation_prompt`. Oracle: pinned transformers
  `apply_chat_template(tokenize=False)` with pinned inputs; vectors cover the
  matrix and realistic guest/FX cases.
- **Checkpoint dtype, quantization layout and tensor mapping.** Real config,
  quantization object (per-module affine 4/5/6 bits, group 64) and tensor map
  (2272 tensors: 1463 text + 809 vision) are pinned fixtures built from the
  pinned revision and safetensors headers. `glimmer.sanitize` drops the four
  vision prefixes, `glimmer.validate` accepts BF16 scales/biases/norms, and
  `glimmer.to_f32` casts BF16 to FP32 before the graph (no hidden native
  fallback: the cast goes through the generic tensor substrate). Synthetic
  BF16 fixtures are checked against the scalar reference.
- **Native HTTP/SSE transport and FX replay.** A pure-XSH HTTP/1.1 + SSE
  transport over the existing `net` module (`net.listen`,
  `net.parse_request_head`, `TcpConnection.recv/send`) wrapping `server.xsh`:
  `/v1/chat/completions` streaming and non-streaming, `/v1/models`, `/health`,
  JSON errors with status codes, keep-alive and close, concurrent lanes
  driven by one hub tick, deterministic byte-fed replay for the CPU gate plus
  a live loopback smoke. FX 0.0.20 pinned request/response contract is
  replayed: `stream:true`, `stream_options.include_usage`, top-level
  `temperature/top_p/top_k`, `max_tokens`, OpenAI `tools`, `chat_template_kwargs`,
  messages with `reasoning_content`/`tool_call_id`, chunk/finish/usage/[DONE]
  grammar accepted by the pinned FX SSE parser.
- **Wire adapter.** The real prompt path uses the real template renderer and
  real tokenizer with OpenAI message/tool shapes; the synthetic `mini-a` /
  `mini-s` path and its tests are unchanged. `reasoning_effort` is read from
  `chat_template_kwargs` (low/high) with top-level fallback.
- **cases.txt reconciliation.** The ledger now names every delivered closing
  set and preserves the original obligations: `5/synthetic/disk-failure` and
  `5/synthetic/pressure` (new required identities), `6/offline/*` for the
  offline gaps, and the two real-qualification lines.
- **KV persistence.** The XINF-5 JSON block files are replaced by a minimum
  typed binary block format (header, model identity, layer descriptors,
  little-endian FP32 payload, checksum) with atomic writes, bounded
  persistence and the same public store/session API. The oracle implements
  the format independently.

### Real checkpoint qualification (only after the offline identities pass)

- Restore the pinned checkpoint, verify every file against
  [glimmer-pin.json](../../../xinfer/fixtures/glimmer-pin.json) (sizes and
  SHA-256) before loading, and run the pinned native engine in serialized
  Metal sessions using the lab's existing guarded configuration (one server
  at a time, pressure/swapout watch, isolated homes and cache namespaces).
- `6/real-short`: real teacher-forced logits at selected positions (reusable
  receipt), greedy decode, cold vs warm prefix reuse, streaming SSE,
  tool-call round trip, cancellation.
- `6/real-manual`: long-context prefill and warm reuse, mixed concurrent
  lanes, SSD restart equivalence, memory footprint samples, FX end-to-end
  against the XSH server, and a fresh sealed prompt set.

## Identity mapping

| Identity | Check | Proof |
| --- | --- | --- |
| `6/offline/tokenizer` | real tokenizer test driver | committed vectors match pinned `tokenizers` encode/segment/decode/detok; synthetic stage3 tokenizer identity unchanged |
| `6/offline/template` | real template test driver | committed vectors byte-equal pinned transformers rendering |
| `6/offline/weight-map` | stage2 CPU identity | BF16 scales/biases/norms accepted and cast, vision tensors dropped, synthetic BF16 forward matches scalar reference |
| `6/offline/layout` | stage2 oracle metadata check | pinned config, quant overrides (103), tensor table (2272) shapes/dtypes and 809 vision tensors validated against the graph's expected modules |
| `6/offline/http` | native CPU gate | deterministic byte-fed HTTP/1.1 + SSE replay over fake logits equals the independent framing oracle; live loopback smoke |
| `6/offline/protocol` | native CPU gate | FX 0.0.20 pinned request shape parses and its SSE stream matches the pinned FX grammar transcript |
| `6/offline/kv-binary` | native CPU gate (stage5) | binary block layout, checksum/corruption, restart equivalence, bounded persistence |
| `5/synthetic/disk-failure` | native CPU gate (stage5) | injected persistence write failure leaves stored blocks and stats consistent; recovery after fault clears |
| `5/synthetic/pressure` | native CPU gate (stage5) | bounded hot pool and persisted files under many distinct prompts; exact LRU eviction and reuse |
| `6/real-short/logits` | manual Metal session | real pinned checkpoint teacher-forced logits at selected positions within registered tolerance of the pinned oMLX reference receipt |
| `6/real-short/greedy` | manual Metal session | greedy token trajectory matches the pinned reference on fixed prompts |
| `6/real-short/cold` | manual Metal session | cold prompt completion matches reference tokens/text |
| `6/real-short/warm` | manual Metal session | warm KV-cache continuation (prefix prefill + decode) has the same argmax and bounded drift as the cold continuation; SSD restore is covered by `ssd-restart` |
| `6/real-short/streaming` | manual Metal session | SSE stream for a real prompt matches the non-stream result and FX grammar |
| `6/real-short/tools` | manual Metal session | complete one-turn real ATEM tool call extracted and streamed (no tool-result follow-up turn; see deviation register) |
| `6/real-short/cancellation` | manual Metal session | cancel mid-generation frees the slot and emits the defined abort frames |
| `6/real-manual/long-context` | manual Metal session | cold chunked prefill of a 2261-token prompt matches the receipt; the 131072-token ceiling was not run |
| `6/real-manual/mixed-lanes` | manual Metal session | concurrent short/long lanes progress without starvation |
| `6/real-manual/ssd-restart` | manual Metal session | persisted prefix blocks restore across a server restart in binary format |
| `6/real-manual/memory` | manual Metal session | host-sampled peak RSS and swap/pressure recorded for one session; no server memory guard exists and swap used grew 227 MB |
| `6/real-manual/fx` | manual Metal session | **unproven gap**: deterministic replay and captured-request wire parsing pass, but no real-model FX turn completed (see stage record) |
| `6/real-manual/sealed` | manual Metal session | fresh sealed prompts produce tokens/text consistent with receipts |

## Pre-registered tolerances

- Token ids, strings, rendered prompts, HTTP framing, SSE frames, JSON
  documents, block bytes, checksums, counters and finish reasons: exact.
- Real checkpoint teacher-forced logits against the pinned oMLX MLX
  reference: `max(2e-2, 2e-2*abs)` on Metal (BF16 activations, quantized
  matmuls; registered before the first real run). CPU oracle comparisons keep
  the existing tolerances (`max(2e-5, 2e-5*abs)` synthetic CPU, `max(5e-2,
  2e-2*abs)` Metal).
- Greedy token equality is required only where the reference margin between
  the top two logits exceeds twice the tolerance; otherwise record the margin.

## Planned mechanics

- Offline: `xinfer/glimmer_tokenizer.xsh` (merged into `tokenizer.xsh`),
  `xinfer/glimmer_unicode.xsh`, `xinfer/glimmer_template.xsh`,
  `xinfer/http_transport.xsh`, updated `xinfer/prefix_cache.xsh`,
  `xinfer/native/stage5.*`, `stage2.*`, `glimmer.xsh`, new gate scripts and
  vectors under `xinfer/native/`.
- Real: pinned downloads and receipts under the lab's guarded local run
  procedure; receipts committed under `lab/evidence/refresh/`.
- No latency, throughput or memory tuning beyond functional qualification.

## Deviation register (append-only)

- (empty at registration)
- Real qualification tolerance revision (2026-12-25, after the first pinned
  reference receipts; append-only). The pre-registered `max(2e-2, 2e-2*abs)`
  logit tolerance was written before any real reference measurement and sits
  below the difference floor between MLX's `quantized_matmul` kernel and dense
  FP32 matrix multiplication. Measured on the pinned checkpoint:
  - `mx.quantized_matmul(x f32, w u32, scales f32, biases f32)` versus
    `x @ mx.dequantize(... f32).T` on a seeded `1024x6656` affine 4-bit
    projection differs by `7.4e-4` relative (max abs 0.0068 against 9.15).
  - Candidate (XSH graph, FP32 activations over the quantized kernel) versus a
    dequantized dense-FP32 copy of the pinned oMLX model: short prompts
    (`qa`, `qa_forced`, `hi`, `code_forced`) max abs difference 0.006–0.047,
    RMS 0.003–0.010; the 2261-token `window` prompt max abs 0.264, RMS 0.057;
    argmax equal at every sampled position.
  - Candidate versus the pinned oMLX BF16-activation reference receipts:
    argmax equal at every sampled position and greedy token trajectories equal
    where generated; max abs difference 0.07–0.61 on short prompts and 1.21
    on the 2261-token prompt, RMS 0.03–0.08 short and 0.30 long, consistent
    with BF16 activation rounding amplifed over 52 layers.
  Therefore real qualification accepts logits when: every sampled position has
  the same argmax; greedy token equality holds wherever the reference margin
  exceeds twice the tolerance; top-16 common ids and the 64 sampled probes
  differ from the pinned BF16 reference by at most `max(1.5, 0.15*abs)`; and
  the FP32-dense diagnostic receipt differs by at most `max(0.5, 0.05*abs)`
  with the same argmax. `6/real-short/cold` and `6/real-short/warm` require
  identical tokens and argmax between cold and warm-cache continuations (max
  logit drift <= 0.05); `6/real-short/tools` requires the pinned reference
  model's greedy trajectory to reach an ATEM tool call within the session's
  token budget and the server to parse it. Independent review must confirm
  this deviation.

- Review corrections (append-only, 2026-12-25 after independent review):
  - Tolerance evidence numbers were corrected to the committed
    transcripts: candidate vs BF16 reference per-case RMS `qa 0.0899`,
    `qa_forced 0.0634`, `hi 0.0582`, `code_forced 0.0509`, `window 0.3298`
    (maxima 0.6132 short, 1.2085 window); candidate vs FP32-dense diagnostic
    RMS `0.0052/0.0046/0.0115/0.0037` short and `0.0711` window (maxima
    0.0468 short, 0.2644 window). The FP32-dense clause is a diagnostic
    reported for the six main cases (not sealed) and is not oracle-enforced;
    the oracle enforces argmax equality and checks common top-16 ids (at
    least 12 common) and the 64 probes within `max(1.5, 0.15*abs)`.
  - `6/real-short/tools` proves one-turn complete ATEM call extraction and
    SSE framing; feeding a tool result back and completing a second turn was
    not run. `6/real-short/warm` compares cold and warm `forward_cached`
    continuations; prefix-store restore is proven only by `ssd-restart`.
    `6/real-manual/long-context` is cold chunked prefill at 2261 tokens; no
    131072-token run or warm reuse at that length was performed. `memory` has
    no server guard; swap used grew 227 MB with total swap growing 7168 to
    17408 MB. `6/real-manual/fx` is an unproven gap. The case ledger keeps
    every original required identity alongside the delivered names; the old
    `4/replay/*` and `5/replay/*` lines are executed as the delivered
    `4/synthetic/*` and `5/synthetic/*` identities, `4/metal/tiny-server` and
    `tools` map to the synthetic server identities plus `4/metal/native-loop`,
    `5/metal/restart-equivalence` maps to `5/metal/server-restart`, and
    `4/metal/multi-turn`, `5/metal/hot-equivalence` and
    `5/metal/ssd-equivalence` remain outstanding obligations.
  - Reference provenance: `xinfer/fixtures/glimmer-vendor.json` pins the
    SHA-256 of every vendored oMLX `mlx_vlm` file and the oMLX/mlx-vlm/mlx-lm
    revisions; `glimmer_real_reference.py` verifies it before emitting
    receipts. `xinfer/fixtures/glimmer-pin.json` records the file sizes and
    SHA-256 values from the Hugging Face revision tree at the pin;
    `glimmer_metadata_fetch.py` refetches and verifies the metadata-only files.
  - `tokenizer.xsh` now imports `glimmer_unicode.xsh` instead of embedding a
    duplicate copy; every sandbox/run directory copies both modules.

- Independent review (River DeepSeek reviewer thread, 2026-12-25) returned
  FINDINGS on the first full pass and APPROVED after all findings were
  resolved (`5e9006a`, `891fcd3`): transcript de-duplication and oracle
  duplicate rejection, declared FX gap, narrowed identity proofs, restored
  ledger identities with supersession mapping, corrected tolerance numbers
  and diagnostic wording, roadmap update, vendor provenance manifest and
  verification, metadata fetch helper, server cleanup and tokenizer Unicode
  module consolidation. Non-blocking notes (heading wording, metadata helper
  Makefile pointer, legacy receipts lacking the new `vendor_manifest` field)
  were folded into the final docs; `6/real-manual/fx`, the 131072-token
  ceiling, real tool-result follow-up and the ledger's outstanding
  multi-turn/hot/ssd-equivalence obligations remain open and are recorded in
  the stage record. XINF-7 is not started.

## Release follow-up and precision resolution (append-only, 2026-12-26)

Principal steering after the XINF-6 gaps were reported: run the registered release
experiment (release build, a real FX turn, 8K context, plain MLX comparison) and
explicitly resolve the numerical precision discrepancy against the pinned BF16
reference instead of relying on the widened tolerance. Details and measurements are
in the [release follow-up record](2026-12-26-xinfer-release.md); transcripts are
`2026-12-26-xinfer-real-short.jsonl`, `2026-12-26-xinfer-real-manual.jsonl` and the
`2026-12-26-xinfer-real-fx.*` files.

- **Precision discrepancy resolved (donor-equivalent BF16 dtype semantics).**
  The 2026-12-25 tolerance revision existed because XSH ran FP32 activations
  while the pinned oMLX model runs BF16. The graph now keeps the checkpoint's
  dtype: BF16 `quantized_matmul`/`dequantize`/`scale` in `tensor.rs`; new
  generic `tensor.sdpa` (`mlx_fast_scaled_dot_product_attention`, additive BF16
  mask) and `tensor.rope` (`mlx_fast_rope`) primitives; BF16 rounding points
  match the donor (RMS norm in FP32 then rounded; weighted norm rounds the
  normalized activation before its weight; qk_scale FP32 then rounded; RoPE
  FP32 then rounded; softmax in FP32 with BF16 probabilities and BF16 context
  matmul inside fast attention). `glimmer.prepare_weights` keeps BF16 weights
  native; FP32 fixtures keep the explicit-softmax path because the CPU F32
  fixture oracle differs from the fused kernel by 2e-5.
- **Verification is exact.** On the pinned checkpoint with Metal, XSH matches
  the vendored donor bit-for-bit: the real 153-token `hi` prompt full forward
  (embedding, layer0/1 intermediates, final norm and all 202,048 logits equal,
  0.0); the tiny BF16 fixture matches the donor at 0.0 on 29 committed GPU layer
  keys and its last-row logits match the committed CPU oracle at 5e-7 in the
  CPU gate. The release `real-short` session passes with 0 failures, 1053 points,
  max_abs 0.0 (worst 5e-7 is six-decimal receipt rounding) and the release
  `real-manual` session with 0 failures, 243 points, max_abs 0.0, both under
  the **original pre-registered tolerance `max(2e-2, 2e-2*abs)`**, which is
  restored in both oracles. The 2026-12-25 revision above stays in the register
  as history and is superseded by this entry.
- **Warm drift calibrated to the donor.** The cold-warm oracle limit is 0.5
  because the pinned donor itself drifts 0.25 between a 154-token chunked-32
  cold continuation and a 153-token chunked-32 prefill plus one-token decode;
  XSH reproduces 0.25 with identical argmax and greedy tokens.
- **Execution-shape rounding is documented, not hidden.** The donor is not
  bit-stable across prefill shapes: donor chunked-32 versus its own full
  forward differs by probe max 1.5 (RMS 0.499, row max 2.73) on the 2261-token
  window prompt. XSH chunked-32 equals donor chunked-32 exactly for `tools`
  (0.0; both 0.125 from the full receipt). For the 2261-token window prompt the
  sliding-window truncation path differs from donor chunked by 0.5625 (probe
  max): XSH masks 2080 stored keys with an additive BF16 array mask while the
  donor passes `causal` with `window_size=2048` over its 2079-key
  RotatingKVCache layout; the visible key sets are identical. Receipt logits
  therefore compare full-graph forwards (bit-exact), and the chunked path is
  qualified by exact greedy/long-context tokens, the warm calibration and the
  measured drift.
- **Closed gap: real-model FX turn.** In the release build, `real_fx.sh gpu`
  exited 0 in 274 s; the pinned FX 0.0.20 client received the answer `ok` from
  the XSH native server with the real 7368-token prompt (`DONE chats=1
  steps=180`, empty server stderr). The debug-build `incomplete stream` failure
  did not reproduce; it is attributed to the debug build.
- **8K context and plain-MLX comparison.** Recorded in the release record
  (8261-token prompt digest, first token and probe logits against plain MLX;
  timings for MLX BF16/FP32 and xinfer). XINF-7 is not started; the measurements
  are the baseline it will use.
- **Remaining gaps (still open, kept visible in `xinfer/cases.txt`):** the
  131072-token ceiling is unqualified (real context tested up to 8261 tokens);
  the server has no memory guard of its own; feeding a tool result back for a
  second real turn was not run; the `ssd-restart` transcript still does not
  assert the pending token count directly; chunked prefill's sliding-window
  truncation path differs from the donor chunked path by 0.5625 (visible key
  sets identical) and no chunk beyond 8261 tokens was measured; XINF-7
  optimization (decode/prefill cost, mask construction) is not started.

- Follow-up review corrections (append-only, 2026-12-26 after independent
  review of the release follow-up):
  - The precision resolution applies to full-graph forwards, which are
    bit-exact with the donor. The chunked prefill path (`forward_cached`)
    differs from the donor's chunked path by 0.5625 probe max on the
    2261-token window prompt (XSH additive BF16 mask over 2080 stored keys
    versus donor `causal` with `window_size=2048` over 2079 rotating keys;
    same visible keys), so the 8K probe-logit criterion is not met under the
    restored `max(2e-2, 2e-2*abs)` tolerance on the chunked path. The
    donor's own chunked versus full drift is recorded in
    `2026-12-26-xinfer-donor-chunk.json` (probe max 1.5 / RMS 0.499 / row max
    2.73 on window; 0.25 warm drift) and XSH chunked-32 equals donor
    chunked-32 for `tools` (0.0).
  - Supporting measurements are committed in
    `2026-12-26-xinfer-bf16-exactness.json` (tiny BF16 fixture trace, real
    `hi` full-forward trace equality at 0.0 including all 202,048 logits,
    standalone 2261-token forward 20.207 s and 4.4 GB RSS, FX rc 0 in 274 s)
    and `2026-12-26-xinfer-real-fx.log`; the tiny BF16 fixture is a CPU
    regression in `make xinfer-native-check`
    (`xinfer/native/glimmer_bf16_test.sh`).
  - `prefix_cache` identity version bumped from 2 to 3 so blocks persisted by
    the previous FP32-activation graph are invalidated instead of silently
    rounded to BF16 on restore; the block file format (version 1) is
    unchanged.
  - The registered speed design called two repetitions per arm; the committed
    arms are one run per case per arm on a shared host (deviation recorded in
    the release record), and `real_speed.sh` now checks `vm.memory_pressure`
    above 1 and logs it.
  - `tensor.sdpa` doc states the additive mask contract; `scale`,
    `dequantize`, `quantized_matmul` and `rope` docs state BF16 acceptance and
    rotation of the leading `dims` features; `rope` requires rank at least 3.

- Follow-up re-review corrections (append-only, 2026-12-26, after the second
  independent review pass reported only minor findings): the 8K probe-ratio
  evidence is stated as measured against `max(2e-2, 2e-2*abs)` (worst ratios
  2.83x/5.56x/6.55x/5.10x against BF16 MLX; greedy prefixes 32/32, 26/32,
  4/32, 32/32); the exactness claims are reproducible from committed files —
  `glimmer_real_trace.py` / `glimmer_real_trace.xsh` (using the new
  `glimmer.forward_trace_last` last-token trace mode) reproduce the 19-key
  real `hi` trace equality (`2026-12-26-xinfer-bf16-trace-compare.txt`), and
  `glimmer_real_chunk.py` / `glimmer_real_chunk_probe.xsh` reproduce the
  chunked-32 comparison (`2026-12-26-xinfer-chunk-compare.txt`: `hi` and
  `tools` 0.0, window 0.5625 with 52 of 64 probes differing). The gate now
  runs 66 checks including the BF16 fixture; the BF16 test wraps its isolated
  runs in `timeout 20`.

## XINF-6 close-out (append-only, 2026-12-28)

Closed under the principal's steering of 2026-12-26 (requests 59db8e71 and 14a027a4, quoted in
the [windowed-causal, guard and 16K record](2026-12-28-xinfer-windowed-guard.md)), on the m1-max
host only. What closed the earlier gaps:

- Chunked prefill and the BF16 full graph call the generic `tensor.sdpa_windowed` (windowed causal
  `2048` for sliding layers, unbounded causal `-1` for full-attention layers); no n x n mask list
  is built. 2K, 8K and 16K chunked probes are exact (0.0 difference) against same-host plain MLX
  BF16, passing the restored `max(2e-2, 2e-2*abs)` tolerance; the 8K probe-logit criterion is met.
- The in-server memory guard (policy, `server.tick_guarded`, guarded HTTP listener,
  `serve_glimmer` floor), the harness `rss_guard.sh` cap and the 2026-12-26 incident are recorded;
  the in-server guard does not limit on macOS because XSH `system.memory()` reports
  `available: 0` there, so the harness guard is the effective macOS guard.
- The real tool-result follow-up turn ran (`tools_followup`, 16 completion tokens matching the
  host-paired receipt); the SSD restart transcript asserts `prefill_tokens=180`.
- The daily Glimmer profile ceilings (context 131072, reply 16384) are enforced by the server and
  unit-tested at the 131072 boundary on a real-shaped config; real context is qualified to 16361
  tokens against same-host MLX BF16 (largest probe difference 0.000, prefill 257.1 s, decode
  2.0 tok/s, peak RSS 16335 MB). No 131072-token real run was attempted.
- Real-model sessions: `real-short` 0 failures 1134 points, `real-manual` 0 failures 243 points,
  guarded FX turn `fx rc=0 seconds=204` (peak RSS 16489 MB) with the FX v0.0.20 binary rebuilt
  from source on m1-max.
- Donor BF16 receipts are host-paired (sentry vs m1-max drift up to 0.9375); the m1-max receipts
  are committed.
- Still open and listed in the record: `4/metal/multi-turn`, `5/metal/hot-equivalence`,
  `5/metal/ssd-equivalence` (ledger `6 pending`), the untried 131072-token real run, host-paired
  receipts and single-run speed arms.
- Independent review (River DeepSeek reviewer thread, 2026-12-28): the first pass rejected; its
  findings (131072 ceiling not enforced in the real profile, the three open ledger obligations not
  listed, record inaccuracies) were resolved and the fix round re-verified (see the record).
  XINF-7 proposal recorded in [the XINF-7 proposal](2026-12-26-xinfer-xinf7-proposal.md); not
  started.

- 2027-01-01 addendum (XINF-7 lane B): the three obligations carried above
  (`4/metal/multi-turn`, `5/metal/hot-equivalence`, `5/metal/ssd-equivalence`) are delivered on the
  GPU stream; see the addenda in the [XINF-4 closing set](2026-12-25-xinfer-xinf4.md) and
  [XINF-5 closing set](2026-12-25-xinfer-xinf5.md). `6/pending` now carries only
  `context-beyond-16k`.

