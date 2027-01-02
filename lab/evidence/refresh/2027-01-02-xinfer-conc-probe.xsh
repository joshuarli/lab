use server
use tokenizer
use glimmer
use generation

type Msg = {role: Str, content: Str}
type Kw = {enable_thinking: Bool, preserve_thinking: Bool, reasoning_effort: Str}
type BodyRec = {model: Str, messages: List[Msg], max_tokens: Int, chat_template_kwargs: Kw}
type SlotTimes = {id: Str, first_ms: Float, closed_ms: Float, tokens: Int}

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc body_of(repeats: Int, decode: Int) -> Result[Str, Error] {
  let filler = " The quick brown fox jumps over the lazy dog 0123456789."
  var content = "Read this and reply with the last word:\n"
  for i in range(repeats) {
    content = content + filler
  }
  let rec = BodyRec(model: "Muse-Glimmer-1.5-30B-oQ4e",
    messages: [Msg(role: "user", content: content)], max_tokens: decode,
    chat_template_kwargs: Kw(enable_thinking: true, preserve_thinking: true, reasoning_effort: "low"))
  json.encode(rec)
}

proc run_conc(dev: Str, weights: Map[Str, Tensor], tok: tokenizer.Tokenizer, cfg: glimmer.Config,
              quant: glimmer.Quant, body: Str, n: Int, decode: Int) -> Result[Unit, Error] {
  let empty_logits: Map[Str, List[List[Float]]] = map.empty()
  var srv = server.start_server("Muse-Glimmer-1.5-30B-oQ4e", tok, "native", dev, cfg, quant, weights,
    empty_logits, 64, n)?
  srv = server.set_today(srv, "2026-12-25")
  var ids: List[Str] = []
  for i in range(n) {
    let id = f"r{i}"
    srv = server.submit(srv, id, body)?
    ids += [id]
  }
  let t0 = time.now()
  var first_ms: Map[Str, Float] = map.empty()
  var closed_ms: Map[Str, Float] = map.empty()
  var tokens: Map[Str, Int] = map.empty()
  var steps = 0
  var done = false
  while steps < 100000 and !done {
    let prior_srv = srv
    srv = server.tick(srv, false, false)?
    server.retire_replaced(prior_srv, srv)?
    let now = (time.now() - t0).float()
    done = true
    for id in ids {
      let slot = srv.requests.get(id)?
      let count = slot.gen.tokens.len()
      let prev = tokens.get(id) ?? 0
      if count > prev {
        tokens = tokens.set(id, count)
      }
      if count > 0 {
        match first_ms.get(id) {
          Err(_) => first_ms = first_ms.set(id, now)
          Ok(_) => ()
        }
      }
      if !slot.closed {
        done = false
      } else {
        match closed_ms.get(id) {
          Err(_) => closed_ms = closed_ms.set(id, now)
          Ok(_) => ()
        }
      }
    }
    steps += 1
  }
  let last_ms = (time.now() - t0).float()
  var first_max = 0.0
  var first_min = 1.0e300
  var closed_max = 0.0
  var closed_min = 1.0e300
  var tok_total = 0
  for id in ids {
    let f = first_ms.get(id) ?? -1.0
    let c = closed_ms.get(id) ?? last_ms
    let k = tokens.get(id) ?? 0
    if f > first_max { first_max = f }
    if f >= 0.0 and f < first_min { first_min = f }
    if c > closed_max { closed_max = c }
    if c < closed_min { closed_min = c }
    tok_total += k
  }
  let window = closed_max - first_min
  emit(f"conc.{n}.steps", steps)?
  emit(f"conc.{n}.first_min_ms", first_min)?
  emit(f"conc.{n}.first_max_ms", first_max)?
  emit(f"conc.{n}.closed_max_ms", closed_max)?
  emit(f"conc.{n}.tokens_total", tok_total)?
  emit(f"conc.{n}.decode_window_ms", window)?
  emit(f"conc.{n}.agg_decode_tps", (tok_total.float() - n.float()) * 1000.0 / window)?
  Ok(())
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0)?
  let model_dir = argv.get(1)?
  let repeats = argv.get(2)?.parse_int()?
  let decode = argv.get(3)?.parse_int()?
  let root = fs.open_root(p".")?
  let cfg_text = root.read_text(p"config.json")?
  let cfg = glimmer.parse_config(cfg_text)?
  let quant = glimmer.parse_quant(cfg_text)?
  let tok_text = root.read_text(p"tokenizer.json")?
  let tok = tokenizer.parse_glimmer_tokenizer(tok_text)?
  let model_root = fs.open_root(Path(model_dir))?
  var raw: Map[Str, Tensor] = map.empty()
  var shard = 1
  while shard <= 5 {
    let name = f"model-0000{shard}-of-00005.safetensors"
    let loaded = tensor.load_safetensors(model_root, fp"{name}".require(RelPath)?, dev)?
    for key in loaded.keys() {
      raw = raw.set(key, glimmer.must_get(loaded, key)?)
    }
    shard += 1
  }
  let sanitized = glimmer.sanitize(raw)?
  glimmer.validate(cfg, quant, sanitized)?
  let weights = glimmer.prepare_weights(cfg, sanitized)?
  let body = body_of(repeats, decode)?
  run_conc(dev, weights, tok, cfg, quant, body, 1, decode)?
  run_conc(dev, weights, tok, cfg, quant, body, 2, decode)?
  run_conc(dev, weights, tok, cfg, quant, body, 4, decode)?
  Ok(())
}
