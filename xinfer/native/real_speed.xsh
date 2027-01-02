use server
use tokenizer
use glimmer
use generation

type CaseBody = {name: Str, body: Str, chunks: List[Int]?}
type Receipts = {probes: List[Int]}
type CaseSet = {current_date: Str, chunks: List[Int], decode: Int, cases: List[CaseBody]}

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

pure argmax_of(row: List[Float]) -> Result[Int, Error] {
  # `for value in list` avoids the per-element get: 12 ms instead of 40 ms per 202048-logit row.
  var best = 0
  var top = -1.0e300
  var index = 0
  for value in row {
    if value > top {
      best = index
      top = value
    }
    index += 1
  }
  Ok(best)
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let device = argv.get(0)?
  let model_dir = argv.get(1)?
  let root = fs.open_root(p".")?
  let cfg_text = root.read_text(p"config.json")?
  let cfg = glimmer.parse_config(cfg_text)?
  let quant = glimmer.parse_quant(cfg_text)?
  let tok_text = root.read_text(p"tokenizer.json")?
  let cases = json.decode(root.read_text(p"cases.json")?)?.require(CaseSet)?
  let probes = json.decode(root.read_text(p"receipts.json")?)?.require(Receipts)?.probes
  let t0 = time.now()
  let tok = tokenizer.parse_glimmer_tokenizer(tok_text)?
  emit("tokenizer_ms", time.now() - t0)?
  let t1 = time.now()
  let model_root = fs.open_root(Path(model_dir))?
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
  emit("load_ms", time.now() - t1)?
  ## The first forward pass pays for reading the lazily loaded weights, so it is timed apart.
  let warm = time.now()
  let _ = generation.forward_cached(cfg, quant, weights, [1], generation.cache_empty(cfg), device)?
  emit("first_forward_ms", time.now() - warm)?
  for entry in cases.cases {
    let prompt = prompt_of(entry.body, cases.current_date, tok)?
    let digest = ids_sha256(prompt)?
    let chunk_list = entry.chunks ?? cases.chunks
    for chunk in chunk_list {
      var cache = generation.cache_empty(cfg)
      var row: List[Float] = []
      var pick = 0
      var pos = 0
      let started = time.now()
      while pos < prompt.len() {
        var size = prompt.len() - pos
        if size > chunk {
          size = chunk
        }
        let out = generation.forward_cached(cfg, quant, weights, prompt[pos..pos + size], cache, device)?
        generation.cache_retire(cache, out.cache)?
        cache = out.cache
        row = out.logits
        pick = out.argmax
        pos += size
      }
      let prefill_ms = time.now() - started
      let last = row_receipt(row, probes)?
      var tokens: List[Int] = []
      let decoding = time.now()
      while tokens.len() < cases.decode {
        let token = pick
        tokens += [token]
        let out = generation.forward_cached(cfg, quant, weights, [token], cache, device)?
        generation.cache_retire(cache, out.cache)?
        cache = out.cache
        row = out.logits
        pick = out.argmax
      }
      let decode_ms = time.now() - decoding
      emit(f"case.{entry.name}/{chunk}", {prompt_tokens: prompt.len(), prompt_sha256: digest,
        prefill_ms: prefill_ms, decode_ms: decode_ms, tokens: tokens, last: last})?
    }
  }
  Ok(())
}
