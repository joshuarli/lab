##! Lever 2 exactness probe on the real Glimmer oQ4e weights: greedy decode from a zero-filled
##! cache at OFFSET through serial forward_cached (host-token path) and the emitted full logits
##! row of the last token, so lever1 (concat/slice sliding caches) and lever2 (ring sliding
##! caches) can be diffed bit-for-bit on real weights.
##! usage: DYLD_LIBRARY_PATH=$KIT/mlx/lib XSH_PREPARED_CACHE=off xsh probe.xsh gpu MODEL CFGDIR OFFSET STEPS [ring]
use glimmer
use generation

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

pure kv_capacity(need: Int) -> Int {
  ((need + 2047) / 2048) * 2048
}

proc make_cache(cfg: glimmer.Config, offset: Int, dev: Str, ring: Bool) -> Result[generation.Cache, Error] {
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
    } else if ring {
      let k = tensor.zeros([kv_heads, window, dim], cfg.dtype, dev)?
      let v = tensor.zeros([kv_heads, window, dim], cfg.dtype, dev)?
      layers += [generation.LayerCache(keys: k, values: v, length: window)]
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
  var ring = false
  if argv.len() > 5 {
    ring = argv.get(5)? == "ring"
  }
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
  var cache = make_cache(cfg, offset, dev, ring)?
  var token = 42
  var tokens: List[Int] = []
  var logits: List[Float] = []
  for step in range(steps) {
    tokens += [token]
    let out = generation.forward_cached(cfg, quant, weights, [token], cache, dev)?
    generation.cache_retire(cache, out.cache)?
    cache = out.cache
    logits = out.logits
    token = out.argmax
  }
  emit(f"exact.offset{offset}.tokens", tokens)?
  emit(f"exact.offset{offset}.next_token", token)?
  emit(f"exact.offset{offset}.logits", logits)?
  Ok(())
}
