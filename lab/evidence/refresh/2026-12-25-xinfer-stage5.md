# XINF-5 prefix cache, persistence and recovery · 2026-12-25

Follows [LAB-2](../../../docs/research/LAB-2-xinfer.md) and the
[registered XINF-5 closing set](2026-12-25-xinfer-xinf5.md). No real
checkpoint, prompt, generated token or timing claim; fake-free tiny `mini-s`
runs and the adopted `blocks` policy.

## Delivered

- `xinfer/prefix_cache.xsh`: `open_store` (creates `cache/`, validates or
  invalidates `identity.json`, removes old block files on identity mismatch),
  `lookup` (chained block lookup with touches and hit/miss counters),
  `capture` (block-aligned sliding-window boundary snapshots),
  `commit` (atomic checksummed `cache/block-<hash>.json` files with full-block
  layer keys/values and sliding tail snapshots, bounded by `max_persisted`
  with least-recently-touched eviction), `restore` (rebuilds
  `generation.Cache` for full and sliding layers from persisted blocks),
  `recover` (validates names, size, JSON, header, token count, layer shapes,
  checksum, parent chain and recomputed chain hash; removes invalid files and
  dependent blocks as `corrupt`), `stats`, and `session_start/submit/tick`
  driving the server with restored prefixes and commit-once completion.
- `xinfer/server.xsh`: `submit_restored` enqueues a request with only the
  unmatched prompt suffix pending.
- `xinfer/native/stage5.xsh`, `stage5.sh`, `stage5_oracle.py`: trusted
  transcript and Python oracle (independent block model written from the
  policy contract, Python prefix store model, stage3/stage4 reference reuse).
- Makefile `xinfer-native-stage5-cpu`/`-metal`; `xinfer-native-check` includes
  stage5 CPU; `build.sh` pins `prefix_cache.xsh`, `blocks.xsh` and the stage5
  files; README updated.

## Results · passed

Hashes are recorded in `.work/tmp/xinfer-native/built` after
`make xinfer-native-build`; gate logs below were produced after the rebuild:
`gates_x5b.log` (`CHECK_RC=0` `S5GPU_RC=0`).

Pinned sources and binaries after the review fixes (`.work/tmp/xinfer-native/built`):

```text
xinfer/prefix_cache.xsh, xinfer/server.xsh, xinfer/native/stage5.xsh,
xinfer/native/stage5.sh, xinfer/native/stage5_oracle.py,
xinfer/policy/blocks.xsh and xinfer/policy/admission.xsh are pinned with the
XINF-1..4 files; `shasum -a 256 -c built` verifies all of them and the built
`xsh`/`xsht` binaries.
```

- `5/synthetic/blocks` passed (scripted trace equals the Python block model
  from CONTRACT.md; config errors, growth, publish, lookups with exact chain
  hashes, acquire/free/release, evictable order, evict, allocation and stats).
- `5/synthetic/prefix-stats` passed (identity digests, lookup misses/hits
  with exact hashes, partial block never hits, restore offset and layer
  lengths, miss on a disjoint prompt, `cache-chunk` and `restore-range`
  rejections, and a block-aligned fully cached prompt dropping one block:
  matched 12, pending 3, tokens/finish/stats exact).
- `5/synthetic/persist-restart` passed (commit files, fresh reopen recovery
  stats, matched prefix `12`, pending suffix, restored generation tokens,
  finish, final logits within `2e-5`, completion document exact; a streaming
  request after restart matches the exact SSE frame sequence including usage
  and `[DONE]`; a request failed after one token yields `finish=error`, a
  server-error document and zero committed blocks/files).
- `5/synthetic/invalidation` passed (changed quant id invalidates: old files
  removed, `invalidated=1`, `blocks=0`, fresh generation without stale reuse;
  malformed `identity.json` invalidates; same-id block-size mismatch open
  invalidates; `cache-config` error; exact identity digests compared).
- `5/synthetic/corruption` passed (malformed filename, bad JSON, checksum
  tamper, wrong filename hash, empty and oversized files: `corrupt=7`, one
  block kept, lookup matches 3 tokens with exact hash; resealed token-count
  and layer-shape corruptions: `corrupt=5`, one block kept; recovery pool
  capacity: 3 blocks kept, `corrupt=3`, matched 9).
- `5/synthetic/bounded` passed (`max_persisted=5`: after touching prompt A,
  committing prompt C evicts the three least-recently-touched B blocks,
  `evictions=3`, 5 blocks/files, lookup B misses and lookup A matches 12
  tokens, stats exact).
- `stage5.sh gpu` (manual): `5/metal/server-restart passed` — before/after
  step-logit rows compared to `ReferenceModel` along the candidate tokens at
  `max(5e-2, 2e-2*abs)`, tokens equal row argmax, finish/`length` consistency,
  completion documents validated against candidate tokens, reopen and
  after-commit stats derived from the candidate token blocks.

## Deviations and limits

- Registered tolerances unchanged. The oracle's `disk_bytes` is checked by
  consistency with the actual file sizes (`files == blocks`,
  `bytes == disk_bytes`), because JSON text length is implementation-defined;
  all counts, stats, hashes and matched lengths are exact.
- Corruption recovery removes a block whose parent chain is broken (cascade);
  blocks beyond pool capacity during recovery also count `corrupt`.
- The store is a single `cache/` directory under an `FsRoot`; one identity at
  a time. Identity changes delete old block files.
- `session_tick` commits a closed request once; fake-logits mode is not used
  with the store.
- No real checkpoint load, prompt token, generated token outside the tiny
  synthetic config, or performance measurement occurred.

Independent review at ded3e5f approved after verifying all eight findings
(one full-prompt cache crash, failed-request commit, chunk that misses
block-aligned boundaries, corruption coverage, exact hash/identity
comparisons, invalidation branches, Metal tolerance consistency, streaming
frames). Non-blocking coverage notes left in place: the foreign-model-id
block header clause, the recomputed-chain-hash mismatch branch, malformed
tail-layer shapes and a valid-JSON wrong-schema identity file have no
failing fixture; the registered "foreign model id" table row is superseded
by the appended corruption set.
