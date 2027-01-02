use server
use tokenizer
use glimmer
use memory
use prefix_cache
use http_transport as http

let root = fs.open_root(p".")?

type Fixtures = {model: Str, chunk: Int, slots: Int, bodies: Map[Str, Str], scripts: Map[Str, List[List[Float]]]}
type ScriptPair = {key: Str, name: Str}
type EmitRow = {id: Str, hex: Str, closed: Bool}
type Trace = {steps: List[List[EmitRow]], conns: Map[Str, Str], closed: Map[Str, Bool]}
type Drive = {hub: http.Hub, trace: Trace}
type Scenario = {name: Str, steps: List[List[EmitRow]], conns: Map[Str, Str],
                 closed: Map[Str, Bool], completed: Int, aborted: Int, failed: Int}
type CacheView = {name: Str, conns: Map[Str, Str], completed: Int, aborted: Int, failed: Int,
                  guard_ticks: Int, matched_cold: Int, matched_warm: Int, hits: Int,
                  misses: Int, stored: Int, restored: Int, blocks: Int,
                  tokens_cold: List[Int], tokens_warm: List[Int], hot_cold_blocks: Int,
                  hot_cold_stored: Int, hot_blocks: Int, hot_bytes: Int, hot_hits: Int,
                  hot_misses: Int, hot_promoted: Int, hot_evictions: Int, hot_tail_hits: Int,
                  hot_tail_tokens: Int}

let tok = tokenizer.parse_tokenizer(root.read_text(p"tok-full.json")?)?
let cfg = glimmer.parse_config(root.read_text(p"mini-s.json")?)?
let quant = glimmer.parse_quant(root.read_text(p"mini-s.quant.json")?)?
let fixture_any = json.decode(root.read_text(p"http_fixtures.json")?)?
let fixtures = fixture_any.require(Fixtures)?

proc emit_event(name: Str, value: Any) -> Result[Unit, Error] {
  print (name + " " + json.encode(value)?)
  Ok(())
}

proc trace_new() -> Trace {
  let steps: List[List[EmitRow]] = []
  let conns: Map[Str, Str] = map.empty()
  let closed: Map[Str, Bool] = map.empty()
  Trace(steps: steps, conns: conns, closed: closed)
}

proc trace_add(trace: Trace, step: http.Step) -> Trace {
  var t = trace
  var row: List[EmitRow] = []
  var conns = t.conns
  var closed = t.closed
  for emit in step.emits {
    let hex = emit.data.hex()
    row += [EmitRow(id: emit.id, hex: hex, closed: emit.closed)]
    let prev = conns.get(emit.id) ?? ""
    conns = conns.set(emit.id, prev + hex)
    closed = closed.set(emit.id, emit.closed)
  }
  t.steps = t.steps + [row]
  t.conns = conns
  t.closed = closed
  t
}

proc make_server(pairs: List[ScriptPair]) -> Result[server.Server, Error] {
  var scripts: Map[Str, List[List[Float]]] = map.empty()
  for pair in pairs {
    scripts = scripts.set(pair.key, fixtures.scripts.get(pair.name)?)
  }
  let empty_weights: Map[Str, Tensor] = map.empty()
  server.start_server(fixtures.model, tok, "fake", "cpu", cfg, quant, empty_weights, scripts,
                      fixtures.chunk, fixtures.slots)
}

proc start(pairs: List[ScriptPair]) -> Result[Drive, Error] {
  let srv = make_server(pairs)?
  Ok(Drive(hub: http.hub_new(srv), trace: trace_new()))
}

proc feed(drive: Drive, id: Str, data: Str) -> Drive {
  Drive(hub: http.hub_feed(drive.hub, id, bytes.from_text(data)), trace: drive.trace)
}

proc advance(drive: Drive) -> Result[Drive, Error] {
  let step = http.hub_step(drive.hub)?
  Ok(Drive(hub: step.hub, trace: trace_add(drive.trace, step)))
}

proc drive_fixed(drive: Drive, count: Int) -> Result[Drive, Error] {
  var d = drive
  var i = 0
  while i < count {
    d = advance(d)?
    i += 1
  }
  Ok(d)
}

proc drive_done(drive: Drive, limit: Int) -> Result[Drive, Error] {
  var d = drive
  var i = 0
  while !http.hub_done(d.hub) and i < limit {
    d = advance(d)?
    i += 1
  }
  Ok(d)
}

proc drive_emit(drive: Drive, limit: Int) -> Result[Drive, Error] {
  var d = drive
  var i = 0
  var seen = false
  while !seen and i < limit {
    d = advance(d)?
    let steps = d.trace.steps
    if steps.len() > 0 {
      let last = steps.get(steps.len() - 1)?
      if last.len() > 0 {
        seen = true
      }
    }
    i += 1
  }
  Ok(d)
}

proc report(name: Str, drive: Drive) -> Result[Unit, Error] {
  let srv = drive.hub.server
  let view = Scenario(name: name, steps: drive.trace.steps, conns: drive.trace.conns,
                      closed: drive.trace.closed, completed: srv.completed, aborted: srv.aborted,
                      failed: srv.failed)
  emit_event("http." + name, view)
}

proc chat_request(body: Str, connection: Str) -> Str {
  let size = bytes.from_text(body).len()
  "POST /v1/chat/completions HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\nContent-Length: "
    + f"{size}" + "\r\nConnection: " + connection + "\r\n\r\n" + body
}

proc health_request(connection: Str) -> Str {
  "GET /health HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: " + connection + "\r\n\r\n"
}

## GET /v1/models, then two keep-alive GET /health on the same connection.
proc scenario_models_health() -> Result[Unit, Error] {
  let d0 = start([])?
  var d = feed(d0, "c0", "GET /v1/models HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
  d = advance(d)?
  d = feed(d, "c0", health_request("keep-alive"))
  d = advance(d)?
  d = feed(d, "c0", "GET /v1/health HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
  d = advance(d)?
  report("models_health", d)
}

## HTTP/1.0 health request closes after one response.
proc scenario_health_http10() -> Result[Unit, Error] {
  let d0 = start([])?
  let d = feed(d0, "c0", "GET /v1/health HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
  let done = drive_fixed(d, 1)?
  report("health_http10", done)
}

proc scenario_not_found() -> Result[Unit, Error] {
  let d = feed(start([])?, "c0", "GET /nope HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
  report("not_found", drive_fixed(d, 1)?)
}

proc scenario_method() -> Result[Unit, Error] {
  let d0 = start([])?
  var d = feed(d0, "c0", "POST /v1/models HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: 0\r\n\r\n")
  d = drive_fixed(d, 1)?
  report("method_models", d)
  let d1 = start([])?
  let d2 = feed(d1, "c0", "GET /v1/chat/completions HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
  report("method_chat", drive_fixed(d2, 1)?)
}

proc scenario_bad_requests() -> Result[Unit, Error] {
  let d0 = start([])?
  var d = feed(d0, "c0", chat_request("{not json", "close"))
  d = drive_fixed(d, 1)?
  report("bad_json", d)

  let d1 = start([])?
  var e = feed(d1, "c0", chat_request("{\"model\":\"fx\"}", "keep-alive"))
  e = advance(e)?
  e = feed(e, "c0", health_request("close"))
  e = advance(e)?
  report("bad_schema_keepalive", e)

  let d2 = start([])?
  let f = feed(d2, "c0", chat_request("", "close"))
  report("empty_body", drive_fixed(f, 1)?)

  let d3 = start([])?
  let g = feed(d3, "c0", "GET /health HTTP/1.1\r\nBad : x\r\n\r\n")
  report("malformed_head", drive_fixed(g, 1)?)

  let d4 = start([])?
  let big = "GET /health HTTP/1.1\r\nX-Pad: " + "a".repeat(70000)? + "\r\n\r\n"
  let h = feed(d4, "c0", big)
  report("head_too_large", drive_fixed(h, 1)?)

  let d5 = start([])?
  let i = feed(d5, "c0", "POST /v1/chat/completions HTTP/1.1\r\nHost: x\r\n\r\n{}")
  report("missing_length", drive_fixed(i, 1)?)

  let d6 = start([])?
  let j = feed(d6, "c0", "POST /v1/chat/completions HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n{}")
  report("chunked_encoding", drive_fixed(j, 1)?)

  let d7 = start([])?
  let k = feed(d7, "c0", "POST /v1/chat/completions HTTP/1.1\r\nHost: x\r\nContent-Length: abc\r\n\r\n{}")
  report("bad_length", drive_fixed(k, 1)?)

  let d8 = start([])?
  let l = feed(d8, "c0", "POST /v1/chat/completions HTTP/1.1\r\nHost: x\r\nContent-Length: 8388609\r\n\r\n")
  report("body_too_large", drive_fixed(l, 1)?)
  Ok(())
}

proc scenario_unknown_model() -> Result[Unit, Error] {
  let body = fixtures.bodies.get("wrong-model")?
  let d0 = start([])?
  var d = feed(d0, "c0", chat_request(body, "keep-alive"))
  d = advance(d)?
  d = feed(d, "c0", health_request("close"))
  d = advance(d)?
  report("unknown_model_keepalive", d)
}

proc scenario_stream_tools() -> Result[Unit, Error] {
  let pairs = [ScriptPair(key: "r0", name: "stream-tools")]
  let body = fixtures.bodies.get("stream-tools")?
  let d = feed(start(pairs)?, "c0", chat_request(body, "close"))
  report("stream_tools", drive_done(d, 200)?)
}

proc scenario_doc_tools_keepalive() -> Result[Unit, Error] {
  let pairs = [ScriptPair(key: "r0", name: "doc-tools")]
  let body = fixtures.bodies.get("doc-tools")?
  var d = feed(start(pairs)?, "c0", chat_request(body, "keep-alive"))
  d = drive_emit(d, 200)?
  d = feed(d, "c0", health_request("close"))
  d = advance(d)?
  report("doc_tools_keepalive", d)
}

proc scenario_doc_reasoning() -> Result[Unit, Error] {
  let pairs = [ScriptPair(key: "r0", name: "doc-reasoning")]
  let body = fixtures.bodies.get("doc-reasoning")?
  let d = feed(start(pairs)?, "c0", chat_request(body, "close"))
  report("doc_reasoning", drive_done(d, 200)?)
}

proc scenario_fx() -> Result[Unit, Error] {
  let exact_pairs = [ScriptPair(key: "r0", name: "fx")]
  let exact = fixtures.bodies.get("fx-exact")?
  let d = feed(start(exact_pairs)?, "c0", chat_request(exact, "close"))
  report("fx_exact", drive_done(d, 200)?)

  let nested = fixtures.bodies.get("fx-tools-nested")?
  let d1 = feed(start([])?, "c0", chat_request(nested, "close"))
  report("fx_tools_nested", drive_fixed(d1, 1)?)

  let accepted_pairs = [ScriptPair(key: "r0", name: "stream-tools")]
  let accepted = fixtures.bodies.get("fx-accepted")?
  let d2 = feed(start(accepted_pairs)?, "c0", chat_request(accepted, "close"))
  report("fx_accepted", drive_done(d2, 200)?)
  Ok(())
}

proc scenario_concurrent() -> Result[Unit, Error] {
  let pairs = [ScriptPair(key: "r0", name: "stream-a"), ScriptPair(key: "r1", name: "stream-b")]
  let body_a = fixtures.bodies.get("stream-a")?
  let body_b = fixtures.bodies.get("stream-b")?
  var d = start(pairs)?
  d = feed(d, "c0", chat_request(body_a, "close"))
  d = feed(d, "c1", chat_request(body_b, "close"))
  report("concurrent_streams", drive_done(d, 200)?)
}

proc scenario_partial() -> Result[Unit, Error] {
  let pairs = [ScriptPair(key: "r0", name: "stream-a")]
  let body = fixtures.bodies.get("stream-a")?
  let full = chat_request(body, "close")
  let head_end = (full.find("\r\n\r\n") ?? 0) + 4
  let body_end = full.byte_len()
  let middle = head_end + (body_end - head_end) / 2
  var d = start(pairs)?
  d = feed(d, "c0", full.byte_slice(0, 5))
  d = advance(d)?
  d = feed(d, "c0", full.byte_slice(5, 20))
  d = advance(d)?
  d = feed(d, "c0", full.byte_slice(25, middle - 25))
  d = advance(d)?
  d = feed(d, "c0", full.byte_slice(middle, body_end - middle))
  d = advance(d)?
  d = drive_done(d, 200)?
  report("partial_bytes", d)
}

## One native CPU server behind a cached hub: a long prompt commits blocks, then the same
## prompt over HTTP restores them under the host-memory guard.
proc scenario_cache_hub() -> Result[Unit, Error] {
  let cache_root = fs.open_root(p".")?
  let cfg_text = cache_root.read_text(p"mini-s.json")?
  let quant_text = cache_root.read_text(p"mini-s.quant.json")?
  let model_id = prefix_cache.identity_of(fixtures.model, cfg_text, quant_text)
  let store = prefix_cache.set_hot_budget(prefix_cache.open_store(cache_root, fixtures.model,
                                      model_id, cfg, fixtures.chunk, 64, 8, 32)?, 1048576)
  let raw = tensor.load_safetensors(cache_root, p"mini-s.safetensors", "cpu")?
  let sanitized = glimmer.sanitize(raw)?
  glimmer.validate(cfg, quant, sanitized)?
  let weights = glimmer.prepare_weights(cfg, sanitized)?
  let empty_logits: Map[Str, List[List[Float]]] = map.empty()
  let srv = server.start_server(fixtures.model, tok, "native", "cpu", cfg, quant, weights,
                                empty_logits, fixtures.chunk, 1)?
  let body = fixtures.bodies.get("cache-long")?
  var d = Drive(hub: http.hub_cached(http.hub_new(srv), store), trace: trace_new())
  d = feed(d, "c0", chat_request(body, "close"))
  d = drive_done(d, 400)?
  var matched_cold = -1
  var tokens_cold: List[Int] = []
  var stats = prefix_cache.stats(store)
  var hot = prefix_cache.hot_stats(store)
  var hot_cold_blocks = 0
  var hot_cold_stored = 0
  if let session = d.hub.session {
    matched_cold = session.matched_tokens.get("r0") ?? -1
    let slot = session.server.requests.get("r0")?
    tokens_cold = slot.gen.tokens
    let cold_hot = prefix_cache.hot_stats(session.store)
    hot_cold_blocks = cold_hot.blocks
    hot_cold_stored = cold_hot.stored
  }
  d = Drive(hub: http.hub_guard(d.hub, memory.start(0, 2)?), trace: d.trace)
  d = feed(d, "c1", chat_request(body, "close"))
  d = drive_done(d, 400)?
  var matched_warm = -1
  var tokens_warm: List[Int] = []
  var guard_ticks = 0
  if let session = d.hub.session {
    matched_warm = session.matched_tokens.get("r1") ?? -1
    let slot = session.server.requests.get("r1")?
    tokens_warm = slot.gen.tokens
    stats = prefix_cache.stats(session.store)
    hot = prefix_cache.hot_stats(session.store)
  }
  if let g = d.hub.guard {
    guard_ticks = g.ticks
  }
  let view = CacheView(name: "cache_hub", conns: d.trace.conns,
    completed: d.hub.server.completed, aborted: d.hub.server.aborted,
    failed: d.hub.server.failed, guard_ticks: guard_ticks, matched_cold: matched_cold,
    matched_warm: matched_warm, hits: stats.hits, misses: stats.misses, stored: stats.stored,
    restored: stats.restored, blocks: stats.blocks, tokens_cold: tokens_cold,
    tokens_warm: tokens_warm, hot_cold_blocks: hot_cold_blocks, hot_cold_stored: hot_cold_stored,
    hot_blocks: hot.blocks, hot_bytes: hot.bytes, hot_hits: hot.hits, hot_misses: hot.misses,
    hot_promoted: hot.promoted, hot_evictions: hot.evictions, hot_tail_hits: hot.tail_hits,
    hot_tail_tokens: hot.tail_tokens)
  emit_event("http.cache_hub", view)
}

root.close()?
scenario_models_health()?
scenario_health_http10()?
scenario_not_found()?
scenario_method()?
scenario_bad_requests()?
scenario_unknown_model()?
scenario_stream_tools()?
scenario_doc_tools_keepalive()?
scenario_doc_reasoning()?
scenario_fx()?
scenario_concurrent()?
scenario_partial()?
scenario_cache_hub()?
