use server
use tokenizer
use glimmer
use generation
use glimmer_template
use wire_json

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

proc chunked_last_logits(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                         tokens: List[Int], chunk: Int, device: Str) -> Result[List[Float], Error] {
  var cache = generation.cache_empty(cfg)
  var pos = 0
  var logits: List[Float] = []
  while pos < tokens.len() {
    var size = tokens.len() - pos
    if size > chunk {
      size = chunk
    }
    let piece = tokens[pos..pos + size]
    let out = generation.forward_cached(cfg, quant, weights, piece, cache, device)?
    generation.cache_retire(cache, out.cache)?
    cache = out.cache
    logits = out.logits
    pos += size
  }
  Ok(logits)
}

proc request_of(parsed: server.ChatRequest, today: Str) -> server.ChatRequest {
  server.ChatRequest(model: parsed.model, messages: parsed.messages, stream: parsed.stream,
    max_tokens: parsed.max_tokens, temperature: parsed.temperature, top_p: parsed.top_p,
    top_k: parsed.top_k, seed: parsed.seed, stop: parsed.stop,
    reasoning_effort: parsed.reasoning_effort, preserve_thinking: parsed.preserve_thinking,
    enable_thinking: parsed.enable_thinking, tools: parsed.tools, real_messages: parsed.real_messages,
    real_tools: parsed.real_tools, response_format: parsed.response_format, current_date: today)
}

proc prompt_for(entry: CaseBody, today: Str, tok: tokenizer.Tokenizer) -> Result[List[Int], Error] {
  let parsed = server.parse_wire_chat_request(entry.body)?
  server.request_prompt(tok, request_of(parsed, today))
}

proc run_server_until_closed(srv: server.Server, id: Str, max_ticks: Int) -> Result[server.Events, Error] {
  var s = srv
  var events: List[server.OutEvent] = []
  var ticks = 0
  while ticks < max_ticks {
    let step = server.tick(s, false, false)?
    let taken = server.take_events(step)
    s = taken.server
    events = events + taken.events
    var closed = false
    match s.requests.get(id) {
      Err(_) => {
        closed = true
      }
      Ok(slot) => {
        closed = slot.closed
      }
    }
    if closed {
      break
    }
    ticks += 1
  }
  Ok(server.Events(server: s, events: events))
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
  let model_id = "Muse-Glimmer-1.5-30B-oQ4e"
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
  emit("load.tensors", weights.len())?
  let cases = json.decode(root.read_text(p"cases.json")?)?.require(CaseSet)?
  let probes = json.decode(root.read_text(p"receipts.json")?)?.require(Receipts)?.probes
  let today = cases.current_date

  for entry in cases.cases {
    let ta = time.now()
    let prompt = prompt_for(entry, today, tok)?
    let prompt_hash = ids_sha256(prompt)?
    var full = prompt
    if let suffix = entry.forced_suffix {
      full = prompt + tokenizer.encode(tok, suffix)?
    }
    let large = full.len() > 4096
    var rows: Map[Str, Any] = map.empty()
    if large {
      let row = chunked_last_logits(cfg, quant, weights, full, 32, device)?
      let pos = full.len() - 1
      if pos in entry.positions.to_set() {
        rows = rows.set(f"{pos}", row_receipt(row, probes)?)
      }
    } else {
      let logits = glimmer.forward(cfg, quant, weights, full, device)?
      let logits32 = glimmer.act_f32(logits)?
      for pos in entry.positions {
        let sliced = tensor.slice(logits32, 0, pos, pos + 1)?
        tensor.eval(sliced)?
        let row = tensor.read_f32(sliced)?
        rows = rows.set(f"{pos}", row_receipt(row, probes)?)
      }
      tensor.close(logits)?
    }
    emit("logits." + entry.name, rows)?
    emit("prompt." + entry.name, {tokens: prompt.len(), sha256: prompt_hash, full: full.len()})?
    if entry.name == "tools" {
      let tools_body = "{\"stream\":true,\"max_tokens\":80,\"temperature\":0.0," + entry.body.byte_slice(1)
      var srv = server.start_server(model_id, tok, "native", device, cfg, quant, weights, map.empty(), 64, 1)?
      srv = server.set_today(srv, today)
      srv = server.submit(srv, "t1", tools_body)?
      let ran = run_server_until_closed(srv, "t1", 120)?
      let slot = ran.server.requests.get("t1")?
      var frames: List[Str] = []
      for ev in ran.events {
        frames += [ev.frame]
      }
      emit("tools.server", {tokens: slot.gen.tokens, raw_text: slot.raw_text,
        finish: slot.finish_reason, completion_tokens: slot.completion_tokens, frames: frames})?
    } else if entry.greedy > 0 {
      let options = generation.GenOptions(max_tokens: entry.greedy,
        sampler: generation.Sampler(temperature: 0.0, top_k: 0, top_p: 0.5), seed: 1,
        stop_tokens: [], stop_strings: [], stop_reasoning: false, chunk: 32,
        cancel_after: -1, cancel_chunk: -1, teacher: [])
      let gen = generation.generate(tok, cfg, quant, weights, prompt, options, device)?
      emit("greedy." + entry.name, {tokens: gen.tokens, reason: gen.reason, text: gen.text,
        last_logits: row_receipt(gen.logits, probes)?})?
    }
    emit("case_seconds." + entry.name, time.now() - ta)?
  }

  ## Cold vs warm KV continuation equivalence on the real model.
  let hi = cases.cases.get(2)?
  let qa = cases.cases.get(0)?
  let prefix = prompt_for(hi, today, tok)?
  let qa_prompt = prompt_for(qa, today, tok)?
  let next_token = qa_prompt.get(qa_prompt.len() - 1)?
  let full_tokens = prefix + [next_token]
  let cold = chunked_last_logits(cfg, quant, weights, full_tokens, 32, device)?
  var warm_cache = generation.cache_empty(cfg)
  var pos = 0
  while pos < prefix.len() {
    var size = prefix.len() - pos
    if size > 32 {
      size = 32
    }
    let out = generation.forward_cached(cfg, quant, weights, prefix[pos..pos + size], warm_cache, device)?
    generation.cache_retire(warm_cache, out.cache)?
    warm_cache = out.cache
    pos += size
  }
  let warm_out = generation.forward_cached(cfg, quant, weights, [next_token], warm_cache, device)?
  let warm = warm_out.logits
  var max_diff = 0.0
  for i in range(cold.len()) {
    let d = (cold.get(i)? - warm.get(i)?).abs()
    if d > max_diff {
      max_diff = d
    }
  }
  let cold_receipt = row_receipt(cold, probes)?
  let warm_receipt = row_receipt(warm, probes)?
  emit("warm.equivalence", {max_diff: max_diff, cold_argmax: cold_receipt.get("argmax")?, warm_argmax: warm_receipt.get("argmax")?})?

  ## Streaming server run on the short prompt with the real model.
  let stream_body = "{\"model\":\"Muse-Glimmer-1.5-30B-oQ4e\",\"stream\":true,\"max_tokens\":8,\"temperature\":0.0,\"seed\":1,\"messages\":[{\"role\":\"user\",\"content\":\"Hi\"}],\"chat_template_kwargs\":{\"enable_thinking\":true,\"preserve_thinking\":true,\"reasoning_effort\":\"low\"}}"
  var s1 = server.start_server(model_id, tok, "native", device, cfg, quant, weights, map.empty(), 64, 1)?
  s1 = server.set_today(s1, today)
  s1 = server.submit(s1, "s1", stream_body)?
  let stream_ran = run_server_until_closed(s1, "s1", 20)?
  let sslot = stream_ran.server.requests.get("s1")?
  var sframes: List[Str] = []
  for ev in stream_ran.events {
    sframes += [ev.frame]
  }
  emit("stream.run", {tokens: sslot.gen.tokens, frames: sframes, finish: sslot.finish_reason,
    prompt_len: sslot.prompt_len, completion_tokens: sslot.completion_tokens})?

  ## Cancellation mid-generation frees the slot.
  let cancel_body = "{\"model\":\"Muse-Glimmer-1.5-30B-oQ4e\",\"stream\":true,\"max_tokens\":8,\"temperature\":0.0,\"seed\":1,\"messages\":[{\"role\":\"user\",\"content\":\"Hi\"}],\"chat_template_kwargs\":{\"enable_thinking\":true,\"preserve_thinking\":true,\"reasoning_effort\":\"low\"}}"
  var s2 = server.start_server(model_id, tok, "native", device, cfg, quant, weights, map.empty(), 64, 1)?
  s2 = server.set_today(s2, today)
  s2 = server.submit(s2, "c1", cancel_body)?
  var cevents: List[server.OutEvent] = []
  var ticks = 0
  while ticks < 4 {
    let step = server.tick(s2, false, false)?
    let taken = server.take_events(step)
    s2 = taken.server
    cevents = cevents + taken.events
    ticks += 1
  }
  let mid = s2.requests.get("c1")?
  emit("cancel.mid", {closed: mid.closed, tokens: mid.gen.tokens.len(), ticks: ticks})?
  s2 = server.cancel(s2, "c1")
  let after_step = server.tick(s2, false, false)?
  let after = server.take_events(after_step)
  s2 = after.server
  cevents = cevents + after.events
  let done = s2.requests.get("c1")?
  var cframes: List[Str] = []
  for ev in cevents {
    cframes += [ev.frame]
  }
  emit("cancel.run", {closed: done.closed, finish: done.finish_reason, aborted: s2.aborted,
    tokens: done.gen.tokens.len(), frames: cframes})?
  emit("session.seconds", time.now() - t0)?
  Ok(())
}
