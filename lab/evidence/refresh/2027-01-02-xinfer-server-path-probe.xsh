##! Server decode-path decomposition on the real Glimmer oQ4e weights (m1-max).
##! Measures, at a target offset: forward_cached([token]) (the serial host-logit step the server
##! uses), the device-token step (build + async_eval) and the argmax-only read, and the f32 logits
##! row read (wait + read_f32) separately, so the server tick cost splits into GPU step and host
##! logits materialization. Also times tokenizer.encode on the 2K/16K prompts.
##! usage: xsh probe.xsh gpu MODEL CFGDIR OFFSET STEPS
use glimmer
use tokenizer
use generation

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc make_cache(cfg: glimmer.Config, offset: Int, dev: Str) -> Result[generation.Cache, Error] {
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let window = cfg.sliding_window
  var layers: List[generation.LayerCache] = []
  for li in range(cfg.num_hidden_layers) {
    let kind = cfg.layer_types.get(li)?
    if kind == "full_attention" {
      let k = tensor.zeros([kv_heads, generation.kv_capacity(offset + 64), dim], cfg.dtype, dev)?
      let v = tensor.zeros([kv_heads, generation.kv_capacity(offset + 64), dim], cfg.dtype, dev)?
      layers += [generation.LayerCache(keys: k, values: v, length: offset)]
    } else {
      let k = tensor.zeros([kv_heads, window, dim], cfg.dtype, dev)?
      let v = tensor.zeros([kv_heads, window, dim], cfg.dtype, dev)?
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

  # Tokenizer encode cost for the 2K and 16K prompts used by the HTTP warm probe.
  let filler = " The quick brown fox jumps over the lazy dog 0123456789."
  for repeats in [140, 1080] {
    var content = "Read this and reply with the last word:\n"
    var r = 0
    while r < repeats {
      content += filler
      r += 1
    }
    let t0 = time.now()
    let ids = tokenizer.encode(tok, content)?
    let dt = time.now() - t0
    emit(f"encode.repeats{repeats}", {tokens: ids.len(), ms: dt})?
  }

  # Warm kernels and allocator at this offset.
  var warm_cache = make_cache(cfg, offset, dev)?
  for step in range(4) {
    let out = generation.forward_cached(cfg, quant, weights, [42], warm_cache, dev)?
    generation.cache_retire(warm_cache, out.cache)?
    warm_cache = out.cache
  }

  # Serial forward_cached step (what the server decode_batch nb=1 path does today).
  var cache = make_cache(cfg, offset, dev)?
  var token = 42
  var serial_sum = 0
  for step in range(steps + 3) {
    let t0 = time.now()
    let out = generation.forward_cached(cfg, quant, weights, [token], cache, dev)?
    let t1 = time.now()
    generation.cache_retire(cache, out.cache)?
    cache = out.cache
    if step >= 3 {
      serial_sum += t1 - t0
    }
    token = out.argmax
  }
  emit(f"serial.offset{offset}.ms_per_step", serial_sum / steps)?
  emit(f"serial.offset{offset}.last_token", token)?

  # Device-token step: build + async_eval, then wait only the argmax and read it.
  var cache2 = make_cache(cfg, offset, dev)?
  var step_t = generation.step_from_token(cfg, quant, weights, 42, cache2, dev)?
  var build_sum = 0
  var wait_sum = 0
  var next_token = 42
  for step in range(steps + 3) {
    let t1 = time.now()
    let arg = generation.step_argmax(step_t)?
    let t2 = time.now()
    let nxt = generation.step_from_argmax(cfg, quant, weights, step_t, dev)?
    let t3 = time.now()
    if step >= 3 {
      wait_sum += t2 - t1
      build_sum += t3 - t2
    }
    generation.step_release(step_t)?
    step_t = nxt
    next_token = arg
  }
  emit(f"device.offset{offset}.build_ms", build_sum / steps)?
  emit(f"device.offset{offset}.wait_argmax_ms", wait_sum / steps)?
  emit(f"device.offset{offset}.token", next_token)?

  # Host logits row read alone: wait + read_f32 of [1, vocab] f32.
  var read_sum = 0
  var n = 0
  var sink = 0
  while n < 5 {
    let t0 = time.now()
    let vals = generation.step_logits(step_t)?
    let t1 = time.now()
    read_sum += t1 - t0
    sink += vals.len()
    n += 1
  }
  emit(f"logits.offset{offset}.read_f32_ms", read_sum / 5)?
  emit(f"logits.offset{offset}.len", sink / 5)?

  # Deep-copy cost of a vocab-sized List[Float] (what Slot/gen.logits copies cost).
  let vals = generation.step_logits(step_t)?
  var copy_sum = 0
  var c = 0
  var last_len = 0
  while c < 5 {
    let t0 = time.now()
    var v2 = vals
    var v3 = v2
    var v4 = v3
    let t1 = time.now()
    copy_sum += t1 - t0
    last_len += v4.len()
    v2 = []
    v3 = []
    v4 = []
    c += 1
  }
  emit(f"logits.offset{offset}.copy3_ms", copy_sum / 5)?
  emit(f"logits.offset{offset}.copy3_len", last_len)
  generation.step_release(step_t)?
  Ok(())
}
