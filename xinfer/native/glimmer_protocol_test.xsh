use server
use tokenizer
use glimmer
use glimmer_template

type BodyCase = {name: Str, body: Str}

type BodyList = List[BodyCase]

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print (name + " " + json.encode(value)?)
}

let root = fs.open_root(p".")?
let cfg_text = root.read_text(p"config.json")?
let cfg = glimmer.parse_config(cfg_text)?
let quant = glimmer.parse_quant(cfg_text)?
let tok_text = root.read_text(p"tokenizer.json")?
let tok = tokenizer.parse_glimmer_tokenizer(tok_text)?
let model = "Muse-Glimmer-1.5-30B-oQ4e"
let bodies = json.decode(root.read_text(p"glimmer_protocol_bodies.json")?)?.require(BodyList)?
var weights: Map[Str, Tensor] = map.empty()
let srv = server.start_server(model, tok, "fake", "cpu", cfg, quant, weights, map.empty(), 16, 1)?
let today = server.set_today(srv, "2026-12-25")
let stepped = server.tick(today, false, false)?
let drained = server.take_events(stepped)
emit("server_state", {real: drained.server.real, today: drained.server.today})?
for entry in bodies {
  let body_text = entry.body
  let parsed = match server.parse_wire_chat_request(body_text) {
    Err(e) => {
      emit(entry.name, {error: e.message})?
      continue
    }
    Ok(request) => request
  }
  if parsed.model != model {
    emit(entry.name, {error: "request-model"})?
    continue
  }
  let request = server.ChatRequest(model: parsed.model, messages: parsed.messages, stream: parsed.stream,
    max_tokens: parsed.max_tokens, temperature: parsed.temperature, top_p: parsed.top_p, top_k: parsed.top_k,
    seed: parsed.seed, stop: parsed.stop, reasoning_effort: parsed.reasoning_effort,
    preserve_thinking: parsed.preserve_thinking, enable_thinking: parsed.enable_thinking, tools: parsed.tools,
    real_messages: parsed.real_messages, real_tools: parsed.real_tools,
    response_format: parsed.response_format, current_date: today.today)
  let ids = match server.request_prompt(tok, request) {
    Err(e) => {
      emit(entry.name, {error: e.message})?
      continue
    }
    Ok(value) => value
  }
  let encoded = json.encode(ids)?
  let digest = hash.sha256(bytes.from_text(encoded))?
  emit(entry.name, {tokens: ids.len(), ids_sha256: digest.hex()})?
}
