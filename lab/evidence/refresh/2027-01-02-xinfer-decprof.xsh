use glimmer
use generation

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc argmax_iter(row: List[Float]) -> Result[Int, Error] {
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
  let dev = argv.get(0)?
  let model_dir = argv.get(1)?
  let prefix_len = argv.get(2)?.parse_int()?
  let chunk = argv.get(3)?.parse_int()?
  let steps = argv.get(4)?.parse_int()?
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
  let warm = time.now()
  let _ = generation.forward_cached(cfg, quant, weights, [1], generation.cache_empty(cfg), dev)?
  emit("warm_ms", (time.now() - warm).float())?
  var cache = generation.cache_empty(cfg)
  let prompt = [300 + (i % 1000) for i in range(prefix_len)]
  let t0 = time.now()
  var pos = 0
  while pos < prompt.len() {
    var size = prompt.len() - pos
    if size > chunk {
      size = chunk
    }
    let out = generation.forward_cached(cfg, quant, weights, prompt[pos..pos + size], cache, dev)?
    generation.cache_retire(cache, out.cache)?
    cache = out.cache
    pos += size
  }
  emit("prefill_ms", (time.now() - t0).float())?
  emit("prefill_tokens", prefix_len)?
  var row: List[Float] = []
  for step in range(steps) {
    let t1 = time.now()
    let out = generation.forward_cached(cfg, quant, weights, [42], cache, dev)?
    let t2 = time.now()
    generation.cache_retire(cache, out.cache)?
    cache = out.cache
    row = out.logits
    let pick = out.argmax
    let t3 = time.now()
    emit(f"step.{step}.forward_ms", (t2 - t1).float())?
    emit(f"step.{step}.argmax_ms", (t3 - t2).float())?
    emit(f"step.{step}.pick", pick)?
  }
  let t4 = time.now()
  let am = tensor.argmax(tensor.from_f32([row.len()], row, dev)?, -1)?
  tensor.eval(am)?
  emit("tensor_argmax_total_ms", (time.now() - t4).float())?
  Ok(())
}
