use server
use generation
use http_transport as http
use tokenizer
use glimmer

let root = fs.open_root(p".")?

type FakeFile = {bodies: Map[Str, Str]}
type SubmitOutcome = {server: server.Server, code: Str}

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc submit_code(s: server.Server, id: Str, body: Str) -> Result[SubmitOutcome, Error] {
  match server.submit(s, id, body) {
    Err(e) => Ok(SubmitOutcome(server: s, code: e.message))
    Ok(value) => Ok(SubmitOutcome(server: value, code: "ok"))
  }
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let tok = tokenizer.parse_tokenizer(root.read_text(p"tok-full.json")?)?
  let cfg = glimmer.parse_config(root.read_text(p"mini-s.json")?)?
  let quant = glimmer.parse_quant(root.read_text(p"mini-s.quant.json")?)?
  let fake = json.decode(root.read_text(p"fake.json")?)?.require(FakeFile)?
  let basic = fake.bodies.get("basic")?
  var filler = ""
  for i in range(2000) {
    filler += "ace "
  }
  let big_body = "{\"model\":\"fx\",\"messages\":[{\"role\":\"user\",\"content\":\"" + filler + "\"}]}"
  let empty_weights: Map[Str, Tensor] = map.empty()
  let empty_logits: Map[Str, List[List[Float]]] = map.empty()
  let srv = server.start_server("fx", tok, "fake", "cpu", cfg, quant, empty_weights, empty_logits, 8, 1)?
  let small = submit_code(srv, "ok1", basic)?
  emit("submit.small", small.code)?
  let big = submit_code(srv, "big1", big_body)?
  emit("submit.over_ceiling", big.code)?
  emit("ceiling.max_position_embeddings", cfg.max_position_embeddings)?

  var too_long: List[Int] = []
  for i in range(cfg.max_position_embeddings + 1) {
    too_long += [1 + (i % 8)]
  }
  let options = generation.GenOptions(max_tokens: 1,
    sampler: generation.Sampler(temperature: 0.0, top_k: 0, top_p: 0.5), seed: 1,
    stop_tokens: [], stop_strings: [], stop_reasoning: false, chunk: 8,
    cancel_after: -1, cancel_chunk: -1, teacher: [])
  let gen_code = match generation.generate(tok, cfg, quant, empty_weights, too_long, options, "cpu") {
    Err(e) => e.message
    Ok(_) => "ok"
  }
  emit("generate.over_ceiling", gen_code)?

  let post_body = "POST /v1/chat/completions HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\nContent-Length: " + f"{big_body.byte_len()}" + "\r\nConnection: close\r\n\r\n" + big_body
  var hub = http.hub_new(srv)
  hub = http.hub_feed(hub, "c0", bytes.from_text(post_body))
  var output = ""
  var steps = 0
  while steps < 8 {
    let stepped = http.hub_step(hub)?
    hub = stepped.hub
    for emit_item in stepped.emits {
      output += emit_item.data.utf8() ?? ""
    }
    steps += 1
  }
  var status = ""
  var first_line = output.split("\n").get(0) ?? ""
  if first_line.byte_len() > 0 {
    status = first_line.trim()
  }
  var http_code = ""
  let marker = "\"message\":\""
  let at = output.find(marker)
  if let pos = at {
    let rest = output.byte_slice(pos + marker.byte_len())
    let end = rest.find("\"")
    if let stop = end {
      http_code = rest.byte_slice(0, stop)
    }
  }
  emit("http.status", status)?
  emit("http.code", http_code)?
  Ok(())
}
