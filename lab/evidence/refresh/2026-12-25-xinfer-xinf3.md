# XINF-3 closing set · 2026-12-25 (registered)

Registered after the XINF-2 independent review approval and before opening
XINF-3. Follows [LAB-2](../../../docs/research/LAB-2-xinfer.md). No real
checkpoint load; synthetic Glimmer-in-miniature fixtures and the tiny
`mini-a`/`mini-b` configs from XINF-2. XSH owns tokenization policy, template
rendering, prefill and decode, caches, sampling, stop/reasoning parsing,
grammar primitives and cancellation. Native code gains no model-specific
operation; any tokenizer or grammar primitive would be generic. Python stays
offline tooling only.

## Scope

Stateful generation around the XINF-2 graph:

- Tiny synthetic tokenizer fixture shaped like the pinned metadata
  (byte-level BPE: vocab, merges, added special tokens, decoder) plus a
  tiny streaming detokenizer that strips the leading space of a generation
  segment, matching the donor parser's observations.
- Glimmer channel template policy: message headers
  `<|start|>role [to=recipient]<|message|>body<|eom|>`, generation prompt
  `<|start|>assistant`, system/user/assistant/tool rendering, ATEM
  `<atem:function_calls>` tool answer rendering, `enable_thinking` and
  `reasoning_effort` low/high, `preserve_thinking` for earlier turns. The
  real pinned `chat_template.jinja` parity stays a XINF-6 real qualification
  item; this milestone freezes a synthetic template policy fixture and
  golden renderings.
- KV caches: per-layer full KV cache for `full_attention` layers and
  rotating KV cache with `sliding_window` for `sliding_attention` layers,
  storing keys/values by layer as lazy tensors or host FP32 lists (XSH
  policy owns cache layout, eviction and position offsets).
- Generation loop: prefill (single or chunked), incremental decode, offset
  tracking, greedy and seeded sampling, stop handling (`<|eot|>`,
  `<|end_of_text|>`, `<|eom|>` continues, stop strings, max tokens,
  reasoning stop).
- Donor Muse Glimmer channel splitter in XSH: `<|start|>`, `<|message|>`,
  `<|eom|>`, `<|eot|>`, `<|end_of_text|>`; `to=self` reasoning wrapped in
  `<think>...</think>`; `to=user`/no-recipient text; other recipients
  suppressed from the stream and parsed into ATEM tool calls at finalize;
  96-char header flush; split across token boundaries; partial marker
  suffix retention.
- Grammar primitives: tiny deterministic JSON grammar state machine over the
  synthetic tokenizer, returning allowed-token masks at each prefix for a
  fixed schema; constrained greedy generation must match an independent
  oracle. A full xgrammar backend stays out of scope until a real profile
  requires it.
- Cancellation: mid-prefill and mid-decode cancellation leaves cached
  prefix state consistent; restart from the retained prefix equals fresh
  prefill of that prefix.

## Identity mapping

| Identity | Check | Proof |
| --- | --- | --- |
| `3/synthetic/tokenizer` | `stage3.xsh tokenizer` | synthetic BPE encode/decode exact against an independent Python oracle; added special tokens recognized; invalid ids rejected; streaming detokenizer boundary segments match the oracle |
| `3/synthetic/template` | `stage3.xsh template` | golden renderings for system/user/assistant/tool messages, tool definitions, headers/recipients, low/high effort, enable_thinking false, preserve_thinking earlier turns; malformed message lists reject with exact codes |
| `3/synthetic/thinking` | `stage3.xsh thinking` | channel splitter transcript: reasoning wrapped in `<think>` markers, text, tool suppression, partial markers split across token boundaries, 96-char header flush, finalize flush; exact donor golden |
| `3/synthetic/greedy` | `stage3.xsh greedy` | argmax token sequence from the tiny graph matches the scalar oracle sequence and stops on `<|eot|>`/`<|end_of_text|>`; `<|eom|>` continues |
| `3/synthetic/sampling` | `stage3.xsh sampling` | seeded PRNG draws with temperature/top-p/top-k reproduce the oracle sequence on fixed logits; extreme temperature 0 equals greedy; invalid sampling params reject |
| `3/synthetic/stops` | `stage3.xsh stops` | max-token, stop token, stop string, and reasoning-stop boundaries end generation with exact truncated text and reason; stop string split across tokens is found |
| `3/synthetic/grammar` | `stage3.xsh grammar` | JSON grammar schema object/array/string/number/bool/null allowed-token masks equal the independent oracle; constrained greedy produces schema-valid output and never picks a disallowed token |
| `3/synthetic/prefill` | `stage3.xsh prefill` | chunked prefill over split chunks (including a 1-token and uneven chunk) yields logits and caches identical to one-shot prefill |
| `3/synthetic/chunking` | `stage3.xsh chunking` | cache position offsets advance per chunk and token; a re-processed chunk fills only its positions |
| `3/synthetic/decode` | `stage3.xsh decode` | teacher-forced single-token decode logits equal the corresponding prefill position logits; cache lengths and offsets exact |
| `3/synthetic/offsets` | `stage3.xsh offsets` | absolute positions across sliding/full layers track cache offsets; RoPE offset at decode matches prefill position |
| `3/synthetic/wraparound` | `stage3.xsh wraparound` | rotating sliding cache wrapping past `sliding_window` keeps at most window entries and its output equals prefill of the last window tokens; full layers keep all entries |
| `3/synthetic/cancel-restart` | `stage3.xsh cancel-restart` | cancellation before/during contrast: state before cancellation remains; restart from the prefix equals fresh prefill+decode |
| `3/metal/cached-equivalence` | manual Metal run | GPU decode with caches equals full GPU prefill for the same token sequence (logits within registered tolerance) |
| `3/metal/batched-equivalence` | manual Metal run | two lanes decoded in a batch on GPU equal sequential decode per lane |

## Pre-registered tolerances

- Tokenizer ids, template bytes, parser transcript, grammar masks, offsets,
  cache lengths, stop reasons: exact.
- Logits and read-back activations: CPU uses `max(2e-5, 2e-5*abs)` for
  synthetic tiny fixtures, Metal uses `max(5e-2, 2e-2*abs)` against the same
  scalar/CPU reference (the finalized XINF-2 Metal tolerance).
- Sampling: the PRNG algorithm and seed are fixed in the fixture and the
  independent oracle; sequence must match exactly.
- Grammar: valid token sets and resulting strings exact; generated text must
  parse under the grammar and equal the oracle token sequence.

## Planned mechanics

- `xinfer/generation.xsh` (XSH library: tokenizer, template, channel parser,
  caches, sampling loop, grammar, cancellation) and `xinfer/tokenizer.xsh`.
- Synthetic fixtures and offline oracle in `xinfer/reference/tokenizer.py`
  and `stage3_oracle.py`.
- Trusted `xinfer/native/stage3.xsh` and `stage3.sh`; CPU identity gates run
  in the macOS sandbox; manual `stage3_metal` covers the two Metal identities.
- No real checkpoint, prompt, generated token or timing claim.

## Frozen policy details (registered before implementation)

These concrete rules were fixed in the registered closing set before the
implementation commit; both the XSH library and the independent Python oracle
in `stage3_oracle.py` implement them separately.

- **Tokenizer fixtures.** `tok-gen` has exactly 48 tokens (ids 0..47) sized to
  the mini-a vocab: 35 base characters (lowercase letters `a c e f g k l m n o
  r s t u`, digits, `{ } [ ] " : , . - =` and space), 8 corpus BPE merges and
  the five added specials `<|start|>` (43), `<|message|>` (44), `<|eom|>` (45),
  `<|eot|>` (46), `<|end_of_text|>` (47). `tok-full` has a wider alphabet with
  64 merges. Encoding finds the leftmost special occurrence (longest on a
  tie), then BPE-encodes the text before it; a character outside the vocab
  is `tokenizer-char`. The streaming detokenizer strips one leading ASCII
  space from the first segment only.
- **Template.** Headers are `<|start|>ROLE[ to=RECIPIENT]<|message|>`.
  System (index 0 only) body is content, then `\n\n<atem:function_definitions>`
  with one `\n<atem:function name="N">DESC<atem:parameters>PARAMS</atem:parameters></atem:function>`
  per tool and `\n</atem:function_definitions>`, then when thinking is enabled
  `\n\n# Reasoning\nEffort: low. Think briefly in the to=self channel.` or
  `Effort: high. Think carefully in the to=self channel.`. Assistant reasoning
  renders as `<|start|>assistant to=self<|message|>REASONING<|eom|>` when
  thinking is enabled and (`preserve_thinking` or it is the last message);
  content renders with the message recipient; each tool call renders as
  `<atem:invoke name="N">` with ordered `<atem:parameter name="K">V</atem:parameter>`
  and `</atem:invoke>` on the `assistant to=N` channel. Tool results render as
  `<|start|>tool[ to=RECIPIENT]<|message|>CONTENT<|eom|>`; the default
  recipient is `assistant`. The generation prompt is `<|start|>assistant`
  with thinking enabled and `<|start|>assistant<|message|>` with it disabled.
  Rejections: `template-role`, `template-system-order`,
  `template-empty-user`, `template-empty-assistant`, `template-empty-tool`,
  `template-recipient`, `template-tool-call`, `template-effort`.
- **Channels.** The donor splitter: earliest marker wins (`<|start|>`,
  `<|message|>`, `<|eom|>`, `<|eot|>`, `<|end_of_text|>`), a partial marker
  suffix of up to 14 bytes is retained, recipient is parsed as a word-boundary
  `to=...` before `<|message|>` (`self` opens thinking with `<think>`, `user`
  or none closes thinking and selects text, anything else selects suppressed
  tool), an unclassified header longer than 96 characters flushes as text, and
  finish flushes the buffer and unclassified header and closes an open
  `<think>`.
- **KV cache.** Per layer keys/values hold `[length, kv_heads, head_dim]`:
  full layers keep all positions, sliding layers keep the last
  `sliding_window` positions. Attention within a chunk uses the untruncated
  keys of the chunk plus cache, masked causally and by window for the absolute
  positions; the stored cache is then truncated. RoPE positions start at the
  cache offset. Rejections: `token-empty`, `cache-layers`, `cache-shape`,
  `context-length`, `token-range`.
- **Sampling.** `xorshift64` on a nonzero 64-bit word state
  (`x ^= x<<13; x ^= x>>7; x ^= x<<17`), one draw per sampled token; `u =
  (state >> 11) as float * 2^-53`. Temperature 0 is greedy argmax (lowest
  index on ties) without a draw. Otherwise scale by `1/temperature`, stable
  sort by descending value then index, keep top `k` when `top_k > 0`, softmax
  over the kept set, nucleus keep the smallest prefix with cumulative
  probability `>= top_p` (all when `top_p >= 1`), renormalize, pick the first
  cumulative probability `> u`. Rejections: `sampling-temperature`,
  `sampling-top-k`, `sampling-top-p`, `sampling-seed`, `sampling-logits`.
- **Generation loop.** Options validate `options-max-tokens`, `options-chunk`,
  `options-cancel`, `sampling-seed`; an empty prompt is `prompt-empty`.
  Prompt tokens are prefilled in chunks of `chunk` (0 = one shot); after each
  chunk `chunks_done` increments and `cancel_chunk >= 0` cancels before the
  next chunk. The decode loop checks `cancel_after` (committed token count)
  and `max_tokens` before each token, consumes `teacher` tokens in order
  instead of sampling while available, stops on a `stop_tokens` member with
  reason `stop-token` without decoding it, otherwise decodes the token through
  the cache, detokenizes it and feeds the channel splitter. Stop strings are
  searched in the visible stream; the earliest occurrence (longest on a tie)
  truncates the text and stops with `stop-string` (the decoding token is still
  counted); otherwise a suffix that is a prefix of any stop string is retained
  as pending. `stop_reasoning` stops at the first thinking-close transition
  with `reasoning-stop`. At the end of non-cancelled generation the splitter
  is finished and its flush is appended; cancellations return the unflushed
  pending text and keep the splitter state for `resume`.
- **Grammar.** Compact JSON (no whitespace) object with keys in any order,
  each of `name` (string of 1..4 `[a-z]`), `score` (number
  `-?[0-9]{1,2}(\.[0-9]{1,2})?`), `count` (`-?[0-9]{1,3}`), `ok`
  (`true|false`), `note` (`null`), `tags` (array of 0..2 strings of 1..4
  `[a-z]`), all keys required and no duplicates. Allowed tokens are those
  whose text keeps the prefix extendable; EOS is allowed only when complete.
  Constrained greedy masks disallowed logits to `-1e30` and runs argmax until
  EOS or `max_steps`.
- **Batch.** `decode_batch` decodes one token per lane cache in a single call;
  each lane's result must equal an independent sequential decode.
- Independent review corrections after XINF-3 registration (append-only):
  sampling top-p keeps every candidate when `top_p == 1.0` (the first
  implementation stopped after the first candidate in both the XSH library and
  the oracle); stop fixtures use header-prefix teacher tokens and a token
  budget larger than the stream so `stop-string` (split across two and across
  three single-character tokens), `reasoning-stop`, `<|eom|>` continuation and
  `<|end_of_text|>` boundaries are reached, and each case asserts its expected
  reason and text; greedy covers the argmax sequence within `max_tokens`, with
  EOS and `<|eom|>` boundaries checked by the stops identities; the Python
  channel splitter retries after an empty `to=` value and a thinking fixture
  covers `to= to=self`; chunking emits cache tensors at every boundary against
  the scalar prefix cache, prefill compares chunked and one-shot caches and a
  `glimmer.forward` one-shot logits cross-check, and wraparound compares final
  logits as well as cache contents; the Metal batch identity compares batch
  lanes against full one-shot GPU prefill per lane; frozen rejection codes for
  cache shape/layers, context length, token range, batch length and grammar
  steps have fixture checks; the oracle asserts `ReferenceModel` matches
  `glimmer.py forward` bit-exactly; unused template `system_seen` state was
  removed.
