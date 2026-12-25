##! Persistent paged prefix cache over blocks and FsRoot.

use blocks
use generation
use glimmer
use tokenizer
use server

## Captured key/value slice for one layer.
export type LayerData = {index: Int, positions: Int, keys: List[Float], values: List[Float]}

## Boundary snapshot of the sliding layers captured when a block completes.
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

## A request tracked by the prefix-aware server driver.
export type Session = {
  store: Store,
  server: server.Server,
  boundaries: Map[Str, List[Boundary]],
  prompts: Map[Str, List[Int]],
  matched_tokens: Map[Str, Int],
  matched: Int,
  committed: Map[Str, Bool],
}

## The checksummed block document payload.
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

## A payload and its SHA-256 checksum envelope.
export type BlockEnvelope = {payload: BlockPayload, checksum: Str}

type Identity = {version: Int, model_id: Str, model: Str, block_size: Int}

type ParsedEnvelope = {hash: Str, payload: BlockPayload}

const MAX_BLOCK_BYTES = 65536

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

pure checksum_of(payload: BlockPayload) -> Result[Str, Error] {
  Ok(bytes.from_text(json.encode(payload)?).sha256().hex())
}

## Seal a payload into its checksummed envelope.
export proc seal(payload: BlockPayload) -> Result[BlockEnvelope, Error] {
  Ok(BlockEnvelope(payload: payload, checksum: checksum_of(payload)?))
}

pure dir_rel(store: Store) -> Result[RelPath, Error] {
  p"cache".require(RelPath)
}

pure block_rel(store: Store, hash: Str) -> Result[RelPath, Error] {
  Path("cache/block-" + hash + ".json").require(RelPath)
}

pure identity_rel(store: Store) -> Result[RelPath, Error] {
  p"cache/identity.json".require(RelPath)
}

proc layer_data_find(items: List[LayerData], index: Int) -> Result[LayerData, Error] {
  for item in items {
    if item.index == index {
      return Ok(item)
    }
  }
  Err(error.failure("layer-data"))
}

proc validate_layer_data(cfg: glimmer.Config, layer: LayerData, full: Bool, block_size: Int) -> Bool {
  let width = cfg.num_key_value_heads * cfg.head_dim
  if layer.positions < 1 or layer.keys.len() != layer.positions * width or layer.values.len() != layer.positions * width {
    return false
  }
  if full {
    return layer.positions == block_size
  }
  layer.positions <= cfg.sliding_window
}

proc build_entry(store: Store, block: Int, ids: List[Int], tokens: List[Int], pool: blocks.State,
                 boundaries: List[Boundary], cache: generation.Cache, cfg: glimmer.Config,
                 device: Str) -> Result[Store, Error] {
  var s = store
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
      let stop = start + bs
      let maybe_keys = layer.keys
      let maybe_values = layer.values
      if maybe_keys == null or maybe_values == null {
        return Err(error.failure("cache-shape"))
      }
      let keys = maybe_keys
      let values = maybe_values
      let key_slice = tensor.slice(keys, 0, start, stop)?
      tensor.eval(key_slice)?
      let key_values = tensor.read_f32(key_slice)?
      let value_slice = tensor.slice(values, 0, start, stop)?
      tensor.eval(value_slice)?
      let value_values = tensor.read_f32(value_slice)?
      full_layers += [LayerData(index: li, positions: bs, keys: key_values, values: value_values)]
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
      let boundary = found ?? found ?? found ?? found
      let data = layer_data_find(boundary.layers, li)?
      tail_layers += [data]
    }
  }
  let block_tokens = tokens[block * bs..(block + 1) * bs]
  let payload = BlockPayload(version: 1, hash: hash, parent: parent, model_id: s.model_id,
                             tokens: block_tokens, full: full_layers, tail: tail_layers, seq: s.clock + 1)
  let checksum = checksum_of(payload)?
  let envelope = BlockEnvelope(payload: payload, checksum: checksum)
  let text = json.encode(envelope)?
  let path = block_rel(s, hash)?
  s.root.write_atomic(path, text)?
  let entry = Entry(hash: hash, parent: parent, tokens: block_tokens, full: full_layers, tail: tail_layers,
                    seq: s.clock + 1, bytes: text.byte_len())
  s.entries = s.entries.set(hash, entry)
  s.block_ids = s.block_ids.set(hash, id)
  s.clock += 1
  s.stored += 1
  s.disk_bytes += text.byte_len()
  Ok(s)
}

proc enforce_bound(store: Store) -> Result[Store, Error] {
  var s = store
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
    let path = block_rel(s, oldest_hash)?
    match s.root.remove(path) {
      Err(_) => (),
      Ok(_) => ()
    }
    var pool = s.pool
    match s.block_ids.get(oldest_hash) {
      Err(_) => (),
      Ok(id) => {
        let released = blocks.release(pool, [id])
        pool = released.state
        let evicted = blocks.evict(pool, id)
        pool = evicted.state
      }
    }
    s.pool = pool
    s.entries = s.entries.remove(oldest_hash)
    s.block_ids = s.block_ids.remove(oldest_hash)
    s.disk_bytes -= entry.bytes
    s.evictions += 1
  }
  Ok(s)
}

proc read_payload(store: Store, child: RelPath, name: Str, hash_part: Str,
                  cfg: glimmer.Config) -> Result[ParsedEnvelope, Error] {
  let info = store.root.stat(child)?
  if info.size > MAX_BLOCK_BYTES {
    return Err(error.failure("oversized"))
  }
  let text = store.root.read_text(child)?
  let decoded = json.decode(text)?
  let envelope = decoded.require(BlockEnvelope)?
  let payload = envelope.payload
  if payload.version != 1 or payload.hash != hash_part or payload.model_id != store.model_id {
    return Err(error.failure("header"))
  }
  if payload.tokens.len() != store.block_size {
    return Err(error.failure("tokens"))
  }
  let checksum = checksum_of(payload)?
  if checksum != envelope.checksum {
    return Err(error.failure("checksum"))
  }
  for layer in payload.full {
    if !validate_layer_data(cfg, layer, true, store.block_size) {
      return Err(error.failure("layer"))
    }
  }
  for layer in payload.tail {
    if !validate_layer_data(cfg, layer, false, store.block_size) {
      return Err(error.failure("layer"))
    }
  }
  Ok(ParsedEnvelope(hash: payload.hash, payload: payload))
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
  var parsed: List[ParsedEnvelope] = []
  for child in listing.children {
    let name = child.name()
    if !name.starts_with("block-") or !name.ends_with(".json") {
      continue
    }
    let hash_part = name.byte_slice(6, name.byte_len() - 11)
    if !hex_valid(hash_part) {
      match s.root.remove(child) {
        Err(_) => (),
        Ok(_) => ()
      }
      s.corrupt += 1
      continue
    }
    match read_payload(s, child, name, hash_part, cfg) {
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
  let ordered = parsed |> sort-by { .payload.seq }
  for item in ordered {
    let payload = item.payload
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
    let entry = Entry(hash: payload.hash, parent: payload.parent, tokens: payload.tokens,
                      full: payload.full, tail: payload.tail, seq: payload.seq,
                      bytes: 0)
    s.entries = s.entries.set(payload.hash, entry)
    s.block_ids = s.block_ids.set(payload.hash, new_id)
    if payload.seq > s.clock {
      s.clock = payload.seq
    }
  }
  for hash in s.entries.keys() {
    let entry = s.entries.get(hash)?
    let id = s.block_ids.get(hash)?
    match s.root.stat(block_rel(s, hash)?) {
      Err(_) => (),
      Ok(info) => {
        s.disk_bytes += info.size
        s.entries = s.entries.set(hash, Entry(hash: entry.hash, parent: entry.parent, tokens: entry.tokens,
          full: entry.full, tail: entry.tail, seq: entry.seq, bytes: info.size))
      }
    }
  }
  Ok(enforce_bound(s)?)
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
                    invalidated: 0)
  let dir = dir_rel(store)?
  match root.mkdir(dir) {
    Err(_) => (),
    Ok(_) => ()
  }
  let id_path = identity_rel(store)?
  let wanted = Identity(version: 1, model_id: model_id, model: model, block_size: block_size)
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
              if existing.version != 1 or existing.model_id != model_id or existing.model != model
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
          if name.starts_with("block-") and name.ends_with(".json") {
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

## Restore the KV cache for a matched full-block prefix.
export proc restore(store: Store, cfg: glimmer.Config, matched: Int, hashes: List[Str],
                    device: Str) -> Result[Restored, Error] {
  let bs = store.block_size
  if matched == 0 {
    return Ok(Restored(store: store, cache: generation.cache_empty(cfg), matched: 0, hashes: hashes))
  }
  if hashes.len() * bs != matched {
    return Err(error.failure("cache-match"))
  }
  let width = cfg.num_key_value_heads * cfg.head_dim
  var layers: List[generation.LayerCache] = []
  for li in range(cfg.num_hidden_layers) {
    let kind = cfg.layer_types.get(li)?
    if kind == "full_attention" {
      var keys: List[Float] = []
      var values: List[Float] = []
      for hash in hashes {
        let entry = match store.entries.get(hash) {
          Err(_) => {
            return Err(error.failure("cache-entry"))
          },
          Ok(value) => value
        }
        let data = layer_data_find(entry.full, li)?
        for value in data.keys {
          keys += [value]
        }
        for value in data.values {
          values += [value]
        }
      }
      let kt = tensor.from_f32([matched, cfg.num_key_value_heads, cfg.head_dim], keys, device)?
      let vt = tensor.from_f32([matched, cfg.num_key_value_heads, cfg.head_dim], values, device)?
      layers += [generation.LayerCache(keys: kt, values: vt, length: matched)]
    } else {
      let last_hash = hashes.get(hashes.len() - 1)?
      let entry = match store.entries.get(last_hash) {
        Err(_) => {
          return Err(error.failure("cache-entry"))
        },
        Ok(value) => value
      }
      let data = layer_data_find(entry.tail, li)?
      let positions = data.positions
      let kt = tensor.from_f32([positions, cfg.num_key_value_heads, cfg.head_dim], data.keys, device)?
      let vt = tensor.from_f32([positions, cfg.num_key_value_heads, cfg.head_dim], data.values, device)?
      layers += [generation.LayerCache(keys: kt, values: vt, length: positions)]
    }
  }
  var s = store
  s.restored += hashes.len()
  Ok(Restored(store: s, cache: generation.Cache(layers: layers, offset: matched), matched: matched,
              hashes: hashes))
}

## Capture the sliding-layer boundary snapshot at the current cache offset.
export proc capture(cfg: glimmer.Config, cache: generation.Cache, block_size: Int) -> Result[Boundary, Error] {
  let offset = cache.offset
  if offset <= 0 or offset % block_size != 0 {
    return Err(error.failure("boundary-offset"))
  }
  let block = offset / block_size - 1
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
    tensor.eval(keys)?
    tensor.eval(values)?
    layers += [LayerData(index: li, positions: layer.length, keys: tensor.read_f32(keys)?,
                         values: tensor.read_f32(values)?)]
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
    return Ok(store)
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
  var s = store
  s.pool = published
  for block in range(cached_blocks, total_blocks) {
    s = build_entry(s, block, ids, tokens, published, boundaries, cache, cfg, device)?
  }
  enforce_bound(s)
}

## Store statistics.
export proc stats(store: Store) -> PrefixStats {
  PrefixStats(hits: store.hits, misses: store.misses, evictions: store.evictions, stored: store.stored,
              restored: store.restored, corrupt: store.corrupt, invalidated: store.invalidated,
              blocks: store.entries.len(), disk_bytes: store.disk_bytes)
}

## Submit a chat request through the prefix store, restoring a matched prefix cache.
export proc session_submit(session: Session, id: Str, body: Str, cfg: glimmer.Config,
                           device: Str) -> Result[Session, Error] {
  var s = session
  let request = server.parse_chat_request(body)?
  if request.model != s.server.model {
    return Err(error.failure("request-model"))
  }
  if s.server.chunk < 1 or s.store.block_size % s.server.chunk != 0 {
    return Err(error.failure("cache-chunk"))
  }
  let prompt = server.request_prompt(s.server.tok, request)?
  s.committed = s.committed.set(id, false)
  let match_result = lookup(s.store, prompt)
  s.store = match_result.store
  var srv = s.server
  var matched = match_result.matched
  var hashes = match_result.hashes
  if matched >= prompt.len() and matched > 0 {
    matched -= s.store.block_size
    hashes = hashes[0..hashes.len() - 1]
  }
  if matched > 0 {
    let restored = restore(s.store, cfg, matched, hashes, device)?
    s.store = restored.store
    srv = server.submit_restored(srv, id, body, matched, restored.cache)?
  } else {
    srv = server.submit(srv, id, body)?
  }
  s.server = srv
  s.prompts = s.prompts.set(id, prompt)
  s.boundaries = s.boundaries.set(id, [])
  s.matched_tokens = s.matched_tokens.set(id, matched)
  s.matched = matched
  Ok(s)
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

## Advance the server one tick, capturing boundaries and committing completed requests.
export proc session_tick(session: Session, cfg: glimmer.Config, paused: Bool, over_limit: Bool,
                         device: Str) -> Result[Session, Error] {
  var s = session
  s.server = server.tick(s.server, paused, over_limit)?
  let bs = s.store.block_size
  for id in s.server.requests.keys() {
    let slot = s.server.requests.get(id)?
    let offset = slot.gen.cache.offset
    if offset > 0 and offset % bs == 0 {
      let block = offset / bs - 1
      let restored = s.matched_tokens.get(id) ?? 0
      let restored_blocks = restored / bs
      if block >= restored_blocks {
        let boundary = capture(cfg, slot.gen.cache, bs)?
        let existing = s.boundaries.get(id) ?? []
        s.boundaries = s.boundaries.set(id, append_boundary(existing, boundary))
      }
    }
    if slot.closed {
      let already = s.committed.get(id) ?? false
      if !already and (slot.finish_reason == "stop" or slot.finish_reason == "length") {
        let prompt = s.prompts.get(id) ?? []
        let tokens = prompt + slot.gen.tokens
        let boundaries = s.boundaries.get(id) ?? []
        if tokens.len() >= bs and slot.gen.cache.offset >= (tokens.len() / bs) * bs {
          s.store = commit(s.store, cfg, tokens, slot.gen.cache, boundaries, device)?
        }
      }
      s.committed = s.committed.set(id, true)
      continue
    }
  }
  Ok(s)
}

## Start a prefix-cache session around a server.
export proc session_start(store: Store, srv: server.Server) -> Session {
  let no_boundaries: Map[Str, List[Boundary]] = map.empty()
  let no_prompts: Map[Str, List[Int]] = map.empty()
  let no_restored: Map[Str, Int] = map.empty()
  let no_committed: Map[Str, Bool] = map.empty()
  Session(store: store, server: srv, boundaries: no_boundaries, prompts: no_prompts,
          matched_tokens: no_restored, matched: 0, committed: no_committed)
}
