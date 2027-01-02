##! Concurrent-path probe on the real Glimmer oQ4e weights (m1-max): decode batch timings
##! (decode_batch with host logits vs decode_batch_greedy argmax-only) at nb=1/2/4 and the
##! given cache offsets, plus single-stream prefill throughput by chunk size.
##! usage: xsh probe.xsh gpu MODEL CFGDIR OFFSET STEPS
use glimmer
use tokenizer
use generation

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc make_cache(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                offset: Int, dev: Str, model: Str) -> Result[generation.Cache, Error] {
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
      let stored = if offset > window { window } else { offset }
      layers += [generation.LayerCache(keys: k, values: v, length: stored)]
    }
  }
  let _m = model
  let _q = quant
  Ok(generation.Cache(layers: layers, offset: offset))
}

proc step_batch(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                caches: List[generation.Cache], tokens: List[Int], dev: Str, greedy: Bool) -> Result[List[generation.Cache], Error] {
  var lanes: List[generation.Lane] = []
  for c in caches {
    lanes += [generation.Lane(cache: c, logits: [])]
  }
  let out = if greedy {
    generation.decode_batch_greedy(cfg, quant, weights, lanes, tokens, dev)?
  } else {
    generation.decode_batch(cfg, quant, weights, lanes, tokens, dev)?
  }
  var next: List[generation.Cache] = []
  for l in out {
    next += [l.cache]
  }
  Ok(next)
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

  for greedy in [false, true] {
    let mode = if greedy { "greedy" } else { "logits" }
    for nb in [1, 2, 4] {
      var c: List[generation.Cache] = []
      var i = 0
      while i < nb {
        c += [make_cache(cfg, quant, weights, offset, dev, "m")?]
        i += 1
      }
      let toks: List[Int] = [42, 43, 44, 45]
      let used = toks[0..nb]
      i = 0
      while i < 4 {
        c = step_batch(cfg, quant, weights, c, used, dev, greedy)?
        i += 1
      }
      let t = time.now()
      i = 0
      while i < steps {
        c = step_batch(cfg, quant, weights, c, used, dev, greedy)?
        i += 1
      }
      emit(f"decode.{mode}.nb{nb}.offset{offset}.ms_per_tick", (time.now() - t) / steps)?
    }
  }

  for chunk in [64, 128, 256, 512] {
    let cap = generation.cache_empty(cfg)
    var cache = cap
    let total = 2048
    var done = 0
    let t = time.now()
    while done < total {
      var piece: List[Int] = []
      var j = 0
      while j < chunk {
        piece += [42]
        j += 1
      }
      let out = generation.forward_cached(cfg, quant, weights, piece, cache, dev)?
      cache = out.cache
      done += chunk
    }
    let elapsed = time.now() - t
    emit(f"prefill.chunk{chunk}.total2048_ms", elapsed)?
    emit(f"prefill.chunk{chunk}.tok_per_s", (total * 1000) / elapsed)?
  }
  Ok(())
}
