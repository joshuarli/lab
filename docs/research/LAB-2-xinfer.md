# LAB-2: xinfer — Glimmer inference in XSH

Status: accepted
Priority: P2 (proposed; existing active commitments retain their sequence)
Effort: L
Owner: lab. No separate repository or fleet promotion yet.

## Summary

Build a reference-driven hillclimb in this repository, under `xinfer/`, toward a Python-free, in-process, text-only Muse Glimmer 1.5 inference engine authored in XSH. The initial target is Apple Silicon macOS/Metal, not CUDA or Linux GPU support. This is a forcing function for XSH numerical systems programming, not an oMLX clone. The owner approved planning this campaign on 2026-12-25; that is not permission to merge experimental language changes, spend new metered credits, or run unrestricted host agents.

Question: can XSH own actual model computation graphs, request scheduling, state and serving while a small native bridge owns only tensor/GPU mechanisms, with nearly all development performed without loading the real checkpoint?

## Motivation

The pinned oMLX runtime combines a large Python orchestration surface with native MLX and custom Metal kernels. Its text-only Glimmer loader constructs the language model without vision. The vendored model includes centered RMSNorm (FP32 scale before cast), Q/K normalization and scaling, selective RoPE, gated attention, mixed sliding/full attention, rotating caches, SwiGLU and softcapped logits. These are precise donor semantics, not generic transformer pseudocode. A Rust/C++ inference engine with an XSH CLI would not answer the research question.

The [December 22 Glimmer receipt](../../lab/evidence/refresh/2026-12-22-glimmer.md) proves text/tool round trips and 66,281-token retrieval, not 128K or sustained multi-lane qualification. Weights and oMLX installation are parked/removed. Do not restore them for routine development. Keep historical evidence unchanged; no Qwen4, Neutrino, alternative checkpoint, model tournament or speculative model research in this campaign.

## Design

### Pins and first source study

- Lab starting commit [24417b8df9dd](https://github.com/joshuarli/lab/tree/24417b8df9dde82c54663a267881f77e938ea652); [pins](../../lab/config/pins.json), [runtime lock](../../omlx.lock), existing lab probes/gates and contained guest policy.
- oMLX 0.8.8 [5a4b22628d5b209bab020c29ee951bf2add16c44](https://github.com/laputa-systems/omlx/tree/5a4b22628d5b209bab020c29ee951bf2add16c44); MLX 0.32.5; mlx-lm [0d4d3d04f8ab7ce4a51e7209e8615755a48ba94d](https://github.com/ml-explore/mlx-lm/tree/0d4d3d04f8ab7ce4a51e7209e8615755a48ba94d); mlx-vlm [36494b42c7676081aa3c14878b3175b90c2fedf4](https://github.com/Neywa-Labs/mlx-vlm/tree/36494b42c7676081aa3c14878b3175b90c2fedf4).
- Inspect [text loader](https://github.com/laputa-systems/omlx/blob/5a4b22628d5b209bab020c29ee951bf2add16c44/omlx/patches/muse_glimmer_loading.py), [vendored language implementation](https://github.com/laputa-systems/omlx/blob/5a4b22628d5b209bab020c29ee951bf2add16c44/omlx/patches/mlx_vlm_muse_glimmer_compat/vendor/mlx_vlm/models/muse_glimmer/language.py), actual quantization/patch registration, adapters, scheduler, cache and their tests. Follow imports and determine the effective patched path, not just the unpatched class.
- Sole production checkpoint: mlx-community/Muse-Glimmer-1.5-30B-oQ4e @ a1db109ecb5c61a0d95db69aa093311d5c7a0165. Fetch only small config/tokenizer/index/template metadata initially. Pin file digests and actual quantization layout before freezing cases. No remote model code. Assistant weights and MTP/DFlash remain off/out of scope.
- Candidate native interface: [mlx-c](https://github.com/ml-explore/mlx-c) (inspected candidate 3a6834635226a4c3d72135ade8a5cbc8fd2cfd76). Resolve and pin a revision compatible with MLX 0.32.5; HEAD compatibility is not established. Prefer MLX CPU for cheap native differential checks where supported; use independent scalar reference for operations unavailable on CPU, and focused Metal tests for GPU-only operations.
- XSH inspected [8f648bcc3551b26326f8e20861a6cd7dae66917b](https://github.com/laputa-systems/xsh/tree/8f648bcc3551b26326f8e20861a6cd7dae66917b). Resolve matched runnable XSH/xsht release and exact source revision locally; inspect actual API before proposing extensions. Pin [usr hillclimb skill](https://github.com/joshuarli/usr/blob/master/dotfiles/base/.agents/skills/hillclimb/SKILL.md) at execution, plus reference-parity, hillclimb-preflight, orchestrate and test-pyramid. Reuse those protocols, not an invented generic CLI.
- Record donor licenses and provenance per imported code/kernel. Python is permitted for offline oracle generation and reference tooling only, never candidate execution.

### Architecture and admitted scope

XSH owns model graph/forward pass, config and checkpoint mapping, tokenization policy and chat rendering, sampling, KV cache semantics, batching/admission, prefix/SSD cache policy, request lifecycle, cancellation, SSE and typed OpenAI chat/tool/usage/error contracts. Native code may own generic tensor allocation/lifetime, operations, execution/streams, Metal kernels and minimal unavoidable tokenizer/grammar primitives. Expose native mechanisms, not a whole-model forward or inference RPC. Reuse pinned tokenizer/grammar libraries behind narrow interfaces if needed rather than reimplement them as a prerequisite. No Python subprocess, HTTP inference fallback, native model-specific control flow or silently unsupported path.

Prefer MLX/MLX-C and existing kernels initially. Use typed resource handles with checked lifetimes and explicit evaluation/synchronization, no implicit host copies or per-op processes. Keep tensor/backend-specific implementation isolated from portable XSH policy. Start with a lab-local extension if XSH supports it; otherwise file minimal demonstrated XSH proposals in the owning repo under the studies policy. Do not design a general FFI, tensor language, compiler or new GPU runtime in advance. A temporary adapter cannot earn native XSH parity if it performs model logic. No production dependency on a fake backend. Linux CPU tests are development aids, not a new production backend.

Freeze the daily Glimmer profile: text-only, 131,072 context ceiling, 16,384 reply ceiling, low/high reasoning effort, template/think preservation, temperature 1/top-p .95/top-k 20 defaults, four slots with bounded queues, hot and SSD prefix cache, memory guard, streaming multi-turn tool calls, structured output where required by the pinned oracle/consumer. Match model discovery, errors, cancellation and usage as exercised by FX/guest callers. Qualify 4GB hot/32GB SSD configuration and 48GB guard only where supported by safe hardware; ceilings are not proof of attainable concurrent context.

Explicit exclusions: other models/quantizations, vision/audio, embedding/reranking, web/admin UI, document conversion, cluster/distributed, CUDA, training, model downloading service, speculative decoding, upstream refresh and broad MLX replacement. Preserve accepted oMLX and existing lab routes. The charter's bespoke-engine exclusion is lifted only for this named experimental campaign. Any later scope expansion is a reviewed epoch, not a denominator edit.

### Fast iteration is the design, not an optimization phase

**Default: zero full-checkpoint loads, zero generated tokens from the real model, zero local-model coding-agent calls.** Use qualified hosted authors/ordinary deterministic development within existing containment and allowances. No new paid route. Development machines need no large weights. Full inference is a scarce qualification resource, not the feedback loop.

| Tier | Proof | Proposed edit-loop budget (not a performance gate) |
| --- | --- | --- |
| T0 | xsht check/test, pure XSH state machines, config and binary codecs, model metadata, replay, API transcripts, malformed inputs | aim seconds, focused <= 30s |
| T1 | independent seeded small Glimmer fixtures, scalar/MLX CPU reference, tiny end-to-end prefill/decode, exact logical cache/scheduler transitions, replay/fuzz | aim <= 60s per affected unit |
| T2 | isolated native tensor/Metal microcases with synthetic inputs, actual quant kernels and shape/dtype/lifetime proof, short reduced Glimmer graph | aim <= 3 min; serialize GPU only when CPU proof cannot decide |
| T3 | one real pinned checkpoint on Metal, short teacher-forced/logit and stream qualification, cold/warm cache and lifecycle | opt-in milestone; <= 10 min of live probes excluding setup |
| T4 | final full-profile real checkpoint qualification: long context, mixed lanes, SSD restart, memory and FX integration | manual only; pre-register <= 20 min per scenario and stop conditions |

Times are test selection budgets, not throughput targets or reasons to reject a correct patch. Record incidental timings only until all admitted functionality is independently qualified. Do not run T3/T4 for a routine commit or to get a new fixture that T0–T2 can supply. T2 must exercise the same model path (not special test behavior).

Build a **Glimmer-in-miniature** oracle, not another model: seeded reduced width/layers/vocabulary/sequence lengths with both full and sliding attention, valid head ratios, norm/RoPE/gate/softcap behaviors, representative oQ4e packing/groups and matching tensor names/config; use multiple valid shapes and edge cases. Tiny dimensions must not silently avoid required alignment/group constraints; include isolated production-shaped operators without full model weights. Generate valid synthetic safetensors and tokenizer fixtures independently; keep exact pinned real metadata fixtures for architecture/weight mapping. Never use model output plausibility as a correctness oracle. Compare per-layer intermediates, logits, cache state and token IDs; exact integers/state and preregistered dtype/operation-specific numerical tolerances, non-finite rejection, argmax only where reference margin exceeds tolerance. Seed sampling or inject identical draws; compare algorithm/distribution and deterministic greedy cases, not unrelated PRNG streams. Compare one-shot vs chunked prefill, cached vs uncached, rotating wraparound, position offsets, batching vs serial and cancel/restart. Use metamorphic tests to avoid a shared implementation bug.

Record/replay request arrivals, token/logit chunks, clock, memory pressure and disk failures with a deterministic scripted tensor/model test double. Use fake state only for scheduler/cache/API policy; label those cases as such. Never credit replay alone as real-model or native Metal proof. Reuse existing FX guest schemas, c2 needle generator, gate.py, serve_probe.py, c2_probe.py and memory/ownership guards where applicable. Use fixtures of tool/reasoning delimiters split at every streaming boundary, malformed JSON, disconnects, restart, cache invalidation, corruption, concurrent request isolation, capacity exhaustion. Independently generate oracle receipts before candidate implementation, freeze hashes and keep sealed fresh seeds/requests with the reviewer. Do not commit full weights, user prompts or huge tensor dumps. Store tiny auditable generated fixtures or deterministic recipes; optionally content-address larger offline artifacts with manifest and reproduction. Capture a compact real-logit/reference transcript once at a milestone and reuse only for the exact matching checkpoint, oracle, dtype and input; no need to regenerate per candidate. Keep teacher-forced comparisons bounded to selected token positions rather than generating long reasoning traces. Real inference counters (loads, prompt/generated tokens, minutes, stops) are part of each receipt.

### Hillclimb sequence

Use the [case ledger](../../xinfer/cases.txt) and [worker loop](../../xinfer/README.md). Each stage closes over all its listed identities and the exits below. The ledger fixes required behavior groups. Freeze concrete vectors, failure classes and tolerances before opening each later stage. Add newly found gaps by reviewed epoch and preserve prior identities. Never shrink a closing set to pass. Separate fixture, replay and native proof. The XINF-0 fixture and native CPU gates run separately. Later judges must distinguish unsupported, incorrect, blocked, delegated, untested, excluded and reference failure. Keep Metal and real qualification separate from default checks.

Proposed checkpoints apply until Joshua changes them. Match a documented donor refusal exactly. On crashes, contradictory results or undocumented refusal, freeze the reproducer as reference failure and stop that unit for owner resolution. At each stage a fresh reviewer checks the integrated diff and representations against the reference, including sealed cases. Fix review defects first. Draft the next closing set and stop for owner approval. No product optimization until all required profiles pass natively with no missing proof, fallback or correctness debt.

| ID | Work and functional exit |
| --- | --- |
| XINF-0 | Resolve exact pins, donor-path and dependency inventory, ownership boundary, frozen admitted cases and oracle/evaluator preflight. Independently demonstrate a tiny tensor operation from XSH without Python or model-specific native code; if unavailable, file minimal language blocker. Negative controls pass. |
| XINF-1 | Generic native tensor substrate; typed ownership, shape/dtype/error contracts, lazy eval, stream and lifetime tests, safetensors validation and quantized operators. Synthetic operation and native Metal microproofs, no checkpoint. |
| XINF-2 | Real Glimmer graph in XSH: embeddings, norms, Q/K scaling, selective RoPE, gated mixed attention, SwiGLU, residuals, final logits and checkpoint mapping. Tiny Glimmer layer/intermediate/logit differential and sealed shapes. No alternate model. |
| XINF-3 | Stateful generation: tokenization/template, prefill/decode, mixed/rotating caches, sampling, stop/reasoning parser, grammar primitives, cancellation. Tiny end-to-end and property tests. Optional T3 short checkpoint proof only if unresolved architecture/quantization ambiguity or at XINF-3 exit; batch questions into one session. |
| XINF-4 | Request state machine, bounded queue, admission, continuous batching, fairness/no starvation, streaming and FX contract; deterministic fake time/logits and then tiny native model. No real inference needed for protocol churn. |
| XINF-5 | Prefix reuse, persistent SSD cache, model identity/version invalidation, restart, bounded memory, corruption recovery and stats. Replay/fault injection plus tiny native equivalence. [blocks.xsh](../../xinfer/policy/blocks.xsh) already holds the block sharing and reference count decisions, checked against the donor under its [contract](../../xinfer/policy/CONTRACT.md). |
| XINF-6 | Functional native qualification. Restore exact Glimmer only if required and authorized within current local rules; one oracle/candidate server at a time, isolated homes/cache namespaces, cold/warm short prompts, real logits/greedy and tool round trip, then relevant long/mixed/cache restart scenarios. Run fresh sealed cases, verify all admitted profiles and independent review. Missing hardware or pressure stops mean blocked, not passed. No performance gate until this closes. |
| XINF-7 | After 100% admitted native functional correctness and owner review, freeze baseline, separately propose throughput/TTFT/memory/size optimization. No tuning, speculative decoding or architecture expansion earlier. Source of ideas, read only: [Blood](https://github.com/ricfulop/MIT-CBA-Glimmer15-Blood/tree/9b5b45ac594dc9455c0f19ea0555b62ea9a986d9), a direct Metal engine for Glimmer (Apache 2.0, one commit, speeds reported by its author on 2-bit weights). Do not run its shipped binary. |
| XINF-8 | Only after evidence and owner decision, consider lab/FX opt-in use, packaging through buildlib and reusable XSH interfaces; no default switch or separate repo implied. |

Critical path XINF-0 -> native boundary -> graph -> stateful generation -> integrated server -> final proof. After interface contracts freeze, independent CPU lanes: A oracle/fixtures and evaluator (protected from implementers); B tensor/graph; C tokenizer/stream protocol; D cache/scheduler policy. Split only disjoint claimed paths. Coordinator prioritizes regressions/shared blockers, then most unlocked cases; cheap approved workers first, stronger reviewer for numerical/effect/FFI errors. Use isolated worktrees, existing usr claims/admission and lab containment. Each worker has case IDs, exact pins, owned paths, commands, budget and stop condition. Workers cannot change evaluator, pins, expected outputs or another lane's files. Recompute ratchet on integrated candidate, retain exact case identity and no accepted-case losses. Full cheap sweep on shared interface changes or ten landings. Stop after two nonprogress attempts for diagnosis, park after third with minimal reproduction. Never use local inference as the agent author loop.

### Must hold / budget / decision

- Before first experiment commit the design/decision rule in lab/evidence/refresh/; use the existing studies protocol for any XSH language/API proposal. Register fixture inputs, digests, tolerances, oracle failures and sealed split; record deviations append-only.
- Initial source/preflight screen: at most one bounded work session (proposed 2 elapsed hours of CPU preparation), no real model download or calls, no metered API spending. If native boundary blocked, return evidence and minimal RFC rather than grow native inference logic. Subsequent units use the smallest gate; stop for explicit approval if additional paid credits, broad host permissions or hardware are required.
- Any actual host GPU test is reviewed trusted harness code, not generated eval code. No tools-bearing host agent. Follow current lab rules, AC/headroom preflight, isolated roots and listener identity; one GPU job at a time; stop at pressure >1 or four successive swapout increases (existing Glimmer guard). Keep sessions/caches and other listeners untouched. No unattended long jobs. No GPU/weights in default CI.
- Falsification: inability to express the real graph through a bounded generic native interface, reproducible mismatch on independent Glimmer fixtures/real qualification, or unavoidable uncontained execution. Refine only with a concrete smallest blocker and evidence; no silent native fallback. Adopt for continued experimental development only if tiny graph and stateful path execute without Python with independent proof. Full adoption requires 100% required case identities across all profiles, no unresolved correctness debt or missing native evidence, independent review and owner decision. Collect baseline timing incidentally; complete first, optimize later.
- Deliverables: xinfer source and thin native bridge, pinned donor manifest/attribution, case ledger, reproducible offline fixture generator/evaluator, negative controls, per-unit receipts, real qualification evidence and minimal upstream RFCs where needed. Keep roadmap status authoritative; no duplicate task list.

## Alternatives considered

Wrap oMLX over HTTP: useful control but fails the XSH model-computation goal. Translate all oMLX: brings irrelevant compatibility/administration baggage. Start with direct Metal runtime: confounds language feasibility with kernel correctness. Test using another small model: fails to cover Glimmer-specific semantics. Repeated real Glimmer generation: slow, expensive in host time and poor at localizing errors. Reduced Glimmer with independent oracles plus sparse real qualification separates these risks.

## Native boundary proposal

The [probe](../../lab/evidence/refresh/2026-12-25-xinfer.md) found no public tensor module or lab-local native import at XSH 5490e600. Joshua subsequently authorized the [isolated implementation](../../xinfer/README.md#native-cpu-gate). The lab applies a patch to a disposable copy of XSH ba7e3f2c. The installed release and ordinary worker judge remain unchanged.

Minimal study request for the XSH owner under [studies](../studies.md). Compare the current pure list fixture with one opt-in, statically linked experimental tensor module. No general FFI. Create two owned FP32 vectors from explicit shape and values on MLX CPU, add equal shapes lazily, explicitly evaluate and read back. The smallest witness is [1, 2] plus [3, -2] giving [4, 0]. The result must remain valid after releasing the inputs. Reject shape mismatch, wrong element count and use after close including through aliases. No implicit device selection, materialization, Python or model operations. Require the checker and runtime to agree on the opaque handle and errors. Disprove this approach if it needs model-specific builtins, unchecked pointers or host execution of generated programs.

Run `make xinfer-native-check` for the link and lifetime witnesses. The build pins MLX-C 3a6834635226a4c3d72135ade8a5cbc8fd2cfd76 and MLX 0.32.5. Keep general dispatch and XINF-1 behind independent review and the owner checkpoint. No upstream language change is authorized here.

## Open questions

Review of tensor ownership beyond the single-thread CPU witness, actual quantized CPU/Metal dispatch and rounding, tokenizer and grammar obligations of FX, qualification headroom and restored weights remain open. See the [source inventory](../../lab/evidence/refresh/2026-12-25-xinfer.md). No inference has run in preflight.

## Decision

Pending. Record adopt/refine/defer/reject/inconclusive, exact evidence, limitations, downstream owner and reopening conditions.

## Xinfer handoff (2026-12-28)

Wind-down record after XINF-6 closed. Xinfer runs on the m1-max host only; the shared
sentry host holds no Xinfer builds or runs.

- **Main SHA at handoff:** lab master includes `fee257c8` (XINF-6 record alignment; on top
  of `84de57fe` ceilings, `c060614f` close-out evidence, `ca767e51` unbounded causal
  window, `912fe2f2` guarded-run env).
- **Shipped:** XINF-0 through XINF-6 closed. The close-out record is
  [2026-12-28-xinfer-windowed-guard.md](../../../lab/evidence/refresh/2026-12-28-xinfer-windowed-guard.md)
  with its raw transcripts, receipts, probe/speed files and logs next to it; the
  [XINF-6 closing set](../../../lab/evidence/refresh/2026-12-25-xinfer-xinf6.md) has the
  append-only close-out. Delivered in the close-out: generic `tensor.sdpa_windowed`
  (windowed causal 2048 / unbounded `-1`, no mask tensors) on the BF16 graph and chunked
  prefill; in-server memory guard plus harness `rss_guard.sh`; real tool-result follow-up
  turn (`tools_followup`); SSD pending-token assertion (`prefill_tokens=180`); daily
  profile ceilings (context 131072, reply 16384) enforced in the server and unit-tested;
  2K/8K/16K chunked probes exact against same-host MLX BF16; 16K real-context arm
  (16361 tokens); real-short/real-manual/FX re-run guarded on m1-max. Independent review
  (River DeepSeek thread, 2026-12-28) rejected the first pass and approved the fix round.
- **In-flight:** none. Nothing is running; no open Xinfer tickets.
- **Owner-gated / remaining gaps** (listed in the record): no 131072-token real-model run
  (ceilings enforced and unit-tested only); original ledger obligations
  `4/metal/multi-turn`, `5/metal/hot-equivalence`, `5/metal/ssd-equivalence` still open
  (`6 pending` in `xinfer/cases.txt`); donor BF16 receipts are host-paired (sentry vs
  m1-max drift up to 0.9375); the in-server guard does not limit on macOS (XSH
  `system.memory()` reports `available: 0`; the harness `rss_guard.sh` is the effective
  guard); direct `generation.generate`/`forward_cached` stay bounded by the model config;
  profile sampling defaults still caller-set; single-run speed arms.
- **Next step:** XINF-7 is proposed in
  [2026-12-26-xinfer-xinf7-proposal.md](../../../lab/evidence/refresh/2026-12-26-xinfer-xinf7-proposal.md)
  (optimize generic XSH runtime overhead first; weight-free reduced benchmarks; no
  model-specific logic in Rust; no MLX kernel replacement without measured evidence; match
  plain MLX BF16 first) and is not started; it starts on the owner's word. A follow-up
  for the XSH owner: adopt `tensor.sdpa_windowed` (and `tensor.rope`, `tensor.sdpa`)
  upstream from `xinfer/native/xsh.patch` / `tensor.rs` with the tensor.sdpa test vectors
  (XSH captain b559b4e3 asked for the diff; not sent).
- **How to resume:** work on m1-max only. The wind-down reclaimed the m1-max scratch
  (`~/repos/lab/.work/tmp/x6`, `~/repos/lab/.work/tmp/xinfer-native`), so rebuild there:
  `make xinfer-native-setup && make xinfer-native-build`; the pinned checkpoint is
  `mlx-community/Muse-Glimmer-1.5-30B-oQ4e` @ `a1db109ecb5c61a0d95db69aa093311d5c7a0165`
  into `.work/tmp/x6/model` (13 files, verified by `xinfer/native/glimmer_pin_verify.py`),
  metadata via `xinfer/native/glimmer_metadata_fetch.py .work/tmp/x6/hf`, the oracle venv
  with `sh xinfer/native/oracle_venv.sh` (Homebrew python3 3.15, mlx 0.32.5,
  transformers 5.25.1, pinned mlx-lm/mlx-vlm, vendored oMLX mlx_vlm files; this is the
  external MLX reference arm only, not needed by the xinfer engine or its checks), and the
  FX v0.0.20 binary from the `fx` repo tag `v0.0.20` with zig
  0.17.1 at `~/repos/fx-0020/zig-out/bin/fx` (the M5-built release binary SIGILLs on M1
  Max). Host-paired receipts regenerate with
  `xinfer/native/glimmer_real_reference.py receipts` on m1-max (the sentry receipts drift
  up to 0.9375). Runners: `make xinfer-native-check`, `sh xinfer/native/real_short.sh gpu`,
  `real_manual.sh gpu`, `real_fx.sh gpu`, `real_speed.sh {xinfer|bf16}`; set
  `XINFER_GLIMMER_RECEIPTS`/`XINFER_GLIMMER_SEALED_RECEIPTS` to the m1-max receipts and
  `FX_BIN` for the rebuilt FX. Guarded runs need `/usr/bin/env DYLD_LIBRARY_PATH=...`
  because the m1-max shell drops `DYLD_*`; background jobs start through a detached
  launcher (setsid/Popen) since the ssh shell kills plain background jobs.

## XINF-7 progress (2027-01-01)

XINF-7 is authorized and xinfer is the primary engineering investment; the trimmed lane scope,
criteria and targets are in the [XINF-7 plan](../../../lab/evidence/refresh/2027-01-01-xinfer-xinf7-plan.md).
Lane B progress on this date: the XSH pin moved from `ba7e3f2c` (2026-12-25) to
`release-252324ac82cfd54fd9cb2679bb10d8d9f5088dab` (2027-01-01) with `xsh.patch` rebased by a
three-way merge onto the new tree (the new `SharedMap`/`Map` variants, `TypeTag::Tensor` arms,
`xsht` surface arm, and `tensor.rs` accepting the new `LoweredValue::DenseList`), and
`make xinfer-native-check` is green on sentry with the new pin (65 passed checks; glimmer-bf16,
tensor-sdpa 536 values, memory-guard policy=9, ceiling 21 checks all zero failures). The three
Metal equivalence obligations are delivered on the GPU stream: `4/metal/multi-turn`
(`stage4.sh gpu`), `5/metal/hot-equivalence` and `5/metal/ssd-equivalence` (`stage5.sh gpu`) —
see the addenda in the XINF-4, XINF-5 and XINF-6 closing sets; `xinfer/cases.txt` `6 pending`
now carries only `context-beyond-16k`. Still open in lane B: the real 128K-context run on
m1-max and the decode-bottleneck profile/fix (2.0 vs plain MLX BF16 14.6 tok/s at 16K).

### 2027-01-01 — 128K real context qualified; memory incident and fixes

Real context is qualified to 129161 tokens on sentry against same-host plain MLX BF16
(prompt, argmax, 32/32 greedy tokens equal, largest probe-logit difference 0.000 within
`max(2e-2, 2e-2*abs)`; xinfer prefill 402.9 vs MLX 449.3 tok/s, decode 6.39 vs 19.7 tok/s, peak
footprint 22528 MB). The first 128K attempt exhausted the host (55 GB footprint with 80 MB ps
RSS); the causes were MLX's unbounded free-buffer cache on growing KV concatenations and XSH
releasing capability handles only at scope exit, so every earlier chunk's KV arrays stayed
alive. Fixed in `161d3bc6` (`mlx_set_cache_limit(2 GiB)` in `tensor.rs` `init_mlx`;
`generation.cache_close` at every cache replacement site; `rss_guard.sh` samples `footprint -p`
`phys_footprint`). Details and numbers: [the XINF-7 plan](../../../lab/evidence/refresh/2027-01-01-xinfer-xinf7-plan.md).

