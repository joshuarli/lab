##! Real-model decode split at a long context without prefilling: loads the checkpoint, builds
##! zero-filled KV caches at the target offset (shapes and lengths only matter for timing), then
##! runs N decode steps timed end to end. Pair with the instrumented generation.xsh
##! (2027-01-02-xinfer-decprof-instrument.py) whose "BUILD n=1 total_ms=..." line is the graph
##! build; eval = forward_ms - build_ms.
##! usage: xsh decprof_fast.xsh gpu MODEL_DIR OFFSET STEPS
use glimmer
use generation

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0)?
  let model_dir = argv.get(1)?
  let offset = argv.get(2)?.parse_int()?
  let steps = argv.get(3)?.parse_int()?
  let root = fs.open_root(p".")?
  let cfg_text = root.read_text(p"config.json")?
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
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let window = cfg.sliding_window
  var layers: List[generation.LayerCache] = []
  for li in range(cfg.num_hidden_layers) {
    let kind = cfg.layer_types.get(li)?
    if kind == "full_attention" {
      let cap = ((offset + 64 + 2047) / 2048) * 2048
      let k = tensor.zeros([kv_heads, cap, dim], cfg.dtype, dev)?
      let v = tensor.zeros([kv_heads, cap, dim], cfg.dtype, dev)?
      layers += [generation.LayerCache(keys: k, values: v, length: offset)]
    } else {
      let k = tensor.zeros([window, kv_heads, dim], cfg.dtype, dev)?
      let v = tensor.zeros([window, kv_heads, dim], cfg.dtype, dev)?
      layers += [generation.LayerCache(keys: k, values: v, length: window)]
    }
  }
  let cache0 = generation.Cache(layers: layers, offset: offset)
  emit("caches_ready", 1)?
  var cache = cache0
  for step in range(steps) {
    let t0 = time.now()
    let out = generation.forward_cached(cfg, quant, weights, [42], cache, dev)?
    let t1 = time.now()
    generation.cache_retire(cache, out.cache)?
    cache = out.cache
    emit(f"step.{step}.forward_ms", (t1 - t0).float())?
  }
  Ok(())
}
