use admission
use generation
use tokenizer
use glimmer
use server

let dev = if args.len() > 0 { args.get(0)? } else { "cpu" }
let root = fs.open_root(p".")?

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print (name + " " + json.encode(value)?)
}

type ParsedView = {
  model: Str,
  stream: Bool,
  max_tokens: Int,
  temperature: Float,
  top_p: Float,
  top_k: Int,
  seed: Int,
  stop: List[Str],
  reasoning_effort: Str,
  preserve_thinking: Bool,
  enable_thinking: Bool,
  tools_len: Int,
  messages_len: Int,
}

type ParseCaseFile = {name: Str, body: Str}
type FakeGroup = {chunk: Int, slots: Int, scripts: Map[Str, List[List[Float]]], bodies: Map[Str, Str]}
type FakeFx = {chunk: Int, slots: Int, scripts: Map[Str, List[List[Float]]], bodies: Map[Str, Str]}
type SchedArrival = {tick: Int, id: Str, body: Str}
type FakeSched = {
  slots: Int,
  chunk: Int,
  ticks: Int,
  paused: List[Bool],
  over: List[Bool],
  scripts: Map[Str, List[List[Float]]],
  arrivals: List[SchedArrival],
  bodies: Map[Str, Str],
}
type FakeBounds = {chunk: Int, slots: Int, bodies: Map[Str, Str], scripts: Map[Str, List[List[Float]]]}
type FakeNative = {chunk: Int, slots: Int, ticks: Int, bodies: Map[Str, Str]}
type FakeFile = {
  bodies: Map[Str, Str],
  streaming: FakeGroup,
  tools: FakeGroup,
  fx: FakeFx,
  scheduler: FakeSched,
  bounds: FakeBounds,
  native: FakeNative,
}
type AdmOp = {op: Str, id: Str, n: Int, paused: Bool, over: Bool}
type AdmTrace = {name: Str, slots: Int, ops: List[AdmOp]}
type AdmRow = {
  result: Str,
  first: List[Str],
  second: List[Str],
  waiting: List[Str],
  prefilling: List[Str],
  running: List[Str],
}
type ActiveRow = {id: Str, phase: Str, tokens: Int, finish: Str}
type Counters = {completed: Int, aborted: Int, failed: Int, generated: Int}
type ArrivalResult = {id: Str, code: Str}
type SingleRun = {
  server: server.Server,
  events: List[server.OutEvent],
  tokens: List[Int],
  finish: Str,
}

let tok = tokenizer.parse_tokenizer(root.read_text(p"tok-full.json")?)?
let cfg = glimmer.parse_config(root.read_text(p"mini-s.json")?)?
let quant = glimmer.parse_quant(root.read_text(p"mini-s.quant.json")?)?
let bodies_any = json.decode(root.read_text(p"bodies.json")?)?
let bodies = bodies_any.require(Map[Str, Str])?
let fake_any = json.decode(root.read_text(p"fake.json")?)?
let fake = fake_any.require(FakeFile)?

proc counters_of(s: server.Server) -> Counters {
  Counters(completed: s.completed, aborted: s.aborted, failed: s.failed, generated: s.generated)
}

proc active_rows_of(s: server.Server) -> Result[List[ActiveRow], Error] {
  var rows: List[ActiveRow] = []
  var ids: List[Str] = []
  for id in s.requests.keys() {
    ids += [id]
  }
  for id in ids {
    let slot = s.requests.get(id)?
    var phase = "other"
    if slot.closed {
      phase = "closed"
    } else if id in s.admit.prefilling {
      phase = "prefilling"
    } else if id in s.admit.running {
      phase = "running"
    } else if id in s.admit.waiting {
      phase = "waiting"
    }
    rows += [ActiveRow(id: id, phase: phase, tokens: slot.gen.tokens.len(), finish: slot.finish_reason)]
  }
  Ok(rows)
}

type SubmitOutcome = {server: server.Server, code: Str}

proc submit_code(s: server.Server, id: Str, body: Str) -> Result[SubmitOutcome, Error] {
  match server.submit(s, id, body) {
    Err(e) => Ok(SubmitOutcome(server: s, code: e.message)),
    Ok(value) => Ok(SubmitOutcome(server: value, code: "ok"))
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

proc run_single(srv: server.Server, id: Str, body: Str) -> Result[SingleRun, Error] {
  var s = srv
  match server.submit(s, id, body) {
    Err(e) => {
      print ("stage4 error " + e.message)
      exit 1
    },
    Ok(value) => {
      s = value
    }
  }
  var collected: List[server.OutEvent] = []
  var attempt = 0
  while attempt < 250 {
    let slot = s.requests.get(id)?
    if slot.closed {
      break
    }
    s = server.tick(s, false, false)?
    let taken = server.take_events(s)
    s = taken.server
    for event in taken.events {
      if event.id == id {
        collected += [event]
      }
    }
    attempt += 1
  }
  let done_slot = s.requests.get(id)?
  Ok(SingleRun(server: s, events: collected, tokens: done_slot.gen.tokens,
               finish: done_slot.finish_reason))
}

if dev == "cpu" {
  let empty_weights: Map[Str, Tensor] = map.empty()
  let empty_logits: Map[Str, List[List[Float]]] = map.empty()

  ## Request parsing identity.
  let cases_any = json.decode(root.read_text(p"parse_cases.json")?)?
  let cases = cases_any.require(List[ParseCaseFile])?
  for case in cases {
    match server.parse_chat_request(case.body) {
      Err(e) => emit("request." + case.name + ".error", e.message)?,
      Ok(req) => {
        emit("request." + case.name + ".parsed", ParsedView(model: req.model, stream: req.stream,
          max_tokens: req.max_tokens, temperature: req.temperature, top_p: req.top_p,
          top_k: req.top_k, seed: req.seed, stop: req.stop,
          reasoning_effort: req.reasoning_effort, preserve_thinking: req.preserve_thinking,
          enable_thinking: req.enable_thinking, tools_len: req.tools.len(),
          messages_len: req.messages.len()))?
        match server.request_prompt(tok, req) {
          Err(e) => emit("request." + case.name + ".prompt_error", e.message)?,
          Ok(prompt) => emit("request." + case.name + ".prompt", prompt)?
        }
      }
    }
  }
  let probe_server = server.start_server("fx", tok, "fake", "cpu", cfg, quant, empty_weights, empty_logits, 8, 1)?
  for pair in [["wrong-model", "wrong-model"], ["bad-role", "bad-role"], ["bad-char", "bad-char"]] {
    let name = pair.get(0)?
    let key = pair.get(1)?
    let submitted = submit_code(probe_server, "x", bodies.get(key)?)?
    emit("request.submit." + name, submitted.code)?
  }

  ## Think-splitter UTF-8 identity: multi-byte text split across deltas, including a suffix
  ## starting inside a UTF-8 character, and a think marker split across chunks.
  var tf_state = server.ThinkState(open: false, pending: "")
  let tf_chunks = ["to=user reasoning héllo — ", "世界 done", " more é<thi", "nk>inside — 世", "</think>after é"]
  for i in range(tf_chunks.len()) {
    let fed = server.think_feed(tf_state, tf_chunks.get(i)?)?
    tf_state = fed.state
    emit(f"thinkutf8.{i}.deltas", fed.deltas)?
  }
  emit("thinkutf8.pending", tf_state.pending)?
  ## Tool-call extraction with a multi-byte header before the recipient marker.
  let tf_tools: List[generation.ToolDef] = []
  let tf_raw = "<|start|>é to=bash<|message|><atem:invoke name=\"bash\"><atem:parameter name=\"command\">ls</atem:parameter></atem:invoke>"
  emit("thinkutf8.invokes", server.extract_tool_calls(tf_raw, "req", tf_tools)?)?

  ## Admission identity.
  let zero = match admission.start(0) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("admission.start_zero", zero)?
  let trace_any = json.decode(root.read_text(p"admission_trace.json")?)?
  let traces = trace_any.require(List[AdmTrace])?
  for trace in traces {
  var state = admission.start(trace.slots)?
  var rows: List[AdmRow] = []
  for op in trace.ops {
    var result = "ok"
    var first: List[Str] = []
    var second: List[Str] = []
    if op.op == "submit" {
      let next = admission.submit(state, op.id, op.n)
      result = match next {
        Err(e) => e.message,
        Ok(_) => "ok"
      }
      match next {
        Err(_) => (),
        Ok(value) => {
          state = value
        }
      }
    } else if op.op == "abort" {
      state = admission.abort(state, op.id)
    } else if op.op == "step" {
      let done = admission.step(state, op.paused, op.over)
      state = done.state
      first = done.aborted
      second = done.admitted
    } else if op.op == "prefilled" {
      let next = admission.prefilled(state, op.id)
      result = match next {
        Err(e) => e.message,
        Ok(_) => "ok"
      }
      match next {
        Err(_) => (),
        Ok(value) => {
          state = value
        }
      }
    } else if op.op == "finish" {
      let next = admission.finish(state, op.id)
      result = match next {
        Err(e) => e.message,
        Ok(_) => "ok"
      }
      match next {
        Err(_) => (),
        Ok(value) => {
          state = value
        }
      }
    } else {
      let done = admission.fail_all(state)
      state = done.state
      first = done.failed
    }
    rows += [AdmRow(result: result, first: first, second: second, waiting: state.waiting,
                    prefilling: state.prefilling, running: state.running)]
  }
  emit("admission." + trace.name + ".rows", rows)?
  }

  ## Bounds identity.
  let bounds = fake.bounds
  var bs = server.start_server("fx", tok, "fake", "cpu", cfg, quant, empty_weights, bounds.scripts,
                               bounds.chunk, bounds.slots)?
  let first_submit = submit_code(bs, "w1", bounds.bodies.get("w1")?)?
  bs = first_submit.server
  let second_submit = submit_code(bs, "w1", bounds.bodies.get("w1")?)?
  bs = second_submit.server
  emit("bounds.exists", second_submit.code)?
  let model_submit = submit_code(bs, "wm", bodies.get("wrong-model")?)?
  bs = model_submit.server
  emit("bounds.model", model_submit.code)?
  let invalid_submit = submit_code(bs, "bad", "{not json")?
  bs = invalid_submit.server
  emit("bounds.invalid", invalid_submit.code)?
  let template_submit = submit_code(bs, "badr", bodies.get("bad-role")?)?
  bs = template_submit.server
  emit("bounds.template", template_submit.code)?
  let char_submit = submit_code(bs, "badc", bodies.get("bad-char")?)?
  bs = char_submit.server
  emit("bounds.char", char_submit.code)?
  let w2_submit = submit_code(bs, "w2", bounds.bodies.get("queued")?)?
  bs = w2_submit.server
  for i in range(30) {
    let queued = submit_code(bs, f"q{i}", bounds.bodies.get("queued")?)?
    bs = queued.server
  }
  let overflow = submit_code(bs, "overflow", bounds.bodies.get("queued")?)?
  bs = overflow.server
  emit("bounds.queue_full", overflow.code)?
  bs = server.cancel(bs, "w2")
  bs = server.tick(bs, false, false)?
  let taken_w = server.take_events(bs)
  bs = taken_w.server
  emit("bounds.cancel_waiting.events", taken_w.events)?
  emit("bounds.cancel_waiting.waiting_len", bs.admit.waiting.len())?
  emit("bounds.cancel_waiting.counters", counters_of(bs))?
  bs = server.cancel(bs, "w1")
  bs = server.tick(bs, false, false)?
  let taken_r = server.take_events(bs)
  bs = taken_r.server
  emit("bounds.cancel_running.events", taken_r.events)?
  emit("bounds.cancel_running.counters", counters_of(bs))?
  let finished_w1 = bs.requests.get("w1")?
  emit("bounds.cancel_running.finish", finished_w1.finish_reason)?
  emit("bounds.cancel_running.queues", [bs.admit.waiting.len(), bs.admit.prefilling.len(), bs.admit.running.len()])?
  for tick in range(3) {
    bs = server.tick(bs, false, false)?
    let taken = server.take_events(bs)
    bs = taken.server
    emit(f"bounds.drain.{tick}.queues", [bs.admit.waiting.len(), bs.admit.prefilling.len(), bs.admit.running.len()])?
    emit(f"bounds.drain.{tick}.events", taken.events)?
  }
  var fs = server.start_server("fx", tok, "fake", "cpu", cfg, quant, empty_weights, bounds.scripts,
                               bounds.chunk, bounds.slots)?
  let f1 = submit_code(fs, "f1", bounds.bodies.get("cur")?)?
  fs = f1.server
  let f2 = submit_code(fs, "f2", bounds.bodies.get("cur")?)?
  fs = f2.server
  let f3 = submit_code(fs, "f3", bounds.bodies.get("queued")?)?
  fs = f3.server
  fs = server.tick(fs, false, false)?
  let discarded = server.take_events(fs)
  fs = discarded.server
  fs = server.fail_all(fs)?
  let taken_f = server.take_events(fs)
  fs = taken_f.server
  emit("bounds.fail.events", taken_f.events)?
  emit("bounds.fail.counters", counters_of(fs))?
  emit("bounds.fail.queues", [fs.admit.waiting.len(), fs.admit.prefilling.len(), fs.admit.running.len()])?

  ## Scheduler identity.
  let sched = fake.scheduler
  var sc = server.start_server("fx", tok, "fake", "cpu", cfg, quant, empty_weights, sched.scripts,
                               sched.chunk, sched.slots)?
  for i in range(sched.ticks) {
    var arrival_results: List[ArrivalResult] = []
    for arrival in sched.arrivals {
      if arrival.tick == i {
        let submitted = submit_code(sc, arrival.id, arrival.body)?
        sc = submitted.server
        arrival_results += [ArrivalResult(id: arrival.id, code: submitted.code)]
      }
    }
    sc = server.tick(sc, sched.paused.get(i)?, sched.over.get(i)?)?
    let taken = server.take_events(sc)
    sc = taken.server
    emit(f"scheduler.tick.{i}.arrivals", arrival_results)?
    emit(f"scheduler.tick.{i}.active", active_rows_of(sc)?)?
    emit(f"scheduler.tick.{i}.events", taken.events)?
    emit(f"scheduler.tick.{i}.counters", counters_of(sc))?
  }
  var sched_finishes: Map[Str, Str] = map.empty()
  for id in sched.bodies.keys() {
    match sc.requests.get(id) {
      Err(_) => (),
      Ok(slot) => {
        sched_finishes = sched_finishes.set(id, slot.finish_reason)
      }
    }
  }
  emit("scheduler.finishes", sched_finishes)?

  ## Streaming identity.
  let streaming = fake.streaming
  for key in ["s1", "s2", "s3", "s4", "s5", "s6", "s7"] {
    let srv = server.start_server("fx", tok, "fake", "cpu", cfg, quant, empty_weights, streaming.scripts,
                                  streaming.chunk, streaming.slots)?
    let result = run_single(srv, key, streaming.bodies.get(key)?)?
    emit(f"streaming.{key}.events", result.events)?
    emit(f"streaming.{key}.tokens", result.tokens)?
    emit(f"streaming.{key}.finish", result.finish)?
  }

  ## Tools identity.
  let tools = fake.tools
  for key in ["t1", "t2", "t3", "t4", "t5"] {
    let srv = server.start_server("fx", tok, "fake", "cpu", cfg, quant, empty_weights, tools.scripts,
                                  tools.chunk, tools.slots)?
    let result = run_single(srv, key, tools.bodies.get(key)?)?
    emit(f"tools.{key}.events", result.events)?
    emit(f"tools.{key}.tokens", result.tokens)?
    emit(f"tools.{key}.finish", result.finish)?
  }

  ## FX contract identity.
  let fx = fake.fx
  let fx_status = server.parse_chat_request(fx.bodies.get("fx")?)
  match fx_status {
    Err(e) => {
      print ("stage4 error " + e.message)
      exit 1
    },
    Ok(req) => {
      let options = generation.TemplateOptions(tools: req.tools, enable_thinking: req.enable_thinking,
        reasoning_effort: req.reasoning_effort, preserve_thinking: req.preserve_thinking,
        add_generation_prompt: true)
      let rendered = generation.render_chat(req.messages, options)?
      emit("fx.rendered", rendered)?
      let prompt = server.request_prompt(tok, req)?
      emit("fx.tokens", prompt)?
    }
  }
  emit("fx.error_doc", server.error_document("request-model"))?
  for pair in [["stream", "fx"], ["doc", "fx-doc"]] {
    let label = pair.get(0)?
    let id = pair.get(1)?
    let srv = server.start_server("fx", tok, "fake", "cpu", cfg, quant, empty_weights, fx.scripts,
                                  fx.chunk, fx.slots)?
    let result = run_single(srv, id, fx.bodies.get(id)?)?
    emit(f"fx.{label}.events", result.events)?
    emit(f"fx.{label}.tokens", result.tokens)?
    emit(f"fx.{label}.finish", result.finish)?
  }

  ## Native loop identity.
  let native = fake.native
  let raw_weights = tensor.load_safetensors(root, p"mini-s.safetensors", dev)?
  let weights = glimmer.sanitize(raw_weights)?
  match glimmer.validate(cfg, quant, weights) {
    Err(e) => {
      print ("stage4 error " + e.message)
      exit 1
    },
    Ok(_) => ()
  }
  var ns = server.start_server("fx", tok, "native", dev, cfg, quant, weights, empty_logits,
                               native.chunk, native.slots)?
  for key in ["n1", "n2", "n3"] {
    let submitted = submit_code(ns, key, native.bodies.get(key)?)?
    ns = submitted.server
  }
  var all_events: List[server.OutEvent] = []
  var steps = 0
  while steps < native.ticks {
    let s1 = ns.requests.get("n1")?
    let s2 = ns.requests.get("n2")?
    let s3 = ns.requests.get("n3")?
    if s1.closed and s2.closed and s3.closed {
      break
    }
    ns = server.tick(ns, false, false)?
    let taken = server.take_events(ns)
    ns = taken.server
    all_events += taken.events
    steps += 1
  }
  for key in ["n1", "n2", "n3"] {
    let slot = ns.requests.get(key)?
    emit(f"native.{key}.tokens", slot.gen.tokens)?
    emit(f"native.{key}.finish", slot.finish_reason)?
    emit(f"native.{key}.events", event_split(all_events, key))?
  }
  emit("native.counters", counters_of(ns))?
  var native_finishes: Map[Str, Str] = map.empty()
  for key in ["n1", "n2", "n3"] {
    let slot = ns.requests.get(key)?
    native_finishes = native_finishes.set(key, slot.finish_reason)
  }
  emit("native.finishes", native_finishes)?
} else {
  ## Metal native loop identity.
  let native = fake.native
  let raw_weights = tensor.load_safetensors(root, p"mini-s.safetensors", dev)?
  let weights = glimmer.sanitize(raw_weights)?
  match glimmer.validate(cfg, quant, weights) {
    Err(e) => {
      print ("stage4 error " + e.message)
      exit 1
    },
    Ok(_) => ()
  }
  let empty_logits: Map[Str, List[List[Float]]] = map.empty()
  var ms = server.start_server("fx", tok, "native", dev, cfg, quant, weights, empty_logits,
                               native.chunk, native.slots)?
  for key in ["n1", "n2", "n3"] {
    let submitted = submit_code(ms, key, native.bodies.get(key)?)?
    ms = submitted.server
  }
  var all_events: List[server.OutEvent] = []
  var step_rows: Map[Str, List[List[Float]]] = map.empty()
  var steps = 0
  while steps < native.ticks {
    let s1 = ms.requests.get("n1")?
    let s2 = ms.requests.get("n2")?
    let s3 = ms.requests.get("n3")?
    if s1.closed and s2.closed and s3.closed {
      break
    }
    ms = server.tick(ms, false, false)?
    let taken = server.take_events(ms)
    ms = taken.server
    all_events += taken.events
    for key in ["n1", "n2", "n3"] {
      let slot = ms.requests.get(key)?
      let tokens_now = slot.gen.tokens.len()
      let recorded = step_rows.get(key) ?? []
      if slot.gen.logits.len() > 0 and slot.gen.pending_prompt.len() == 0 and recorded.len() == tokens_now {
        step_rows = step_rows.set(key, recorded + [slot.gen.logits])
      }
    }
    steps += 1
  }
  for key in ["n1", "n2", "n3"] {
    let slot = ms.requests.get(key)?
    emit(f"metal.{key}.tokens", slot.gen.tokens)?
    emit(f"metal.{key}.finish", slot.finish_reason)?
    emit(f"metal.{key}.events", event_split(all_events, key))?
    emit(f"metal.{key}.logits", slot.gen.logits)?
    emit(f"metal.{key}.step_logits", step_rows.get(key) ?? [])?
  }

  ## Multi-turn GPU identity: turn 1 generates a reply on the GPU stream; turn 2 replays the
  ## conversation with that reply as the assistant turn.
  var mt = server.start_server("fx", tok, "native", dev, cfg, quant, weights, empty_logits, 8, 1)?
  mt = server.submit(mt, "mt1", native.bodies.get("n1")?)?
  var mt1_rows: List[List[Float]] = []
  var mt1_events: List[server.OutEvent] = []
  var mt1_steps = 0
  while mt1_steps < 80 {
    let slot = mt.requests.get("mt1")?
    if slot.closed {
      break
    }
    mt = server.tick(mt, false, false)?
    let taken = server.take_events(mt)
    mt = taken.server
    mt1_events += taken.events
    let after = mt.requests.get("mt1")?
    if after.gen.logits.len() > 0 and after.gen.pending_prompt.len() == 0 and mt1_rows.len() == after.gen.tokens.len() {
      mt1_rows += [after.gen.logits]
    }
    mt1_steps += 1
  }
  let mt1 = mt.requests.get("mt1")?
  if mt1.gen.logits.len() > 0 and mt1.gen.pending_prompt.len() == 0 and mt1_rows.len() == mt1.gen.tokens.len() {
    mt1_rows += [mt1.gen.logits]
  }
  emit("multi.turn1.tokens", mt1.gen.tokens)?
  emit("multi.turn1.finish", mt1.finish_reason)?
  emit("multi.turn1.step_logits", mt1_rows)?
  let mt1_text = match tokenizer.decode(tok, mt1.gen.tokens) {
    Err(_) => "",
    Ok(value) => value
  }
  emit("multi.turn1.text", mt1_text)?
  let mt2_text = mt1_text.replace("\\", with: "\\\\").replace("\"", with: "\\\"").replace("\n", with: "\\n").replace("\r", with: "\\r").replace("\t", with: "\\t")
  let mt2_body = "{\"model\":\"fx\",\"messages\":[{\"role\":\"user\",\"content\":\"Hello.\"},{\"role\":\"assistant\",\"content\":\"" + mt2_text + "\"},{\"role\":\"user\",\"content\":\"again\"}],\"stream\":false,\"max_tokens\":5,\"temperature\":0.0}"
  let mt2_request = server.parse_server_request(mt, mt2_body)?
  let mt2_prompt = server.request_prompt(tok, mt2_request)?
  emit("multi.turn2.prompt", mt2_prompt)?
  mt = server.submit(mt, "mt2", mt2_body)?
  var mt2_rows: List[List[Float]] = []
  var mt2_events: List[server.OutEvent] = []
  var mt2_steps = 0
  while mt2_steps < 80 {
    let slot = mt.requests.get("mt2")?
    if slot.closed {
      break
    }
    mt = server.tick(mt, false, false)?
    let taken = server.take_events(mt)
    mt = taken.server
    mt2_events += taken.events
    let after = mt.requests.get("mt2")?
    if after.gen.logits.len() > 0 and after.gen.pending_prompt.len() == 0 and mt2_rows.len() == after.gen.tokens.len() {
      mt2_rows += [after.gen.logits]
    }
    mt2_steps += 1
  }
  let mt2 = mt.requests.get("mt2")?
  if mt2.gen.logits.len() > 0 and mt2.gen.pending_prompt.len() == 0 and mt2_rows.len() == mt2.gen.tokens.len() {
    mt2_rows += [mt2.gen.logits]
  }
  emit("multi.turn2.tokens", mt2.gen.tokens)?
  emit("multi.turn2.finish", mt2.finish_reason)?
  emit("multi.turn2.step_logits", mt2_rows)?
  emit("multi.turn2.events", mt2_events)?
}

root.close()?
