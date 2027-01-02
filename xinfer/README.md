# Continue xinfer

Start at [roadmap status](../docs/roadmap.md#status). Run these from the
checkout root. The coordinator owns the checkout and commands. Workers
receive one generated brief each.

```sh
make xinfer-status
make xinfer-next
make xinfer-preflight
make xinfer-check
```

The first two need only Git and a `python3` 3.11 or newer (the scripts use `enum.StrEnum`
and `match`; the Homebrew `python3` is 3.15 on sentry and m1-max, while macOS
`/usr/bin/python3` is 3.9, so keep `/opt/homebrew/bin` first on `PATH`). Nothing in
xinfer requires the 3.11 interpreter itself; `python3.11` is only oMLX's own venv
requirement (oMLX 0.8.8 declares `requires-python >=3.11,<3.14`). Status lists **recorded**
module identities and open obligations. Check replays every accepted module.
Preflight runs the evaluator controls, including a real timeout. All execution
is CPU-only, with no model, network, GPU, guest author or automatic downloads.
The checker and runtime run in Docker. This is a judge for individual modules.
It grants no permission to launch agents on the host.

## Prepare once on the coordinator

Use the lab's local Linux arm64 Docker context. If the pair or image is
missing, run the following explicit setup from the primary checkout with
`.work/` excluded via `.git/info/exclude`. It fetches only XSH release
5490e600653dcc7ff29de5d278e29ed51073e8ac and the pinned Alpine image.
Linked worktrees use the same pair. The judge checks both SHA-256 values
before copying either into a run and disables image pulls.

```sh
set -eu
mkdir -p .work/tmp/xinfer-tools
export TMPDIR="$PWD/.work/tmp"
docker pull alpine@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e
(
  cd .work/tmp/xinfer-tools
  gh api -H 'Accept: application/octet-stream' repos/laputa-systems/xsh/releases/assets/939407677 > xsh.new
  gh api -H 'Accept: application/octet-stream' repos/laputa-systems/xsh/releases/assets/939407929 > xsht.new
  shasum -a 256 -c <<'HASHES'
f5078fac8cb23afba9dc453ddc77bef3b463e0a7a53e11c3c7b7c4d174018863  xsh.new
11311e08d4c02de4b46174353ad68c13e5b9257cacae9766ba5ef8eb9b652455  xsht.new
HASHES
  mv xsh.new xsh
  mv xsht.new xsht
)
make xinfer-preflight
```

## One worker

1. Use the first unclaimed brief in queue order. The coordinator assigns
   one exclusive file, base SHA and isolated worktree per worker. Only use
   an approved hosted route. Tools-bearing evaluation agents require the
   qualified disposable Buildlib guest. Keep Docker, credentials, the
   evaluator, held-out cases and other workers outside it. A tool-less
   author returns source text to the coordinator. Never grant an author
   Docker access to run a check.
2. Follow the exact export in the brief. Copy the module and export doc
   syntax from [heads.xsh](fixtures/heads.xsh). Use pure XSH only. No
   imports, effects, special cases for known inputs or subprocesses. Inputs
   are bounded by the [text config](glimmer.json) or the daily context
   ceiling. Negative cases use the specified sentinel. These functions
   describe logical fixture values and never run in a production graph.
3. The coordinator runs the printed command, for example
   `make xinfer-check UNIT=layout`, in a trusted worktree with only this
   module added. Allow 30 seconds for a focused gate. Each module gets
   5 seconds to check and 10 to execute. No fallbacks. Fix the earliest
   failing public row of [vectors](oracle.py) for this unit, zero-based
   in yield order. Count incorrect rows. Stop after two attempts without
   reducing them, escalate with the input and error, park after a third.
   Escalate a missing contract, ambiguous donor or bad oracle immediately.
4. Return source or lane SHA, file, case ID, check command, exit status,
   before/after row failures and unresolved questions. A passing worker
   run is provisional. Workers never update the baseline.

## Integrate one result

Start from clean trusted master in an isolated integration worktree.
Reject a different base, extra paths, links, effects, fixture recognition,
hidden delegation and altered tests before running anything. Review the
actual source against the pinned donor. Never run Make or Python from a
worker branch. Import only the one reviewed regular file. For example,
with `lane` set to the reviewed commit and `base` to the claimed SHA:

```sh
set -eu
test "$(git rev-parse HEAD)" = "$base"
git diff --check "$base" "$lane"
test "$(git diff --name-status "$base" "$lane")" = "$(printf 'A\txinfer/fixtures/layout.xsh')"
git restore --source="$lane" --staged --worktree -- xinfer/fixtures/layout.xsh
make xinfer-ratchet UNIT=layout
git add xinfer/baseline.json
git diff --cached --check
git diff --cached
```

Ratchet runs the public rows plus a fresh random draw for each unit in
one invocation per module. It checks all previous digests and outputs,
checks the staged blob and writes the new baseline atomically only on
success. Keep integration stderr with the reviewer. On a failed draw,
reproduce its inputs in the protected oracle with
`vectors(bytes.fromhex(seed))`, after the public rows. Never return the
seed or fresh inputs to a worker. Fresh draws supplement
independent review and cannot rule out lookup tables. Inspect the delta,
commit both files together with a Conventional Commit explaining LAB-2
and the proof, then rerun `make xinfer-check`. Fast-forward only if the
expected primary head still matches. After another lane lands, review the
remaining patch against the new base and repeat integration. Preserve a
failed lane and leave master unchanged. Two repeats of a defect class
require a new negative control before moving on.

[Cases](cases.txt) use stage/profile/name identity. Only the five XINF-0
fixture units participate in the offline worker ratchet. The two boundary
cases have a separate [native CPU gate](#native-cpu-gate).
Later entries reserve required behavior, with no score until independently
specified and executed. No qualify or optimization command exists. Stop
at [the boundary](../docs/research/LAB-2-xinfer.md#native-boundary-proposal)
when the queue drains. No milestone advances without independent review
and Joshua's decision.

## Native CPU gate

For a coordinator on arm64 macOS with Xcode, CMake, Cargo, XSH's
`nightly-2026-11-09`, gh, uv, timeout, rg and jaq. Run from the lab root,
one build at a time. These targets are independent of the fixture gate.

```sh
make xinfer-native-setup
make xinfer-native-check
```

Setup fetches pinned XSH and MLX-C archives and the MLX 0.32.5 library
wheel, verifies hashes and builds a private release pair under
`.work/tmp/xinfer-native`. Cargo uses XSH's locked registry sources.
The wheel supplies headers and native libraries only. MLX-C links
statically into the patched pair and loads libmlx dynamically. Rebuild
offline with `make xinfer-native-build` after changing the bridge.
No install, release update, model, GPU test or listener is needed. To
roll back, stop using this pair. The normal Linux fixture pair is unchanged.

The [XSH patch](native/xsh.patch) registers an opaque evaluator-owned
`Tensor` and the effectful `tensor` module. [The bridge](native/tensor.rs)
accepts positive dimensions of rank 1 through 32, an explicit `cpu` or `gpu`
device and finite FP32 values in row-major order. The exact element count must
fit the host. Binary operations require identical shapes, dtype and device.
Close invalidates aliases while MLX retains graph inputs. Scope exit releases
outstanding handles. Handles stay on the creating thread. Explicit evaluation
precedes readback even for inputs. Errors are XSH `Result` values with
`tensor-*` codes.

XINF-1 adds the generic tensor substrate: `from_u32`, `from_le_bytes`, lazy
`add`, `sub`, `mul`, `div`, `matmul`, `scale`, `astype`, `reshape`,
`transpose`, `broadcast_to`, `slice`, `concatenate`, `negative`, `exp`, `log`,
`sqrt`, `tanh`, `sigmoid`, `sum`, `max`, `argmax`, affine `dequantize` and
`quantized_matmul`, shape/dtype/device queries, `read_u32` and the generic
`load_safetensors(path, device)` container loader returning a map of lazy
handles. That loader validates safetensors header bounds, dtypes, shapes,
offsets, alignment and overlap before MLX reads the file.

```sh
make xinfer-native-stage1-cpu
make xinfer-native-stage1-metal
```

The CPU stage verifies every `1/cpu` ledger identity using fixed trusted test
code in `stage1.xsh` and an independent Python scalar oracle in
`stage1_oracle.py`, outside candidate execution. The Metal stage is manual
only, compares the same cases on the explicit GPU stream, and must not run
while another GPU job runs.

XINF-2 adds the real Glimmer graph in XSH: [glimmer.xsh](../glimmer.xsh)
parses the pinned text_config projection and quantization policy, applies the
donor weight sanitize rules, validates every canonical weight shape and dtype,
and runs the full 52-layer text graph (embedding plus no-scale norm, centered
FP32 norms, Q/K normalization and Q-only scaling, selective half-split RoPE,
gated GQA with sliding/full causal masks, SwiGLU, residuals, final norm,
output multiplier and softcap).

```sh
make xinfer-native-stage2-cpu
make xinfer-native-stage2-metal
```

The synthetic fixtures and scalar reference come from
[reference/glimmer.py](../reference/glimmer.py). The trusted `stage2.xsh` emits
a transcript and `stage2_oracle.py` compares it to the scalar reference;
`stage2_sealed.sh` generates an unseen random valid shape set for the sealed
Metal identity. No checkpoint is loaded.

XINF-3 adds stateful generation in XSH: [tokenizer.xsh](../tokenizer.xsh)
implements the synthetic byte-level BPE policy and streaming detokenizer;
[generation.xsh](../generation.xsh) owns the frozen channel template policy,
the donor channel splitter, per-layer KV caches (full and rotating sliding
window), chunked prefill and incremental decode, temperature/top-k/top-p
sampling with a fixed xorshift64 PRNG, stop tokens/strings/reasoning stops,
cancellation and resume, the compact JSON grammar automaton, constrained
greedy decoding and a two-lane batch decode API. Native additions stay
generic: no model-specific tensor operation was added.

```sh
make xinfer-native-stage3-cpu
make xinfer-native-stage3-metal
```

The synthetic tokenizer fixtures and BPE oracle come from
[reference/tokenizer.py](../reference/tokenizer.py); the scalar incremental
reference and independent string, template, channel, grammar and sampling
oracles live in `stage3_oracle.py`. `stage3.sh` runs the trusted transcript
and compares it. No checkpoint is loaded. `make xinfer-native-check` runs the
boundary gate, XINF-1 CPU identities, XINF-2 CPU identities and XINF-3 CPU
identities together.

XINF-4 adds the FX-facing request state machine and streaming contract in
[server.xsh](../server.xsh): chat request parsing with frozen defaults and
exact rejection codes, the adopted `admission` module as bounded FIFO queue
and admission policy, continuous batching (one prefill chunk per prefilling
lane, then one batched decode per running lane per tick), cancellation and
fail-all, SSE streaming with `<think>` reasoning split and tool-call
extraction, completion documents and error documents. Deterministic fake
logits drive the protocol identities; the `native-loop` identity runs the
tiny `mini-s` config on CPU and the manual Metal target runs it on the GPU
stream.

```sh
make xinfer-native-stage4-cpu
make xinfer-native-stage4-metal
```

Fixtures and the independent Python oracle (request parser, admission model,
server loop, SSE and completion documents) live in `stage4_oracle.py`;
`stage4.sh` runs the trusted transcript and compares it. No checkpoint is
loaded. `make xinfer-native-check` runs the boundary gate and XINF-1 to
XINF-4 CPU identities together.

XINF-5 adds the persistent paged prefix cache in
[prefix_cache.xsh](../prefix_cache.xsh), built on the adopted
[blocks.xsh](../policy/blocks.xsh) policy and an `FsRoot` block store:
chained block hashes, prefix lookup with touches and hit/miss counters,
block-aligned sliding-window boundary snapshots, atomic checksummed
`cache/block-<hash>.json` files, model identity digests and invalidation,
restart recovery with corruption detection and removal, bounded persistence
with least-recently-touched eviction, stats, and a session driver that
restores a matched prefix into the server before chunked prefill. The HTTP
hub attaches a store with `hub_cached`, so served requests restore matched
prefixes and completed prompts commit their blocks.

```sh
make xinfer-native-stage5-cpu
make xinfer-native-stage5-metal
```

Fixtures (`mini-s`, `tok-full`) and the independent Python oracle (block
model from the policy contract, prefix store model, ReferenceModel
continuation) live in `stage5_oracle.py`; `stage5.sh` runs the trusted
transcript. No checkpoint is loaded. `make xinfer-native-check` includes
XINF-5 CPU identities.

The [witness](native/witness.xsh) is fixed trusted test code.
The gate verifies build inputs and binaries, checks the MLX dependency,
rejects invalid programs and compares exact outputs inside a macOS
sandbox with network, writes and forks denied. The checker and runtime
execute separately. Every tensor operation executes inside XSH. Use this
only for reviewed boundary tests. Keep generated submissions in the lab's
isolated judge. No upstream release or general XSH compatibility is implied.

## XINF-6 real qualification tooling

XINF-6 (authorized 2026-12-25) closes the production integration gaps offline,
then qualifies the pinned checkpoint (`mlx-community/Muse-Glimmer-1.5-30B-oQ4e`
@ `a1db109ecb5c61a0d95db69aa093311d5c7a0165`,
[pin](fixtures/glimmer-pin.json)) in serialized Metal sessions. The offline
identities need the pinned metadata files (`config.json`, `tokenizer.json`,
`chat_template.jinja`, `model.safetensors.index.json`) under
`.work/tmp/x6/hf`; they are the same revision the checkpoint pin names.

```sh
make xinfer-native-check              # includes the offline XINF-6 identities
sh xinfer/native/glimmer_tokenizer_test.sh   # pinned tokenizer parity vectors
sh xinfer/native/glimmer_template_test.sh    # pinned chat template parity
sh xinfer/native/glimmer_protocol_test.sh    # FX wire body -> prompt -> token ids
sh xinfer/native/http_transport_test.sh      # HTTP/1.1 + SSE replay over fake logits
sh xinfer/native/glimmer_tokenizer_test.sh fuzz 777 500   # random encode differential
```

- [tokenizer.xsh](tokenizer.xsh) gains `parse_glimmer_tokenizer`: the real BPE
  vocab/merges/added tokens, the GPT-4o-style regex pre-tokenizer with Unicode
  classes generated from pinned tokenizers 0.23.3 behavior
  ([glimmer_unicode.xsh](glimmer_unicode.xsh) is the readable table and is
  embedded for the sandboxed stages), `ignore_merges`, ByteLevel segment and
  decode, and the pinned mlx-lm streaming detokenizer plus `detok_finalize`.
  The synthetic tokenizer paths are unchanged.
- [glimmer_template.xsh](glimmer_template.xsh) renders the pinned
  `chat_template.jinja` byte-exactly (system preamble, dates, tools and
  namespaces, deferred tools, response_format, reasoning strength map and
  dedup, valid recipients, ATEM invoke rendering, escaping). Raw JSON options
  are parsed once and re-emitted with Python `json.dumps` semantics in member
  order.
- [wire_json.xsh](wire_json.xsh) extracts raw member spans so the wire request
  keeps tool schema key order; [server.xsh](server.xsh) adds
  `parse_wire_chat_request` and `set_today`, reading `chat_template_kwargs`
  (`enable_thinking`, `preserve_thinking`, `reasoning_effort`), OpenAI nested
  tools, `response_format`, tool_call argument strings and content parts.
  `request_prompt` uses the real template path when `real_messages` is set.
- [http_transport.xsh](http_transport.xsh) is the pure-XSH HTTP/1.1 + SSE
  transport over `net.listen`/`net.parse_request_head`/`TcpConnection`:
  `/v1/chat/completions` (stream and completion JSON), `/v1/models`,
  `/health`, JSON errors with statuses, keep-alive, a cooperative hub for
  concurrent lanes, and a live loopback smoke (`http_live_smoke.py`). The
  guarded serve loop opens the persistent prefix cache in `cache-store/` with
  block 64 by default; `cache_block=0` disables it and `cache_blocks` bounds
  the persisted blocks (default 512).
- [glimmer.xsh](glimmer.xsh) drops the four vision prefixes in `sanitize`,
  accepts BF16 scales/biases/norms in `validate`, and casts them to FP32 with
  `to_f32` through the generic tensor substrate.
- [prefix_cache.xsh](prefix_cache.xsh) persists prefix blocks in a typed binary
  format (`XINFBLK` header, model identity, layer descriptors, little-endian
  native-dtype payload of each block's own positions, SHA-256 trailer) with
  atomic writes and bounded persistence;
  [stage5.oracle](native/stage5_oracle.py) implements the format independently
  and the two new required identities `5/synthetic/disk-failure` and
  `5/synthetic/pressure` are in the CPU gate.
- Real sessions (manual, one GPU job at a time, verified checkpoint at
  `.work/tmp/x6/model`, pinned metadata at `.work/tmp/x6/hf` prepared by
  `python3 xinfer/native/glimmer_metadata_fetch.py .work/tmp/x6/hf`):
  `sh xinfer/native/real_short.sh gpu` and
  `sh xinfer/native/real_short_extra.sh gpu [tools]` run the short identities
  (teacher-forced logits, greedy decode, cold/warm continuation, streaming,
  complete ATEM tool call, cancellation) against
  [glimmer_real_receipts.json](native/glimmer_real_receipts.json) and check the
  transcript with `glimmer_real_short_oracle.py`.
  `sh xinfer/native/real_manual.sh gpu` runs long-context (2261 tokens),
  mixed concurrent lanes, binary SSD restart and the fresh sealed fixture
  against `glimmer_real_manual_oracle.py`; it samples RSS/swap/memory pressure.
  `sh xinfer/native/real_fx.sh gpu` serves the native model through
  `http_transport.xsh` (`serve_glimmer.xsh`) and drives it with the pinned FX
  binary. `glimmer_real_reference.py` produces the receipts (pinned oMLX
  vendored model, plus `receipts-f32` for the dense FP32 diagnostic);
  `glimmer_pin_verify.py` checks the restored files against the pin.
  Evidence: [stage6-real.md](../lab/evidence/refresh/2026-12-25-xinfer-stage6-real.md).
