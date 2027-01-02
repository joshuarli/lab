use server
use tokenizer
use glimmer
use generation
use prefix_cache

type Msg = {role: Str, content: Str}
type Kw = {enable_thinking: Bool, preserve_thinking: Bool, reasoning_effort: Str}
type BodyRec = {model: Str, messages: List[Msg], max_tokens: Int, chat_template_kwargs: Kw}
type RunOut = {session: prefix_cache.Session, closed: Bool, first_ms: Float, total_ms: Float, tokens: List[Int]}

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

proc run_one(sess: prefix_cache.Session, cfg: glimmer.Config, id: Str, dev: Str,
             max_steps: Int, emit_ticks: Bool) -> Result[RunOut, Error] {
  var s = sess
  let t0 = time.now()
  var first_ms = -1.0
  var steps = 0
  while steps < max_steps {
    let slot = s.server.requests.get(id)?
    if slot.closed {
      break
    }
    let tk0 = time.now()
    s = prefix_cache.session_tick(s, cfg, false, false, dev)?
    let tk_ms = (time.now() - tk0).float()
    let after = s.server.requests.get(id)?
    if first_ms < 0.0 and after.gen.tokens.len() > 0 {
      first_ms = (time.now() - t0).float()
    }
    if emit_ticks {
      emit(f"tick.{steps}.ms", tk_ms)?
      emit(f"tick.{steps}.offset", after.gen.cache.offset)?
    }
    steps += 1
  }
  let total_ms = (time.now() - t0).float()
  let slot_final = s.server.requests.get(id)?
  let toks = slot_final.gen.tokens
  emit(id + ".closed", slot_final.closed)?
  emit(id + ".first_ms", first_ms)?
  emit(id + ".total_ms", total_ms)?
  emit(id + ".steps", steps)?
  emit(id + ".tokens", toks)?
  Ok(RunOut(session: s, closed: slot_final.closed, first_ms: first_ms, total_ms: total_ms, tokens: toks))
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0)?
  let model_dir = argv.get(1)?
  let repeats = argv.get(2)?.parse_int()?
  let decode = argv.get(3)?.parse_int()?
  let chunk = argv.get(4)?.parse_int()?
  let block = argv.get(5)?.parse_int()?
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
  let model = "Muse-Glimmer-1.5-30B-oQ4e"
  let model_id = prefix_cache.identity_of("fx", cfg_text, cfg_text)
  match root.mkdir(Path("store").require(RelPath)?) {
    Err(_) => ()
    Ok(_) => ()
  }
  let store_root = fs.open_root(Path("store").require(RelPath)?)?
  let store = prefix_cache.open_store(store_root, model, model_id, cfg, block, 128, 32, 32)?
  let empty_logits: Map[Str, List[List[Float]]] = map.empty()
  var srv = server.start_server(model, tok, "native", dev, cfg, quant, weights, empty_logits, chunk, 1)?
  srv = server.set_today(srv, "2026-12-25")
  let sess = prefix_cache.session_start(store, srv)
  let body = body_of(repeats, decode)?
  let parsed = server.parse_server_request(sess.server, body)?
  let prompt = server.request_prompt(sess.server.tok, parsed)?
  emit("prompt_tokens", prompt.len())?
  var s1 = prefix_cache.session_submit(sess, "cold", body, cfg, dev)?
  emit("cold.matched", s1.matched)?
  let cold = run_one(s1, cfg, "cold", dev, 100000, true)?
  var s2 = cold.session
  s2 = prefix_cache.session_submit(s2, "warm", body, cfg, dev)?
  emit("warm.matched", s2.matched)?
  let warm = run_one(s2, cfg, "warm", dev, 100000, true)?
  emit("tokens_equal", cold.tokens == warm.tokens)?
  Ok(())
}
