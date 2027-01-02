##! Persistent paged prefix cache over blocks and FsRoot.
#
# XINF-6 binary block format (version 2), little-endian, all offsets in bytes:
#   0..8    magic "XINFBLK\0"
#   8..12   version u32 = 2
#   12..16  token_count u32 (block_size)
#   16..20  layer_count u32
#   20..52  model_id SHA-256 raw digest (32 bytes)
#   52..84  block chain hash raw digest (32 bytes)
#   84..85  parent_flag u8 (0 absent, 1 present)
#   85..117 parent raw digest (32 zero bytes when absent)
#   117..125 seq u64 (least-recently-touched persistence sequence)
#   125..125+4*token_count tokens u32 each
#   descriptors: layer_count fixed 31-byte records, full layers then tail layers:
#     index u32, kind u8 (0 full, 1 sliding tail), key_dtype u8 (0 f32, 1 bf16),
#     key_length u32, key_heads u32, key_dim u32,
#     value_dtype u8 (0 f32, 1 bf16), value_length u32, value_heads u32, value_dim u32
#   payload: per descriptor in order, keys then values, each
#     length*heads*dim*itemsize raw little-endian bytes in the model's native
#     dtype (cfg.dtype), compatible with tensor.from_le_bytes(..., cfg.dtype, ...)
#   A block stores only its own positions for every layer: full-attention layers
#   carry the block's block_size positions; sliding layers carry the last
#   min(length, block_size) positions of the window at block completion.
#   restore() rebuilds each sliding window from the last matched blocks.
#   trailer: 64 ASCII bytes of lowercase SHA-256 hex over all preceding bytes.
# Writes use FsRoot.write_atomic (data synced before rename; crash leaves the
# old or the new file). Reading validates the size bound, checksum, header,
# layer shapes and names before exposing any payload.

use blocks
use generation
use glimmer
use memory
use tokenizer
use server

## Captured key/value slice for one layer, raw little-endian payloads in cfg.dtype.
export type LayerData = {index: Int, positions: Int, keys: Bytes, values: Bytes}

## Boundary snapshot of each sliding layer's own block positions when a block completes.
export type Boundary = {block: Int, layers: List[LayerData]}

## One persisted block's in-memory record.
export type Entry = {
  hash: Str,
  parent: Str?,
  tokens: List[Int],
  full: List[LayerData],
  tail: List[LayerData],
  seq: Int,
  bytes: Int,
}

## One hot (device-resident) block layer in cache layout: full layers head-first
## [kv_heads, block_size, dim]; sliding layers head-first temporal rows [kv_heads, positions, dim].
export type HotLayer = {index: Int, positions: Int, keys: Tensor, values: Tensor}

## One device-resident block in the hot cache with its byte size and LRU clock.
export type HotBlock = {
  hash: Str,
  device: Str,
  full: List[HotLayer],
  tail: List[HotLayer],
  bytes: Int,
  touched: Int,
}

## Trailing partial-block KV rows of the most recent commit (hot-only, never persisted):
## positions after the last complete block of the committed token sequence. Matching a later
## prompt's continuation against `tokens` extends a block restore by up to positions tokens so
## the suffix prefill is only the final token.
export type HotTail = {
  hash: Str,
  parent: Str?,
  tokens: List[Int],
  device: Str,
  full: List[HotLayer],
  tail: List[HotLayer],
  bytes: Int,
}

## Bounded LRU cache of device-resident blocks layered over the SSD store. `budget` is the
## maximum resident tensor bytes; 0 disables the hot layer.
export type HotCache = {
  blocks: Map[Str, HotBlock],
  # Hot-only partial-block tails, most recent first, one per parent chain (concurrent sessions
  # each keep their own tail instead of the latest commit clobbering the others).
  tails: List[HotTail],
  bytes: Int,
  budget: Int,
  clock: Int,
  hits: Int,
  misses: Int,
  stored: Int,
  promoted: Int,
  evictions: Int,
  tail_hits: Int,
  tail_tokens: Int,
}

## Hot-cache statistics.
export type HotStats = {
  blocks: Int,
  bytes: Int,
  budget: Int,
  hits: Int,
  misses: Int,
  stored: Int,
  promoted: Int,
  evictions: Int,
  tail_hits: Int,
  tail_tokens: Int,
}

## The persistent prefix store.
export type Store = {
  root: FsRoot,
  model: Str,
  model_id: Str,
  dir: Str,
  block_size: Int,
  max_persisted: Int,
  pool: blocks.State,
  entries: Map[Str, Entry],
  block_ids: Map[Str, Int],
  clock: Int,
  disk_bytes: Int,
  hits: Int,
  misses: Int,
  evictions: Int,
  stored: Int,
  restored: Int,
  corrupt: Int,
  invalidated: Int,
  hot: HotCache,
}

## Store-level statistics.
export type PrefixStats = {
  hits: Int,
  misses: Int,
  evictions: Int,
  stored: Int,
  restored: Int,
  corrupt: Int,
  invalidated: Int,
  blocks: Int,
  disk_bytes: Int,
}

## Result of a prefix lookup.
export type Match = {store: Store, matched: Int, hashes: List[Str], ids: List[Int]}

## Restored prefix cache and its metadata.
export type Restored = {store: Store, cache: generation.Cache, matched: Int, hashes: List[Str]}

## The prefix-aware server after a guarded tick and the next guard state.
export type GuardedSession = {session: Session, guard: memory.State}

## A request held back until the prefix blocks it shares with a not-yet-prefilled lane are
## committed, so its lookup restores them instead of re-prefilling the shared rows.
export type Deferred = {
  id: Str,
  request: server.ChatRequest,
  prompt: List[Int],
  waited: Int,
}

## A request tracked by the prefix-aware server driver.
export type Session = {
  store: Store,
  server: server.Server,
  boundaries: Map[Str, List[Boundary]],
  prompts: Map[Str, List[Int]],
  matched_tokens: Map[Str, Int],
  matched: Int,
  committed: Map[Str, Bool],
  # Number of prompt blocks already committed (restored + committed during prefill), per request.
  prefix_committed: Map[Str, Int],
  deferred: List[Deferred],
}

## The typed block payload carried by one binary block file.
export type BlockPayload = {
  version: Int,
  hash: Str,
  parent: Str?,
  model_id: Str,
  tokens: List[Int],
  full: List[LayerData],
  tail: List[LayerData],
  seq: Int,
}

type Identity = {version: Int, model_id: Str, model: Str, block_size: Int}

type LayerDesc = {
  index: Int,
  kind: Int,
  key_dtype: Int,
  key_length: Int,
  key_heads: Int,
  key_dim: Int,
  value_dtype: Int,
  value_length: Int,
  value_heads: Int,
  value_dim: Int,
}

type PreparedBlock = {entry: Entry, encoded: Bytes}

type BoundPlan = {store: Store, evicted: List[Str]}

type HotPut = {hot: HotCache, admitted: Bool}

const BLOCK_MAGIC = b"XINFBLK\x00"
const BLOCK_VERSION = 2
const DTYPE_F32 = 0
const DTYPE_BF16 = 1
const FIXED_HEADER_BYTES = 125
const LAYER_DESC_BYTES = 31
const CHECKSUM_BYTES = 64

## Digest over the model name, config text and quantization text.
export pure identity_of(model: Str, config_text: Str, quant_text: Str) -> Str {
  bytes.concat([bytes.from_text(model), bytes.from_text("\n"), bytes.from_text(config_text),
                bytes.from_text("\n"), bytes.from_text(quant_text)]).sha256().hex()
}

pure rel(text: Str) -> Result[RelPath, Error] {
  Path(text).require(RelPath)
}

pure hex_digit(value: Int) -> Bool {
  (value >= 48 and value <= 57) or (value >= 97 and value <= 102)
}

pure hex_valid(text: Str) -> Bool {
  if text.byte_len() != 64 {
    return false
  }
  for ch in text {
    if !hex_digit(ch.byte_at(0) ?? -1) {
      return false
    }
  }
  true
}

pure raw_digest(text: Str) -> Result[Bytes, Error] {
  if !hex_valid(text) {
    return Err(error.failure("header"))
  }
  bytes.from_ints([f"0x{text.byte_slice(i * 2, length: 2)}".parse_int()? for i in range(32)])
}

pure dir_rel(store: Store) -> Result[RelPath, Error] {
  p"cache".require(RelPath)
}

pure block_rel(store: Store, hash: Str) -> Result[RelPath, Error] {
  Path("cache/block-" + hash + ".bin").require(RelPath)
}

pure identity_rel(store: Store) -> Result[RelPath, Error] {
  p"cache/identity.json".require(RelPath)
}

pure block_name(name: Str) -> Bool {
  name.starts_with("block-") and name.ends_with(".bin")
}

pure smaller(a: Int, b: Int) -> Int {
  if a < b { a } else { b }
}

pure dtype_code(dtype: Str) -> Result[Int, Error] {
  if dtype == "f32" {
    return Ok(DTYPE_F32)
  }
  if dtype == "bf16" {
    return Ok(DTYPE_BF16)
  }
  Err(error.failure("cache-dtype"))
}

pure dtype_itemsize(dtype: Str) -> Result[Int, Error] {
  if dtype == "f32" {
    return Ok(4)
  }
  if dtype == "bf16" {
    return Ok(2)
  }
  Err(error.failure("cache-dtype"))
}

proc layer_data_find(items: List[LayerData], index: Int) -> Result[LayerData, Error] {
  for item in items {
    if item.index == index {
      return Ok(item)
    }
  }
  Err(error.failure("layer-data"))
}

pure hot_empty() -> HotCache {
  let none: Map[Str, HotBlock] = map.empty()
  let no_tails: List[HotTail] = []
  HotCache(blocks: none, tails: no_tails, bytes: 0, budget: 0, clock: 0, hits: 0, misses: 0,
           stored: 0, promoted: 0, evictions: 0, tail_hits: 0, tail_tokens: 0)
}

proc hot_layer_find(items: List[HotLayer], index: Int) -> Result[HotLayer, Error] {
  for item in items {
    if item.index == index {
      return Ok(item)
    }
  }
  Err(error.failure("hot-layer"))
}

proc tensor_nbytes(t: Tensor) -> Result[Int, Error] {
  let shape = tensor.shape(t)?
  var count = 1
  for extent in shape {
    count *= extent
  }
  let size = dtype_itemsize(tensor.dtype(t)?)?
  Ok(count * size)
}

# Copy a head-first cache slice into an independent buffer so the live cache's in-place appends
# cannot mutate the hot entry.
proc hot_snapshot(t: Tensor) -> Result[Tensor, Error] {
  let copy = tensor.concatenate([t], 1)?
  tensor.eval(copy)?
  Ok(copy)
}

# Decode a block layer payload ([positions, kv_heads, dim] little-endian rows) to a resident
# head-first tensor [kv_heads, positions, dim].
proc hf_decode(data: Bytes, positions: Int, kv_heads: Int, dim: Int, dtype: Str,
               device: Str) -> Result[Tensor, Error] {
  let temporal = tensor.from_le_bytes([positions, kv_heads, dim], dtype, data, device)?
  let hf = tensor.transpose(temporal, [1, 0, 2])?
  tensor.eval(hf)?
  Ok(hf)
}

proc hot_layers_bytes(full: List[HotLayer], tail: List[HotLayer]) -> Result[Int, Error] {
  var total = 0
  for item in full {
    total += tensor_nbytes(item.keys)? + tensor_nbytes(item.values)?
  }
  for item in tail {
    total += tensor_nbytes(item.keys)? + tensor_nbytes(item.values)?
  }
  Ok(total)
}

const HOT_TAIL_MAX = 8

proc hot_clear_tails(hot: HotCache) -> HotCache {
  var h = hot
  for tail in h.tails {
    h.bytes -= tail.bytes
  }
  let none: List[HotTail] = []
  h.tails = none
  h
}

proc hot_install_tail(hot: HotCache, tail: HotTail) -> HotCache {
  var h = hot
  if h.budget <= 0 or tail.bytes > h.budget {
    return h
  }
  # Drop an identical tail (same content hash) before prepending; tails of the same parent
  # chain with different rows coexist (concurrent sessions branch off a shared prefix).
  var kept: List[HotTail] = []
  for item in h.tails {
    if item.hash == tail.hash {
      h.bytes -= item.bytes
    } else {
      kept += [item]
    }
  }
  h.tails = [tail] + kept
  h.bytes += tail.bytes
  while h.tails.len() > HOT_TAIL_MAX {
    let last = h.tails.get(h.tails.len() - 1)?
    h.bytes -= last.bytes
    h.tails = h.tails[0..h.tails.len() - 1]
  }
  while h.bytes > h.budget and h.blocks.len() > 0 {
    let before = h.blocks.len()
    h = hot_evict_one(h)
    if h.blocks.len() == before {
      break
    }
  }
  while h.bytes > h.budget and h.tails.len() > 0 {
    let last = h.tails.get(h.tails.len() - 1)?
    h.bytes -= last.bytes
    h.tails = h.tails[0..h.tails.len() - 1]
  }
  h
}

proc hot_tail_valid(tail: HotTail, cfg: glimmer.Config, device: Str, parent: Str?,
                    tail_used: Int) -> Result[Bool, Error] {
  if tail.device != device or tail.parent != parent {
    return Ok(false)
  }
  let r = tail.tokens.len()
  if tail_used < 1 or tail_used > r {
    return Ok(false)
  }
  let window = cfg.sliding_window
  let take_t = smaller(r, window)
  # The tail keeps only its last min(r, window) sliding rows.
  if r > window and tail_used != r {
    return Ok(false)
  }
  if tail_used <= r - take_t {
    return Ok(false)
  }
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  for li in range(cfg.num_hidden_layers) {
    let kind = cfg.layer_types.get(li)?
    if kind == "full_attention" {
      match hot_layer_find(tail.full, li) {
        Err(_) => {
          return Ok(false)
        },
        Ok(item) => {
          if item.positions != r or tensor.shape(item.keys)? != [kv_heads, r, dim]
             or tensor.shape(item.values)? != [kv_heads, r, dim]
             or tensor.dtype(item.keys)? != cfg.dtype or tensor.dtype(item.values)? != cfg.dtype {
            return Ok(false)
          }
        }
      }
    } else {
      match hot_layer_find(tail.tail, li) {
        Err(_) => {
          return Ok(false)
        },
        Ok(item) => {
          if item.positions != take_t or tensor.shape(item.keys)? != [kv_heads, take_t, dim]
             or tensor.shape(item.values)? != [kv_heads, take_t, dim]
             or tensor.dtype(item.keys)? != cfg.dtype or tensor.dtype(item.values)? != cfg.dtype {
            return Ok(false)
          }
        }
      }
    }
  }
  Ok(true)
}

# Head-first temporal rows [kv_heads, count, dim] of the last `count` positions ending at
# `offset` of a sliding ring [kv_heads, window, dim], as an independent snapshot.
proc ring_hf_rows(ring: Tensor, offset: Int, count: Int, window: Int) -> Result[Tensor, Error] {
  if count < 1 or count > window or offset < count {
    return Err(error.failure("cache-shape"))
  }
  let start = (offset - count) % window
  let first = smaller(count, window - start)
  let head = tensor.slice(ring, 1, start, start + first)?
  if first < count {
    let rest = tensor.slice(ring, 1, 0, count - first)?
    return hot_snapshot(tensor.concatenate([head, rest], 1)?)
  }
  hot_snapshot(head)
}

proc hot_tail_from_commit(model: Str, cfg: glimmer.Config, cache: generation.Cache, bs: Int,
                          total_blocks: Int, parent: Str?, tail_tokens: List[Int],
                          device: Str) -> Result[HotTail, Error] {
  let consumed = total_blocks * bs
  let r = tail_tokens.len()
  if r < 1 or r >= bs or cache.offset < consumed + r {
    return Err(error.failure("cache-tail"))
  }
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let window = cfg.sliding_window
  let take_t = smaller(r, window)
  var full_layers: List[HotLayer] = []
  var slide_layers: List[HotLayer] = []
  for li in range(cfg.num_hidden_layers) {
    let kind = cfg.layer_types.get(li)?
    let layer = cache.layers.get(li)?
    let maybe_keys = layer.keys
    let maybe_values = layer.values
    if maybe_keys == null or maybe_values == null {
      return Err(error.failure("cache-shape"))
    }
    let keys = maybe_keys
    let values = maybe_values
    if kind == "full_attention" {
      let kpart = tensor.slice(keys, 1, consumed, consumed + r)?
      let vpart = tensor.slice(values, 1, consumed, consumed + r)?
      let kcopy = hot_snapshot(kpart)?
      let vcopy = hot_snapshot(vpart)?
      full_layers += [HotLayer(index: li, positions: r, keys: kcopy, values: vcopy)]
    } else {
      let kcopy = ring_hf_rows(keys, cache.offset, take_t, window)?
      let vcopy = ring_hf_rows(values, cache.offset, take_t, window)?
      slide_layers += [HotLayer(index: li, positions: take_t, keys: kcopy, values: vcopy)]
    }
  }
  let total_bytes = hot_layers_bytes(full_layers, slide_layers)?
  Ok(HotTail(hash: blocks.chain_hash(model, parent, tail_tokens), parent: parent,
             tokens: tail_tokens, device: device, full: full_layers, tail: slide_layers,
             bytes: total_bytes))
}

# Shape and dtype invariants are established when a hot block is admitted (commit snapshot or
# disk decode with cfg.dtype); restore re-checks device, layer coverage and positions without
# per-tensor FFI queries.
proc hot_block_valid(block: HotBlock, cfg: glimmer.Config, device: Str, bs: Int) -> Bool {
  if block.device != device {
    return false
  }
  var full_count = 0
  var slide_count = 0
  for kind in cfg.layer_types {
    if kind == "full_attention" {
      full_count += 1
    } else {
      slide_count += 1
    }
  }
  if block.full.len() != full_count or block.tail.len() != slide_count {
    return false
  }
  for item in block.full {
    if item.positions != bs or item.index < 0 or item.index >= cfg.num_hidden_layers {
      return false
    }
  }
  for item in block.tail {
    if item.positions < 1 or item.positions > bs or item.index < 0
       or item.index >= cfg.num_hidden_layers {
      return false
    }
  }
  true
}

proc hot_drop(hot: HotCache, hash: Str) -> HotCache {
  var h = hot
  match h.blocks.get(hash) {
    Err(_) => (),
    Ok(block) => {
      h.bytes -= block.bytes
      h.blocks = h.blocks.remove(hash)
    }
  }
  h
}

proc hot_touch(hot: HotCache, hash: Str) -> HotCache {
  var h = hot
  match h.blocks.get(hash) {
    Err(_) => (),
    Ok(block) => {
      h.clock += 1
      h.blocks = h.blocks.set(hash, { ...block, touched: h.clock })
    }
  }
  h
}

proc hot_evict_one(hot: HotCache) -> HotCache {
  var h = hot
  var oldest_hash = ""
  var oldest = -1
  for hash in h.blocks.keys() {
    match h.blocks.get(hash) {
      Err(_) => (),
      Ok(item) => {
        if oldest < 0 or item.touched < oldest {
          oldest = item.touched
          oldest_hash = hash
        }
      }
    }
  }
  if oldest < 0 {
    return h
  }
  h = hot_drop(h, oldest_hash)
  h.evictions += 1
  h
}

# Admit a block into the hot cache, evicting least-recently-touched blocks until it fits.
proc hot_admit(hot: HotCache, block: HotBlock) -> HotPut {
  var h = hot_drop(hot, block.hash)
  if h.budget <= 0 or block.bytes > h.budget {
    return HotPut(hot: h, admitted: false)
  }
  while h.bytes + block.bytes > h.budget and h.blocks.len() > 0 {
    let before = h.blocks.len()
    h = hot_evict_one(h)
    if h.blocks.len() == before {
      break
    }
  }
  if h.bytes + block.bytes > h.budget {
    return HotPut(hot: h, admitted: false)
  }
  h.clock += 1
  h.blocks = h.blocks.set(block.hash, { ...block, touched: h.clock })
  h.bytes += block.bytes
  HotPut(hot: h, admitted: true)
}

proc hot_insert(hot: HotCache, block: HotBlock) -> HotCache {
  let put = hot_admit(hot, block)
  var h = put.hot
  if put.admitted {
    h.stored += 1
  }
  h
}

proc hot_promote(hot: HotCache, block: HotBlock) -> HotCache {
  let put = hot_admit(hot, block)
  var h = put.hot
  if put.admitted {
    h.promoted += 1
  }
  h
}

## Set the hot-cache byte budget; 0 disables the hot layer and drops resident tensors.
export proc set_hot_budget(store: Store, budget_bytes: Int) -> Store {
  var s = store
  var h = s.hot
  h.budget = budget_bytes
  if budget_bytes <= 0 {
    let none: Map[Str, HotBlock] = map.empty()
    h.blocks = none
    h.tails = []
    h.bytes = 0
  } else {
    while h.bytes > h.budget and h.blocks.len() > 0 {
      let before = h.blocks.len()
      h = hot_evict_one(h)
      if h.blocks.len() == before {
        break
      }
    }
  }
  s.hot = h
  s
}

## Hot-cache statistics.
export proc hot_stats(store: Store) -> HotStats {
  HotStats(blocks: store.hot.blocks.len(), bytes: store.hot.bytes, budget: store.hot.budget,
           hits: store.hot.hits, misses: store.hot.misses, stored: store.hot.stored,
           promoted: store.hot.promoted, evictions: store.hot.evictions,
           tail_hits: store.hot.tail_hits, tail_tokens: store.hot.tail_tokens)
}

proc validate_layer_data(cfg: glimmer.Config, layer: LayerData, full: Bool, block_size: Int) -> Bool {
  let width = cfg.num_key_value_heads * cfg.head_dim
  let itemsize = match dtype_itemsize(cfg.dtype) {
    Err(_) => {
      return false
    },
    Ok(value) => value
  }
  let expected = layer.positions * width * itemsize
  if layer.positions < 1 or layer.keys.len() != expected or layer.values.len() != expected {
    return false
  }
  if full {
    return layer.positions == block_size
  }
  layer.positions <= block_size and layer.positions <= cfg.sliding_window
}

# Conservative upper bound: 4-byte elements for every key and value, and a full window for every
# sliding layer, even though blocks store native-dtype payloads of their own positions only.
proc max_block_bytes(cfg: glimmer.Config, block_size: Int) -> Result[Int, Error] {
  let width = cfg.num_key_value_heads * cfg.head_dim
  var positions = 0
  for li in range(cfg.num_hidden_layers) {
    let kind = cfg.layer_types.get(li)?
    if kind == "full_attention" {
      positions += block_size
    } else {
      positions += cfg.sliding_window
    }
  }
  let header = FIXED_HEADER_BYTES + block_size * 4 + cfg.num_hidden_layers * LAYER_DESC_BYTES
  Ok(header + positions * width * 8 + CHECKSUM_BYTES)
}

# Head-first full-attention cache [kv_heads, length, dim]: slice positions on axis 1 and lay the
# block payload out position-major ([count, kv_heads, dim]) like the sliding-layer payloads.
proc tensor_le_bytes_hf(source: Tensor, start: Int, count: Int) -> Result[Bytes, Error] {
  if start < 0 or count < 1 {
    return Err(error.failure("cache-shape"))
  }
  let piece = tensor.slice(source, 1, start, start + count)?
  let ordered = tensor.transpose(piece, [1, 0, 2])?
  tensor.eval(ordered)?
  tensor.to_le_bytes(ordered)
}

# Position-major bytes of the last `count` positions (ending at `offset`) of a sliding ring
# [kv_heads, window, dim], whose slot for absolute position p is p % window.
proc ring_tail_bytes(ring: Tensor, offset: Int, count: Int, window: Int) -> Result[Bytes, Error] {
  if count < 1 or count > window or offset < count {
    return Err(error.failure("cache-shape"))
  }
  let start = (offset - count) % window
  let first = smaller(count, window - start)
  var hf = tensor.slice(ring, 1, start, start + first)?
  if first < count {
    let rest = tensor.slice(ring, 1, 0, count - first)?
    hf = tensor.concatenate([hf, rest], 1)?
  }
  let ordered = tensor.transpose(hf, [1, 0, 2])?
  tensor.eval(ordered)?
  tensor.to_le_bytes(ordered)
}

# Head-first ring [kv_heads, window, dim] holding the temporal window rows
# [kv_heads, take, dim] of positions end-take..end-1 at their absolute slots p % window.
proc ring_from_headfirst(hf: Tensor, take: Int, end: Int, kv_heads: Int, window: Int,
                         dim: Int, dtype: Str, device: Str) -> Result[Tensor, Error] {
  if take < window {
    let ring = tensor.zeros([kv_heads, window, dim], dtype, device)?
    tensor.kv_append(ring, hf, 1, 0)?
    return Ok(ring)
  }
  let shift = end % window
  if shift == 0 {
    return Ok(hf)
  }
  tensor.concatenate([tensor.slice(hf, 1, window - shift, window)?,
                      tensor.slice(hf, 1, 0, window - shift)?], 1)
}

# Head-first ring [kv_heads, window, dim] holding the temporal window rows [take, kv_heads, dim]
# of positions end-take..end-1 at their absolute slots p % window.
proc ring_from_temporal(temporal: Tensor, take: Int, end: Int, kv_heads: Int, window: Int,
                        dim: Int, dtype: Str, device: Str) -> Result[Tensor, Error] {
  ring_from_headfirst(tensor.transpose(temporal, [1, 0, 2])?, take, end, kv_heads, window, dim,
                      dtype, device)
}

proc descriptor_bytes(cfg: glimmer.Config, layer: LayerData, kind: Int) -> Result[Bytes, Error] {
  let heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let dtype = dtype_code(cfg.dtype)?
  Ok(bytes.concat([
    bytes.pack_le(layer.index, 4)?,
    bytes.pack_le(kind, 1)?,
    bytes.pack_le(dtype, 1)?,
    bytes.pack_le(layer.positions, 4)?,
    bytes.pack_le(heads, 4)?,
    bytes.pack_le(dim, 4)?,
    bytes.pack_le(dtype, 1)?,
    bytes.pack_le(layer.positions, 4)?,
    bytes.pack_le(heads, 4)?,
    bytes.pack_le(dim, 4)?,
  ]))
}

proc encode_payload(cfg: glimmer.Config, payload: BlockPayload) -> Result[Bytes, Error] {
  let block_size = payload.tokens.len()
  let layer_count = payload.full.len() + payload.tail.len()
  if layer_count != cfg.num_hidden_layers {
    return Err(error.failure("cache-shape"))
  }
  var parts: List[Bytes] = [
    BLOCK_MAGIC,
    bytes.pack_le(BLOCK_VERSION, 4)?,
    bytes.pack_le(block_size, 4)?,
    bytes.pack_le(layer_count, 4)?,
    raw_digest(payload.model_id)?,
    raw_digest(payload.hash)?,
  ]
  if payload.parent == null {
    parts += [bytes.pack_le(0, 1)?, bytes.zero(32)?]
  } else {
    let parent_hash = payload.parent ?? ""
    parts += [bytes.pack_le(1, 1)?, raw_digest(parent_hash)?]
  }
  parts += [bytes.pack_le(payload.seq, 8)?]
  for token in payload.tokens {
    parts += [bytes.pack_le(token, 4)?]
  }
  var descriptors: List[Bytes] = []
  var data_parts: List[Bytes] = []
  var seen_indices: List[Int] = []
  for layer in payload.full {
    if layer.index in seen_indices or !validate_layer_data(cfg, layer, true, block_size) {
      return Err(error.failure("cache-shape"))
    }
    seen_indices += [layer.index]
    let kind = cfg.layer_types.get(layer.index)?
    if kind != "full_attention" {
      return Err(error.failure("cache-shape"))
    }
    descriptors += [descriptor_bytes(cfg, layer, 0)?]
    data_parts += [layer.keys, layer.values]
  }
  for layer in payload.tail {
    if layer.index in seen_indices or !validate_layer_data(cfg, layer, false, block_size) {
      return Err(error.failure("cache-shape"))
    }
    seen_indices += [layer.index]
    let kind = cfg.layer_types.get(layer.index)?
    if kind == "full_attention" {
      return Err(error.failure("cache-shape"))
    }
    descriptors += [descriptor_bytes(cfg, layer, 1)?]
    data_parts += [layer.keys, layer.values]
  }
  let body = bytes.concat(parts + descriptors + data_parts)
  let checksum = bytes.from_text(body.sha256().hex())
  Ok(bytes.concat([body, checksum]))
}

proc prepare_block_entry(s: Store, cfg: glimmer.Config, block: Int, ids: List[Int],
                         tokens: List[Int], pool: blocks.State, boundaries: List[Boundary],
                         cache: generation.Cache, seq: Int) -> Result[PreparedBlock, Error] {
  let bs = s.block_size
  let id = ids.get(block)?
  let row = pool.pool.get(id)?
  let hash_opt = row.hash
  if hash_opt == null {
    return Err(error.failure("cache-hash"))
  }
  let hash = hash_opt
  var parent: Str? = null
  if block > 0 {
    let parent_id = ids.get(block - 1)?
    let parent_row = pool.pool.get(parent_id)?
    parent = parent_row.hash
  }
  var full_layers: List[LayerData] = []
  var tail_layers: List[LayerData] = []
  for li in range(cfg.num_hidden_layers) {
    let kind = cfg.layer_types.get(li)?
    let layer = cache.layers.get(li)?
    if kind == "full_attention" {
      let start = block * bs
      let maybe_keys = layer.keys
      let maybe_values = layer.values
      if maybe_keys == null or maybe_values == null {
        return Err(error.failure("cache-shape"))
      }
      let keys = maybe_keys
      let values = maybe_values
      let key_bytes = tensor_le_bytes_hf(keys, start, bs)?
      let value_bytes = tensor_le_bytes_hf(values, start, bs)?
      full_layers += [LayerData(index: li, positions: bs, keys: key_bytes, values: value_bytes)]
    } else {
      var found: Boundary? = null
      for boundary in boundaries {
        if boundary.block == block {
          found = boundary
        }
      }
      if found == null {
        return Err(error.failure("boundary-missing"))
      }
      let boundary = found ?? found
      let data = layer_data_find(boundary.layers, li)?
      tail_layers += [data]
    }
  }
  let block_tokens = tokens[block * bs..(block + 1) * bs]
  let payload = BlockPayload(version: BLOCK_VERSION, hash: hash, parent: parent, model_id: s.model_id,
                             tokens: block_tokens, full: full_layers, tail: tail_layers, seq: seq)
  let encoded = encode_payload(cfg, payload)?
  let entry = Entry(hash: hash, parent: parent, tokens: block_tokens, full: full_layers,
                    tail: tail_layers, seq: seq, bytes: encoded.len())
  Ok(PreparedBlock(entry: entry, encoded: encoded))
}

proc parse_descriptor(data: Bytes, offset: Int, cfg: glimmer.Config) -> Result[LayerDesc, Error] {
  let index = bytes.unpack_le(data, 4, offset)?
  let kind = bytes.unpack_le(data, 1, offset + 4)?
  let key_dtype = bytes.unpack_le(data, 1, offset + 5)?
  let key_length = bytes.unpack_le(data, 4, offset + 6)?
  let key_heads = bytes.unpack_le(data, 4, offset + 10)?
  let key_dim = bytes.unpack_le(data, 4, offset + 14)?
  let value_dtype = bytes.unpack_le(data, 1, offset + 18)?
  let value_length = bytes.unpack_le(data, 4, offset + 19)?
  let value_heads = bytes.unpack_le(data, 4, offset + 23)?
  let value_dim = bytes.unpack_le(data, 4, offset + 27)?
  if index < 0 or index >= cfg.num_hidden_layers {
    return Err(error.failure("layer"))
  }
  if kind != 0 and kind != 1 {
    return Err(error.failure("layer"))
  }
  if key_dtype != value_dtype {
    return Err(error.failure("layer"))
  }
  let dtype = dtype_code(cfg.dtype)?
  if key_dtype != dtype {
    return Err(error.failure("layer"))
  }
  if key_heads != cfg.num_key_value_heads or value_heads != cfg.num_key_value_heads {
    return Err(error.failure("layer"))
  }
  if key_dim != cfg.head_dim or value_dim != cfg.head_dim {
    return Err(error.failure("layer"))
  }
  let expected_kind = if cfg.layer_types.get(index)? == "full_attention" { 0 } else { 1 }
  if kind != expected_kind {
    return Err(error.failure("layer"))
  }
  Ok(LayerDesc(index: index, kind: kind, key_dtype: key_dtype, key_length: key_length,
               key_heads: key_heads, key_dim: key_dim, value_dtype: value_dtype,
               value_length: value_length, value_heads: value_heads, value_dim: value_dim))
}

proc read_payload(store: Store, child: RelPath, hash_part: Str,
                  cfg: glimmer.Config) -> Result[BlockPayload, Error] {
  let info = store.root.stat(child)?
  let limit = max_block_bytes(cfg, store.block_size)?
  if info.size > limit {
    return Err(error.failure("oversized"))
  }
  if info.size < FIXED_HEADER_BYTES + CHECKSUM_BYTES {
    return Err(error.failure("header"))
  }
  let data = store.root.read_bytes(child)?
  let size = data.len()
  if size > limit {
    return Err(error.failure("oversized"))
  }
  if size < FIXED_HEADER_BYTES + CHECKSUM_BYTES {
    return Err(error.failure("header"))
  }
  let checksum_offset = size - CHECKSUM_BYTES
  let checksum_text = match data.slice(checksum_offset, CHECKSUM_BYTES).utf8() {
    Err(cause) => {
      return Err(error.failure("checksum"), cause: cause)
    },
    Ok(text) => text
  }
  if !hex_valid(checksum_text) {
    return Err(error.failure("checksum"))
  }
  if data.slice(0, checksum_offset).sha256().hex() != checksum_text {
    return Err(error.failure("checksum"))
  }
  if data.slice(0, 8) != BLOCK_MAGIC {
    return Err(error.failure("header"))
  }
  if bytes.unpack_le(data, 4, 8)? != BLOCK_VERSION {
    return Err(error.failure("header"))
  }
  let token_count = bytes.unpack_le(data, 4, 12)?
  let layer_count = bytes.unpack_le(data, 4, 16)?
  if token_count != store.block_size {
    return Err(error.failure("tokens"))
  }
  if layer_count != cfg.num_hidden_layers {
    return Err(error.failure("layer"))
  }
  if data.slice(20, 32) != raw_digest(store.model_id)? {
    return Err(error.failure("header"))
  }
  if !hex_valid(hash_part) or data.slice(52, 32) != raw_digest(hash_part)? {
    return Err(error.failure("header"))
  }
  let parent_flag = bytes.unpack_le(data, 1, 84)?
  var parent: Str? = null
  if parent_flag == 0 {
    if data.slice(85, 32) != bytes.zero(32)? {
      return Err(error.failure("header"))
    }
  } else if parent_flag == 1 {
    parent = data.slice(85, 32).hex()
  } else {
    return Err(error.failure("header"))
  }
  let seq = bytes.unpack_le(data, 8, 117)?
  if seq < 0 {
    return Err(error.failure("header"))
  }
  let tokens_offset = FIXED_HEADER_BYTES
  let desc_offset = tokens_offset + token_count * 4
  let payload_offset = desc_offset + layer_count * LAYER_DESC_BYTES
  if desc_offset > checksum_offset or payload_offset > checksum_offset {
    return Err(error.failure("layer"))
  }
  var tokens: List[Int] = []
  for i in range(token_count) {
    tokens += [bytes.unpack_le(data, 4, tokens_offset + i * 4)?]
  }
  var descriptors: List[LayerDesc] = []
  var seen_indices: List[Int] = []
  for i in range(layer_count) {
    let desc = parse_descriptor(data, desc_offset + i * LAYER_DESC_BYTES, cfg)?
    if desc.index in seen_indices {
      return Err(error.failure("layer"))
    }
    seen_indices += [desc.index]
    descriptors += [desc]
  }
  var cursor = payload_offset
  var full_layers: List[LayerData] = []
  var tail_layers: List[LayerData] = []
  for desc in descriptors {
    if desc.key_length < 1 or desc.key_length != desc.value_length {
      return Err(error.failure("layer"))
    }
    if desc.kind == 0 {
      if desc.key_length != store.block_size {
        return Err(error.failure("layer"))
      }
    } else {
      if desc.key_length > store.block_size or desc.key_length > cfg.sliding_window {
        return Err(error.failure("layer"))
      }
    }
    let width = cfg.num_key_value_heads * cfg.head_dim
    let itemsize = dtype_itemsize(cfg.dtype)?
    let byte_len = desc.key_length * width * itemsize
    if cursor + byte_len * 2 > checksum_offset {
      return Err(error.failure("layer"))
    }
    let keys = data.slice(cursor, byte_len)
    let values = data.slice(cursor + byte_len, byte_len)
    cursor += byte_len * 2
    let layer = LayerData(index: desc.index, positions: desc.key_length, keys: keys, values: values)
    if !validate_layer_data(cfg, layer, desc.kind == 0, store.block_size) {
      return Err(error.failure("layer"))
    }
    if desc.kind == 0 {
      full_layers += [layer]
    } else {
      tail_layers += [layer]
    }
  }
  if cursor != checksum_offset {
    return Err(error.failure("layer"))
  }
  Ok(BlockPayload(version: BLOCK_VERSION, hash: hash_part, parent: parent, model_id: store.model_id,
                  tokens: tokens, full: full_layers, tail: tail_layers, seq: seq))
}

proc plan_bound(store: Store) -> Result[BoundPlan, Error] {
  var s = store
  var evicted: List[Str] = []
  while s.entries.len() > s.max_persisted {
    var oldest_hash = ""
    var oldest_seq = -1
    for hash in s.entries.keys() {
      let entry = s.entries.get(hash)?
      if oldest_seq < 0 or entry.seq < oldest_seq {
        oldest_seq = entry.seq
        oldest_hash = hash
      }
    }
    if oldest_seq < 0 {
      break
    }
    let entry = s.entries.get(oldest_hash)?
    evicted += [oldest_hash]
    var pool = s.pool
    match s.block_ids.get(oldest_hash) {
      Err(_) => (),
      Ok(id) => {
        let released = blocks.release(pool, [id])
        pool = released.state
        let dropped = blocks.evict(pool, id)
        pool = dropped.state
      }
    }
    s.pool = pool
    s.entries = s.entries.remove(oldest_hash)
    s.block_ids = s.block_ids.remove(oldest_hash)
    s.hot = hot_drop(s.hot, oldest_hash)
    s.disk_bytes -= entry.bytes
    s.evictions += 1
  }
  Ok(BoundPlan(store: s, evicted: evicted))
}

# Entries kept in Store.entries hold block metadata only; a block's layer payload bytes live in
# its file and are read back only when a restore needs them (keeping every persisted block's
# payload in memory cost ~26 MiB per block: ~2.3 GiB for a 90-block session).
proc entry_meta(entry: Entry) -> Entry {
  let empty: List[LayerData] = []
  Entry(hash: entry.hash, parent: entry.parent, tokens: entry.tokens, full: empty, tail: empty,
        seq: entry.seq, bytes: entry.bytes)
}

proc entry_with_payload(store: Store, cfg: glimmer.Config, hash: Str) -> Result[Entry, Error] {
  let meta = match store.entries.get(hash) {
    Err(_) => {
      return Err(error.failure("cache-entry"))
    },
    Ok(value) => value
  }
  let path = block_rel(store, hash)?
  let payload = read_payload(store, path, hash, cfg)?
  Ok(Entry(hash: meta.hash, parent: meta.parent, tokens: meta.tokens, full: payload.full,
           tail: payload.tail, seq: meta.seq, bytes: meta.bytes))
}

proc restore_entry_file(root: FsRoot, cfg: glimmer.Config, store: Store, entry: Entry) -> Bool {
  let payload = BlockPayload(version: BLOCK_VERSION, hash: entry.hash, parent: entry.parent,
                             model_id: store.model_id, tokens: entry.tokens, full: entry.full,
                             tail: entry.tail, seq: entry.seq)
  match encode_payload(cfg, payload) {
    Err(_) => false,
    Ok(encoded) => {
      match block_rel(store, entry.hash) {
        Err(_) => false,
        Ok(path) => match root.write_atomic(path, encoded) {
          Err(_) => false,
          Ok(_) => true
        }
      }
    }
  }
}

proc recover(store: Store, cfg: glimmer.Config) -> Result[Store, Error] {
  var s = store
  let dir = dir_rel(s)?
  let listing = match s.root.children(dir) {
    Err(_) => {
      return Ok(s)
    },
    Ok(value) => value
  }
  var parsed: List[BlockPayload] = []
  for child in listing.children {
    let name = child.name()
    if !block_name(name) {
      continue
    }
    let hash_part = name.byte_slice(6, name.byte_len() - 10)
    if !hex_valid(hash_part) {
      match s.root.remove(child) {
        Err(_) => (),
        Ok(_) => ()
      }
      s.corrupt += 1
      continue
    }
    match read_payload(s, child, hash_part, cfg) {
      Err(_) => {
        match s.root.remove(child) {
          Err(_) => (),
          Ok(_) => ()
        }
        s.corrupt += 1
      },
      Ok(value) => {
        parsed += [value]
      }
    }
  }
  let ordered = parsed |> sort-by { .seq }
  for payload in ordered {
    var chain_id: Int? = null
    var parent_ok = payload.parent == null
    if let parent = payload.parent {
      match s.entries.get(parent) {
        Err(_) => (),
        Ok(_) => {
          parent_ok = true
        }
      }
    }
    if !parent_ok {
      let path = block_rel(s, payload.hash)?
      match s.root.remove(path) {
        Err(_) => (),
        Ok(_) => ()
      }
      s.corrupt += 1
      continue
    }
    var pool = s.pool
    let prefix_tokens: List[Int] = payload.tokens
    let allocated = blocks.allocate(pool, 1)
    pool = allocated.state
    var ids: List[Int] = []
    var has_ids = false
    if let picked = allocated.blocks {
      ids = picked
      has_ids = true
    }
    if !has_ids {
      let path = block_rel(s, payload.hash)?
      match s.root.remove(path) {
        Err(_) => (),
        Ok(_) => ()
      }
      s.corrupt += 1
      continue
    }
    var published = pool
    if payload.parent == null {
      published = blocks.publish(pool, ids, prefix_tokens, 0, 1)?
    } else {
      let parent_hash = payload.parent ?? ""
      let parent_entry = s.entries.get(parent_hash)?
      let parent_id = s.block_ids.get(parent_hash)?
      published = blocks.publish(pool, [parent_id] + ids, parent_entry.tokens + prefix_tokens, 1, 2)?
    }
    let new_id = ids.get(0)?
    let computed = published.pool.get(new_id)?.hash
    if computed != payload.hash {
      let dropped = blocks.release(published, ids)
      published = dropped.state
      let evicted = blocks.evict(published, new_id)
      published = evicted.state
      s.pool = published
      let path = block_rel(s, payload.hash)?
      match s.root.remove(path) {
        Err(_) => (),
        Ok(_) => ()
      }
      s.corrupt += 1
      continue
    }
    s.pool = published
    let empty: List[LayerData] = []
    let entry = Entry(hash: payload.hash, parent: payload.parent, tokens: payload.tokens,
                      full: empty, tail: empty, seq: payload.seq, bytes: 0)
    s.entries = s.entries.set(payload.hash, entry)
    s.block_ids = s.block_ids.set(payload.hash, new_id)
    if payload.seq > s.clock {
      s.clock = payload.seq
    }
  }
  for hash in s.entries.keys() {
    let entry = s.entries.get(hash)?
    match s.root.stat(block_rel(s, hash)?) {
      Err(_) => (),
      Ok(info) => {
        s.disk_bytes += info.size
        s.entries = s.entries.set(hash, Entry(hash: entry.hash, parent: entry.parent, tokens: entry.tokens,
          full: entry.full, tail: entry.tail, seq: entry.seq, bytes: info.size))
      }
    }
  }
  let planned = plan_bound(s)?
  for hash in planned.evicted {
    let path = block_rel(planned.store, hash)?
    match planned.store.root.remove(path) {
      Err(cause) => {
        return Err(error.failure("cache-remove"), cause: cause)
      },
      Ok(_) => ()
    }
  }
  Ok(planned.store)
}

## Open or create a persistent prefix store for one model identity.
export proc open_store(root: FsRoot, model: Str, model_id: Str, cfg: glimmer.Config,
                       block_size: Int, max_blocks: Int, initial_blocks: Int,
                       max_persisted: Int) -> Result[Store, Error] {
  if max_persisted < 1 {
    return Err(error.failure("cache-config"))
  }
  let pool = blocks.start(block_size, max_blocks, initial_blocks, model)?
  let no_entries: Map[Str, Entry] = map.empty()
  let no_ids: Map[Str, Int] = map.empty()
  var store = Store(root: root, model: model, model_id: model_id, dir: "model-" + model_id,
                    block_size: block_size, max_persisted: max_persisted, pool: pool,
                    entries: no_entries, block_ids: no_ids, clock: 0, disk_bytes: 0,
                    hits: 0, misses: 0, evictions: 0, stored: 0, restored: 0, corrupt: 0,
                    invalidated: 0, hot: hot_empty())
  let dir = dir_rel(store)?
  match root.mkdir(dir) {
    Err(_) => (),
    Ok(_) => ()
  }
  let id_path = identity_rel(store)?
  let wanted = Identity(version: 4, model_id: model_id, model: model, block_size: block_size)
  var fresh = true
  var mismatch = false
  match root.read_text(id_path) {
    Err(_) => (),
    Ok(text) => {
      match json.decode(text) {
        Err(_) => {
          mismatch = true
        },
        Ok(decoded) => {
          match decoded.require(Identity) {
            Err(_) => {
              mismatch = true
            },
            Ok(existing) => {
              if existing.version != 4 or existing.model_id != model_id or existing.model != model
                 or existing.block_size != block_size {
                mismatch = true
              } else {
                fresh = false
              }
            }
          }
        }
      }
    }
  }
  if mismatch {
    store.invalidated += 1
    match root.children(dir) {
      Err(_) => (),
      Ok(listing) => {
        for child in listing.children {
          let name = child.name()
          if name.starts_with("block-") and (name.ends_with(".bin") or name.ends_with(".json")) {
            match root.remove(child) {
              Err(_) => (),
              Ok(_) => ()
            }
          }
        }
      }
    }
  }
  root.write_atomic(id_path, json.encode(wanted)?)?
  if fresh {
    return Ok(store)
  }
  recover(store, cfg)
}

## Look up the longest cached full-block prefix of the token list.
export proc lookup(store: Store, tokens: List[Int]) -> Match {
  let before = store.pool.misses
  let found = blocks.lookup(store.pool, tokens)
  let bs = store.block_size
  let total_full = tokens.len() / bs
  var s = store
  s.pool = found.state
  s.hits += found.blocks.len()
  for hash in found.hashes {
    match s.entries.get(hash) {
      Err(_) => (),
      Ok(entry) => {
        s.clock += 1
        s.entries = s.entries.set(hash, Entry(hash: entry.hash, parent: entry.parent,
          tokens: entry.tokens, full: entry.full, tail: entry.tail, seq: s.clock, bytes: entry.bytes))
      }
    }
  }
  var miss_count = found.state.misses - before
  if found.blocks.len() < total_full and miss_count == 0 {
    miss_count = 1
  }
  s.misses += miss_count
  Match(store: s, matched: found.tokens, hashes: found.hashes, ids: found.blocks)
}

## Restore the KV cache for a matched full-block prefix, optionally extended by `matched - base`
## trailing tokens from the hot tail record (hot-only partial block rows, never persisted). With
## a hot budget configured, hot blocks and the tail are concatenated directly in cache layout,
## disk blocks are decoded per block and promoted; outputs are bit-identical between hot and
## disk blocks.
export proc restore(store: Store, cfg: glimmer.Config, matched: Int, hashes: List[Str],
                    device: Str, tail_choice: HotTail?) -> Result[Restored, Error] {
  let bs = store.block_size
  if matched == 0 {
    return Ok(Restored(store: store, cache: generation.cache_empty(cfg), matched: 0, hashes: hashes))
  }
  let base = hashes.len() * bs
  if matched < base {
    return Err(error.failure("cache-match"))
  }
  let tail_used = matched - base
  let kv_heads = cfg.num_key_value_heads
  let head_dim = cfg.head_dim
  var hot = store.hot
  let use_hot = hot.budget > 0
  if tail_used > 0 and !use_hot {
    return Err(error.failure("cache-tail"))
  }
  var full_tail: List[HotLayer] = []
  var slide_tail: List[HotLayer] = []
  var tail_tokens_len = 0
  if tail_used > 0 {
    let parent: Str? = if hashes.len() > 0 { hashes.get(hashes.len() - 1)? } else { null }
    var tail_ok = false
    if let tail = tail_choice {
      tail_ok = hot_tail_valid(tail, cfg, device, parent, tail_used)?
      if tail_ok {
        full_tail = tail.full
        slide_tail = tail.tail
        tail_tokens_len = tail.tokens.len()
      }
    }
    if !tail_ok {
      return Err(error.failure("cache-tail"))
    }
  }
  var hot_flags: List[Bool] = []
  var hot_count = 0
  for hash in hashes {
    var flag = false
    if use_hot {
      match hot.blocks.get(hash) {
        Err(_) => (),
        Ok(block) => {
          if hot_block_valid(block, cfg, device, bs) {
            flag = true
          } else {
            hot = hot_drop(hot, hash)
          }
        }
      }
    }
    if flag {
      hot_count += 1
    }
    hot_flags += [flag]
  }
  let all_hot = use_hot and hot_count == hashes.len()
  let per_block = use_hot and !all_hot
  var disk_entries: Map[Str, Entry] = map.empty()
  if !all_hot {
    for idx in range(hashes.len()) {
      if !hot_flags.get(idx)? {
        let hash = hashes.get(idx)?
        let entry = entry_with_payload(store, cfg, hash)?
        disk_entries = disk_entries.set(hash, entry)
      }
    }
  }
  var promo_full: Map[Str, List[HotLayer]] = map.empty()
  var promo_tail: Map[Str, List[HotLayer]] = map.empty()
  var layers: List[generation.LayerCache] = []
  for li in range(cfg.num_hidden_layers) {
    let kind = cfg.layer_types.get(li)?
    if kind == "full_attention" {
      if all_hot {
        var key_parts: List[Tensor] = []
        var value_parts: List[Tensor] = []
        for hash in hashes {
          let block = hot.blocks.get(hash)?
          let item = hot_layer_find(block.full, li)?
          key_parts += [item.keys]
          value_parts += [item.values]
        }
        if tail_used > 0 {
          let titem = hot_layer_find(full_tail, li)?
          key_parts += [tensor.slice(titem.keys, 1, 0, tail_used)?]
          value_parts += [tensor.slice(titem.values, 1, 0, tail_used)?]
          # Pad to the next append's capacity so the first continuation token appends in place.
          let pad = generation.kv_capacity(matched + 1) - matched
          if pad > 0 {
            key_parts += [tensor.zeros([kv_heads, pad, head_dim], cfg.dtype, device)?]
            value_parts += [tensor.zeros([kv_heads, pad, head_dim], cfg.dtype, device)?]
          }
        }
        let khf = tensor.concatenate(key_parts, 1)?
        let vhf = tensor.concatenate(value_parts, 1)?
        layers += [generation.LayerCache(keys: khf, values: vhf, length: matched)]
      } else if !per_block {
        var key_parts: List[Bytes] = []
        var value_parts: List[Bytes] = []
        for hash in hashes {
          let entry = match disk_entries.get(hash) {
            Err(_) => {
              return Err(error.failure("cache-entry"))
            },
            Ok(value) => value
          }
          let data = layer_data_find(entry.full, li)?
          key_parts += [data.keys]
          value_parts += [data.values]
        }
        let kt = tensor.from_le_bytes([matched, kv_heads, head_dim], cfg.dtype, bytes.concat(key_parts), device)?
        let vt = tensor.from_le_bytes([matched, kv_heads, head_dim], cfg.dtype, bytes.concat(value_parts), device)?
        # Full-attention caches are head-first [kv_heads, length, dim].
        let khf = tensor.transpose(kt, [1, 0, 2])?
        let vhf = tensor.transpose(vt, [1, 0, 2])?
        layers += [generation.LayerCache(keys: khf, values: vhf, length: matched)]
      } else {
        var key_parts: List[Tensor] = []
        var value_parts: List[Tensor] = []
        for idx in range(hashes.len()) {
          let hash = hashes.get(idx)?
          if hot_flags.get(idx)? {
            let block = hot.blocks.get(hash)?
            let item = hot_layer_find(block.full, li)?
            key_parts += [item.keys]
            value_parts += [item.values]
          } else {
            let entry = match disk_entries.get(hash) {
              Err(_) => {
                return Err(error.failure("cache-entry"))
              },
              Ok(value) => value
            }
            let data = layer_data_find(entry.full, li)?
            let khf_b = hf_decode(data.keys, data.positions, kv_heads, head_dim, cfg.dtype, device)?
            let vhf_b = hf_decode(data.values, data.positions, kv_heads, head_dim, cfg.dtype, device)?
            key_parts += [khf_b]
            value_parts += [vhf_b]
            let existing_f = promo_full.get(hash) ?? []
            promo_full = promo_full.set(hash, existing_f + [HotLayer(index: li, positions: data.positions, keys: khf_b, values: vhf_b)])
          }
        }
        if tail_used > 0 {
          let titem = hot_layer_find(full_tail, li)?
          key_parts += [tensor.slice(titem.keys, 1, 0, tail_used)?]
          value_parts += [tensor.slice(titem.values, 1, 0, tail_used)?]
          # Pad to the next append's capacity so the first continuation token appends in place.
          let pad = generation.kv_capacity(matched + 1) - matched
          if pad > 0 {
            key_parts += [tensor.zeros([kv_heads, pad, head_dim], cfg.dtype, device)?]
            value_parts += [tensor.zeros([kv_heads, pad, head_dim], cfg.dtype, device)?]
          }
        }
        let khf = tensor.concatenate(key_parts, 1)?
        let vhf = tensor.concatenate(value_parts, 1)?
        layers += [generation.LayerCache(keys: khf, values: vhf, length: matched)]
      }
    } else {
      # A block stores only its own positions; rebuild the sliding window from the last matched
      # blocks, newest first, plus the hot tail rows when the match extends into the tail.
      let window = cfg.sliding_window
      let take = smaller(matched, window)
      if !use_hot {
        var collected = 0
        var key_parts: List[Bytes] = []
        var value_parts: List[Bytes] = []
        var cursor = hashes.len()
        while cursor > 0 and collected < window {
          cursor -= 1
          let hash = hashes.get(cursor)?
          let entry = match disk_entries.get(hash) {
            Err(_) => {
              return Err(error.failure("cache-entry"))
            },
            Ok(value) => value
          }
          let data = layer_data_find(entry.tail, li)?
          key_parts = [data.keys] + key_parts
          value_parts = [data.values] + value_parts
          collected += data.positions
        }
        if collected < take {
          return Err(error.failure("cache-shape"))
        }
        var kt = tensor.from_le_bytes([collected, kv_heads, head_dim], cfg.dtype, bytes.concat(key_parts), device)?
        var vt = tensor.from_le_bytes([collected, kv_heads, head_dim], cfg.dtype, bytes.concat(value_parts), device)?
        if collected > take {
          kt = tensor.slice(kt, 0, collected - take, collected)?
          vt = tensor.slice(vt, 0, collected - take, collected)?
        }
        let ring_k = ring_from_temporal(kt, take, matched, kv_heads, window, head_dim, cfg.dtype, device)?
        let ring_v = ring_from_temporal(vt, take, matched, kv_heads, window, head_dim, cfg.dtype, device)?
        layers += [generation.LayerCache(keys: ring_k, values: ring_v, length: take)]
      } else {
        var tail_rows = 0
        if tail_used > 0 {
          tail_rows = smaller(tail_used, window)
        }
        let need_blocks = take - tail_rows
        var key_parts: List[Tensor] = []
        var value_parts: List[Tensor] = []
        if need_blocks > 0 {
          var collected = 0
          var block_key_rows: List[Tensor] = []
          var block_value_rows: List[Tensor] = []
          var cursor = hashes.len()
          while cursor > 0 and collected < need_blocks {
            cursor -= 1
            let hash = hashes.get(cursor)?
            if hot_flags.get(cursor)? {
              let block = hot.blocks.get(hash)?
              let item = hot_layer_find(block.tail, li)?
              block_key_rows = [item.keys] + block_key_rows
              block_value_rows = [item.values] + block_value_rows
              collected += item.positions
            } else {
              let entry = match disk_entries.get(hash) {
                Err(_) => {
                  return Err(error.failure("cache-entry"))
                },
                Ok(value) => value
              }
              let data = layer_data_find(entry.tail, li)?
              let khf_b = hf_decode(data.keys, data.positions, kv_heads, head_dim, cfg.dtype, device)?
              let vhf_b = hf_decode(data.values, data.positions, kv_heads, head_dim, cfg.dtype, device)?
              block_key_rows = [khf_b] + block_key_rows
              block_value_rows = [vhf_b] + block_value_rows
              collected += data.positions
              let existing_t = promo_tail.get(hash) ?? []
              promo_tail = promo_tail.set(hash, existing_t + [HotLayer(index: li, positions: data.positions, keys: khf_b, values: vhf_b)])
            }
          }
          if collected < need_blocks {
            return Err(error.failure("cache-shape"))
          }
          var bk = tensor.concatenate(block_key_rows, 1)?
          var bv = tensor.concatenate(block_value_rows, 1)?
          if collected > need_blocks {
            bk = tensor.slice(bk, 1, collected - need_blocks, collected)?
            bv = tensor.slice(bv, 1, collected - need_blocks, collected)?
          }
          key_parts += [bk]
          value_parts += [bv]
        }
        if tail_rows > 0 {
          let titem = hot_layer_find(slide_tail, li)?
          let idx0 = tail_used - tail_rows - tail_tokens_len + titem.positions
          if idx0 < 0 {
            return Err(error.failure("cache-tail"))
          }
          let tk = tensor.slice(titem.keys, 1, idx0, idx0 + tail_rows)?
          let tv = tensor.slice(titem.values, 1, idx0, idx0 + tail_rows)?
          key_parts += [tk]
          value_parts += [tv]
        }
        if key_parts.len() == 0 {
          return Err(error.failure("cache-shape"))
        }
        let kt = tensor.concatenate(key_parts, 1)?
        let vt = tensor.concatenate(value_parts, 1)?
        let ring_k = ring_from_headfirst(kt, take, matched, kv_heads, window, head_dim, cfg.dtype, device)?
        let ring_v = ring_from_headfirst(vt, take, matched, kv_heads, window, head_dim, cfg.dtype, device)?
        layers += [generation.LayerCache(keys: ring_k, values: ring_v, length: take)]
      }
    }
  }
  var s = store
  s.restored += hashes.len()
  if use_hot {
    hot.hits += hot_count
    hot.misses += hashes.len() - hot_count
    if tail_used > 0 {
      hot.tail_hits += 1
      hot.tail_tokens += tail_used
    }
    for idx in range(hashes.len()) {
      let hash = hashes.get(idx)?
      if hot_flags.get(idx)? {
        hot = hot_touch(hot, hash)
      } else {
        let full_layers = promo_full.get(hash) ?? []
        let decoded_tail = promo_tail.get(hash) ?? []
        var tail_layers: List[HotLayer] = []
        for li in range(cfg.num_hidden_layers) {
          let kind = cfg.layer_types.get(li)?
          if kind == "full_attention" {
            continue
          }
          var present = false
          for item in decoded_tail {
            if item.index == li {
              tail_layers += [item]
              present = true
            }
          }
          if !present {
            let entry = match disk_entries.get(hash) {
              Err(_) => {
                return Err(error.failure("cache-entry"))
              },
              Ok(value) => value
            }
            let data = layer_data_find(entry.tail, li)?
            let khf_b = hf_decode(data.keys, data.positions, kv_heads, head_dim, cfg.dtype, device)?
            let vhf_b = hf_decode(data.values, data.positions, kv_heads, head_dim, cfg.dtype, device)?
            tail_layers += [HotLayer(index: li, positions: data.positions, keys: khf_b, values: vhf_b)]
          }
        }
        let block = HotBlock(hash: hash, device: device, full: full_layers, tail: tail_layers,
                             bytes: hot_layers_bytes(full_layers, tail_layers)?, touched: 0)
        hot = hot_promote(hot, block)
      }
    }
    s.hot = hot
  }
  Ok(Restored(store: s, cache: generation.Cache(layers: layers, offset: matched), matched: matched,
              hashes: hashes))
}

## Capture each sliding layer's own block positions at the current cache offset.
## Snapshot the sliding-window ring rows of block `block` (positions ending at the block end).
## The cache offset may be past the block end by up to `sliding_window - block_size` positions:
## prefills cross block boundaries mid-chunk (and restores may start non-aligned), so the ring
## is read at the block end rather than only when the offset lands on it.
export proc capture(cfg: glimmer.Config, cache: generation.Cache, block_size: Int,
                    block: Int) -> Result[Boundary, Error] {
  let offset = cache.offset
  let end = (block + 1) * block_size
  if block < 0 or end <= 0 or end > offset {
    return Err(error.failure("boundary-offset"))
  }
  var layers: List[LayerData] = []
  for li in range(cfg.num_hidden_layers) {
    let kind = cfg.layer_types.get(li)?
    if kind == "full_attention" {
      continue
    }
    let layer = cache.layers.get(li)?
    if layer.length == 0 {
      continue
    }
    let maybe_keys = layer.keys
    let maybe_values = layer.values
    if maybe_keys == null or maybe_values == null {
      return Err(error.failure("cache-shape"))
    }
    let keys = maybe_keys
    let values = maybe_values
    let take = smaller(smaller(end, cfg.sliding_window), block_size)
    let key_bytes = ring_tail_bytes(keys, end, take, cfg.sliding_window)?
    let value_bytes = ring_tail_bytes(values, end, take, cfg.sliding_window)?
    layers += [LayerData(index: li, positions: take, keys: key_bytes, values: value_bytes)]
  }
  Ok(Boundary(block: block, layers: layers))
}

## Persist every complete new full block of the token sequence from the cache.
export proc commit(store: Store, cfg: glimmer.Config, tokens: List[Int], cache: generation.Cache,
                   boundaries: List[Boundary], device: Str) -> Result[Store, Error] {
  let bs = store.block_size
  let total_blocks = tokens.len() / bs
  if total_blocks == 0 or total_blocks * bs > cache.offset {
    return Ok(store)
  }
  let found = blocks.lookup(store.pool, tokens)
  let cached_blocks = found.tokens / bs
  if cached_blocks >= total_blocks {
    # Every block is already persisted (committed during prefill or by an earlier request); the
    # trailing partial-block rows still belong in the hot tail record.
    var existing = store
    if existing.hot.budget > 0 and tokens.len() > total_blocks * bs {
      let last_id = found.blocks.get(total_blocks - 1)?
      let last_row = existing.pool.pool.get(last_id)?
      match hot_tail_from_commit(existing.model, cfg, cache, bs, total_blocks, last_row.hash,
                                 tokens[total_blocks * bs..], device) {
        Err(_) => (),
        Ok(tail) => {
          var hot = existing.hot
          hot = hot_install_tail(hot, tail)
          existing.hot = hot
        }
      }
    }
    return Ok(existing)
  }
  let fresh = total_blocks - cached_blocks
  let allocated = blocks.allocate(found.state, fresh)
  var new_ids: List[Int] = []
  var allocated_ok = false
  if let picked = allocated.blocks {
    new_ids = picked
    allocated_ok = true
  }
  if !allocated_ok {
    return Err(error.failure("cache-allocate"))
  }
  let ids = found.blocks + new_ids
  let published = blocks.publish(allocated.state, ids, tokens, cached_blocks, total_blocks)?
  var candidate = store
  candidate.pool = published
  var prepared: List[PreparedBlock] = []
  var seq = candidate.clock + 1
  for block in range(cached_blocks, total_blocks) {
    let item = prepare_block_entry(candidate, cfg, block, ids, tokens, published, boundaries, cache, seq)?
    prepared += [item]
    seq += 1
  }
  var entries = candidate.entries
  var block_ids = candidate.block_ids
  for i in range(prepared.len()) {
    let entry = prepared.get(i)?.entry
    let id = ids.get(cached_blocks + i)?
    entries = entries.set(entry.hash, entry_meta(entry))
    block_ids = block_ids.set(entry.hash, id)
    candidate.disk_bytes += entry.bytes
    candidate.stored += 1
    candidate.clock += 1
  }
  candidate.entries = entries
  candidate.block_ids = block_ids
  let planned = plan_bound(candidate)?
  let final = planned.store
  var written: List[Str] = []
  var write_error: Error? = null
  for i in range(prepared.len()) {
    let item = prepared.get(i)?
    let path = block_rel(store, item.entry.hash)?
    match store.root.write_atomic(path, item.encoded) {
      Err(cause) => {
        write_error = cause
      },
      Ok(_) => {
        written += [item.entry.hash]
      }
    }
    if write_error != null {
      break
    }
  }
  if write_error != null {
    for hash in written {
      let path = block_rel(store, hash)?
      match store.root.remove(path) {
        Err(_) => (),
        Ok(_) => ()
      }
    }
    let cause = write_error ?? error.failure("cache-write")
    return Err(error.failure("cache-write"), cause: cause)
  }
  var removed_old: List[Str] = []
  var removed_payloads: Map[Str, Entry] = map.empty()
  for hash in planned.evicted {
    let path = block_rel(store, hash)?
    # Read the evicted block's payload before removing it so a later removal failure can restore it.
    match entry_with_payload(store, cfg, hash) {
      Err(_) => (),
      Ok(entry) => {
        removed_payloads = removed_payloads.set(hash, entry)
      }
    }
    match store.root.remove(path) {
      Err(cause) => {
        for new_hash in written {
          let new_path = block_rel(store, new_hash)?
          match store.root.remove(new_path) {
            Err(_) => (),
            Ok(_) => ()
          }
        }
        for old_hash in removed_old {
          let entry = match removed_payloads.get(old_hash) {
            Err(_) => {
              continue
            },
            Ok(value) => value
          }
          let _restored = restore_entry_file(store.root, cfg, store, entry)
        }
        return Err(error.failure("cache-remove"), cause: cause)
      },
      Ok(_) => {
        removed_old += [hash]
      }
    }
  }
  var filled = final
  if filled.hot.budget > 0 {
    var hot = filled.hot
    for i in range(prepared.len()) {
      let item = prepared.get(i)?
      match hot_block_from_commit(cfg, cache, bs, cached_blocks + i, item.entry, device) {
        Err(_) => (),
        Ok(block) => {
          hot = hot_insert(hot, block)
        }
      }
    }
    let consumed = total_blocks * bs
    if tokens.len() > consumed {
      let last_id = ids.get(total_blocks - 1)?
      let last_row = published.pool.get(last_id)?
      match hot_tail_from_commit(filled.model, cfg, cache, bs, total_blocks, last_row.hash,
                                 tokens[consumed..], device) {
        Err(_) => (),
        Ok(tail) => {
          hot = hot_install_tail(hot, tail)
        }
      }
    }
    filled.hot = hot
  }
  Ok(filled)
}

# Build a hot block from the live cache: full layers snapshot the block's rows, sliding layers
# decode the captured block positions once.
proc hot_block_from_commit(cfg: glimmer.Config, cache: generation.Cache, bs: Int, block: Int,
                           entry: Entry, device: Str) -> Result[HotBlock, Error] {
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  var full_layers: List[HotLayer] = []
  var tail_layers: List[HotLayer] = []
  for li in range(cfg.num_hidden_layers) {
    let kind = cfg.layer_types.get(li)?
    if kind == "full_attention" {
      let layer = cache.layers.get(li)?
      let maybe_keys = layer.keys
      let maybe_values = layer.values
      if maybe_keys == null or maybe_values == null {
        return Err(error.failure("cache-shape"))
      }
      let keys = maybe_keys
      let values = maybe_values
      let kpart = tensor.slice(keys, 1, block * bs, (block + 1) * bs)?
      let vpart = tensor.slice(values, 1, block * bs, (block + 1) * bs)?
      let kcopy = hot_snapshot(kpart)?
      let vcopy = hot_snapshot(vpart)?
      full_layers += [HotLayer(index: li, positions: bs, keys: kcopy, values: vcopy)]
    } else {
      let data = layer_data_find(entry.tail, li)?
      let keys = hf_decode(data.keys, data.positions, kv_heads, dim, cfg.dtype, device)?
      let values = hf_decode(data.values, data.positions, kv_heads, dim, cfg.dtype, device)?
      tail_layers += [HotLayer(index: li, positions: data.positions, keys: keys, values: values)]
    }
  }
  let bytes_total = hot_layers_bytes(full_layers, tail_layers)?
  Ok(HotBlock(hash: entry.hash, device: device, full: full_layers, tail: tail_layers,
              bytes: bytes_total, touched: 0))
}

## Store statistics.
export proc stats(store: Store) -> PrefixStats {
  PrefixStats(hits: store.hits, misses: store.misses, evictions: store.evictions, stored: store.stored,
              restored: store.restored, corrupt: store.corrupt, invalidated: store.invalidated,
              blocks: store.entries.len(), disk_bytes: store.disk_bytes)
}

# Block-aligned token prefix that `prompt` shares with any request the server has not finished
# prefilling (waiting or prefilling): those lanes commit their prompt blocks as they go.
proc pending_shared_prefix(s: Session, prompt: List[Int]) -> Result[Int, Error] {
  let bs = s.store.block_size
  var best = 0
  for id in s.server.admit.waiting {
    let other = s.prompts.get(id) ?? []
    let limit = smaller(prompt.len(), other.len())
    var common = 0
    while common < limit and prompt.get(common)? == other.get(common)? {
      common += 1
    }
    let shared = (common / bs) * bs
    if shared > best {
      best = shared
    }
  }
  for id in s.server.admit.prefilling {
    let other = s.prompts.get(id) ?? []
    let limit = smaller(prompt.len(), other.len())
    var common = 0
    while common < limit and prompt.get(common)? == other.get(common)? {
      common += 1
    }
    let shared = (common / bs) * bs
    if shared > best {
      best = shared
    }
  }
  Ok(best)
}

proc stored_prefix_tokens(store: Store, prompt: List[Int]) -> Int {
  match blocks.lookup(store.pool, prompt) {
    Err(_) => 0,
    Ok(found) => found.tokens
  }
}

# True while a not-yet-prefilled lane shares a full block prefix with `prompt` whose blocks are
# not all in the store yet; the request is held until they are committed.
proc shared_prefix_blocked(s: Session, prompt: List[Int]) -> Result[Bool, Error] {
  let shared = pending_shared_prefix(s, prompt)?
  if shared == 0 {
    return Ok(false)
  }
  Ok(stored_prefix_tokens(s.store, prompt) < shared)
}

## Submit a chat request through the prefix store, restoring a matched prefix cache. A request
## that shares a block prefix with a lane that is still waiting or prefilling is held until
## those blocks are committed, then looked up at admission so it restores them.
export proc session_submit(session: Session, id: Str, body: Str, cfg: glimmer.Config,
                           device: Str) -> Result[Session, Error] {
  var s = session
  let request = server.parse_server_request(s.server, body)?
  if request.model != s.server.model {
    return Err(error.failure("request-model"))
  }
  if s.server.chunk < 1 or s.store.block_size % s.server.chunk != 0 {
    return Err(error.failure("cache-chunk"))
  }
  let prompt = server.request_prompt(s.server.tok, request)?
  s.committed = s.committed.set(id, false)
  if s.deferred.len() < 32 and shared_prefix_blocked(s, prompt)? {
    s.deferred = s.deferred + [Deferred(id: id, request: request, prompt: prompt, waited: 0)]
    return Ok(s)
  }
  submit_lookup(s, id, request, prompt, cfg, device)
}

# Look up the prompt prefix in the store and submit the request restored to it (or fresh).
proc submit_lookup(session: Session, id: Str, request: server.ChatRequest, prompt: List[Int],
                   cfg: glimmer.Config, device: Str) -> Result[Session, Error] {
  var s = session
  let match_result = lookup(s.store, prompt)
  s.store = match_result.store
  var srv = s.server
  var matched = match_result.matched
  var hashes = match_result.hashes
  if matched >= prompt.len() and matched > 0 {
    matched -= s.store.block_size
    hashes = hashes[0..hashes.len() - 1]
  }
  let no_tail: HotTail? = null
  var tail_used: HotTail? = no_tail
  if s.store.hot.budget > 0 and matched < prompt.len() - 1 {
    let pick = tail_match(s.store, cfg, prompt, matched, hashes, device)?
    matched += pick.common
    tail_used = pick.tail
  }
  if matched > 0 {
    let restored = restore(s.store, cfg, matched, hashes, device, tail_used)?
    s.store = restored.store
    srv = server.submit_restored_parsed(srv, id, request, prompt, matched, restored.cache)?
  } else {
    srv = server.submit_parsed(srv, id, request, prompt)?
  }
  s.server = srv
  s.prompts = s.prompts.set(id, prompt)
  s.boundaries = s.boundaries.set(id, [])
  s.matched_tokens = s.matched_tokens.set(id, matched)
  s.prefix_committed = s.prefix_committed.set(id, matched / s.store.block_size)
  s.matched = matched
  Ok(s)
}

type TailPick = {common: Int, tail: HotTail?}

# Longest token-prefix continuation of prompt[base..] against any hot tail of this parent chain,
# capped to keep at least one prompt token pending for the first logits.
proc tail_match(store: Store, cfg: glimmer.Config, prompt: List[Int], base: Int,
                hashes: List[Str], device: Str) -> Result[TailPick, Error] {
  let none: HotTail? = null
  if base % store.block_size != 0 or base > prompt.len() {
    return Ok(TailPick(common: 0, tail: none))
  }
  let parent: Str? = if hashes.len() > 0 { hashes.get(hashes.len() - 1)? } else { null }
  let rest = prompt[base..]
  let window = cfg.sliding_window
  var best = 0
  var chosen = none
  for tail in store.hot.tails {
    if tail.device == device and tail.parent == parent {
      let limit = smaller(rest.len(), tail.tokens.len())
      var common = 0
      while common < limit and rest.get(common)? == tail.tokens.get(common)? {
        common += 1
      }
      if base + common >= prompt.len() {
        common -= 1
      }
      let r = tail.tokens.len()
      let take_t = smaller(r, window)
      var ok = true
      if r > window and common != r {
        ok = false
      }
      if common < 1 or common <= r - take_t {
        ok = false
      }
      if ok and common > best {
        best = common
        chosen = tail
      }
    }
  }
  Ok(TailPick(common: best, tail: chosen))
}

proc append_boundary(items: List[Boundary], boundary: Boundary) -> List[Boundary] {
  var out = items
  var present = false
  for item in items {
    if item.block == boundary.block {
      present = true
    }
  }
  if !present {
    out += [boundary]
  }
  out
}

# Apply a ticked server: capture boundaries, commit completed requests, retire replaced caches.
proc session_accept(session: Session, ticked: server.Server, cfg: glimmer.Config,
                    device: Str) -> Result[Session, Error] {
  let prior_server = session.server
  var s = session
  s.server = ticked
  let bs = s.store.block_size
  for id in s.server.requests.keys() {
    let slot = s.server.requests.get(id)?
    let offset = slot.gen.cache.offset
    let restored = s.matched_tokens.get(id) ?? 0
    let restored_blocks = restored / bs
    let done_blocks = offset / bs
    if done_blocks > restored_blocks {
      var boundaries = s.boundaries.get(id) ?? []
      for block in range(restored_blocks, done_blocks) {
        var present = false
        for item in boundaries {
          if item.block == block {
            present = true
          }
        }
        if !present {
          let boundary = capture(cfg, slot.gen.cache, bs, block)?
          boundaries = append_boundary(boundaries, boundary)
        }
      }
      s.boundaries = s.boundaries.set(id, boundaries)
    }
    if slot.closed {
      let already = s.committed.get(id) ?? false
      if !already and (slot.finish_reason == "stop" or slot.finish_reason == "length"
                       or slot.finish_reason == "tool_calls") {
        let prompt = s.prompts.get(id) ?? []
        let tokens = prompt + slot.gen.tokens
        let boundaries = s.boundaries.get(id) ?? []
        if tokens.len() >= bs and slot.gen.cache.offset >= (tokens.len() / bs) * bs {
          s.store = commit(s.store, cfg, tokens, slot.gen.cache, boundaries, device)?
        }
      }
      s.committed = s.committed.set(id, true)
      # Drop the boundary snapshots (tens of MB per committed block) once the slot is closed;
      # the small per-request counters stay for inspection (matched_tokens, prompts).
      s.boundaries = s.boundaries.remove(id)
      s.prefix_committed = s.prefix_committed.remove(id)
      continue
    }
    # Commit the prompt's complete blocks while the request is still prefilling (or decoding):
    # concurrent sessions sharing that prefix can then restore it instead of re-prefilling it.
    let prompt = s.prompts.get(id) ?? []
    let upto = smaller(done_blocks, prompt.len() / bs)
    let committed_prefix = s.prefix_committed.get(id) ?? restored_blocks
    if upto > committed_prefix and upto > 0 and offset >= upto * bs {
      let prefix_tokens = prompt[0..upto * bs]
      let boundaries = s.boundaries.get(id) ?? []
      s.store = commit(s.store, cfg, prefix_tokens, slot.gen.cache, boundaries, device)?
      s.prefix_committed = s.prefix_committed.set(id, upto)
    }
  }
  # Retry held requests: once the shared blocks are committed (or no lane will commit them), do
  # the lookup and submit.
  if s.deferred.len() > 0 {
    var remaining: List[Deferred] = []
    var pending = s.deferred
    var index = 0
    while index < pending.len() {
      let item = pending.get(index)?
      index += 1
      let blocked = if item.waited < 1200 { shared_prefix_blocked(s, item.prompt)? } else { false }
      if blocked {
        remaining += [Deferred(id: item.id, request: item.request, prompt: item.prompt,
                               waited: item.waited + 1)]
      } else {
        s = submit_lookup(s, item.id, item.request, item.prompt, cfg, device)?
      }
    }
    s.deferred = remaining
  }
  server.retire_replaced(prior_server, s.server)?
  # Release the KV caches of finished requests: a closed slot keeps its tokens, logits and
  # reason for inspection, but its buffers (full-attention capacity + sliding rings, tens to
  # hundreds of MB depending on context) are no longer needed once the commit has read them.
  for id in s.server.requests.keys() {
    let slot = s.server.requests.get(id)?
    if slot.closed and slot.gen.cache.offset > 0 {
      s.server = server.release_closed_cache(s.server, id, cfg)?
    }
  }
  Ok(s)
}

## Advance the server one tick, capturing boundaries and committing completed requests.
## A failed block write or eviction removal returns Err("cache-write" or
## "cache-remove") and leaves the Session unchanged; retrying after the fault
## clears repeats the tick and commit.
export proc session_tick(session: Session, cfg: glimmer.Config, paused: Bool, over_limit: Bool,
                         device: Str) -> Result[Session, Error] {
  let ticked = server.tick(session.server, paused, over_limit)?
  session_accept(session, ticked, cfg, device)
}

## Advance the server one tick while driving paused/over_limit from the host-memory guard,
## committing completed requests like session_tick.
export proc session_tick_guarded(session: Session, cfg: glimmer.Config, gate: memory.State,
                                 available: Int?, device: Str) -> Result[GuardedSession, Error] {
  let step = server.tick_guarded(session.server, gate, false, available)?
  let next = session_accept(session, step.server, cfg, device)?
  Ok(GuardedSession(session: next, guard: step.guard))
}

## Drop a held request (client disconnect): no slot was created for it yet.
export proc session_cancel(session: Session, id: Str) -> Session {
  var s = session
  s.deferred = [item for item in s.deferred if item.id != id]
  s
}

## Start a prefix-cache session around a server.
export proc session_start(store: Store, srv: server.Server) -> Session {
  let no_boundaries: Map[Str, List[Boundary]] = map.empty()
  let no_prompts: Map[Str, List[Int]] = map.empty()
  let no_restored: Map[Str, Int] = map.empty()
  let no_committed: Map[Str, Bool] = map.empty()
  let no_prefix: Map[Str, Int] = map.empty()
  let no_deferred: List[Deferred] = []
  Session(store: store, server: srv, boundaries: no_boundaries, prompts: no_prompts,
          matched_tokens: no_restored, matched: 0, committed: no_committed,
          prefix_committed: no_prefix, deferred: no_deferred)
}
