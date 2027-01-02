##! Decode through the public generation path (`generation.resume`, which runs the pipelined
##! greedy loop `decode_pipelined`) after a real chunk-64 prefill on the real Glimmer weights, so
##! the 2K/16K decode number is confirmed through the harness path and not only the zero-cache
##! probe. Same prompt as real_speed (2261 / 16361 tokens).
##! usage: xsh probe.xsh gpu MODEL CFGDIR REPEATS DECODE CHUNK
use server
use tokenizer
use glimmer
use generation

type Msg = {role: Str, content: Str}
type Kw = {enable_thinking: Bool, preserve_thinking: Bool, reasoning_effort: Str}
type BodyRec = {model: Str, messages: List[Msg], max_tokens: Int, chat_template_kwargs: Kw}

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

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0)?
  let model_dir = argv.get(1)?
  let cfg_dir = argv.get(2)?
  let repeats = argv.get(3)?.parse_int()?
  let decode = argv.get(4)?.parse_int()?
  let chunk = argv.get(5)?.parse_int()?
  let root = fs.open_root(Path(cfg_dir))?
  let cfg_text = root.read_text(p"config.json")?
  let cfg = glimmer.parse_config(cfg_text)?
  let quant = glimmer.parse_quant(cfg_text)?
  let tok = tokenizer.parse_glimmer_tokenizer(root.read_text(p"tokenizer.json")?)?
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
  # One decode step warms the kernels and allocator.
  let _ = generation.forward_cached(cfg, quant, weights, [1], generation.cache_empty(cfg), dev)?
  let body = body_of(repeats, decode)?
  let prompt = prompt_of(body, "2026-12-25", tok)?
  emit("prompt_tokens", prompt.len())?
  var cache = generation.cache_empty(cfg)
  var row: List[Float] = []
  var pick = 0
  var pos = 0
  let t0 = time.now()
  while pos < prompt.len() {
    var size = prompt.len() - pos
    if size > chunk {
      size = chunk
    }
    let out = generation.forward_cached(cfg, quant, weights, prompt[pos..pos + size], cache, dev)?
    generation.cache_retire(cache, out.cache)?
    cache = out.cache
    row = out.logits
    pick = out.argmax
    pos += size
  }
  let prefill_ms = (time.now() - t0).float()
  emit("prefill_ms", prefill_ms)?
  emit("prefill_tps", prompt.len().float() * 1000.0 / prefill_ms)?
  let start = generation.Generation(tokens: [], text: "", reason: "", cache: cache,
    logits: row, greedy: pick, rng: generation.Rng(state: 1), detok: tokenizer.Detok(first: true),
    channel: generation.channel_new(), committed: "", pending: "", pending_prompt: [],
    chunks_done: 0, teacher_pos: 0)
  let options = generation.GenOptions(max_tokens: decode,
    sampler: generation.Sampler(temperature: 0.0, top_k: 0, top_p: 1.0), seed: 1,
    stop_tokens: [], stop_strings: [], stop_reasoning: false, chunk: 0,
    cancel_after: -1, cancel_chunk: -1, teacher: [])
  let d0 = time.now()
  let out = generation.resume(tok, cfg, quant, weights, start, options, dev)?
  let decode_ms = (time.now() - d0).float()
  emit("decode_ms", decode_ms)?
  emit("decode_tokens", out.tokens.len())?
  emit("decode_tps", out.tokens.len().float() * 1000.0 / decode_ms)?
  emit("decode_ms_per_token", decode_ms / out.tokens.len().float())?
  emit("tokens", out.tokens)?
  emit("first_token", out.tokens.get(0)?)?
  emit("prefill_pick", pick)?
  emit("offset", out.cache.offset)?
  Ok(())
}
