##! Lever 1 A/B old arm: the pre-lever serial forward_cached decode loop on the real weights
##! (same body as the serial section of 2027-01-02-xinfer-lever1-xsh.xsh, runnable by the old kit).
##! usage: DYLD_LIBRARY_PATH=$KIT/mlx/lib XSH_PREPARED_CACHE=off xsh probe.xsh gpu MODEL CFGDIR OFFSET STEPS
use glimmer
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

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0)?
  let model_dir = argv.get(1)?
  let cfg_dir = argv.get(2)?
  let offset = argv.get(3)?.parse_int()?
  let steps = argv.get(4)?.parse_int()?
  let cfg_root = fs.open_root(Path(cfg_dir))?
  let cfg_text = cfg_root.read_text(p"config.json")?
  let cfg = glimmer.parse_config(cfg_text)?
  let quant = glimmer.parse_quant(cfg_text)?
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
  emit("setup", offset)?

  # Warm kernels: two serial steps (discarded).
  var warm_cache = make_cache(cfg, offset, dev)?
  for step in range(2) {
    let out = generation.forward_cached(cfg, quant, weights, [42], warm_cache, dev)?
    generation.cache_retire(warm_cache, out.cache)?
    warm_cache = out.cache
  }

  # Serial reference and timing: N greedy steps from token 42 through forward_cached.
  var cache = make_cache(cfg, offset, dev)?
  var token = 42
  var serial_tokens: List[Int] = []
  var serial_logits: List[Float] = []
  var serial_ms: List[Float] = []
  for step in range(steps) {
    serial_tokens += [token]
    let t0 = now_ms()?
    let out = generation.forward_cached(cfg, quant, weights, [token], cache, dev)?
    let t1 = now_ms()?
    generation.cache_retire(cache, out.cache)?
    cache = out.cache
    serial_ms += [t1 - t0]
    serial_logits = out.logits
    token = out.argmax
  }
  var serial_sum = 0.0
  for value in serial_ms {
    serial_sum += value
  }
  emit(f"serial.offset{offset}.ms_per_step", serial_sum / steps.float())?
  emit(f"serial.offset{offset}.step0_ms", serial_ms.get(0)?)?
  emit(f"serial.offset{offset}.last_token", token)?
  emit(f"serial.offset{offset}.tokens", serial_tokens)?
  emit(f"serial.offset{offset}.logits_len", serial_logits.len())?
  emit(f"out.offset{offset}.logits_head", [serial_logits.get(0)?, serial_logits.get(1)?, serial_logits.get(2)?, serial_logits.get(3)?])?
  Ok(())
}
