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

proc run_until_closed(srv: server.Server, id: Str, max_ticks: Int) -> Result[server.Events, Error] {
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
  let cfg = glimmer.parse_config(root.read_text(p"config.json")?)?
  let quant = glimmer.parse_quant(root.read_text(p"config.json")?)?
  let tok = tokenizer.parse_glimmer_tokenizer(root.read_text(p"tokenizer.json")?)?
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
  let cases = json.decode(root.read_text(p"cases.json")?)?.require(CaseSet)?
  let receipts = json.decode(root.read_text(p"receipts.json")?)?.require(Receipts)?
  let probes = receipts.probes
  let today = cases.current_date
  var by_name: Map[Str, CaseBody] = map.empty()
  for entry in cases.cases {
    by_name = by_name.set(entry.name, entry)
  }
  let hi_body = by_name.get("hi")?.body
  let tools_body = by_name.get("tools")?.body

  let only_tools = (argv.get(2) ?? "") == "tools"
  if !only_tools {
    let hi_prompt = prompt_of(hi_body, today, tok)?
    let hi_opts = generation.GenOptions(max_tokens: 8,
      sampler: generation.Sampler(temperature: 0.0, top_k: 0, top_p: 0.5), seed: 1,
      stop_tokens: [], stop_strings: [], stop_reasoning: false, chunk: 32,
      cancel_after: -1, cancel_chunk: -1, teacher: [])
    let hi_gen = generation.generate(tok, cfg, quant, weights, hi_prompt, hi_opts, device)?
    emit("greedy.hi", {tokens: hi_gen.tokens, reason: hi_gen.reason, text: hi_gen.text,
      last_logits: row_receipt(hi_gen.logits, probes)?})?
  }
  let tools_stream_body = "{\"stream\":true,\"max_tokens\":80,\"temperature\":0.0," + tools_body.byte_slice(1)
  var srv = server.start_server(model, tok, "native", device, cfg, quant, weights, map.empty(), 64, 1)?
  srv = server.set_today(srv, today)
  srv = server.submit(srv, "t1", tools_stream_body)?
  let ran = run_until_closed(srv, "t1", 120)?
  let slot = ran.server.requests.get("t1")?
  var frames: List[Str] = []
  for ev in ran.events {
    frames += [ev.frame]
  }
  emit("tools.server", {tokens: slot.gen.tokens, raw_text: slot.raw_text,
    finish: slot.finish_reason, completion_tokens: slot.completion_tokens, frames: frames})?

  if !only_tools {
    let stream_body = "{\"stream\":true,\"max_tokens\":8,\"temperature\":0.0,\"seed\":1," + hi_body.byte_slice(1)
    var s1 = server.start_server(model, tok, "native", device, cfg, quant, weights, map.empty(), 64, 1)?
    s1 = server.set_today(s1, today)
    s1 = server.submit(s1, "s1", stream_body)?
    let stream_ran = run_until_closed(s1, "s1", 40)?
    let sslot = stream_ran.server.requests.get("s1")?
    var sframes: List[Str] = []
    for ev in stream_ran.events {
      sframes += [ev.frame]
    }
    emit("stream.run", {tokens: sslot.gen.tokens, frames: sframes, finish: sslot.finish_reason,
      prompt_len: sslot.prompt_len, completion_tokens: sslot.completion_tokens})?

    let cancel_body = "{\"stream\":true,\"max_tokens\":8,\"temperature\":0.0,\"seed\":1," + hi_body.byte_slice(1)
    var s2 = server.start_server(model, tok, "native", device, cfg, quant, weights, map.empty(), 64, 1)?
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
  }
  Ok(())
}
