##! Mixed-forward timing probe on the real Glimmer oQ4e weights (m1-max): compares one batched
##! forward_lanes call (prefill chunk rows + decode rows) against the serial forward_cached
##! calls it replaces, at a given cache offset.
##! usage: xsh probe.xsh gpu MODEL CFGDIR OFFSET STEPS
use glimmer
use tokenizer
use generation

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc make_cache(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                offset: Int, dev: Str) -> Result[generation.Cache, Error] {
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
  let _q = quant
  let _w = weights
  Ok(generation.Cache(layers: layers, offset: offset))
}

proc timed_prefill(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                   cache: generation.Cache, tokens: List[Int], dev: Str, steps: Int) -> Result[Int, Error] {
  var c = cache
  var t = time.now()
  var i = 0
  while i < steps {
    let out = generation.forward_cached(cfg, quant, weights, tokens, c, dev)?
    c = out.cache
    i += 1
  }
  Ok((time.now() - t) / steps)
}

proc timed_mixed(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                 caches: List[generation.Cache], rows: List[List[Int]], dev: Str, steps: Int) -> Result[Int, Error] {
  var cs = caches
  var t = time.now()
  var i = 0
  while i < steps {
    let _out = generation.forward_lanes(cfg, quant, weights, cs, rows, dev, false)?
    i += 1
  }
  Ok((time.now() - t) / steps)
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

  var chunk: List[Int] = []
  var j = 0
  while j < 64 {
    chunk += [42]
    j += 1
  }
  let one: List[Int] = [42]

  # serial: one 64-token prefill chunk per forward
  let c_pf = make_cache(cfg, quant, weights, offset, dev)?
  emit("serial.prefill64.ms", timed_prefill(cfg, quant, weights, c_pf, chunk, dev, 3)?)?

  # serial: 3 decode lanes one at a time (forward_cached each)
  let c_d = make_cache(cfg, quant, weights, offset, dev)?
  var td = time.now()
  var k = 0
  while k < 3 {
    let _out = generation.forward_cached(cfg, quant, weights, one, c_d, dev)?
    k += 1
  }
  emit("serial.decode3.ms", (time.now() - td) / 3)?

  # mixed: 64-token chunk lane + 3 decode lanes in one forward (4 lanes)
  var mc: List[generation.Cache] = [c_pf, c_d, c_d, c_d]
  emit("mixed.64plus3.ms", timed_mixed(cfg, quant, weights, mc, [chunk, one, one, one], dev, 3)?)?

  # mixed: 64-token chunk lane + 1 decode lane
  var mc2: List[generation.Cache] = [c_pf, c_d]
  emit("mixed.64plus1.ms", timed_mixed(cfg, quant, weights, mc2, [chunk, one], dev, 3)?)?

  # mixed: 2 chunk lanes (64 each) + 2 decode lanes (130 rows)
  var mc3: List[generation.Cache] = [c_pf, c_pf, c_d, c_d]
  emit("mixed.128plus2.ms", timed_mixed(cfg, quant, weights, mc3, [chunk, chunk, one, one], dev, 3)?)?

  # serial: two 64-token chunks one after another + 2-lane decode batch
  var ts = time.now()
  var k2 = 0
  while k2 < 2 {
    let _a = generation.forward_cached(cfg, quant, weights, chunk, c_pf, dev)?
    k2 += 1
  }
  emit("serial.128.ms", (time.now() - ts) / 2)?

  # row-count scaling of one forward: n prefill rows (one lane) and n decode rows (n lanes)
  for n in [4, 8, 16, 24, 32, 33, 48, 64, 65] {
    var rows_n: List[Int] = []
    var q = 0
    while q < n {
      rows_n += [42]
      q += 1
    }
    let cn = make_cache(cfg, quant, weights, offset, dev)?
    var tn = time.now()
    var r = 0
    while r < 2 {
      let _o = generation.forward_cached(cfg, quant, weights, rows_n, cn, dev)?
      r += 1
    }
    emit(f"scale.prefill_rows{n}.ms", (time.now() - tn) / 2)?
  }
  for n in [1, 2, 4, 8] {
    var cs: List[generation.Cache] = []
    var rs: List[List[Int]] = []
    var q = 0
    while q < n {
      cs += [make_cache(cfg, quant, weights, offset, dev)?]
      rs += [[42]]
      q += 1
    }
    var tn = time.now()
    var r = 0
    while r < 2 {
      let _o = generation.forward_lanes(cfg, quant, weights, cs, rs, dev, false)?
      r += 1
    }
    emit(f"scale.decode_lanes{n}.ms", (time.now() - tn) / 2)?
  }
  Ok(())
}
