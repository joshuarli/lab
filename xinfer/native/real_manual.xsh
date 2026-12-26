use server
use tokenizer
use glimmer
use generation
use glimmer_template
use wire_json
use prefix_cache

type CaseBody = {name: Str, body: Str, forced_suffix: Str?, positions: List[Int], greedy: Int}
type CaseSet = {current_date: Str, cases: List[CaseBody]}
type Receipts = {probes: List[Int], cases: Map[Str, Any]}

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  let line = name + " " + json.encode(value)?
  print --flush (line)
}

proc ids_sha256(ids: List[Int]) -> Result[Str, Error] {
  let encoded = json.encode(ids)?
  Ok(hash.sha256(bytes.from_text(encoded)).hex())
}

proc row_receipt(row: List[Float], probes: List[Int]) -> Result[Map[Str, Any], Error] {
  var ids: List[Int] = []
  var vals: List[Float] = []
  var threshold = -1.0e30
  for i in range(row.len()) {
    let v = row.get(i)?
    if v > threshold {
      var at = ids.len()
      while at > 0 and vals.get(at - 1)? < v {
        at -= 1
      }
      ids = ids[0..at] + [i] + ids[at..ids.len()]
      vals = vals[0..at] + [v] + vals[at..vals.len()]
      if ids.len() > 16 {
        ids = ids[0..16]
        vals = vals[0..16]
      }
      if ids.len() == 16 {
        threshold = vals.get(15)?
      }
    }
  }
  var top: List[List[Any]] = []
  for k in range(ids.len()) {
    top += [[ids.get(k)?, vals.get(k)?]]
  }
  var probes_out: Map[Str, Float] = map.empty()
  for id in probes {
    probes_out = probes_out.set(f"{id}", row.get(id)?)
  }
  let best = ids.get(0)?
  Ok({argmax: best, margin: vals.get(0)? - vals.get(1)?, top: top, probes: probes_out})
}

proc request_of(parsed: server.ChatRequest, today: Str) -> server.ChatRequest {
  server.ChatRequest(model: parsed.model, messages: parsed.messages, stream: parsed.stream,
    max_tokens: parsed.max_tokens, temperature: parsed.temperature, top_p: parsed.top_p,
    top_k: parsed.top_k, seed: parsed.seed, stop: parsed.stop,
    reasoning_effort: parsed.reasoning_effort, preserve_thinking: parsed.preserve_thinking,
    enable_thinking: parsed.enable_thinking, tools: parsed.tools, real_messages: parsed.real_messages,
    real_tools: parsed.real_tools, response_format: parsed.response_format, current_date: today)
}

proc prompt_of(body: Str, today: Str, tok: tokenizer.Tokenizer) -> Result[List[Int], Error] {
  let parsed = server.parse_wire_chat_request(body)?
  server.request_prompt(tok, request_of(parsed, today))
}

proc count_files(root_fs: FsRoot, rel: Str) -> Result[Int, Error] {
  match root_fs.children(Path(rel).require(RelPath)?) {
    Err(_) => Ok(0),
    Ok(listing) => {
      var count = 0
      for child in listing.children {
        let name = child.name()
        if name.starts_with("block-") and name.ends_with(".bin") {
          count += 1
        }
      }
      Ok(count)
    }
  }
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let device = argv.get(0) ?? "gpu"
  let model_dir = argv.get(1) ?? "/Users/josh/repos/lab/.work/tmp/x6/model"
  let root = fs.open_root(p".")?
  let cfg_text = root.read_text(p"config.json")?
  let cfg = glimmer.parse_config(cfg_text)?
  let quant = glimmer.parse_quant(cfg_text)?
  let tok_text = root.read_text(p"tokenizer.json")?
  let t0 = time.now()
  let tok = tokenizer.parse_glimmer_tokenizer(tok_text)?
  emit("load.tokenizer_ms", time.now() - t0)?
  let model_root = fs.open_root(Path(model_dir))?
  let model = "Muse-Glimmer-1.5-30B-oQ4e"
  var raw: Map[Str, Tensor] = map.empty()
  var shard = 1
  while shard <= 5 {
    let name = f"model-0000{shard}-of-00005.safetensors"
    let loaded = tensor.load_safetensors(model_root, fp"{name}".require(RelPath)?, device)?
    for key in loaded.keys() {
      raw = raw.set(key, glimmer.must_get(loaded, key)?)
    }
    shard += 1
  }
  let sanitized = glimmer.sanitize(raw)?
  glimmer.validate(cfg, quant, sanitized)?
  let weights = glimmer.prepare_weights(cfg, sanitized)?
  emit("load.model_ms", time.now() - t0)?
  let cases = json.decode(root.read_text(p"cases.json")?)?.require(CaseSet)?
  let receipts = json.decode(root.read_text(p"receipts.json")?)?.require(Receipts)?
  let sealed = json.decode(root.read_text(p"sealed.json")?)?.require(CaseSet)?
  let sealed_receipts = json.decode(root.read_text(p"sealed_receipts.json")?)?.require(Receipts)?
  let today = cases.current_date
  let probes = receipts.probes
  var by_name: Map[Str, CaseBody] = map.empty()
  for entry in cases.cases {
    by_name = by_name.set(entry.name, entry)
  }
  let hi_body = by_name.get("hi")?.body
  let window_body = by_name.get("window")?.body
  let tools_body = by_name.get("tools")?.body

  ## Long-context decode beyond the sliding window (2261-token prompt, chunked prefill).
  let window_prompt = prompt_of(window_body, today, tok)?
  let long_opts = generation.GenOptions(max_tokens: 2,
    sampler: generation.Sampler(temperature: 0.0, top_k: 0, top_p: 0.5), seed: 1,
    stop_tokens: [], stop_strings: [], stop_reasoning: false, chunk: 32,
    cancel_after: -1, cancel_chunk: -1, teacher: [])
  let tlong = time.now()
  let long_gen = generation.generate(tok, cfg, quant, weights, window_prompt, long_opts, device)?
  emit("long.result", {tokens: long_gen.tokens, reason: long_gen.reason, prompt_tokens: window_prompt.len(),
    last_logits: row_receipt(long_gen.logits, probes)?})?
  emit("long.seconds", time.now() - tlong)?

  ## Mixed concurrent lanes: a short prompt finishes while a long prompt is still prefilling.
  let tslice = time.now()
  let m1_body = "{\"stream\":true,\"max_tokens\":2,\"temperature\":0.0,\"seed\":1,\"model\":\"Muse-Glimmer-1.5-30B-oQ4e\",\"messages\":[{\"role\":\"user\",\"content\":\"Hi\"}],\"chat_template_kwargs\":{\"enable_thinking\":true,\"preserve_thinking\":true,\"reasoning_effort\":\"low\"}}"
  let m2_body = "{\"stream\":false,\"max_tokens\":2,\"temperature\":0.0,\"seed\":1," + window_body.byte_slice(1)
  var msv = server.start_server(model, tok, "native", device, cfg, quant, weights, map.empty(), 64, 2)?
  msv = server.set_today(msv, today)
  msv = server.submit(msv, "mix1", m1_body)?
  msv = server.submit(msv, "mix2", m2_body)?
  var mix_events: List[server.OutEvent] = []
  var closed1 = -1
  var closed2 = -1
  var ticks = 0
  while ticks < 90 and (closed1 < 0 or closed2 < 0) {
    let step = server.tick(msv, false, false)?
    let taken = server.take_events(step)
    msv = taken.server
    mix_events = mix_events + taken.events
    ticks += 1
    let s1 = msv.requests.get("mix1")?
    if s1.closed and closed1 < 0 {
      closed1 = ticks
    }
    let s2 = msv.requests.get("mix2")?
    if s2.closed and closed2 < 0 {
      closed2 = ticks
    }
  }
  let slot1 = msv.requests.get("mix1")?
  let slot2 = msv.requests.get("mix2")?
  var ev1 = 0
  var ev2 = 0
  for ev in mix_events {
    if ev.id == "mix1" {
      ev1 += 1
    }
    if ev.id == "mix2" {
      ev2 += 1
    }
  }
  emit("mixed.result", {m1_tokens: slot1.gen.tokens, m2_tokens: slot2.gen.tokens,
    m1_finish: slot1.finish_reason, m2_finish: slot2.finish_reason,
    m1_closed: closed1, m2_closed: closed2, m1_events: ev1, m2_events: ev2,
    m1_prompt: slot1.prompt_len, m2_prompt: slot2.prompt_len, ticks: ticks})?
  emit("mixed.seconds", time.now() - tslice)?

  ## SSD prefix restart with the binary block format at real KV geometry.
  let tssd = time.now()
  let ssd_fs = fs.open_root(p"ssd")?
  let empty_logits: Map[Str, List[List[Float]]] = map.empty()
  let model_id = prefix_cache.identity_of(model, cfg_text, cfg_text)
  let body_a = "{\"stream\":false,\"max_tokens\":1,\"temperature\":0.0," + tools_body.byte_slice(1)
  let body_b = "{\"stream\":false,\"max_tokens\":2,\"temperature\":0.0," + tools_body.byte_slice(1)
  let store1 = prefix_cache.open_store(ssd_fs, model, model_id, cfg, 512, 16, 4, 4)?
  var ssd_srv1 = server.start_server(model, tok, "native", device, cfg, quant, weights, empty_logits, 64, 1)?
  ssd_srv1 = server.set_today(ssd_srv1, today)
  var session1 = prefix_cache.session_start(store1, ssd_srv1)
  session1 = prefix_cache.session_submit(session1, "a1", body_a, cfg, device)?
  var steps_a = 0
  while steps_a < 30 {
    let sl = session1.server.requests.get("a1")?
    if sl.closed {
      break
    }
    session1 = prefix_cache.session_tick(session1, cfg, false, false, device)?
    steps_a += 1
  }
  let slot_a = session1.server.requests.get("a1")?
  let stats_a = prefix_cache.stats(session1.store)
  emit("ssd.first", {tokens: slot_a.gen.tokens, finish: slot_a.finish_reason,
    blocks: stats_a.blocks, disk_bytes: stats_a.disk_bytes, stored: stats_a.stored,
    files: count_files(ssd_fs, "cache")?})?
  let store2 = prefix_cache.open_store(ssd_fs, model, model_id, cfg, 512, 16, 4, 4)?
  let recover_stats = prefix_cache.stats(store2)
  var ssd_srv2 = server.start_server(model, tok, "native", device, cfg, quant, weights, empty_logits, 64, 1)?
  ssd_srv2 = server.set_today(ssd_srv2, today)
  var session2 = prefix_cache.session_start(store2, ssd_srv2)
  session2 = prefix_cache.session_submit(session2, "b1", body_b, cfg, device)?
  let matched_b = session2.matched
  var steps_b = 0
  while steps_b < 30 {
    let sl = session2.server.requests.get("b1")?
    if sl.closed {
      break
    }
    session2 = prefix_cache.session_tick(session2, cfg, false, false, device)?
    steps_b += 1
  }
  let slot_b = session2.server.requests.get("b1")?
  let stats_b = prefix_cache.stats(session2.store)
  emit("ssd.second", {tokens: slot_b.gen.tokens, finish: slot_b.finish_reason, matched: matched_b,
    blocks: stats_b.blocks, hits: stats_b.hits, restored: stats_b.restored, stored: stats_b.stored,
    recover_blocks: recover_stats.blocks, recover_hits: recover_stats.hits,
    prompt_len: slot_b.prompt_len, prefill_tokens: slot_b.prefill_tokens})?
  emit("ssd.seconds", time.now() - tssd)?

  ## Multi-turn tool result follow-up: feed the read_file result back and generate a second turn.
  let tfollow = time.now()
  let followup_body = by_name.get("tools_followup")?.body
  let followup_prompt = prompt_of(followup_body, today, tok)?
  let followup_hash = ids_sha256(followup_prompt)?
  let followup_request = "{\"stream\":false,\"max_tokens\":16,\"temperature\":0.0,\"seed\":1," + followup_body.byte_slice(1)
  var follow_srv = server.start_server(model, tok, "native", device, cfg, quant, weights, map.empty(), 64, 1)?
  follow_srv = server.set_today(follow_srv, today)
  follow_srv = server.submit(follow_srv, "f1", followup_request)?
  var follow_ticks = 0
  var follow_closed = false
  while follow_ticks < 80 {
    let fs0 = follow_srv.requests.get("f1")?
    if fs0.closed {
      follow_closed = true
      break
    }
    let step = server.tick(follow_srv, false, false)?
    let taken = server.take_events(step)
    follow_srv = taken.server
    follow_ticks += 1
  }
  let follow_slot = follow_srv.requests.get("f1")?
  emit("tools.followup", {tokens: follow_slot.gen.tokens, finish: follow_slot.finish_reason,
    prompt_len: follow_slot.prompt_len, prompt_sha256: followup_hash,
    completion_tokens: follow_slot.completion_tokens, closed: follow_closed, ticks: follow_ticks})?
  emit("tools.followup_seconds", time.now() - tfollow)?

  ## Sealed prompts: fresh teacher-forced logits and greedy tokens.
  for entry in sealed.cases {
    let ts = time.now()
    let prompt = prompt_of(entry.body, today, tok)?
    let prompt_hash = ids_sha256(prompt)?
    var full = prompt
    if let suffix = entry.forced_suffix {
      full = prompt + tokenizer.encode(tok, suffix)?
    }
    let logits = glimmer.forward(cfg, quant, weights, full, device)?
    let logits32 = glimmer.act_f32(logits)?
    var rows: Map[Str, Any] = map.empty()
    for pos in entry.positions {
      let sliced = tensor.slice(logits32, 0, pos, pos + 1)?
      tensor.eval(sliced)?
      let row = tensor.read_f32(sliced)?
      rows = rows.set(f"{pos}", row_receipt(row, sealed_receipts.probes)?)
    }
    tensor.close(logits)?
    emit("sealed.logits." + entry.name, rows)?
    emit("sealed.prompt." + entry.name, {tokens: prompt.len(), sha256: prompt_hash, full: full.len()})?
    if entry.greedy > 0 {
      let options = generation.GenOptions(max_tokens: entry.greedy,
        sampler: generation.Sampler(temperature: 0.0, top_k: 0, top_p: 0.5), seed: 1,
        stop_tokens: [], stop_strings: [], stop_reasoning: false, chunk: 32,
        cancel_after: -1, cancel_chunk: -1, teacher: [])
      let gen = generation.generate(tok, cfg, quant, weights, prompt, options, device)?
      emit("sealed.greedy." + entry.name, {tokens: gen.tokens, reason: gen.reason,
        last_logits: row_receipt(gen.logits, sealed_receipts.probes)?})?
    }
    emit("sealed.seconds." + entry.name, time.now() - ts)?
  }
  emit("session.seconds", time.now() - t0)?
  Ok(())
}
