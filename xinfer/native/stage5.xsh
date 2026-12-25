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

type LookupView = {matched: Int, hashes_len: Int, ids_len: Int}

type FileInfo = {files: Int, bytes: Int}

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

proc cache_files(root_fs: FsRoot, model_id: Str) -> Result[FileInfo, Error] {
  let dir = p"cache".require(RelPath)?
  match root_fs.children(dir) {
    Err(_) => Ok(FileInfo(files: 0, bytes: 0)),
    Ok(listing) => {
      var count = 0
      var total = 0
      for child in listing.children {
        let name = child.name()
        if name.starts_with("block-") and name.ends_with(".json") {
          count += 1
          match root_fs.stat(child) {
            Err(_) => (),
            Ok(info) => {
              total += info.size
            }
          }
        }
      }
      Ok(FileInfo(files: count, bytes: total))
    }
  }
}

let tok = tokenizer.parse_tokenizer(root.read_text(p"tok-full.json")?)?
let cfg_text = root.read_text(p"mini-s.json")?
let quant_text = root.read_text(p"mini-s.quant.json")?
let cfg = glimmer.parse_config(cfg_text)?
let quant = glimmer.parse_quant(quant_text)?
let bodies = (json.decode(root.read_text(p"bodies.json")?)?.require(Map[Str, Str]))?
let model_id = prefix_cache.identity_of("fx", cfg_text, quant_text)

proc load_weights(root_fs: FsRoot, device: Str) -> Result[Map[Str, Tensor], Error] {
  let raw = tensor.load_safetensors(root_fs, p"mini-s.safetensors", device)?
  glimmer.sanitize(raw)
}

## Shared native run helpers.
proc new_server(store: prefix_cache.Store, device: Str, weights: Map[Str, Tensor],
                bs: Int) -> Result[prefix_cache.Session, Error] {
  let empty_logits: Map[Str, List[List[Float]]] = map.empty()
  let srv = server.start_server("fx", tok, "native", device, cfg, quant, weights, empty_logits, bs, 1)?
  Ok(prefix_cache.session_start(store, srv))
}

type RunResult = {
  session: prefix_cache.Session,
  steps: Int,
}

proc run_until_closed(session: prefix_cache.Session, id: Str, device: Str) -> Result[prefix_cache.Session, Error] {
  var s = session
  var steps = 0
  while steps < 80 {
    let slot = s.server.requests.get(id)?
    if slot.closed {
      break
    }
    s = prefix_cache.session_tick(s, cfg, false, false, device)?
    steps += 1
  }
  Ok(s)
}

proc slot_offset(session: prefix_cache.Session, id: Str) -> Result[Int, Error] {
  let slot = session.server.requests.get(id)?
  Ok(slot.gen.cache.offset)
}

proc slot_pending(session: prefix_cache.Session, id: Str) -> Result[Int, Error] {
  let slot = session.server.requests.get(id)?
  Ok(slot.gen.pending_prompt.len())
}

proc slot_tokens(session: prefix_cache.Session, id: Str) -> Result[List[Int], Error] {
  let slot = session.server.requests.get(id)?
  Ok(slot.gen.tokens)
}

proc slot_finish(session: prefix_cache.Session, id: Str) -> Result[Str, Error] {
  let slot = session.server.requests.get(id)?
  Ok(slot.finish_reason)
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

proc open_case(name: Str, block_size: Int, max_blocks: Int, initial: Int, max_persisted: Int,
               use_model_id: Str) -> Result[prefix_cache.Store, Error] {
  match root.mkdir(Path(name).require(RelPath)?) {
    Err(_) => (),
    Ok(_) => ()
  }
  let case_root = fs.open_root(Path(name).require(RelPath)?)?
  prefix_cache.open_store(case_root, "fx", use_model_id, cfg, block_size, max_blocks, initial,
                          max_persisted)
}

if dev == "cpu" {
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
  let first_hash = look1.hashes.get(0)?
  let look2 = blocks.lookup(state, [1, 2, 3, 4, 9, 9, 9, 9])
  state = look2.state
  rows += [BlocksRow(op: "lookup2", result: "ok",
    detail: json.encode([look2.tokens, look2.blocks.len(), look2.hashes.len()])?, stats: stats_list(state))]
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
  let store_a = open_case("case-prefix", 6, 64, 8, 32, model_id)?
  let weights = load_weights(root, "cpu")?
  var sa = new_server(store_a, "cpu", weights, 6)?
  let prompt1 = match server.parse_chat_request(bodies.get("p1")?) {
    Err(e) => {
      print ("p1 parse " + e.message)
      exit 1
    },
    Ok(req) => server.request_prompt(tok, req)?
  }
  sa = prefix_cache.session_submit(sa, "a1", bodies.get("p1")?, cfg, "cpu")?
  emit("prefix.first_submit_matched", sa.matched)?
  sa = run_until_closed(sa, "a1", "cpu")?
  emit("prefix.a1.tokens", slot_tokens(sa, "a1"?)?)?
  emit("prefix.a1.finish", slot_finish(sa, "a1"?)?)?
  emit("prefix.after_commit", stats_view(sa.store))?
  emit("prefix.after_commit_files", cache_files(fs.open_root(p"case-prefix")?, model_id)?)?
  let partial = prompt1[0..8]
  let look_partial = prefix_cache.lookup(sa.store, partial)
  emit("prefix.partial_matched", look_partial.matched)?
  sa = { ...sa, store: look_partial.store }
  let look_hit = prefix_cache.lookup(sa.store, prompt1)
  emit("prefix.hit_matched", look_hit.matched)?
  emit("prefix.hit_hashes_len", look_hit.hashes.len())?
  sa = { ...sa, store: look_hit.store }
  let restored = prefix_cache.restore(sa.store, cfg, look_hit.matched, look_hit.hashes, "cpu")?
  emit("prefix.restore_offset", restored.cache.offset)?
  var restore_lengths: List[Int] = []
  for layer in restored.cache.layers {
    restore_lengths += [layer.length]
  }
  emit("prefix.restore_lengths", restore_lengths)?
  sa = { ...sa, store: restored.store }
  let missing = match server.parse_chat_request(bodies.get("p2")?) {
    Err(e) => {
      print ("p2 parse " + e.message)
      exit 1
    },
    Ok(req) => server.request_prompt(tok, req)?
  }
  let look_miss = prefix_cache.lookup(sa.store, missing)
  emit("prefix.miss_matched", look_miss.matched)?
  emit("prefix.after_lookups", stats_view(look_miss.store))?

  ## Persist-restart identity.
  let store_b = open_case("case-restart", 6, 64, 8, 32, model_id)?
  let weights_b = load_weights(root, "cpu")?
  var sb = new_server(store_b, "cpu", weights_b, 6)?
  sb = prefix_cache.session_submit(sb, "r1", bodies.get("r1")?, cfg, "cpu")?
  sb = run_until_closed(sb, "r1", "cpu")?
  emit("restart.before.tokens", slot_tokens(sb, "r1"?)?)?
  emit("restart.before.finish", slot_finish(sb, "r1"?)?)?
  emit("restart.before.stats", stats_view(sb.store))?
  emit("restart.before.files", cache_files(fs.open_root(p"case-restart")?, model_id)?)?
  let store_b2 = prefix_cache.open_store(fs.open_root(p"case-restart")?, "fx", model_id, cfg, 6, 64, 8, 32)?
  emit("restart.reopen.stats", stats_view(store_b2))?
  var sb2 = new_server(store_b2, "cpu", weights_b, 6)?
  sb2 = prefix_cache.session_submit(sb2, "r1", bodies.get("r1")?, cfg, "cpu")?
  emit("restart.submit.matched", sb2.matched)?
  emit("restart.submit.offset", slot_offset(sb2, "r1"?)?)?
  emit("restart.submit.pending", slot_pending(sb2, "r1"?)?)?
  sb2 = run_until_closed(sb2, "r1", "cpu")?
  emit("restart.after.tokens", slot_tokens(sb2, "r1"?)?)?
  emit("restart.after.finish", slot_finish(sb2, "r1"?)?)?
  emit("restart.after.stats", stats_view(sb2.store))?
  let slot_after = sb2.server.requests.get("r1")?
  emit("restart.after.logits", slot_after.gen.logits)?
  emit("restart.after.events", event_split(sb2.server.outbox, "r1"))?

  ## Other model id invalidates the store.
  let other_id = prefix_cache.identity_of("fx", cfg_text, "{\"bits\":5,\"group_size\":64,\"mode\":\"affine\"}")
  emit("identity.differs", other_id != model_id)?
  let store_b3 = prefix_cache.open_store(fs.open_root(p"case-restart")?, "fx", other_id, cfg, 6, 64, 8, 32)?
  emit("restart.invalidate.stats", stats_view(store_b3))?
  emit("restart.invalidate.files_old", cache_files(fs.open_root(p"case-restart")?, model_id)?)?
  emit("restart.invalidate.files_new", cache_files(fs.open_root(p"case-restart")?, other_id)?)?
  var sb3 = new_server(store_b3, "cpu", weights_b, 6)?
  sb3 = prefix_cache.session_submit(sb3, "r1", bodies.get("r1")?, cfg, "cpu")?
  emit("invalidate.submit_matched", sb3.matched)?
  sb3 = run_until_closed(sb3, "r1", "cpu")?
  emit("invalidate.tokens", slot_tokens(sb3, "r1"?)?)?
  emit("invalidate.finish", slot_finish(sb3, "r1"?)?)?
  emit("invalidate.stats", stats_view(sb3.store))?
  emit("invalidate.files_new", cache_files(fs.open_root(p"case-restart")?, other_id)?)?

  ## Corruption identity.
  let store_c = open_case("case-corrupt", 3, 64, 8, 32, model_id)?
  let weights_c = load_weights(root, "cpu")?
  var sc = new_server(store_c, "cpu", weights_c, 3)?
  sc = prefix_cache.session_submit(sc, "c1", bodies.get("c1")?, cfg, "cpu")?
  let prompt_c = match server.parse_chat_request(bodies.get("c1")?) {
    Err(e) => {
      print ("c1 parse " + e.message)
      exit 1
    },
    Ok(req) => server.request_prompt(tok, req)?
  }
  sc = run_until_closed(sc, "c1", "cpu")?
  emit("corrupt.before.stats", stats_view(sc.store))?
  let c_tokens = slot_tokens(sc, "c1"?)? 
  let corrupt_look = prefix_cache.lookup(sc.store, prompt_c + c_tokens)
  let hashes = corrupt_look.hashes
  emit("corrupt.block_count", hashes.len())?
  let case_root = fs.open_root(p"case-corrupt")?
  let h0 = hashes.get(0)?
  let h1 = hashes.get(1)?
  let h2 = hashes.get(2)?
  let h3 = hashes.get(3)?
  let h4 = hashes.get(4)?
  let h5 = hashes.get(5)?
  case_root.write(Path("cache/block-" + h1 + ".json").require(RelPath)?, "{not json")?
  let text3 = case_root.read_text(Path("cache/block-" + h3 + ".json").require(RelPath)?)?
  case_root.write(Path("cache/block-" + h3 + ".json").require(RelPath)?,
    text3.replace("\"model_id\":\"fx\"", with: "\"model_id\":\"fz\""))?
  case_root.write(Path("cache/block-" + h4 + ".json").require(RelPath)?, "")?
  let big = "x".repeat(70000)?
  case_root.write(Path("cache/block-" + h5 + ".json").require(RelPath)?, big)?
  emit("corrupt.h0_kept_expected", h0 != "")?
  let store_c2 = prefix_cache.open_store(case_root, "fx", model_id, cfg, 3, 64, 8, 32)?
  emit("corrupt.after.stats", stats_view(store_c2))?
  emit("corrupt.after.files", cache_files(case_root, model_id)?)?
  let look_after = prefix_cache.lookup(store_c2, prompt_c)
  emit("corrupt.after.matched", look_after.matched)?
  emit("corrupt.rename.unused", [h0.byte_len(), h2.byte_len()])?

  ## Bounded persistence identity.
  let store_d = open_case("case-bounded", 6, 64, 8, 5, model_id)?
  let weights_d = load_weights(root, "cpu")?
  var sd = new_server(store_d, "cpu", weights_d, 6)?
  sd = prefix_cache.session_submit(sd, "b1", bodies.get("b1")?, cfg, "cpu")?
  sd = run_until_closed(sd, "b1", "cpu")?
  emit("bounded.after_a", stats_view(sd.store))?
  sd = prefix_cache.session_submit(sd, "b2", bodies.get("b2")?, cfg, "cpu")?
  sd = run_until_closed(sd, "b2", "cpu")?
  emit("bounded.after_b", stats_view(sd.store))?
  let prompt_a = match server.parse_chat_request(bodies.get("b1")?) {
    Err(e) => {
      print ("b1 parse " + e.message)
      exit 1
    },
    Ok(req) => server.request_prompt(tok, req)?
  }
  let prompt_b = match server.parse_chat_request(bodies.get("b2")?) {
    Err(e) => {
      print ("b2 parse " + e.message)
      exit 1
    },
    Ok(req) => server.request_prompt(tok, req)?
  }
  let touch_a = prefix_cache.lookup(sd.store, prompt_a)
  sd = { ...sd, store: touch_a.store }
  emit("bounded.touch_a_matched", touch_a.matched)?
  sd = prefix_cache.session_submit(sd, "b3", bodies.get("b3")?, cfg, "cpu")?
  sd = run_until_closed(sd, "b3", "cpu")?
  emit("bounded.after_c", stats_view(sd.store))?
  emit("bounded.after_c_files", cache_files(fs.open_root(p"case-bounded")?, model_id)?)?
  let look_b = prefix_cache.lookup(sd.store, prompt_b)
  emit("bounded.lookup_b", look_b.matched)?
  emit("bounded.lookup_b_stats", stats_view(look_b.store))?
  let look_a = prefix_cache.lookup(look_b.store, prompt_a)
  emit("bounded.lookup_a", look_a.matched)?
  emit("bounded.lookup_a_stats", stats_view(look_a.store))?
} else {
  ## Metal restart identity.
  let store_m = open_case("case-metal", 6, 64, 8, 32, model_id)?
  let weights_m = load_weights(root, "gpu")?
  var sm = new_server(store_m, "gpu", weights_m, 6)?
  sm = prefix_cache.session_submit(sm, "m1", bodies.get("mstream")?, cfg, "gpu")?
  let prompt_m = match server.parse_chat_request(bodies.get("mstream")?) {
    Err(e) => {
      print ("mstream parse " + e.message)
      exit 1
    },
    Ok(req) => server.request_prompt(tok, req)?
  }
  sm = run_until_closed(sm, "m1", "gpu")?
  emit("metal.before.tokens", slot_tokens(sm, "m1"?)?)?
  emit("metal.before.finish", slot_finish(sm, "m1"?)?)?
  emit("metal.before.stats", stats_view(sm.store))?
  let store_m2 = prefix_cache.open_store(fs.open_root(p"case-metal")?, "fx", model_id, cfg, 6, 64, 8, 32)?
  emit("metal.reopen.stats", stats_view(store_m2))?
  var sm2 = new_server(store_m2, "gpu", weights_m, 6)?
  sm2 = prefix_cache.session_submit(sm2, "m1", bodies.get("mstream")?, cfg, "gpu")?
  emit("metal.submit.matched", sm2.matched)?
  emit("metal.submit.offset", slot_offset(sm2, "m1"?)?)?
  emit("metal.submit.pending", slot_pending(sm2, "m1"?)?)?
  var rows_m: List[List[Float]] = []
  var steps_m = 0
  while steps_m < 80 {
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
  emit("metal.after.tokens", slot_tokens(sm2, "m1"?)?)?
  emit("metal.after.finish", slot_finish(sm2, "m1"?)?)?
  emit("metal.after.stats", stats_view(sm2.store))?
  emit("metal.after.step_logits", rows_m)?
  emit("metal.after.prompt_len", prompt_m.len())?
}

root.close()?
