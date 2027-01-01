# XINF-5 closing set · 2026-12-25 (registered)

Registered after the XINF-4 independent review approval and before opening
XINF-5. Follows [LAB-2](../../../docs/research/LAB-2-xinfer.md) and the
[XINF-4 closure](2026-12-25-xinfer-xinf4.md). No real checkpoint load; the
tiny `mini-s` config, `tok-full`, the adopted
[blocks.xsh](../policy/blocks.xsh) policy and a synthetic on-disk block store
only. XSH owns prefix lookup, block lifecycle, persistence, model identity
and version invalidation, restart recovery, corruption recovery, bounded disk
and memory use, and stats.

## Scope

- **Prefix cache policy.** `xinfer/prefix_cache.xsh` adopts
  [blocks.xsh](../policy/blocks.xsh) (donor `PagedCacheManager` policy: chain
  hashes, free queue, touch order, hit/miss/eviction counters, lookup of
  consecutive full blocks) as the in-memory block pool and adds:
  - `open_store(root: FsRoot, model: Str, model_id: Str, cfg, block_size:
    Int, max_blocks: Int, initial_blocks: Int, max_persisted: Int)` creating
    or recovering a store beneath `root/cache/`. `model_id` is
    `identity_of(model, config_text, quant_text)`, a SHA-256 digest over the
    model name, config projection and quantization policy.
  - `lookup(store, tokens)` returning the matched full-block prefix length,
    block hashes (from `blocks.lookup`), touching every matched entry (touch
    counters) and updating hit/miss counters; a partial trailing block never
    hits and a full-block miss counts one miss.
  - `capture(cfg, cache, block_size)` and `commit(store, cfg, tokens, cache,
    boundaries)` persisting every newly complete full block as an atomically
    written `cache/block-<hash>.json` (version, hash, parent, model id, the
    block tokens, full-block keys/values per full layer, sliding-window tail
    keys/values per sliding layer, sequence/touch number, SHA-256 checksum
    envelope). Partial tail blocks are not persisted.
  - `restore(store, cfg, matched, hashes)` returning a `generation.Cache`
    whose full layers hold every restored block's keys/values and whose
    sliding layers hold the trailing `sliding_window` positions of the
    restored prefix (boundary snapshot), so a continuation from the reused
    prefix produces the same tokens and logits as a fresh prefill.
  - Identity check on `open_store`: when `cache/identity.json` (version, model
    id, model name, block size) disagrees with the requested identity or is
    malformed, the store counts `invalidated`, `max_persisted` and block size
    are re-checked, the old `block-*.json` files are removed and the new
    identity is written; blocks from the old identity are never reused.
  - Recovery on `open_store`: every `cache/block-*.json` is validated (name
    has 64 lowercase hex chars, JSON shape, file size under 64 KiB, header
    version/hash/model id, token count equals `block_size`, layer shapes,
    checksum over the canonical payload, and after re-publishing into the
    pool that the recomputed chain hash equals the stored hash and the parent
    exists). Invalid files are removed and counted `corrupt` (missing parent
    cascades and capacity failures count `corrupt` too); valid files
    repopulate the pool and persisted index; entries above `max_persisted`
    are evicted least-recently-touched first (files removed, pool block
    evicted, counted `evictions`).
  - `stats(store)` returning `{hits, misses, evictions, stored, restored,
    corrupt, invalidated, blocks, disk_bytes}`.
  - `session_start/session_submit/session_tick` drive `server.Server` with
    the store: a native submit restores a matched prefix (`matched` tokens)
    and prefills only the remaining prompt suffix; each tick captures a
    block-aligned sliding boundary; a completed request commits its complete
    prompt+generated blocks.
- **Server integration.** `xinfer/server.xsh` gains `submit_restored(server,
  id, body, matched, cache)` used by `session_submit`: it validates the body
  and model, requires `restored.offset == matched` (`restore-range`), and
  enqueues the request with only `prompt[matched..]` pending. Finished
  requests with `stop` or `length` are committed by `session_tick`; fake
  mode is not used with the store.
- **Deterministic fake persistence tests and tiny native equivalence.** The
  store is pure XSH over an `FsRoot` (the sandbox run directory); the native
  identities run `mini-s` on CPU and the manual Metal target on GPU.

## Identity mapping

| Identity | Check | Proof |
| --- | --- | --- |
| `5/synthetic/blocks` | `stage5.xsh blocks` | scripted trace through `blocks.xsh` (start errors, allocate growth and head allocation, publish chain hashes, acquire/free/release, evictable order, evict, stats) equals the independent Python model written from CONTRACT.md |
| `5/synthetic/prefix-stats` | `stage5.xsh prefix-stats` | block hashing and chained prefixes: partial blocks never hit, the same prompt hits the same blocks, a shared prefix of k full blocks yields tokens `k*block_size` and the matching hashes, misses/evictions/hits counters exact |
| `5/synthetic/persist-restart` | `stage5.xsh persist-restart` | commit writes `block-<hash>.json` files with checksums; a fresh `open_store` on the same root recovers the same block count and lookup hits; a different model id or block size open counts `invalidated`, clears the old block files and misses; a config change produces a different model id |
| `5/synthetic/corruption` | `stage5.xsh corruption` | before reopen, the harness corrupts six files (bad JSON, bad checksum, empty, foreign hash header, oversized, foreign model id); recovery removes the invalid files and any dependent descendants, keeps valid blocks, counts `corrupt` exactly, and a lookup over remaining chains hits only intact prefixes |
| `5/synthetic/bounded` | `stage5.xsh bounded` | `max_persisted` cap: committing a third disjoint prompt evicts the least-recently-touched persisted block and deletes its file; `blocks`, disk file count and `disk_bytes` stay at the bound; a lookup after eviction shows which chains remain |
| `5/synthetic/server-restart` | `stage5.xsh server-restart` | native `mini-s` CPU: request A completes and commits blocks; a fresh server (restart) opened on the same root serves request B with the shared prompt prefix from the store (cache offset equals the shared full-block prefix, only the suffix is prefilled); emitted tokens, finish reasons and SSE/ completion documents equal the oracle full generation, and the store stats show restored blocks and hits |
| `5/synthetic/invalidation` | `stage5.xsh invalidation` | a server restarted with a changed config or model id invalidates the old store, counts `invalidated`, misses, and produces correct output without reusing stale blocks |
| `5/metal/server-restart` | manual Metal run | the same two-request reuse-restart scenario on the GPU stream matches the oracle tokens/text and final logits within the registered Metal tolerance |

## Pre-registered tolerances

- Block hashes, token counts, counters, stats, tokens, text, documents,
  finish reasons, error codes and file names: exact.
- Native logits after a prefix-restored continuation must match the scalar
  `ReferenceModel` at the registered CPU tolerance `max(2e-5, 2e-5*abs)` on
  CPU (through token/text equality and direct logits compare)
  and at Metal `max(5e-2, 2e-2*abs)` on GPU.

## Planned mechanics

- `xinfer/prefix_cache.xsh` (XSH library over `blocks.xsh` and `FsRoot`),
  `server.xsh` optional store integration, `xinfer/native/stage5.xsh`,
  `stage5.sh`, `stage5_oracle.py` (trusted transcript, independent Python
  block model from CONTRACT.md, on-disk fixture generation and corruption,
  ReferenceModel reuse).
- `make xinfer-native-stage5-cpu` and manual
  `make xinfer-native-stage5-metal`; `make xinfer-native-check` includes the
  CPU stage.
- No real checkpoint, prompt, generated token or timing claim.

## Deviation register (append-only)

- (empty at registration)
- Independent review corrections after XINF-5 registration (append-only):
  - A prompt whose whole length is cached drops one restored block in
    `session_submit` before submitting, so `pending_prompt` is never empty
    and `submit_restored` rejects `matched >= prompt.len()` with
    `restore-range`; the `prefix-stats` identity submits a block-aligned
    cached prompt (`case-full`, block_size 3) and checks the dropped-block
    offset/pending/tokens/stats.
  - Failed requests map to finish_reason `error` (not `stop`), so
    `session_tick` never commits an aborted or failed request; the
    `persist-restart` identity runs a request to one decoded token, calls
    `fail_all`, and checks `finish=error`, zero committed blocks/files and the
    server-error document. The stage4 oracle mirrors `error`.
  - Prefix-aware sessions require the server prefill chunk to divide
    `block_size` (`cache-chunk`), so every block-aligned offset is visited
    and a sliding boundary snapshot exists for every persisted block; the
    identity checks the rejection with chunk 4 and block_size 6.
  - Corruption identity now performs malformed filename, invalid JSON,
    checksum tamper, wrong filename hash (header mismatch), empty and
    oversized files (corrupt=7, one block kept, 3 tokens matched), plus a
    second prompt with resealed token-count and layer-shape payloads
    (corrupt=5, one block kept), plus a recovery pool capacity case
    (max_blocks 4: 3 blocks kept, 3 corrupt, matched 9). The oracle model
    validates every removed file and cascade.
  - Transcripts now emit and the oracle compares exact block hashes
    (`blocks.lookup1_hashes`, `blocks.lookup2_hashes`, `prefix.hit_hashes`,
    `corrupt.hashes`, `corrupt.after.hashes`, `shape.hashes`,
    `cap.after.hashes`) and the exact identity digests (`identity.model_id`,
    `other_id`, `config_id`, `model2_id` and their inequality flags).
  - Invalidation identity also covers malformed `identity.json`
    (`invalidated=1`, old files removed, fresh commit), a same-identity
    block-size mismatch open, and `cache-config` (max_persisted 0).
  - `persist-restart` now exercises a streaming request after restart with
    exact SSE frame comparison against the Python streaming pipeline
    (`restart.stream.*`), including the final chunk usage and `[DONE]`.
  - The Metal identity is tolerance-consistent: before/after tokens are the
    argmax of the candidate's recorded step-logit rows, each row is compared
    to `ReferenceModel` stepped along the candidate's own tokens at
    `max(5e-2, 2e-2*abs)`, finish is `length` at `max_tokens` or `stop` when
    the final row picks EOS, completion documents are validated against the
    candidate tokens, and after-commit stats (stored/blocks) are derived from
    the candidate's own before/after token blocks.
  - `cache_files` drops its unused model-id argument; file counts and byte
    sizes are consistency checks (`files == blocks`, `bytes == disk_bytes`)
    while block counts come from the oracle model.

## XINF-7 addendum (append-only, 2027-01-01): `5/metal/hot-equivalence` and `5/metal/ssd-equivalence` delivered

`stage5.sh gpu` now also runs two equivalence identities on the GPU stream:
- `5/metal/hot-equivalence`: a first request commits blocks to the store's hot pool; a second
  request for the same prompt on the same store restores the matched prefix from the hot entries
  without a reopen (matched 12, block size 6; second-run stats hits 2, restored 2) and its
  tokens equal the cold first run's, with every step row equal within the Metal tolerance.
- `5/metal/ssd-equivalence`: a first request commits blocks to disk; the store reopens from the
  same root (reopen stats blocks 3, stored 0), and the restored request (matched 12, restored 2)
  equals the warm first run: equal tokens and every step row equal within the Metal tolerance.
Both groups also validate the documents and greedy picks against the reference. Output on sentry
(M5 Max, release kit, 2027-01-01): `5/metal/server-restart passed`,
`5/metal/hot-equivalence passed`, `5/metal/ssd-equivalence passed`, `oracle: all groups passed`.

