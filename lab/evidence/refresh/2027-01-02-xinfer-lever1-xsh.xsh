##! Lever 1 A/B on the real Glimmer oQ4e weights: the unchanged serial forward_cached decode loop
##! vs the pipelined greedy loop (device argmax -> take embedding -> build -> async_eval; wait the
##! previous step's own argmax). Also checks the two paths are identical (same greedy tokens and
##! logits rows). Both arms report steady-state steps (after three warm decode steps on the same
##! fresh cache shape) so the number matches the stock-MLX steady window.
##! usage: DYLD_LIBRARY_PATH=$KIT/mlx/lib XSH_PREPARED_CACHE=off xsh probe.xsh gpu MODEL CFGDIR OFFSET STEPS
use glimmer
use tokenizer
use generation

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc now_ms() -> Result[Float, Error] {
  Ok(time.monotonic()?.float() / 1000000.0)
}

pure kv_capacity(need: Int) -> Int {
  ((need + 2047) / 2048) * 2048
}

proc make_cache(cfg: glimmer.Config, offset: Int, dev: Str) -> Result[generation.Cache, Error] {
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let window = cfg.sliding_window
  var layers: List[generation.LayerCache] = []
  for li in range(cfg.num_hidden_layers) {
    let kind = cfg.layer_types.get(li)?
    if kind == "full_attention" {
      let k = tensor.zeros([kv_heads, kv_capacity(offset + 64), dim], cfg.dtype, dev)?
      let v = tensor.zeros([kv_heads, kv_capacity(offset + 64), dim], cfg.dtype, dev)?
      layers += [generation.LayerCache(keys: k, values: v, length: offset)]
    } else {
      let k = tensor.zeros([window, kv_heads, dim], cfg.dtype, dev)?
      let v = tensor.zeros([window, kv_heads, dim], cfg.dtype, dev)?
      layers += [generation.LayerCache(keys: k, values: v, length: window)]
    }
  }
  Ok(generation.Cache(layers: layers, offset: offset))
}

proc max_diff(a: List[Float], b: List[Float]) -> Float {
  var worst = 0.0
  let n = if a.len() < b.len() { a.len() } else { b.len() }
  for i in range(n) {
    let d = (a.get(i)? - b.get(i)?).abs()
    if d > worst {
      worst = d
    }
  }
  worst
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0)?
  let model_dir = argv.get(1)?
  let cfg_dir = argv.get(2)?
  let offset = argv.get(3)?.parse_int()?
  let steps = argv.get(4)?.parse_int()?
  let warm = 3
  let total = steps + warm
  let cfg_root = fs.open_root(Path(cfg_dir))?
  let cfg_text = cfg_root.read_text(p"config.json")?
  let cfg = glimmer.parse_config(cfg_text)?
  let quant = glimmer.parse_quant(cfg_text)?
  let tok = tokenizer.parse_glimmer_tokenizer(cfg_root.read_text(p"tokenizer.json")?)?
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
  let sampler = generation.Sampler(temperature: 0.0, top_k: 0, top_p: 1.0)
  emit("setup", offset)?

  # Warm compiled kernels and steady-state allocator: 4 serial steps.
  var warm_cache = make_cache(cfg, offset, dev)?
  for step in range(4) {
    let out = generation.forward_cached(cfg, quant, weights, [42], warm_cache, dev)?
    generation.cache_retire(warm_cache, out.cache)?
    warm_cache = out.cache
  }

  # Serial reference: `total` greedy steps from token 42 through forward_cached; timing excludes
  # the first `warm` steps.
  var cache = make_cache(cfg, offset, dev)?
  var token = 42
  var serial_tokens: List[Int] = []
  var serial_logits: List[Float] = []
  var serial_sum = 0.0
  for step in range(total) {
    serial_tokens += [token]
    let t0 = now_ms()?
    let out = generation.forward_cached(cfg, quant, weights, [token], cache, dev)?
    let t1 = now_ms()?
    generation.cache_retire(cache, out.cache)?
    cache = out.cache
    if step >= warm {
      emit(f"serial.offset{offset}.step{step}.ms", t1 - t0)?
      serial_sum += (t1 - t0)
    }
    serial_logits = out.logits
    token = out.argmax
  }
  emit(f"serial.offset{offset}.ms_per_step", serial_sum / steps.float())?
  emit(f"serial.offset{offset}.last_token", token)?
  emit(f"serial.offset{offset}.tokens", serial_tokens)?

  # Pipelined: one warm call on a fresh cache (kernels and allocator), then a fresh cache
  # advanced `warm` untimed tokens and timed for the remaining `steps` tokens.
  let warm_opts = generation.GenOptions(max_tokens: 4, sampler: sampler, seed: 1,
    stop_tokens: [], stop_strings: [], stop_reasoning: false, chunk: 0,
    cancel_after: -1, cancel_chunk: -1, teacher: [])
  let warm_pipe_cache = make_cache(cfg, offset, dev)?
  let warm_start = generation.Generation(tokens: [], text: "", reason: "",
    cache: warm_pipe_cache, logits: [0.0], greedy: 42, rng: generation.Rng(state: 1),
    detok: tokenizer.Detok(first: true), channel: generation.channel_new(), committed: "",
    pending: "", pending_prompt: [], chunks_done: 0, teacher_pos: 0)
  let _warm_pipe = generation.decode_pipelined(tok, cfg, quant, weights, warm_start, warm_opts, dev)?

  let prime_opts = generation.GenOptions(max_tokens: warm, sampler: sampler, seed: 1,
    stop_tokens: [], stop_strings: [], stop_reasoning: false, chunk: 0,
    cancel_after: -1, cancel_chunk: -1, teacher: [])
  let opts = generation.GenOptions(max_tokens: total, sampler: sampler, seed: 1,
    stop_tokens: [], stop_strings: [], stop_reasoning: false, chunk: 0,
    cancel_after: -1, cancel_chunk: -1, teacher: [])
  let pipe_cache = make_cache(cfg, offset, dev)?
  let start = generation.Generation(tokens: [], text: "", reason: "",
    cache: pipe_cache, logits: [0.0], greedy: 42, rng: generation.Rng(state: 1),
    detok: tokenizer.Detok(first: true), channel: generation.channel_new(), committed: "",
    pending: "", pending_prompt: [], chunks_done: 0, teacher_pos: 0)
  let primed = generation.decode_pipelined(tok, cfg, quant, weights, start, prime_opts, dev)?
  let resume = generation.Generation(tokens: primed.tokens, text: primed.text, reason: "",
    cache: primed.cache, logits: primed.logits, greedy: primed.greedy, rng: primed.rng, detok: primed.detok,
    channel: primed.channel, committed: primed.committed, pending: primed.pending,
    pending_prompt: primed.pending_prompt, chunks_done: primed.chunks_done, teacher_pos: primed.teacher_pos)
  let t0 = now_ms()?
  let result = generation.decode_pipelined(tok, cfg, quant, weights, resume, opts, dev)?
  let t1 = now_ms()?
  emit(f"pipe.offset{offset}.ms_per_step", (t1 - t0) / steps.float())?
  emit(f"pipe.offset{offset}.total_ms", t1 - t0)?
  emit(f"pipe.offset{offset}.reason", result.reason)?
  emit(f"pipe.offset{offset}.last_token", result.greedy)?
  emit(f"pipe.offset{offset}.tokens", result.tokens)?

  # Exactness: same greedy tokens and bit-identical final logits row.
  var tokens_equal = result.tokens.len() == serial_tokens.len()
  if tokens_equal {
    for i in range(serial_tokens.len()) {
      if serial_tokens.get(i)? != result.tokens.get(i)? {
        tokens_equal = false
      }
    }
  }
  emit(f"exact.offset{offset}.tokens_equal", tokens_equal)?
  emit(f"exact.offset{offset}.last_token_equal", result.greedy == token)?
  emit(f"exact.offset{offset}.logits_max_diff", max_diff(serial_logits, result.logits))?
  emit(f"exact.offset{offset}.logits_len", result.logits.len())?
  emit(f"out.offset{offset}.logits_head", [result.logits.get(0)?, result.logits.get(1)?, result.logits.get(2)?, result.logits.get(3)?])?
  Ok(())
}
