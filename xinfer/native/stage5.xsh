use blocks
use prefix_cache
use server
use tokenizer
use glimmer
use generation

let dev = if args.len() > 0 { args.get(0)? } else { "cpu" }
let root = fs.open_root(p".")?

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print (name + " " + json.encode(value)?)
}

type BlocksRow = {op: Str, result: Str, detail: Str, stats: List[Int]}

type StatsView = {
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

type FileInfo = {files: Int, bytes: Int}

type CaseOpen = {store: prefix_cache.Store, case_root: FsRoot}

proc stats_view(store: prefix_cache.Store) -> StatsView {
  let stats = prefix_cache.stats(store)
  StatsView(hits: stats.hits, misses: stats.misses, evictions: stats.evictions, stored: stats.stored,
            restored: stats.restored, corrupt: stats.corrupt, invalidated: stats.invalidated,
            blocks: stats.blocks, disk_bytes: stats.disk_bytes)
}

proc stats_list(state: blocks.State) -> List[Int] {
  let stats = blocks.stats(state)
  [stats.hits, stats.misses, stats.evictions, stats.total, stats.allocated, stats.free]
}

proc cache_files(root_fs: FsRoot) -> Result[FileInfo, Error] {
  let dir = p"cache".require(RelPath)?
  match root_fs.children(dir) {
    Err(_) => Ok(FileInfo(files: 0, bytes: 0)),
    Ok(listing) => {
      var count = 0
      var total = 0
      for child in listing.children {
        let name = child.name()
        if name.starts_with("block-") and name.ends_with(".bin") {
          match root_fs.stat(child) {
            Err(_) => (),
            Ok(info) => {
              if info.kind == "file" {
                count += 1
                total += info.size
              }
            }
          }
        }
      }
      Ok(FileInfo(files: count, bytes: total))
    }
  }
}

proc event_split(events: List[server.OutEvent], id: Str) -> List[server.OutEvent] {
  var out: List[server.OutEvent] = []
  for event in events {
    if event.id == id {
      out += [event]
    }
  }
  out
}

let tok = tokenizer.parse_tokenizer(root.read_text(p"tok-full.json")?)?
let cfg_text = root.read_text(p"mini-s.json")?
let quant_text = root.read_text(p"mini-s.quant.json")?
let cfg = glimmer.parse_config(cfg_text)?
let quant = glimmer.parse_quant(quant_text)?
let bodies = (json.decode(root.read_text(p"bodies.json")?)?.require(Map[Str, Str]))?
let model_id = prefix_cache.identity_of("fx", cfg_text, quant_text)

proc prompt_of(body: Str) -> Result[List[Int], Error] {
  let request = server.parse_chat_request(body)?
  server.request_prompt(tok, request)
}

proc load_weights(root_fs: FsRoot, device: Str) -> Result[Map[Str, Tensor], Error] {
  let raw = tensor.load_safetensors(root_fs, p"mini-s.safetensors", device)?
  glimmer.sanitize(raw)
}

proc new_server(store: prefix_cache.Store, use_cfg: glimmer.Config, device: Str,
                weights: Map[Str, Tensor], chunk: Int) -> Result[prefix_cache.Session, Error] {
  let empty_logits: Map[Str, List[List[Float]]] = map.empty()
  let srv = server.start_server("fx", tok, "native", device, use_cfg, quant, weights, empty_logits, chunk, 1)?
  Ok(prefix_cache.session_start(store, srv))
}

## Hot tail (partial-block rows) case: a commit stores the trailing tokens past the last full
## block in the hot cache only; a repeat prompt then restores to one token before its end and
## must produce the same tokens and logits rows as the cold run.
proc hot_tail_case(name: Str, device: Str) -> Result[Unit, Error] {
  let cfg_text_w = root.read_text(p"mini-s-wide.json")?
  let cfg_w = glimmer.parse_config(cfg_text_w)?
  let model_id_w = prefix_cache.identity_of("fx", cfg_text_w, quant_text)
  let raw = tensor.load_safetensors(root, p"mini-s.safetensors", device)?
  let sanitized = glimmer.sanitize(raw)?
  glimmer.validate(cfg_w, quant, sanitized)?
  let weights_w = glimmer.prepare_weights(cfg_w, sanitized)?
  let opened = open_case(name, 6, 64, 8, 32, model_id_w)?
  let store = prefix_cache.set_hot_budget(opened.store, 1048576)
  var s = new_server(store, cfg_w, device, weights_w, 6)?
  s = prefix_cache.session_submit(s, "t1", bodies.get("t1")?, cfg_w, device)?
  let cold = run_collected(s, cfg_w, "t1", device)?
  s = cold.session
  emit(name + ".cold.tokens", slot_tokens(s, "t1")?)?
  emit(name + ".cold.finish", slot_finish(s, "t1")?)?
  emit(name + ".cold.rows", cold.rows)?
  emit(name + ".cold.hot", hot_view(s.store))?
  s = prefix_cache.session_submit(s, "t2", bodies.get("t1")?, cfg_w, device)?
  emit(name + ".warm.matched", s.matched)?
  emit(name + ".warm.pending", slot_pending(s, "t2")?)?
  let warm_restored = slot_tokens(s, "t2")?
  emit(name + ".warm.restore.offset", slot_offset(s, "t2")?)?
  emit(name + ".warm.restore.hot", hot_view(s.store))?
  let warm = run_collected(s, cfg_w, "t2", device)?
  s = warm.session
  emit(name + ".warm.tokens", slot_tokens(s, "t2")?)?
  emit(name + ".warm.finish", slot_finish(s, "t2")?)?
  emit(name + ".warm.rows", warm.rows)?
  emit(name + ".warm.restore.tokens", warm_restored)?
  Ok(())
}

## Concurrent hot tails: two live slots commit different partial-block tails; both tails stay
## resident and each repeat prompt restores to one token before its end (neither commit
## clobbers the other's tail). Bodies t1 (2 blocks + 4 tail rows) and q3 (3 blocks + 3 tail rows)
## both leave a tail within the sliding window so tail_match applies to each.
proc hot_tails_case(name: Str, device: Str) -> Result[Unit, Error] {
  let cfg_text_w = root.read_text(p"mini-s-wide.json")?
  let cfg_w = glimmer.parse_config(cfg_text_w)?
  let model_id_w = prefix_cache.identity_of("fx", cfg_text_w, quant_text)
  let raw = tensor.load_safetensors(root, p"mini-s.safetensors", device)?
  let sanitized = glimmer.sanitize(raw)?
  glimmer.validate(cfg_w, quant, sanitized)?
  let weights_w = glimmer.prepare_weights(cfg_w, sanitized)?
  let opened = open_case(name, 6, 64, 8, 32, model_id_w)?
  let store = prefix_cache.set_hot_budget(opened.store, 1048576)
  let empty_logits: Map[Str, List[List[Float]]] = map.empty()
  let srv = server.start_server("fx", tok, "native", device, cfg_w, quant, weights_w, empty_logits, 6, 2)?
  var s = prefix_cache.session_start(store, srv)
  s = prefix_cache.session_submit(s, "ta", bodies.get("t1")?, cfg_w, device)?
  s = prefix_cache.session_submit(s, "tb", bodies.get("q3")?, cfg_w, device)?
  var steps = 0
  while steps < 100 {
    let a_closed = s.server.requests.get("ta")?.closed
    let b_closed = s.server.requests.get("tb")?.closed
    if a_closed and b_closed {
      break
    }
    s = prefix_cache.session_tick(s, cfg_w, false, false, device)?
    steps += 1
  }
  emit(name + ".cold.tokens.a", slot_tokens(s, "ta")?)?
  emit(name + ".cold.tokens.b", slot_tokens(s, "tb")?)?
  emit(name + ".cold.hot", hot_view(s.store))?
  emit(name + ".cold.tails", s.store.hot.tails.len())?
  s = prefix_cache.session_submit(s, "ta2", bodies.get("t1")?, cfg_w, device)?
  emit(name + ".repeat.a.matched", s.matched)?
  emit(name + ".repeat.a.pending", slot_pending(s, "ta2")?)?
  s = run_until_closed(s, "ta2", device)?
  emit(name + ".repeat.a.tokens", slot_tokens(s, "ta2")?)?
  s = prefix_cache.session_submit(s, "tb2", bodies.get("q3")?, cfg_w, device)?
  emit(name + ".repeat.b.matched", s.matched)?
  emit(name + ".repeat.b.pending", slot_pending(s, "tb2")?)?
  s = run_until_closed(s, "tb2", device)?
  emit(name + ".repeat.b.tokens", slot_tokens(s, "tb2")?)?
  emit(name + ".warm.hot", hot_view(s.store))?
  emit(name + ".warm.tails", s.store.hot.tails.len())?
  Ok(())
}

## Shared-prefix reuse: a request sharing full blocks with a lane that has not finished
## prefilling is held until those blocks are committed mid-prefill, then restores them (matched
## 12 of a 15-token prompt instead of 0). A held request whose client disconnects is dropped
## and never reaches the server.
proc shared_prefix_case(name: Str, device: Str) -> Result[Unit, Error] {
  let cfg_text_w = root.read_text(p"mini-s-wide.json")?
  let cfg_w = glimmer.parse_config(cfg_text_w)?
  let model_id_w = prefix_cache.identity_of("fx", cfg_text_w, quant_text)
  let raw = tensor.load_safetensors(root, p"mini-s.safetensors", device)?
  let sanitized = glimmer.sanitize(raw)?
  glimmer.validate(cfg_w, quant, sanitized)?
  let weights_w = glimmer.prepare_weights(cfg_w, sanitized)?
  let opened = open_case(name, 6, 64, 8, 32, model_id_w)?
  let store = prefix_cache.set_hot_budget(opened.store, 1048576)
  let empty_logits: Map[Str, List[List[Float]]] = map.empty()
  let srv = server.start_server("fx", tok, "native", device, cfg_w, quant, weights_w, empty_logits, 6, 2)?
  var s = prefix_cache.session_start(store, srv)
  s = prefix_cache.session_submit(s, "ta", bodies.get("c1")?, cfg_w, device)?
  s = prefix_cache.session_submit(s, "tb", bodies.get("c1")?, cfg_w, device)?
  emit(name + ".after_submit.deferred", s.deferred.len())?
  emit(name + ".after_submit.requests", s.server.requests.len())?
  s = prefix_cache.session_tick(s, cfg_w, false, false, device)?
  emit(name + ".tick1.deferred", s.deferred.len())?
  emit(name + ".tick1.requests", s.server.requests.len())?
  s = prefix_cache.session_tick(s, cfg_w, false, false, device)?
  emit(name + ".tick2.deferred", s.deferred.len())?
  emit(name + ".tick2.requests", s.server.requests.len())?
  emit(name + ".tb.matched", s.matched_tokens.get("tb")?)?
  var steps = 0
  while steps < 100 {
    let a_closed = match s.server.requests.get("ta") {
      Err(_) => false,
      Ok(v) => v.closed
    }
    let b_closed = match s.server.requests.get("tb") {
      Err(_) => true,
      Ok(v) => v.closed
    }
    if a_closed and b_closed {
      break
    }
    s = prefix_cache.session_tick(s, cfg_w, false, false, device)?
    steps += 1
  }
  emit(name + ".ta.tokens", slot_tokens(s, "ta")?)?
  emit(name + ".tb.tokens", slot_tokens(s, "tb")?)?
  emit(name + ".tb.deferred_after", s.deferred.len())?
  # A held request whose client disconnects is dropped before it ever reaches the server.
  s = prefix_cache.session_submit(s, "tc", bodies.get("q1")?, cfg_w, device)?
  s = prefix_cache.session_submit(s, "td", bodies.get("q1")?, cfg_w, device)?
  emit(name + ".cancel.deferred_before", s.deferred.len())?
  s = prefix_cache.session_cancel(s, "td")
  emit(name + ".cancel.deferred_after", s.deferred.len())?
  s = run_until_closed(s, "tc", device)?
  emit(name + ".cancel.tc.tokens", slot_tokens(s, "tc")?)?
  emit(name + ".cancel.td.present", match s.server.requests.get("td") { Err(_) => false, Ok(_) => true })?
  Ok(())
}

proc run_until_closed(session: prefix_cache.Session, id: Str, device: Str) -> Result[prefix_cache.Session, Error] {
  var s = session
  var steps = 0
  while steps < 100 {
    let slot = s.server.requests.get(id)?
    if slot.closed {
      break
    }
    s = prefix_cache.session_tick(s, cfg, false, false, device)?
    steps += 1
  }
  Ok(s)
}

type HotView = {blocks: Int, bytes: Int, budget: Int, hits: Int, misses: Int, stored: Int,
                promoted: Int, evictions: Int, tail_hits: Int, tail_tokens: Int}

proc hot_view(store: prefix_cache.Store) -> HotView {
  let hs = prefix_cache.hot_stats(store)
  HotView(blocks: hs.blocks, bytes: hs.bytes, budget: hs.budget, hits: hs.hits, misses: hs.misses,
          stored: hs.stored, promoted: hs.promoted, evictions: hs.evictions,
          tail_hits: hs.tail_hits, tail_tokens: hs.tail_tokens)
}

proc cache_digest(cache: generation.Cache) -> Result[List[Str], Error] {
  var out: List[Str] = []
  for layer in cache.layers {
    if let k = layer.keys {
      tensor.eval(k)?
      let raw_k = tensor.to_le_bytes(k)?
      out += [raw_k.sha256().hex()]
    }
    if let v = layer.values {
      tensor.eval(v)?
      let raw_v = tensor.to_le_bytes(v)?
      out += [raw_v.sha256().hex()]
    }
  }
  Ok(out)
}

## Hot (device-resident) block cache: commit fills it from the live cache, hot restore must be
## bit-identical to the disk path, a reopened store promotes disk blocks on restore, and a tiny
## budget evicts LRU blocks while mixed hot/cold restores stay correct.
proc hot_case(name: Str, device: Str, weights: Map[Str, Tensor]) -> Result[Unit, Error] {
  let opened = open_case(name, 2, 64, 8, 32, model_id)?
  let hot_store = prefix_cache.set_hot_budget(opened.store, 1048576)
  var s = new_server(hot_store, cfg, device, weights, 2)?
  s = prefix_cache.session_submit(s, "h1", bodies.get("c1")?, cfg, device)?
  let cold = run_collected(s, cfg, "h1", device)?
  s = cold.session
  emit(name + ".commit.tokens", slot_tokens(s, "h1")?)?
  emit(name + ".commit.finish", slot_finish(s, "h1")?)?
  emit(name + ".commit.stats", stats_view(s.store))?
  emit(name + ".commit.hot", hot_view(s.store))?
  let prompt = prompt_of(bodies.get("c1")?)?
  let look_hot = prefix_cache.lookup(s.store, prompt)
  emit(name + ".lookup.matched", look_hot.matched)?
  let restored_hot = prefix_cache.restore(look_hot.store, cfg, look_hot.matched, look_hot.hashes, device, null)?
  emit(name + ".hot.restore.hot", hot_view(restored_hot.store))?
  let hot_digest = cache_digest(restored_hot.cache)?
  emit(name + ".hot_digest", hot_digest)?

  let disk_store = prefix_cache.open_store(opened.case_root, "fx", model_id, cfg, 2, 64, 8, 32)?
  emit(name + ".disk.open.hot", hot_view(disk_store))?
  let look_disk = prefix_cache.lookup(disk_store, prompt)
  let restored_disk = prefix_cache.restore(look_disk.store, cfg, look_disk.matched, look_disk.hashes, device, null)?
  emit(name + ".disk.restore.hot", hot_view(restored_disk.store))?
  let disk_digest = cache_digest(restored_disk.cache)?
  emit(name + ".disk_digest", disk_digest)?
  emit(name + ".digest_equal", hot_digest == disk_digest)?

  let promo_open = prefix_cache.open_store(opened.case_root, "fx", model_id, cfg, 2, 64, 8, 32)?
  let promo_store = prefix_cache.set_hot_budget(promo_open, 1048576)
  emit(name + ".promo.open.hot", hot_view(promo_store))?
  let look_promo = prefix_cache.lookup(promo_store, prompt)
  let restored_promo = prefix_cache.restore(look_promo.store, cfg, look_promo.matched, look_promo.hashes, device, null)?
  emit(name + ".promo.restore.hot", hot_view(restored_promo.store))?
  let promo_digest = cache_digest(restored_promo.cache)?
  emit(name + ".promo_digest", promo_digest)?
  let look_warm = prefix_cache.lookup(restored_promo.store, prompt)
  let restored_warm = prefix_cache.restore(look_warm.store, cfg, look_warm.matched, look_warm.hashes, device, null)?
  emit(name + ".warm.restore.hot", hot_view(restored_warm.store))?
  let warm_digest = cache_digest(restored_warm.cache)?
  emit(name + ".warm_digest", warm_digest)?

  let tiny_open = prefix_cache.open_store(opened.case_root, "fx", model_id, cfg, 2, 64, 8, 32)?
  let tiny_store = prefix_cache.set_hot_budget(tiny_open, 3072)
  emit(name + ".tiny.open.hot", hot_view(tiny_store))?
  let look_tiny = prefix_cache.lookup(tiny_store, prompt)
  let tiny_first = prefix_cache.restore(look_tiny.store, cfg, look_tiny.matched, look_tiny.hashes, device, null)?
  emit(name + ".tiny.first.hot", hot_view(tiny_first.store))?
  let tiny_first_digest = cache_digest(tiny_first.cache)?
  emit(name + ".tiny.first_digest", tiny_first_digest)?
  let look_tiny2 = prefix_cache.lookup(tiny_first.store, prompt)
  let tiny_second = prefix_cache.restore(look_tiny2.store, cfg, look_tiny2.matched, look_tiny2.hashes, device, null)?
  emit(name + ".tiny.second.hot", hot_view(tiny_second.store))?
  let tiny_second_digest = cache_digest(tiny_second.cache)?
  emit(name + ".tiny.second_digest", tiny_second_digest)?
  emit(name + ".tiny.digest_equal", tiny_first_digest == disk_digest and tiny_second_digest == disk_digest)?
  Ok(())
}

type CollectedRun = {session: prefix_cache.Session, rows: List[List[Float]]}

proc run_collected(session: prefix_cache.Session, use_cfg: glimmer.Config, id: Str,
                   device: Str) -> Result[CollectedRun, Error] {
  var s = session
  var rows: List[List[Float]] = []
  var steps = 0
  while steps < 100 {
    let slot = s.server.requests.get(id)?
    if slot.closed {
      break
    }
    s = prefix_cache.session_tick(s, use_cfg, false, false, device)?
    let after = s.server.requests.get(id)?
    if after.gen.logits.len() > 0 and after.gen.pending_prompt.len() == 0 and rows.len() == after.gen.tokens.len() {
      rows += [after.gen.logits]
    }
    steps += 1
  }
  let slot = s.server.requests.get(id)?
  if slot.gen.logits.len() > 0 and slot.gen.pending_prompt.len() == 0 and rows.len() == slot.gen.tokens.len() {
    rows += [slot.gen.logits]
  }
  Ok(CollectedRun(session: s, rows: rows))
}

proc slot_offset(session: prefix_cache.Session, id: Str) -> Result[Int, Error] {
  Ok(session.server.requests.get(id)?.gen.cache.offset)
}

proc slot_pending(session: prefix_cache.Session, id: Str) -> Result[Int, Error] {
  Ok(session.server.requests.get(id)?.gen.pending_prompt.len())
}

proc slot_tokens(session: prefix_cache.Session, id: Str) -> Result[List[Int], Error] {
  Ok(session.server.requests.get(id)?.gen.tokens)
}

proc slot_finish(session: prefix_cache.Session, id: Str) -> Result[Str, Error] {
  Ok(session.server.requests.get(id)?.finish_reason)
}

proc slot_logits(session: prefix_cache.Session, id: Str) -> Result[List[Float], Error] {
  Ok(session.server.requests.get(id)?.gen.logits)
}

proc open_case(name: Str, block_size: Int, max_blocks: Int, initial: Int, max_persisted: Int,
               use_model_id: Str) -> Result[CaseOpen, Error] {
  match root.mkdir(Path(name).require(RelPath)?) {
    Err(_) => (),
    Ok(_) => ()
  }
  let case_root = fs.open_root(Path(name).require(RelPath)?)?
  let store = prefix_cache.open_store(case_root, "fx", use_model_id, cfg, block_size, max_blocks,
                                      initial, max_persisted)?
  Ok(CaseOpen(store: store, case_root: case_root))
}

type SubmitOutcome = {session: prefix_cache.Session, code: Str}

proc submit_code(session: prefix_cache.Session, id: Str, body: Str, device: Str) -> Result[SubmitOutcome, Error] {
  match prefix_cache.session_submit(session, id, body, cfg, device) {
    Err(e) => Ok(SubmitOutcome(session: session, code: e.message)),
    Ok(value) => Ok(SubmitOutcome(session: value, code: "ok"))
  }
}

proc digest_code(ch: Str) -> Str {
  if ch == "f" {
    "e"
  } else {
    "f"
  }
}

proc replace_byte(data: Bytes, offset: Int, value: Int) -> Result[Bytes, Error] {
  if offset < 0 or offset >= data.len() {
    return Err(error.failure("range"))
  }
  let one = bytes.from_ints([value])?
  let head = data.slice(0, offset)
  let tail = data.slice(offset + 1, data.len() - offset - 1)
  Ok(bytes.concat([head, one, tail]))
}

proc flip_byte(data: Bytes, offset: Int) -> Result[Bytes, Error] {
  let current = data.byte_at(offset) ?? 0
  let next = if current == 0 { 1 } else { 0 }
  replace_byte(data, offset, next)
}

proc reseal_bytes(data: Bytes) -> Result[Bytes, Error] {
  if data.len() <= 64 {
    return Err(error.failure("range"))
  }
  let cut = data.len() - 64
  let body = data.slice(0, cut)
  Ok(bytes.concat([body, bytes.from_text(body.sha256().hex())]))
}

type TickResult = {session: prefix_cache.Session, code: Str}

proc run_ticks(session: prefix_cache.Session, id: Str, device: Str) -> Result[TickResult, Error] {
  var s = session
  var code = ""
  var steps = 0
  while steps < 120 {
    let slot = s.server.requests.get(id)?
    if slot.closed {
      break
    }
    match prefix_cache.session_tick(s, cfg, false, false, device) {
      Err(e) => {
        code = e.message
        break
      },
      Ok(value) => {
        s = value
        steps += 1
      }
    }
  }
  Ok(TickResult(session: s, code: code))
}

proc prompt_block_hashes(block_size: Int, tokens: List[Int]) -> Result[List[Str], Error] {
  let full = tokens.len() / block_size
  if full < 1 {
    return Err(error.failure("cache-hash"))
  }
  let base = blocks.start(block_size, 128, 2, "fx")?
  let allocated = blocks.allocate(base, full)
  var ids: List[Int] = []
  var ok = false
  if let picked = allocated.blocks {
    ids = picked
    ok = true
  }
  if !ok {
    return Err(error.failure("cache-hash"))
  }
  let published = blocks.publish(allocated.state, ids, tokens, 0, full)?
  let found = blocks.lookup(published, tokens)
  Ok(found.hashes)
}

proc first_block_hash(block_size: Int, tokens: List[Int]) -> Result[Str, Error] {
  let hashes = prompt_block_hashes(block_size, tokens)?
  hashes.get(0)?
}

type PoolView = {hits: Int, misses: Int, evictions: Int, total: Int, allocated: Int, free: Int}

proc pool_view(state: blocks.State) -> PoolView {
  let stats = blocks.stats(state)
  PoolView(hits: stats.hits, misses: stats.misses, evictions: stats.evictions, total: stats.total,
           allocated: stats.allocated, free: stats.free)
}

type PressureRow = {name: Str, stats: StatsView, pool: PoolView, files: FileInfo}

type PressureOutcome = {session: prefix_cache.Session, row: PressureRow}

proc pressure_step(session: prefix_cache.Session, name: Str, id: Str, body: Str, device: Str) -> Result[PressureOutcome, Error] {
  var s = prefix_cache.session_submit(session, id, body, cfg, device)?
  s = run_until_closed(s, id, device)?
  let row = PressureRow(name: name, stats: stats_view(s.store), pool: pool_view(s.store.pool),
                        files: cache_files(session.store.root)?)
  Ok(PressureOutcome(session: s, row: row))
}

proc layer_dtype(layer: generation.LayerCache) -> Result[Str, Error] {
  if let k = layer.keys {
    return tensor.dtype(k)
  }
  Ok("null")
}

proc v2_mode(name: Str, cfg_file: Str, weights_file: Str) -> Result[Unit, Error] {
  let cfg_text2 = root.read_text(Path(cfg_file).require(RelPath)?)?
  let cfg2 = glimmer.parse_config(cfg_text2)?
  let quant2 = glimmer.parse_quant(quant_text)?
  let raw = tensor.load_safetensors(root, Path(weights_file).require(RelPath)?, "cpu")?
  let sanitized = glimmer.sanitize(raw)?
  glimmer.validate(cfg2, quant2, sanitized)?
  let weights2 = glimmer.prepare_weights(cfg2, sanitized)?
  let model_id2 = prefix_cache.identity_of("fx", cfg_text2, quant_text)
  let case_name = "case-" + name
  match root.mkdir(Path(case_name).require(RelPath)?) {
    Err(_) => (),
    Ok(_) => ()
  }
  let case_root = fs.open_root(Path(case_name).require(RelPath)?)?
  let store = prefix_cache.open_store(case_root, "fx", model_id2, cfg2, 2, 64, 8, 32)?
  let body = bodies.get("c1")?
  let cold_server = new_server(store, cfg2, "cpu", weights2, 2)?
  let cold_session = prefix_cache.session_submit(cold_server, "c1", body, cfg2, "cpu")?
  let cold = run_collected(cold_session, cfg2, "c1", "cpu")?
  emit(name + ".cold_tokens", slot_tokens(cold.session, "c1")?)?
  emit(name + ".cold_rows", cold.rows)?
  let prompt = prompt_of(body)?
  let look = prefix_cache.lookup(cold.session.store, prompt)
  emit(name + ".matched", look.matched)?
  let restored = prefix_cache.restore(look.store, cfg2, look.matched, look.hashes, "cpu", null)?
  var lengths: List[Int] = []
  var dtypes: List[Str] = []
  for layer in restored.cache.layers {
    lengths += [layer.length]
    dtypes += [layer_dtype(layer)?]
  }
  emit(name + ".restore_lengths", lengths)?
  emit(name + ".restore_dtypes", dtypes)?
  let store2 = prefix_cache.open_store(case_root, "fx", model_id2, cfg2, 2, 64, 8, 32)?
  let warm_server = new_server(store2, cfg2, "cpu", weights2, 2)?
  let warm_session = prefix_cache.session_submit(warm_server, "c1", body, cfg2, "cpu")?
  let warm = run_collected(warm_session, cfg2, "c1", "cpu")?
  emit(name + ".warm_tokens", slot_tokens(warm.session, "c1")?)?
  emit(name + ".warm_rows", warm.rows)?
  emit(name + ".files", cache_files(case_root)?)?
  let h0 = first_block_hash(2, prompt)?
  let bytes0 = case_root.read_bytes(Path("cache/block-" + h0 + ".bin").require(RelPath)?)?
  let desc_offset = 125 + 2 * 4
  emit(name + ".layout.version", bytes.unpack_le(bytes0, 4, 8)?)?
  emit(name + ".layout.block_bytes", bytes0.len())?
  emit(name + ".layout.desc0_kind", bytes.unpack_le(bytes0, 1, desc_offset + 4)?)?
  emit(name + ".layout.desc0_dtype", bytes.unpack_le(bytes0, 1, desc_offset + 5)?)?
  emit(name + ".layout.desc0_positions", bytes.unpack_le(bytes0, 4, desc_offset + 6)?)?
  emit(name + ".layout.desc1_kind", bytes.unpack_le(bytes0, 1, desc_offset + 31 + 4)?)?
  emit(name + ".layout.desc1_dtype", bytes.unpack_le(bytes0, 1, desc_offset + 31 + 5)?)?
  emit(name + ".layout.desc1_positions", bytes.unpack_le(bytes0, 4, desc_offset + 31 + 6)?)?
  let stale = "{\"version\":3,\"model_id\":\"" + model_id2 + "\",\"model\":\"fx\",\"block_size\":2}"
  case_root.write(p"cache/identity.json", stale)?
  let reopened = prefix_cache.open_store(case_root, "fx", model_id2, cfg2, 2, 64, 8, 32)?
  emit(name + ".stale.stats", stats_view(reopened))?
  emit(name + ".stale.files", cache_files(case_root)?)?
  Ok(())
}

if dev == "cpu" {
  emit("identity.model_id", model_id)?
  let other_id = prefix_cache.identity_of("fx", cfg_text, "{\"bits\":5,\"group_size\":64,\"mode\":\"affine\"}")
  let config_id = prefix_cache.identity_of("fx", cfg_text + "\n", quant_text)
  let model2_id = prefix_cache.identity_of("fx2", cfg_text, quant_text)
  emit("identity.other_id", other_id)?
  emit("identity.config_id", config_id)?
  emit("identity.model2_id", model2_id)?
  emit("identity.config_differs", config_id != model_id)?
  emit("identity.quant_differs", other_id != model_id)?
  emit("identity.model_differs", model2_id != model_id)?

  ## Blocks identity: fixed call sequence against the adopted policy.
  var rows: List[BlocksRow] = []
  let err_config = match blocks.start(1, 4, 4, "fx") {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("blocks.start_config", err_config)?
  var state = blocks.start(4, 8, 2, "fx")?
  rows += [BlocksRow(op: "start", result: "ok", detail: "", stats: stats_list(state))]
  let alloc1 = blocks.allocate(state, 3)
  state = alloc1.state
  var ids: List[Int] = []
  if let picked = alloc1.blocks {
    ids = picked
  }
  rows += [BlocksRow(op: "allocate3", result: "ok", detail: json.encode(ids)?, stats: stats_list(state))]
  let tokens = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
  match blocks.publish(state, ids, tokens, 0, 3) {
    Err(e) => rows += [BlocksRow(op: "publish", result: e.message, detail: "", stats: stats_list(state))],
    Ok(value) => {
      state = value
      rows += [BlocksRow(op: "publish", result: "ok", detail: "", stats: stats_list(state))]
    }
  }
  let look1 = blocks.lookup(state, [1, 2, 3, 4, 5, 6, 7, 8, 9])
  state = look1.state
  rows += [BlocksRow(op: "lookup1", result: "ok",
    detail: json.encode([look1.tokens, look1.blocks.len(), look1.hashes.len()])?, stats: stats_list(state))]
  emit("blocks.lookup1_hashes", look1.hashes)?
  let first_hash = look1.hashes.get(0)?
  let look2 = blocks.lookup(state, [1, 2, 3, 4, 9, 9, 9, 9])
  state = look2.state
  rows += [BlocksRow(op: "lookup2", result: "ok",
    detail: json.encode([look2.tokens, look2.blocks.len(), look2.hashes.len()])?, stats: stats_list(state))]
  emit("blocks.lookup2_hashes", look2.hashes)?
  let wrong = blocks.acquire(state, ids.get(0)?, "00")
  state = wrong.state
  rows += [BlocksRow(op: "acquire-wrong", result: f"{wrong.changed}", detail: "", stats: stats_list(state))]
  let right = blocks.acquire(state, ids.get(0)?, first_hash)
  state = right.state
  rows += [BlocksRow(op: "acquire-right", result: f"{right.changed}", detail: "", stats: stats_list(state))]
  let freed = blocks.free(state, ids.get(0)?)
  state = freed.state
  rows += [BlocksRow(op: "free1", result: f"{freed.changed}", detail: "", stats: stats_list(state))]
  let released = blocks.release(state, ids)
  state = released.state
  rows += [BlocksRow(op: "release", result: f"{released.released}", detail: "", stats: stats_list(state))]
  let candidates = blocks.evictable(state, 5)
  rows += [BlocksRow(op: "evictable", result: "ok", detail: json.encode(candidates)?, stats: stats_list(state))]
  let evicted = blocks.evict(state, ids.get(1)?)
  state = evicted.state
  rows += [BlocksRow(op: "evict2", result: f"{evicted.changed}", detail: "", stats: stats_list(state))]
  let alloc2 = blocks.allocate(state, 2)
  state = alloc2.state
  var ids2: List[Int] = []
  if let picked = alloc2.blocks {
    ids2 = picked
  }
  rows += [BlocksRow(op: "allocate2", result: "ok", detail: json.encode(ids2)?, stats: stats_list(state))]
  let look3 = blocks.lookup(state, tokens)
  state = look3.state
  rows += [BlocksRow(op: "lookup3", result: "ok",
    detail: json.encode([look3.tokens, look3.blocks.len(), look3.hashes.len()])?, stats: stats_list(state))]
  let neg = blocks.allocate(state, -1)
  rows += [BlocksRow(op: "allocate-neg", result: "none", detail: "", stats: stats_list(neg.state))]
  emit("blocks.rows", rows)?

  ## Prefix stats identity.
  let weights = load_weights(root, "cpu")?
  let opened = open_case("case-prefix", 6, 64, 8, 32, model_id)?
  var sa = new_server(opened.store, cfg, "cpu", weights, 6)?
  let prompt1 = prompt_of(bodies.get("p1")?)?
  sa = prefix_cache.session_submit(sa, "a1", bodies.get("p1")?, cfg, "cpu")?
  emit("prefix.first_submit_matched", sa.matched)?
  sa = run_until_closed(sa, "a1", "cpu")?
  emit("prefix.a1.tokens", slot_tokens(sa, "a1"?)?)?
  emit("prefix.a1.finish", slot_finish(sa, "a1"?)?)?
  emit("prefix.after_commit", stats_view(sa.store))?
  emit("prefix.after_commit_files", cache_files(opened.case_root)?)?
  let partial = prompt1[0..8]
  let look_partial = prefix_cache.lookup(sa.store, partial)
  emit("prefix.partial_matched", look_partial.matched)?
  sa = { ...sa, store: look_partial.store }
  let look_hit = prefix_cache.lookup(sa.store, prompt1)
  emit("prefix.hit_matched", look_hit.matched)?
  emit("prefix.hit_hashes", look_hit.hashes)?
  sa = { ...sa, store: look_hit.store }
  let restored = prefix_cache.restore(sa.store, cfg, look_hit.matched, look_hit.hashes, "cpu", null)?
  emit("prefix.restore_offset", restored.cache.offset)?
  var restore_lengths: List[Int] = []
  for layer in restored.cache.layers {
    restore_lengths += [layer.length]
  }
  emit("prefix.restore_lengths", restore_lengths)?
  sa = { ...sa, store: restored.store }
  let missing = prompt_of(bodies.get("p2")?)?
  let look_miss = prefix_cache.lookup(sa.store, missing)
  emit("prefix.miss_matched", look_miss.matched)?
  emit("prefix.miss_hashes_len", look_miss.hashes.len())?
  emit("prefix.after_lookups", stats_view(look_miss.store))?
  ## Chunk rule and restore-range rejections.
  let chunked = new_server(prefix_cache.open_store(opened.case_root, "fx", model_id, cfg, 6, 64, 8, 32)?,
                           cfg, "cpu", weights, 4)?
  let chunk_outcome = submit_code(chunked, "ce", bodies.get("p1")?, "cpu")?
  emit("prefix.chunk_error", chunk_outcome.code)?
  let empty_server = server.start_server("fx", tok, "native", "cpu", cfg, quant, weights,
    map.empty(), 6, 1)?
  let chunk_empty = match server.submit_restored(empty_server, "re", bodies.get("p1")?, 1,
      generation.cache_empty(cfg)) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("prefix.restore_range_offset", chunk_empty)?
  ## Full-match handling on a block-aligned prompt.
  let full_open = open_case("case-full", 3, 16, 8, 16, model_id)?
  var sf = new_server(full_open.store, cfg, "cpu", weights, 3)?
  sf = prefix_cache.session_submit(sf, "f1", bodies.get("c1")?, cfg, "cpu")?
  sf = run_until_closed(sf, "f1", "cpu")?
  emit("prefix.full.first_tokens", slot_tokens(sf, "f1"?)?)?
  emit("prefix.full.first_finish", slot_finish(sf, "f1"?)?)?
  emit("prefix.full.first_stats", stats_view(sf.store))?
  let prompt_c1 = prompt_of(bodies.get("c1")?)?
  let look_full = prefix_cache.lookup(sf.store, prompt_c1)
  emit("prefix.full.lookup_matched", look_full.matched)?
  emit("prefix.full.lookup_hashes", look_full.hashes)?
  sf = { ...sf, store: look_full.store }
  let full_restored = prefix_cache.restore(sf.store, cfg, look_full.matched, look_full.hashes, "cpu", null)?
  sf = { ...sf, store: full_restored.store }
  let range_outcome = match server.submit_restored(
      server.start_server("fx", tok, "native", "cpu", cfg, quant, weights, map.empty(), 3, 1)?,
      "rfull", bodies.get("c1")?, look_full.matched, full_restored.cache) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("prefix.full.restore_range", range_outcome)?
  var sf2 = new_server(sf.store, cfg, "cpu", weights, 3)?
  sf2 = prefix_cache.session_submit(sf2, "f2", bodies.get("c1")?, cfg, "cpu")?
  emit("prefix.full.second_matched", sf2.matched)?
  emit("prefix.full.second_offset", slot_offset(sf2, "f2"?)?)?
  emit("prefix.full.second_pending", slot_pending(sf2, "f2"?)?)?
  sf2 = run_until_closed(sf2, "f2", "cpu")?
  emit("prefix.full.second_tokens", slot_tokens(sf2, "f2"?)?)?
  emit("prefix.full.second_finish", slot_finish(sf2, "f2"?)?)?
  emit("prefix.full.second_stats", stats_view(sf2.store))?

  ## Persist-restart identity.
  let restart_open = open_case("case-restart", 6, 64, 8, 32, model_id)?
  var sb = new_server(restart_open.store, cfg, "cpu", weights, 6)?
  sb = prefix_cache.session_submit(sb, "r1", bodies.get("r1")?, cfg, "cpu")?
  sb = run_until_closed(sb, "r1", "cpu")?
  emit("restart.before.tokens", slot_tokens(sb, "r1"?)?)?
  emit("restart.before.finish", slot_finish(sb, "r1"?)?)?
  emit("restart.before.stats", stats_view(sb.store))?
  emit("restart.before.files", cache_files(restart_open.case_root)?)?
  let store_b2 = prefix_cache.open_store(restart_open.case_root, "fx", model_id, cfg, 6, 64, 8, 32)?
  emit("restart.reopen.stats", stats_view(store_b2))?
  var sb2 = new_server(store_b2, cfg, "cpu", weights, 6)?
  sb2 = prefix_cache.session_submit(sb2, "r1", bodies.get("r1")?, cfg, "cpu")?
  emit("restart.submit.matched", sb2.matched)?
  emit("restart.submit.offset", slot_offset(sb2, "r1"?)?)?
  emit("restart.submit.pending", slot_pending(sb2, "r1"?)?)?
  sb2 = run_until_closed(sb2, "r1", "cpu")?
  emit("restart.after.tokens", slot_tokens(sb2, "r1"?)?)?
  emit("restart.after.finish", slot_finish(sb2, "r1"?)?)?
  emit("restart.after.stats", stats_view(sb2.store))?
  emit("restart.after.logits", slot_logits(sb2, "r1"?)?)?
  let after_events = server.take_events(sb2.server)
  sb2 = { ...sb2, server: after_events.server }
  emit("restart.after.events", after_events.events)?
  ## Streaming request on the restarted store.
  sb2 = prefix_cache.session_submit(sb2, "rs", bodies.get("rstream")?, cfg, "cpu")?
  emit("restart.stream.matched", sb2.matched)?
  sb2 = run_until_closed(sb2, "rs", "cpu")?
  emit("restart.stream.tokens", slot_tokens(sb2, "rs"?)?)?
  emit("restart.stream.finish", slot_finish(sb2, "rs"?)?)?
  emit("restart.stream.stats", stats_view(sb2.store))?
  let stream_events = server.take_events(sb2.server)
  sb2 = { ...sb2, server: stream_events.server }
  emit("restart.stream.events", stream_events.events)?
  ## Failed request is not committed.
  let fail_open = open_case("case-fail", 6, 8, 8, 8, model_id)?
  var sfl = new_server(fail_open.store, cfg, "cpu", weights, 6)?
  sfl = prefix_cache.session_submit(sfl, "fail1", bodies.get("fail1")?, cfg, "cpu")?
  var fail_steps = 0
  while fail_steps < 40 {
    let slot = sfl.server.requests.get("fail1")?
    if slot.gen.tokens.len() >= 1 {
      break
    }
    sfl = prefix_cache.session_tick(sfl, cfg, false, false, "cpu")?
    fail_steps += 1
  }
  let fail_slot = sfl.server.requests.get("fail1")?
  emit("restart.fail.steps_tokens", fail_slot.gen.tokens)?
  sfl = { ...sfl, server: server.fail_all(sfl.server)? }
  let fail_events = server.take_events(sfl.server)
  sfl = { ...sfl, server: fail_events.server }
  emit("restart.fail.events", fail_events.events)?
  sfl = prefix_cache.session_tick(sfl, cfg, false, false, "cpu")?
  emit("restart.fail.finish", slot_finish(sfl, "fail1"?)?)?
  emit("restart.fail.stats", stats_view(sfl.store))?
  emit("restart.fail.files", cache_files(fail_open.case_root)?)?

  ## Invalidation identity.
  let store_b3 = prefix_cache.open_store(restart_open.case_root, "fx", other_id, cfg, 6, 64, 8, 32)?
  emit("restart.invalidate.stats", stats_view(store_b3))?
  emit("restart.invalidate.files_old", cache_files(restart_open.case_root)?)?
  var sb3 = new_server(store_b3, cfg, "cpu", weights, 6)?
  sb3 = prefix_cache.session_submit(sb3, "r1", bodies.get("r1")?, cfg, "cpu")?
  emit("invalidate.submit_matched", sb3.matched)?
  sb3 = run_until_closed(sb3, "r1", "cpu")?
  emit("invalidate.tokens", slot_tokens(sb3, "r1"?)?)?
  emit("invalidate.finish", slot_finish(sb3, "r1"?)?)?
  emit("invalidate.stats", stats_view(sb3.store))?
  emit("invalidate.files_new", cache_files(restart_open.case_root)?)?
  ## Malformed identity file.
  let badid_open = open_case("case-badid", 6, 64, 8, 32, model_id)?
  var sbad = new_server(badid_open.store, cfg, "cpu", weights, 6)?
  sbad = prefix_cache.session_submit(sbad, "b1", bodies.get("r1")?, cfg, "cpu")?
  sbad = run_until_closed(sbad, "b1", "cpu")?
  emit("badid.before.stats", stats_view(sbad.store))?
  badid_open.case_root.write(p"cache/identity.json", "{bad")?
  let store_bad = prefix_cache.open_store(badid_open.case_root, "fx", model_id, cfg, 6, 64, 8, 32)?
  emit("badid.reopen.stats", stats_view(store_bad))?
  emit("badid.reopen.files", cache_files(badid_open.case_root)?)?
  var sbad2 = new_server(store_bad, cfg, "cpu", weights, 6)?
  sbad2 = prefix_cache.session_submit(sbad2, "b2", bodies.get("r1")?, cfg, "cpu")?
  emit("badid.submit_matched", sbad2.matched)?
  sbad2 = run_until_closed(sbad2, "b2", "cpu")?
  emit("badid.tokens", slot_tokens(sbad2, "b2"?)?)?
  emit("badid.finish", slot_finish(sbad2, "b2"?)?)?
  emit("badid.after.stats", stats_view(sbad2.store))?
  emit("badid.after.files", cache_files(badid_open.case_root)?)?
  ## Block-size mismatch invalidates the same identity.
  let store_bs = prefix_cache.open_store(badid_open.case_root, "fx", model_id, cfg, 4, 64, 8, 32)?
  emit("badid.size_mismatch.stats", stats_view(store_bs))?
  emit("badid.size_mismatch.files", cache_files(badid_open.case_root)?)?
  let config_error = match prefix_cache.open_store(badid_open.case_root, "fx", model_id, cfg, 4, 64, 8, 0) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("invalidation.cache_config", config_error)?

  ## Corruption identity (binary block format).
  let corrupt_open = open_case("case-corrupt", 2, 16, 8, 16, model_id)?
  var sc = new_server(corrupt_open.store, cfg, "cpu", weights, 2)?
  sc = prefix_cache.session_submit(sc, "c1", bodies.get("c1")?, cfg, "cpu")?
  sc = run_until_closed(sc, "c1", "cpu")?
  emit("corrupt.before.stats", stats_view(sc.store))?
  let prompt_c1x = prompt_of(bodies.get("c1")?)?
  let c_tokens = slot_tokens(sc, "c1"?)? 
  let corrupt_look = prefix_cache.lookup(sc.store, prompt_c1x + c_tokens)
  sc = { ...sc, store: corrupt_look.store }
  let hashes = corrupt_look.hashes
  emit("corrupt.hashes", hashes)?
  emit("corrupt.block_count", hashes.len())?
  let cache_root = corrupt_open.case_root
  let h0 = hashes.get(0)?
  let h1 = hashes.get(1)?
  let h2 = hashes.get(2)?
  let h3 = hashes.get(3)?
  let h4 = hashes.get(4)?
  let h5 = hashes.get(5)?
  let h6 = hashes.get(6)?
  let h7 = hashes.get(7)?
  let h8 = hashes.get(8)?
  let h0_bytes = cache_root.read_bytes(Path("cache/block-" + h0 + ".bin").require(RelPath)?)?
  let h1_bytes = cache_root.read_bytes(Path("cache/block-" + h1 + ".bin").require(RelPath)?)?
  let h2_bytes = cache_root.read_bytes(Path("cache/block-" + h2 + ".bin").require(RelPath)?)?
  let h3_bytes = cache_root.read_bytes(Path("cache/block-" + h3 + ".bin").require(RelPath)?)?
  let h4_bytes = cache_root.read_bytes(Path("cache/block-" + h4 + ".bin").require(RelPath)?)?
  let h5_bytes = cache_root.read_bytes(Path("cache/block-" + h5 + ".bin").require(RelPath)?)?
  let h6_bytes = cache_root.read_bytes(Path("cache/block-" + h6 + ".bin").require(RelPath)?)?
  let h8_bytes = cache_root.read_bytes(Path("cache/block-" + h8 + ".bin").require(RelPath)?)?
  let desc_offset = 125 + 2 * 4
  let payload_offset = desc_offset + 2 * 31
  emit("layout.length", h0_bytes.len())?
  emit("layout.magic", h0_bytes.slice(0, 8).hex())?
  emit("layout.version", bytes.unpack_le(h0_bytes, 4, 8)?)?
  emit("layout.token_count", bytes.unpack_le(h0_bytes, 4, 12)?)?
  emit("layout.layer_count", bytes.unpack_le(h0_bytes, 4, 16)?)?
  emit("layout.model_id", h0_bytes.slice(20, 32).hex())?
  emit("layout.hash", h0_bytes.slice(52, 32).hex())?
  emit("layout.parent_flag", bytes.unpack_le(h0_bytes, 1, 84)?)?
  emit("layout.parent", h0_bytes.slice(85, 32).hex())?
  emit("layout.seq", bytes.unpack_le(h0_bytes, 8, 117)?)?
  emit("layout.tokens_offset", 125)?
  emit("layout.descriptors_offset", 125 + 2 * 4)?
  emit("layout.payload_offset", payload_offset)?
  emit("layout.desc0_kind", bytes.unpack_le(h0_bytes, 1, desc_offset + 4)?)?
  emit("layout.desc0_dtype", bytes.unpack_le(h0_bytes, 1, desc_offset + 5)?)?
  emit("layout.desc0_value_dtype", bytes.unpack_le(h0_bytes, 1, desc_offset + 18)?)?
  emit("layout.desc1_kind", bytes.unpack_le(h0_bytes, 1, desc_offset + 31 + 4)?)?
  emit("layout.desc1_dtype", bytes.unpack_le(h0_bytes, 1, desc_offset + 31 + 5)?)?
  emit("layout.desc1_value_dtype", bytes.unpack_le(h0_bytes, 1, desc_offset + 31 + 18)?)?
  emit("layout.desc1_positions", bytes.unpack_le(h0_bytes, 4, desc_offset + 31 + 6)?)?
  let layout_cut = h0_bytes.len() - 64
  emit("layout.checksum_offset", layout_cut)?
  emit("layout.checksum", h0_bytes.slice(layout_cut, 64).utf8()?)?
  emit("layout.body_sha256", h0_bytes.slice(0, layout_cut).sha256().hex())?
  let h1_bad = h1_bytes.slice(0, h1_bytes.len() / 2)
  let h2_bad = flip_byte(h2_bytes, payload_offset)?
  let h3_bad = flip_byte(h3_bytes, 117)?
  let h4_bad = reseal_bytes(flip_byte(h4_bytes, 0)?)?
  let h5_bad = reseal_bytes(flip_byte(h5_bytes, 8)?)?
  let h6_bad = reseal_bytes(flip_byte(h6_bytes, 20)?)?
  let big = "x".repeat(70000)?
  let empty_bytes = bytes.from_text("")
  match cache_root.mkdir(p"fixtures") {
    Err(_) => (),
    Ok(_) => ()
  }
  cache_root.write(Path("fixtures/valid.bin").require(RelPath)?, h0_bytes)?
  cache_root.write(Path("fixtures/truncated.bin").require(RelPath)?, h1_bad)?
  cache_root.write(Path("fixtures/payload-flip.bin").require(RelPath)?, h2_bad)?
  cache_root.write(Path("fixtures/header-flip.bin").require(RelPath)?, h3_bad)?
  cache_root.write(Path("fixtures/wrong-magic.bin").require(RelPath)?, h4_bad)?
  cache_root.write(Path("fixtures/wrong-version.bin").require(RelPath)?, h5_bad)?
  cache_root.write(Path("fixtures/wrong-model.bin").require(RelPath)?, h6_bad)?
  cache_root.write(Path("fixtures/empty.bin").require(RelPath)?, empty_bytes)?
  cache_root.write(Path("fixtures/oversized.bin").require(RelPath)?, big)?
  cache_root.write(Path("cache/block-xyz.bin").require(RelPath)?, empty_bytes)?
  cache_root.write_atomic(Path("cache/block-" + h1 + ".bin").require(RelPath)?, h1_bad)?
  cache_root.write_atomic(Path("cache/block-" + h2 + ".bin").require(RelPath)?, h2_bad)?
  cache_root.write_atomic(Path("cache/block-" + h3 + ".bin").require(RelPath)?, h3_bad)?
  cache_root.write_atomic(Path("cache/block-" + h4 + ".bin").require(RelPath)?, h4_bad)?
  cache_root.write_atomic(Path("cache/block-" + h5 + ".bin").require(RelPath)?, h5_bad)?
  cache_root.write_atomic(Path("cache/block-" + h6 + ".bin").require(RelPath)?, h6_bad)?
  cache_root.write(Path("cache/block-" + h7 + ".bin").require(RelPath)?, big)?
  let bad_name_hash = h8.byte_slice(0, 63) + digest_code(h8.byte_slice(63, 1))
  cache_root.write(Path("cache/block-" + bad_name_hash + ".bin").require(RelPath)?, h8_bytes)?
  cache_root.write(Path("cache/block-" + ("0".repeat(64)?) + ".bin").require(RelPath)?, empty_bytes)?
  let store_c2 = prefix_cache.open_store(corrupt_open.case_root, "fx", model_id, cfg, 2, 16, 8, 16)?
  emit("corrupt.after.stats", stats_view(store_c2))?
  emit("corrupt.after.files", cache_files(corrupt_open.case_root)?)?
  let look_after = prefix_cache.lookup(store_c2, prompt_c1x + c_tokens)
  emit("corrupt.after.matched", look_after.matched)?
  emit("corrupt.after.hashes", look_after.hashes)?
  ## Token count and layer shape corruptions (valid checksum).
  let shape_open = open_case("case-shape", 3, 8, 8, 16, model_id)?
  var ss = new_server(shape_open.store, cfg, "cpu", weights, 3)?
  ss = prefix_cache.session_submit(ss, "s1", bodies.get("c2")?, cfg, "cpu")?
  ss = run_until_closed(ss, "s1", "cpu")?
  let prompt_c2 = prompt_of(bodies.get("c2")?)?
  let s_tokens = slot_tokens(ss, "s1"?)? 
  let shape_look = prefix_cache.lookup(ss.store, prompt_c2 + s_tokens)
  ss = { ...ss, store: shape_look.store }
  let sh = shape_look.hashes
  emit("shape.hashes", sh)?
  let sh1 = sh.get(1)?
  let sh2 = sh.get(2)?
  let sh3 = sh.get(3)?
  let sh1_path = Path("cache/block-" + sh1 + ".bin").require(RelPath)?
  let sh2_path = Path("cache/block-" + sh2 + ".bin").require(RelPath)?
  let sh1_bytes = shape_open.case_root.read_bytes(sh1_path)?
  let sh2_bytes = shape_open.case_root.read_bytes(sh2_path)?
  let sh1_bad = reseal_bytes(replace_byte(sh1_bytes, 12, 2)?)?
  let sh2_bad = reseal_bytes(replace_byte(sh2_bytes, 125 + 3 * 4 + 6, 2)?)?
  shape_open.case_root.write_atomic(sh1_path, sh1_bad)?
  shape_open.case_root.write_atomic(sh2_path, sh2_bad)?
  let store_sh = prefix_cache.open_store(shape_open.case_root, "fx", model_id, cfg, 3, 8, 8, 16)?
  emit("shape.after.stats", stats_view(store_sh))?
  emit("shape.after.files", cache_files(shape_open.case_root)?)?
  let look_sh = prefix_cache.lookup(store_sh, prompt_c2 + s_tokens)
  emit("shape.after.matched", look_sh.matched)?
  emit("shape.after.hashes", look_sh.hashes)?
  ## Recovery pool capacity failure counts corrupt.
  let cap_open = open_case("case-cap", 3, 8, 8, 16, model_id)?
  var scap = new_server(cap_open.store, cfg, "cpu", weights, 3)?
  scap = prefix_cache.session_submit(scap, "k1", bodies.get("c1")?, cfg, "cpu")?
  scap = run_until_closed(scap, "k1", "cpu")?
  emit("cap.before.stats", stats_view(scap.store))?
  let store_cap = prefix_cache.open_store(cap_open.case_root, "fx", model_id, cfg, 3, 4, 2, 16)?
  emit("cap.after.stats", stats_view(store_cap))?
  emit("cap.after.files", cache_files(cap_open.case_root)?)?
  let look_cap = prefix_cache.lookup(store_cap, prompt_c1x + c_tokens)
  emit("cap.after.matched", look_cap.matched)?
  emit("cap.after.hashes", look_cap.hashes)?

  ## Bounded persistence identity.
  let bounded_open = open_case("case-bounded", 6, 64, 8, 5, model_id)?
  var sd = new_server(bounded_open.store, cfg, "cpu", weights, 6)?
  sd = prefix_cache.session_submit(sd, "b1", bodies.get("b1")?, cfg, "cpu")?
  sd = run_until_closed(sd, "b1", "cpu")?
  emit("bounded.after_a", stats_view(sd.store))?
  sd = prefix_cache.session_submit(sd, "b2", bodies.get("b2")?, cfg, "cpu")?
  sd = run_until_closed(sd, "b2", "cpu")?
  emit("bounded.after_b", stats_view(sd.store))?
  let prompt_a = prompt_of(bodies.get("b1")?)?
  let prompt_b = prompt_of(bodies.get("b2")?)?
  let touch_a = prefix_cache.lookup(sd.store, prompt_a)
  sd = { ...sd, store: touch_a.store }
  emit("bounded.touch_a_matched", touch_a.matched)?
  sd = prefix_cache.session_submit(sd, "b3", bodies.get("b3")?, cfg, "cpu")?
  sd = run_until_closed(sd, "b3", "cpu")?
  emit("bounded.after_c", stats_view(sd.store))?
  emit("bounded.after_c_files", cache_files(bounded_open.case_root)?)?
  let look_b = prefix_cache.lookup(sd.store, prompt_b)
  emit("bounded.lookup_b", look_b.matched)?
  emit("bounded.lookup_b_stats", stats_view(look_b.store))?
  let look_a = prefix_cache.lookup(look_b.store, prompt_a)
  emit("bounded.lookup_a", look_a.matched)?
  emit("bounded.lookup_a_stats", stats_view(look_a.store))?

  ## Disk-failure identity.
  let disk_open = open_case("case-diskfail", 6, 64, 8, 32, model_id)?
  var sd0 = new_server(disk_open.store, cfg, "cpu", weights, 6)?
  sd0 = prefix_cache.session_submit(sd0, "da", bodies.get("b1")?, cfg, "cpu")?
  sd0 = run_until_closed(sd0, "da", "cpu")?
  emit("diskfail.base.stats", stats_view(sd0.store))?
  emit("diskfail.base.files", cache_files(disk_open.case_root)?)?
  let prompt_b1_df = prompt_of(bodies.get("b1")?)?
  let base_hash = first_block_hash(6, prompt_b1_df)?
  let base_path = Path("cache/block-" + base_hash + ".bin").require(RelPath)?
  let base_bytes = disk_open.case_root.read_bytes(base_path)?
  emit("diskfail.base.digest", base_bytes.sha256().hex())?
  let prompt_r1_df = prompt_of(bodies.get("r1")?)?
  let fail_hash = first_block_hash(6, prompt_r1_df)?
  let fail_path = Path("cache/block-" + fail_hash + ".bin").require(RelPath)?
  let dir_ready = match disk_open.case_root.mkdir(fail_path) {
    Err(_) => false,
    Ok(_) => true
  }
  emit("diskfail.write.dir_ready", dir_ready)?
  var sw = new_server(sd0.store, cfg, "cpu", weights, 6)?
  sw = prefix_cache.session_submit(sw, "df1", bodies.get("r1")?, cfg, "cpu")?
  emit("diskfail.write.matched", sw.matched)?
  emit("diskfail.write.after_submit", stats_view(sw.store))?
  let wr = run_ticks(sw, "df1", "cpu")?
  emit("diskfail.write.code", wr.code)?
  emit("diskfail.write.stats", stats_view(wr.session.store))?
  emit("diskfail.write.files", cache_files(disk_open.case_root)?)?
  let base_after = disk_open.case_root.read_bytes(base_path)?
  emit("diskfail.write.digest_after", base_after.sha256().hex())?
  match disk_open.case_root.remove(fail_path, dir: true) {
    Err(_) => (),
    Ok(_) => ()
  }
  let wr2 = run_ticks(wr.session, "df1", "cpu")?
  emit("diskfail.write.recover.code", wr2.code)?
  emit("diskfail.write.recover.tokens", slot_tokens(wr2.session, "df1"?)?)?
  emit("diskfail.write.recover.finish", slot_finish(wr2.session, "df1"?)?)?
  emit("diskfail.write.recover.stats", stats_view(wr2.session.store))?
  emit("diskfail.write.recover.files", cache_files(disk_open.case_root)?)?

  ## Disk-failure during eviction removal.
  let evict_open = open_case("case-diskfail-evict", 6, 16, 8, 3, model_id)?
  var se = new_server(evict_open.store, cfg, "cpu", weights, 6)?
  se = prefix_cache.session_submit(se, "ea", bodies.get("r1")?, cfg, "cpu")?
  se = run_until_closed(se, "ea", "cpu")?
  emit("diskfail.evict.base.stats", stats_view(se.store))?
  emit("diskfail.evict.base.files", cache_files(evict_open.case_root)?)?
  let prompt_r1_e = prompt_of(bodies.get("r1")?)?
  let prompt_r1_hashes = prompt_block_hashes(6, prompt_r1_e)?
  let old_hash = prompt_r1_hashes.get(1)?
  let old_path = Path("cache/block-" + old_hash + ".bin").require(RelPath)?
  let old_bytes = evict_open.case_root.read_bytes(old_path)?
  let removed = match evict_open.case_root.remove(old_path) {
    Err(_) => false,
    Ok(_) => true
  }
  let made_dir = match evict_open.case_root.mkdir(old_path) {
    Err(_) => false,
    Ok(_) => true
  }
  emit("diskfail.evict.sabotage", [removed, made_dir])?
  var se2 = new_server(se.store, cfg, "cpu", weights, 6)?
  se2 = prefix_cache.session_submit(se2, "eb", bodies.get("b3")?, cfg, "cpu")?
  emit("diskfail.evict.after_submit", stats_view(se2.store))?
  let er = run_ticks(se2, "eb", "cpu")?
  emit("diskfail.evict.code", er.code)?
  emit("diskfail.evict.stats", stats_view(er.session.store))?
  match evict_open.case_root.remove(old_path, dir: true) {
    Err(_) => (),
    Ok(_) => ()
  }
  evict_open.case_root.write(old_path, old_bytes)?
  emit("diskfail.evict.files", cache_files(evict_open.case_root)?)?
  let er2 = run_ticks(er.session, "eb", "cpu")?
  emit("diskfail.evict.recover.code", er2.code)?
  emit("diskfail.evict.recover.tokens", slot_tokens(er2.session, "eb"?)?)?
  emit("diskfail.evict.recover.finish", slot_finish(er2.session, "eb"?)?)?
  emit("diskfail.evict.recover.stats", stats_view(er2.session.store))?
  emit("diskfail.evict.recover.files", cache_files(evict_open.case_root)?)?

  ## Pressure identity.
  let pressure_open = open_case("case-pressure", 6, 12, 2, 4, model_id)?
  var sp = new_server(pressure_open.store, cfg, "cpu", weights, 6)?
  var prows: List[PressureRow] = []
  let p1out = pressure_step(sp, "q1", "pq1", bodies.get("q1")?, "cpu")?
  sp = p1out.session
  prows += [p1out.row]
  let p2out = pressure_step(sp, "q2", "pq2", bodies.get("q2")?, "cpu")?
  sp = p2out.session
  prows += [p2out.row]
  let prompt_q1_p = prompt_of(bodies.get("q1")?)?
  let touch_q1_p = prefix_cache.lookup(sp.store, prompt_q1_p)
  sp = { ...sp, store: touch_q1_p.store }
  prows += [PressureRow(name: "touch_q1", stats: stats_view(sp.store), pool: pool_view(sp.store.pool),
                        files: cache_files(pressure_open.case_root)?)]
  emit("pressure.touch_q1_matched", touch_q1_p.matched)?
  let p3out = pressure_step(sp, "q3", "pq3", bodies.get("q3")?, "cpu")?
  sp = p3out.session
  prows += [p3out.row]
  let p4out = pressure_step(sp, "q4", "pq4", bodies.get("q4")?, "cpu")?
  sp = p4out.session
  prows += [p4out.row]
  let p5out = pressure_step(sp, "q5", "pq5", bodies.get("q5")?, "cpu")?
  sp = p5out.session
  prows += [p5out.row]
  emit("pressure.rows", prows)?
  let prompt_q5_p = prompt_of(bodies.get("q5")?)?
  let look_q5_p = prefix_cache.lookup(sp.store, prompt_q5_p)
  emit("pressure.lookup_q5_matched", look_q5_p.matched)?
  emit("pressure.lookup_q5_stats", stats_view(look_q5_p.store))?
  let look_q1_p = prefix_cache.lookup(look_q5_p.store, prompt_q1_p)
  emit("pressure.lookup_q1_matched", look_q1_p.matched)?
  emit("pressure.lookup_q1_stats", stats_view(look_q1_p.store))?
  let prompt_q2_p = prompt_of(bodies.get("q2")?)?
  let look_q2_p = prefix_cache.lookup(look_q1_p.store, prompt_q2_p)
  emit("pressure.lookup_q2_matched", look_q2_p.matched)?
  emit("pressure.lookup_q2_stats", stats_view(look_q2_p.store))?

  ## v2 native dtype payloads and sliding-window rebuild across matched blocks.
  v2_mode("v2f32", "mini-s-wide.json", "mini-s.safetensors")?
  v2_mode("v2bf16", "mini-s-wide-bf16.json", "mini-s-bf16.safetensors")?
  v2_mode("v2bf16w3", "mini-s-wide3-bf16.json", "mini-s-bf16.safetensors")?

  ## Hot (device-resident) block cache on CPU, then the hot partial-block tail case.
  hot_case("hotcache", "cpu", weights)?
  hot_tail_case("hotcache-tail", "cpu")?
  hot_tails_case("hotcache-tails", "cpu")?
  shared_prefix_case("shared-prefix", "cpu")?
} else {
  ## Metal restart identity.
  let weights_m = load_weights(root, "gpu")?
  let metal_open = open_case("case-metal", 6, 64, 8, 32, model_id)?
  var sm = new_server(metal_open.store, cfg, "gpu", weights_m, 6)?
  sm = prefix_cache.session_submit(sm, "m1", bodies.get("mstream")?, cfg, "gpu")?
  var before_rows: List[List[Float]] = []
  var before_steps = 0
  while before_steps < 100 {
    let slot = sm.server.requests.get("m1")?
    if slot.closed {
      break
    }
    sm = prefix_cache.session_tick(sm, cfg, false, false, "gpu")?
    let after = sm.server.requests.get("m1")?
    if after.gen.logits.len() > 0 and after.gen.pending_prompt.len() == 0 and before_rows.len() == after.gen.tokens.len() {
      before_rows += [after.gen.logits]
    }
    before_steps += 1
  }
  let slot_b = sm.server.requests.get("m1")?
  if slot_b.gen.logits.len() > 0 and slot_b.gen.pending_prompt.len() == 0 and before_rows.len() == slot_b.gen.tokens.len() {
    before_rows += [slot_b.gen.logits]
  }
  emit("metal.before.tokens", slot_b.gen.tokens)?
  emit("metal.before.finish", slot_b.finish_reason)?
  emit("metal.before.stats", stats_view(sm.store))?
  emit("metal.before.step_logits", before_rows)?
  emit("metal.before.events", server.take_events(sm.server).events)?
  let store_m2 = prefix_cache.open_store(metal_open.case_root, "fx", model_id, cfg, 6, 64, 8, 32)?
  emit("metal.reopen.stats", stats_view(store_m2))?
  var sm2 = new_server(store_m2, cfg, "gpu", weights_m, 6)?
  sm2 = prefix_cache.session_submit(sm2, "m1", bodies.get("mstream")?, cfg, "gpu")?
  emit("metal.submit.matched", sm2.matched)?
  emit("metal.submit.offset", slot_offset(sm2, "m1"?)?)?
  emit("metal.submit.pending", slot_pending(sm2, "m1"?)?)?
  var rows_m: List[List[Float]] = []
  var steps_m = 0
  while steps_m < 100 {
    let slot = sm2.server.requests.get("m1")?
    if slot.closed {
      break
    }
    sm2 = prefix_cache.session_tick(sm2, cfg, false, false, "gpu")?
    let after = sm2.server.requests.get("m1")?
    if after.gen.logits.len() > 0 and rows_m.len() == after.gen.tokens.len() {
      rows_m += [after.gen.logits]
    }
    steps_m += 1
  }
  let slot_m = sm2.server.requests.get("m1")?
  if slot_m.gen.logits.len() > 0 and rows_m.len() == slot_m.gen.tokens.len() {
    rows_m += [slot_m.gen.logits]
  }
  emit("metal.after.tokens", slot_m.gen.tokens)?
  emit("metal.after.finish", slot_m.finish_reason)?
  emit("metal.after.stats", stats_view(sm2.store))?
  emit("metal.after.step_logits", rows_m)?
  emit("metal.after.events", server.take_events(sm2.server).events)?

  ## Hot (in-memory) restore equivalence: the first request commits blocks into the hot pool;
  ## a second request for the same prompt on the same store restores the matched prefix from
  ## the hot entries without a reopen. Output must equal the cold first run.
  let hot_open = open_case("case-hot", 6, 64, 8, 32, model_id)?
  var sh = new_server(hot_open.store, cfg, "gpu", weights_m, 6)?
  sh = prefix_cache.session_submit(sh, "h1", bodies.get("mstream")?, cfg, "gpu")?
  let hot_first = run_collected(sh, cfg, "h1", "gpu")?
  sh = hot_first.session
  emit("hot.first.tokens", slot_tokens(sh, "h1")?)?
  emit("hot.first.finish", slot_finish(sh, "h1")?)?
  emit("hot.first.step_logits", hot_first.rows)?
  emit("hot.first.stats", stats_view(sh.store))?
  let hot_first_taken = server.take_events(sh.server)
  sh = { ...sh, server: hot_first_taken.server }
  emit("hot.first.events", hot_first_taken.events)?
  sh = prefix_cache.session_submit(sh, "h2", bodies.get("mstream")?, cfg, "gpu")?
  emit("hot.submit.matched", sh.matched)?
  emit("hot.submit.offset", slot_offset(sh, "h2")?)?
  emit("hot.submit.pending", slot_pending(sh, "h2")?)?
  let hot_second = run_collected(sh, cfg, "h2", "gpu")?
  sh = hot_second.session
  emit("hot.second.tokens", slot_tokens(sh, "h2")?)?
  emit("hot.second.finish", slot_finish(sh, "h2")?)?
  emit("hot.second.step_logits", hot_second.rows)?
  emit("hot.second.stats", stats_view(sh.store))?
  emit("hot.second.events", server.take_events(sh.server).events)?

  ## SSD restore equivalence: after committing to disk and reopening the store, the restored
  ## request must equal the cold first run of the same store.
  let ssd_open = open_case("case-ssd", 6, 64, 8, 32, model_id)?
  var ss = new_server(ssd_open.store, cfg, "gpu", weights_m, 6)?
  ss = prefix_cache.session_submit(ss, "s1", bodies.get("mstream")?, cfg, "gpu")?
  let ssd_warm = run_collected(ss, cfg, "s1", "gpu")?
  ss = ssd_warm.session
  emit("ssd.warm.tokens", slot_tokens(ss, "s1")?)?
  emit("ssd.warm.finish", slot_finish(ss, "s1")?)?
  emit("ssd.warm.step_logits", ssd_warm.rows)?
  emit("ssd.warm.stats", stats_view(ss.store))?
  let store_ssd = prefix_cache.open_store(ssd_open.case_root, "fx", model_id, cfg, 6, 64, 8, 32)?
  emit("ssd.reopen.stats", stats_view(store_ssd))?
  var ss2 = new_server(store_ssd, cfg, "gpu", weights_m, 6)?
  ss2 = prefix_cache.session_submit(ss2, "s2", bodies.get("mstream")?, cfg, "gpu")?
  emit("ssd.submit.matched", ss2.matched)?
  emit("ssd.submit.offset", slot_offset(ss2, "s2")?)?
  emit("ssd.submit.pending", slot_pending(ss2, "s2")?)?
  let ssd_restored = run_collected(ss2, cfg, "s2", "gpu")?
  ss2 = ssd_restored.session
  emit("ssd.restored.tokens", slot_tokens(ss2, "s2")?)?
  emit("ssd.restored.finish", slot_finish(ss2, "s2")?)?
  emit("ssd.restored.step_logits", ssd_restored.rows)?
  emit("ssd.restored.stats", stats_view(ss2.store))?
  emit("ssd.restored.events", server.take_events(ss2.server).events)?

  ## Hot (device-resident) block cache on Metal, then the hot partial-block tail case.
  hot_case("hotcache-metal", "gpu", weights_m)?
  hot_tail_case("hotcache-tail-metal", "gpu")?
  hot_tails_case("hotcache-tails-metal", "gpu")?
  shared_prefix_case("shared-prefix-metal", "gpu")?
}

root.close()?
