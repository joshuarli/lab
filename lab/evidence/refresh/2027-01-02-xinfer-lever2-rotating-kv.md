# Lever 2: in-place rotating sliding-window KV ring (XINF-7)

January 2, 2027 (UTC). Request 25e5e832 (Xinfer captain, XINF-7 decode parity). Follows
[lever 1](2027-01-02-xinfer-lever1-async-pipeline.md). This record covers the sliding-window
cache only.

## Change

- `generation.xsh`: a sliding layer's cache is now a head-first ring `[kv_heads, sliding_window,
  dim]` in the model dtype; absolute position `p` lives in slot `p % sliding_window`.
  - `sliding_step` (single-token step, used by `forward_cached` with n == 1 and by
    `decode_batch` per lane): RoPE on the head-first row, in-place `tensor.kv_append` into the
    ring at slot `offset % window`, then windowed causal SDPA directly over the ring (bf16 path;
    before the window fills only the first `offset + 1` slots are passed). No concat, slice or
    transpose of the window in the decode loop. The f32 fixture path keeps the masked
    `attention_joined` math over the temporal window and writes the ring in place afterwards.
  - Chunked prefill (n > 1) keeps the exact previous math: `ring_temporal` gives the window in
    temporal order (`concat` of at most two slices at wraparound), the new rows are appended for
    the masked/windowed attention, and `ring_write` stores the last `min(n, window)` rows into
    the ring (at most two in-place appends).
  - `check_cache_step` now also validates the cache shapes: full-attention buffers
    `[kv_heads, >= length, dim]`, sliding rings `[kv_heads, window, dim]`, keys and values both
    present or both absent. `decode_batch` uses the same check.
- `prefix_cache.xsh`: sliding caches are captured and restored as rings at their absolute slots
  (`ring_tail_bytes`, `ring_from_temporal`); block payload format is unchanged (position-major
  bytes). Removed the unused position-major `tensor_le_bytes` helper.
- `stage3.xsh` / `stage3_oracle.py`: the oracle reads sliding rings in temporal order
  (`cache_position_major` rotates at wraparound) and a `decode.error.cache-shape-ring` case
  covers a wrong ring shape (mini-a window 3).
- No native op changes: lever 2 uses the `tensor.kv_append`/`tensor.zeros` already present in
  master (75a99e6c); `xsh.patch` and the kit binaries are unchanged from lever 1.

## Semantics note

For a single-token decode after the window has filled, `sdpa_windowed` with one query, a
`window`-sized key axis and `window_size = window` attends every slot of the ring; the key set
is the same as the previous temporal-order window, only its order around the ring differs, so
the attention softmax reduction order differs at the last bf16 ulp. Synthetic zero-filled-cache
greedy trajectories at 2K/16K therefore differ from lever 1's temporal-order cache (real-weight
probe tokens shift), while in-process serial and pipelined runs agree bit-for-bit
(`logits_max_diff 0.0`, 202048 values) and the exactness gates hold: stage3 synthetic
wraparound/cache-shape oracles, glimmer-bf16, tensor-sdpa, stage3/4/5 CPU + Metal, and the
real-weight short session (tokens, probe logits and cold-vs-warm equivalence).

## Same-host A/B (m1-max, Glimmer 1.5 30B oQ4e, 3 interleaved rounds, steady steps)

Probes `2027-01-02-xinfer-lever{1,2}-xsh.xsh`, driver `2027-01-02-xinfer-lever2-ab.sh`; each arm
runs its own serial reference and pipelined decode from the same zero-filled cache at the target
offset. 1-min load 5.6-7.5 during both windows.

| arm (ms/token) | 2K offset (rounds) | 16K offset (rounds) |
|---|---|---|
| xinfer lever 1 (concat/slice window), pipelined | 72.26, 72.65, 72.27 | 75.25, 75.33, 75.81 |
| xinfer lever 2 (ring window), pipelined | **70.19, 69.73, 69.98** | **73.41, 74.11, 74.43** |
| xinfer lever 2, serial reference | 81.44, 80.56, 80.90 | 84.42, 84.27, 84.40 |
| stock MLX pipelined | 61.06, 60.94, 60.56 | 64.21, 64.32, 64.72 |

Median lever 1 -> lever 2: **72.3 -> 70.0 ms/token at 2K (-2.3 ms, -3.2%)** and
**75.3 -> 74.1 ms/token at 16K (-1.2 ms, -1.6%)**. The gain is smaller than the 6 ms chain
estimate because that estimate included XSH dispatch that the lever-1 pipeline already hides;
the removed GPU work is the 39-layer concat/slice/transpose of the window and the two rope
transposes per sliding layer.

## Gates

- sentry CPU: `stage3.sh cpu`, `stage4.sh cpu`, `stage5.sh cpu` (all groups passed, including
  wraparound, cache-shape-ring and prefix-cache window rebuild), plus the lever-1 CPU gates
  unchanged.
- m1-max Metal: `stage3.sh gpu`, `stage4.sh gpu`, `stage5.sh gpu`; `stage4.sh cpu`,
  `stage5.sh cpu`.
- m1-max real-weight short session (`real_short.sh gpu` with the read-only xinfer-7 checkpoint):
  all decode-side checks pass — greedy tokens for qa/hi/window/tools_followup and the tool server
  tokens match the receipts (near-ties allowed), `warm.equivalence` max diff 0.359375 <= 0.5
  with the same argmax 328 (chunked prefill vs 1-token ring decode), stream and cancellation
  checks pass. The 191 failures reported by the oracle are all `logits.*` probe rows, which
  this host computes through the unchanged full-graph `glimmer.forward` (prompts < 4096); they
  are the documented sentry-receipts drift on m1-max (LAB-2: drift up to 0.9375; observed
  max_abs 1.15625, worst ratio 40.7), not lever 2. Host-paired receipts remain an open XINF-7
  gap.
