##! Large-batch prefill probe on the real Glimmer oQ4e weights (m1-max): per-row cost of the
##! real chunk forward at M = 512/1024/2048 rows (one lane and four lanes) against the qmm-only
##! floor for the same row counts.
##! usage: xsh probe.xsh gpu MODEL CFGDIR
use glimmer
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
      let k = tensor.zeros([kv_heads, generation.kv_capacity(offset + 4096), dim], cfg.dtype, dev)?
      let v = tensor.zeros([kv_heads, generation.kv_capacity(offset + 4096), dim], cfg.dtype, dev)?
      layers += [generation.LayerCache(keys: k, values: v, length: offset)]
    } else {
      let k = tensor.zeros([kv_heads, window, dim], cfg.dtype, dev)?
      let v = tensor.zeros([kv_heads, window, dim], cfg.dtype, dev)?
      let stored = if offset > window { window } else { offset }
      layers += [generation.LayerCache(keys: k, values: v, length: stored)]
    }
  }
  Ok(generation.Cache(layers: layers, offset: offset))
}

# All eight quantized linear calls per layer plus lm_head (kept alive with shape-matched sums).
proc run_qmm_all(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                 emb: Tensor, n: Int, dev: Str) -> Result[Int, Error] {
  let q_dim = cfg.num_attention_heads * cfg.head_dim
  let kv_dim = cfg.num_key_value_heads * cfg.head_dim
  let inter = cfg.intermediate_size
  let acc_q0 = tensor.zeros([n, q_dim], cfg.dtype, dev)?
  let acc_kv0 = tensor.zeros([n, kv_dim], cfg.dtype, dev)?
  let acc_up0 = tensor.zeros([n, inter], cfg.dtype, dev)?
  let acc_gm0 = tensor.zeros([n, inter], cfg.dtype, dev)?
  tensor.eval(acc_q0)?
  tensor.eval(acc_kv0)?
  tensor.eval(acc_up0)?
  tensor.eval(acc_gm0)?
  var hidden = emb
  var acc_q = acc_q0
  var acc_kv = acc_kv0
  var acc_up = acc_up0
  var acc_gm = acc_gm0
  for li in range(cfg.num_hidden_layers) {
    let prefix = f"language_model.model.layers.{li}"
    let q = glimmer.linear(hidden, weights, quant, prefix + ".self_attn.q_proj")?
    let k = glimmer.linear(hidden, weights, quant, prefix + ".self_attn.k_proj")?
    let v = glimmer.linear(hidden, weights, quant, prefix + ".self_attn.v_proj")?
    let g = glimmer.linear(hidden, weights, quant, prefix + ".self_attn.gate_proj")?
    acc_q = tensor.add(acc_q, tensor.add(q, g)?)?
    acc_kv = tensor.add(acc_kv, tensor.add(k, v)?)?
    let o = glimmer.linear(q, weights, quant, prefix + ".self_attn.o_proj")?
    let up = glimmer.linear(o, weights, quant, prefix + ".mlp.up_proj")?
    let gm = glimmer.linear(o, weights, quant, prefix + ".mlp.gate_proj")?
    acc_up = tensor.add(acc_up, up)?
    acc_gm = tensor.add(acc_gm, gm)?
    hidden = glimmer.linear(up, weights, quant, prefix + ".mlp.down_proj")?
  }
  let head = glimmer.linear(hidden, weights, quant, "language_model.lm_head")?
  let t0 = time.now()
  tensor.eval(head)?
  tensor.eval(acc_q)?
  tensor.eval(acc_kv)?
  tensor.eval(acc_up)?
  tensor.eval(acc_gm)?
  Ok(time.now() - t0)
}

proc tokens_of(n: Int) -> List[Int] {
  var out: List[Int] = []
  var i = 0
  while i < n {
    out += [42]
    i += 1
  }
  out
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0)?
  let model_dir = argv.get(1)?
  let cfg_dir = argv.get(2)?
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
  let hidden_size = cfg.hidden_size

  # qmm floor at large row counts
  for m in [512, 1024, 2048] {
    let emb = tensor.zeros([m, hidden_size], cfg.dtype, dev)?
    tensor.eval(emb)?
    let _w = run_qmm_all(cfg, quant, weights, emb, m, dev)?
    let ms = run_qmm_all(cfg, quant, weights, emb, m, dev)?
    emit(f"qmm_all.m{m}.ms", ms)?
    emit(f"qmm_all.m{m}.ms_per_row", ms.float() / m.float())?
  }

  # real chunk forward, one lane (offset 1024: a fresh cache at offset 0 cannot carry zero-length
  # allocated layers through check_cache_step)
  for offset in [1024] {
    for m in [512, 1024, 2048] {
      if offset + m <= 4096 {
        let tokens = tokens_of(m)
        let cache0 = make_cache(cfg, offset, dev)?
        let out = generation.forward_cached(cfg, quant, weights, tokens, cache0, dev)?
        let _am = out.argmax
        let cache1 = make_cache(cfg, offset, dev)?
        let t0 = time.now()
        let out1 = generation.forward_cached(cfg, quant, weights, tokens, cache1, dev)?
        let ms = time.now() - t0
        let _am1 = out1.argmax
        emit(f"forward.offset{offset}.m{m}.ms", ms)?
        emit(f"forward.offset{offset}.m{m}.ms_per_row", ms.float() / m.float())?
      }
    }
  }

  # real batched forward_lanes: 4 lanes x m rows each at ctx 1024 (total 4m rows)
  for m in [256, 512] {
    var caches: List[generation.Cache] = []
    var rows: List[List[Int]] = []
    for li in range(4) {
      caches += [make_cache(cfg, 1024, dev)?]
      rows += [tokens_of(m)]
    }
    let _w = generation.forward_lanes(cfg, quant, weights, caches, rows, dev, false)?
    var caches2: List[generation.Cache] = []
    for li in range(4) {
      caches2 += [make_cache(cfg, 1024, dev)?]
    }
    let t0 = time.now()
    let lanes = generation.forward_lanes(cfg, quant, weights, caches2, rows, dev, false)?
    let ms = time.now() - t0
    var am = 0
    for lane in lanes {
      am += lane.argmax
    }
    emit(f"lanes4.ctx1024.m{m}.total_rows", 4 * m)?
    emit(f"lanes4.ctx1024.m{m}.ms", ms)?
    emit(f"lanes4.ctx1024.m{m}.ms_per_row", ms.float() / (4 * m).float())?
    emit(f"lanes4.ctx1024.m{m}.checksum", am)?
  }
  Ok(())
}
