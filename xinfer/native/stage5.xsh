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

proc new_server(store: prefix_cache.Store, device: Str, weights: Map[Str, Tensor], bs: Int,
                chunk: Int) -> Result[prefix_cache.Session, Error] {
  let empty_logits: Map[Str, List[List[Float]]] = map.empty()
  let srv = server.start_server("fx", tok, "native", device, cfg, quant, weights, empty_logits, chunk, 1)?
  Ok(prefix_cache.session_start(store, srv))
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

proc cache_root_to_envelope(root_fs: FsRoot, hash: Str) -> Result[prefix_cache.BlockEnvelope, Error] {
  let text = root_fs.read_text(Path("cache/block-" + hash + ".json").require(RelPath)?)?
  json.decode(text)?.require(prefix_cache.BlockEnvelope)
}

proc submit_code(session: prefix_cache.Session, id: Str, body: Str, device: Str) -> Result[SubmitOutcome, Error] {
  match prefix_cache.session_submit(session, id, body, cfg, device) {
    Err(e) => Ok(SubmitOutcome(session: session, code: e.message)),
    Ok(value) => Ok(SubmitOutcome(session: value, code: "ok"))
  }
}

proc flip_char(ch: Str) -> Str {
  if ch == "0" {
    "1"
  } else {
    "0"
  }
}

proc digest_code(ch: Str) -> Str {
  if ch == "f" {
    "e"
  } else {
    "f"
  }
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
  var sa = new_server(opened.store, "cpu", weights, 6, 6)?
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
  let restored = prefix_cache.restore(sa.store, cfg, look_hit.matched, look_hit.hashes, "cpu")?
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
                           "cpu", weights, 6, 4)?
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
  var sf = new_server(full_open.store, "cpu", weights, 3, 3)?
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
  let full_restored = prefix_cache.restore(sf.store, cfg, look_full.matched, look_full.hashes, "cpu")?
  sf = { ...sf, store: full_restored.store }
  let range_outcome = match server.submit_restored(
      server.start_server("fx", tok, "native", "cpu", cfg, quant, weights, map.empty(), 3, 1)?,
      "rfull", bodies.get("c1")?, look_full.matched, full_restored.cache) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("prefix.full.restore_range", range_outcome)?
  var sf2 = new_server(sf.store, "cpu", weights, 3, 3)?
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
  var sb = new_server(restart_open.store, "cpu", weights, 6, 6)?
  sb = prefix_cache.session_submit(sb, "r1", bodies.get("r1")?, cfg, "cpu")?
  sb = run_until_closed(sb, "r1", "cpu")?
  emit("restart.before.tokens", slot_tokens(sb, "r1"?)?)?
  emit("restart.before.finish", slot_finish(sb, "r1"?)?)?
  emit("restart.before.stats", stats_view(sb.store))?
  emit("restart.before.files", cache_files(restart_open.case_root)?)?
  let store_b2 = prefix_cache.open_store(restart_open.case_root, "fx", model_id, cfg, 6, 64, 8, 32)?
  emit("restart.reopen.stats", stats_view(store_b2))?
  var sb2 = new_server(store_b2, "cpu", weights, 6, 6)?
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
  var sfl = new_server(fail_open.store, "cpu", weights, 6, 6)?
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
  var sb3 = new_server(store_b3, "cpu", weights, 6, 6)?
  sb3 = prefix_cache.session_submit(sb3, "r1", bodies.get("r1")?, cfg, "cpu")?
  emit("invalidate.submit_matched", sb3.matched)?
  sb3 = run_until_closed(sb3, "r1", "cpu")?
  emit("invalidate.tokens", slot_tokens(sb3, "r1"?)?)?
  emit("invalidate.finish", slot_finish(sb3, "r1"?)?)?
  emit("invalidate.stats", stats_view(sb3.store))?
  emit("invalidate.files_new", cache_files(restart_open.case_root)?)?
  ## Malformed identity file.
  let badid_open = open_case("case-badid", 6, 64, 8, 32, model_id)?
  var sbad = new_server(badid_open.store, "cpu", weights, 6, 6)?
  sbad = prefix_cache.session_submit(sbad, "b1", bodies.get("r1")?, cfg, "cpu")?
  sbad = run_until_closed(sbad, "b1", "cpu")?
  emit("badid.before.stats", stats_view(sbad.store))?
  badid_open.case_root.write(p"cache/identity.json", "{bad")?
  let store_bad = prefix_cache.open_store(badid_open.case_root, "fx", model_id, cfg, 6, 64, 8, 32)?
  emit("badid.reopen.stats", stats_view(store_bad))?
  emit("badid.reopen.files", cache_files(badid_open.case_root)?)?
  var sbad2 = new_server(store_bad, "cpu", weights, 6, 6)?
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

  ## Corruption identity.
  let corrupt_open = open_case("case-corrupt", 3, 8, 8, 16, model_id)?
  var sc = new_server(corrupt_open.store, "cpu", weights, 3, 3)?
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
  # malformed file name
  cache_root.write(Path("cache/block-xyz.json").require(RelPath)?, "{}")?
  # invalid JSON
  cache_root.write(Path("cache/block-" + h1 + ".json").require(RelPath)?, "{not json")?
  # checksum tamper: flip one hex digit of the checksum
  let text2 = cache_root.read_text(Path("cache/block-" + h2 + ".json").require(RelPath)?)?
  let cpos = (text2.find("\"checksum\":\"") ?? -1) + 12
  let tampered2 = text2.byte_slice(0, cpos) + flip_char(text2.byte_slice(cpos, 1)) + text2.byte_slice(cpos + 1)
  cache_root.write(Path("cache/block-" + h2 + ".json").require(RelPath)?, tampered2)?
  # wrong file name for a valid envelope (header hash mismatch)
  let text3 = cache_root.read_text(Path("cache/block-" + h3 + ".json").require(RelPath)?)?
  let bad_name_hash = h3.byte_slice(0, 63) + digest_code(h3.byte_slice(63, 1))
  cache_root.write(Path("cache/block-" + bad_name_hash + ".json").require(RelPath)?, text3)?
  # empty and oversized files
  cache_root.write(Path("cache/block-" + h4 + ".json").require(RelPath)?, "")?
  let big = "x".repeat(70000)?
  cache_root.write(Path("cache/block-" + h5 + ".json").require(RelPath)?, big)?
  let store_c2 = prefix_cache.open_store(corrupt_open.case_root, "fx", model_id, cfg, 3, 8, 8, 16)?
  emit("corrupt.after.stats", stats_view(store_c2))?
  emit("corrupt.after.files", cache_files(corrupt_open.case_root)?)?
  let look_after = prefix_cache.lookup(store_c2, prompt_c1x + c_tokens)
  emit("corrupt.after.matched", look_after.matched)?
  emit("corrupt.after.hashes", look_after.hashes)?
  ## Token count and layer shape corruptions (resealed).
  let shape_open = open_case("case-shape", 3, 8, 8, 16, model_id)?
  var ss = new_server(shape_open.store, "cpu", weights, 3, 3)?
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
  let e1 = cache_root_to_envelope(shape_open.case_root, sh1)?
  let p1 = e1.payload
  let e1_bad = prefix_cache.BlockPayload(version: p1.version, hash: p1.hash, parent: p1.parent,
    model_id: p1.model_id, tokens: p1.tokens[0..p1.tokens.len() - 1], full: p1.full, tail: p1.tail, seq: p1.seq)
  shape_open.case_root.write(Path("cache/block-" + sh1 + ".json").require(RelPath)?,
    json.encode(prefix_cache.seal(e1_bad)?)?)?
  let e2 = cache_root_to_envelope(shape_open.case_root, sh2)?
  let p2 = e2.payload
  var bad_full: List[prefix_cache.LayerData] = []
  for layer in p2.full {
    if bad_full.len() == 0 {
      bad_full += [prefix_cache.LayerData(index: layer.index, positions: layer.positions,
        keys: layer.keys[0..layer.keys.len() - 1], values: layer.values)]
    } else {
      bad_full += [layer]
    }
  }
  let e2_bad = prefix_cache.BlockPayload(version: p2.version, hash: p2.hash, parent: p2.parent,
    model_id: p2.model_id, tokens: p2.tokens, full: bad_full, tail: p2.tail, seq: p2.seq)
  shape_open.case_root.write(Path("cache/block-" + sh2 + ".json").require(RelPath)?,
    json.encode(prefix_cache.seal(e2_bad)?)?)?
  let store_sh = prefix_cache.open_store(shape_open.case_root, "fx", model_id, cfg, 3, 8, 8, 16)?
  emit("shape.after.stats", stats_view(store_sh))?
  emit("shape.after.files", cache_files(shape_open.case_root)?)?
  let look_sh = prefix_cache.lookup(store_sh, prompt_c2 + s_tokens)
  emit("shape.after.matched", look_sh.matched)?
  emit("shape.after.hashes", look_sh.hashes)?
  ## Recovery pool capacity failure counts corrupt.
  let cap_open = open_case("case-cap", 3, 8, 8, 16, model_id)?
  var scap = new_server(cap_open.store, "cpu", weights, 3, 3)?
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
  var sd = new_server(bounded_open.store, "cpu", weights, 6, 6)?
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
} else {
  ## Metal restart identity.
  let weights_m = load_weights(root, "gpu")?
  let metal_open = open_case("case-metal", 6, 64, 8, 32, model_id)?
  var sm = new_server(metal_open.store, "gpu", weights_m, 6, 6)?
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
  var sm2 = new_server(store_m2, "gpu", weights_m, 6, 6)?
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
}

root.close()?
