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
