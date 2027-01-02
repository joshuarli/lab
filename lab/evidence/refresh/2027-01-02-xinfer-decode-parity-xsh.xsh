##! Per-family decode profile on the real Glimmer oQ4e weights.
##! usage: xsh decop_fam.xsh gpu MODEL_DIR CONFIG OFFSET
##! whole.*   : clean forward_cached decode steps (build+eval+read)
##! fam.*     : a chain of one op family across the real layers/weights, one eval, ms per call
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

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0)?
  let model_dir = argv.get(1)?
  let cfg_path = argv.get(2)?
  let offset = argv.get(3)?.parse_int()?
  let cfg_root = fs.open_root(Path(cfg_path))?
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
  let inter = cfg.intermediate_size
  let heads = cfg.num_attention_heads
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let window = cfg.sliding_window
  let layers_n = cfg.num_hidden_layers
  let attn_scale = 1.0 / dim.float().sqrt()
  var layers: List[generation.LayerCache] = []
  for li in range(layers_n) {
    let kind = cfg.layer_types.get(li)?
    if kind == "full_attention" {
      let cap = kv_capacity(offset + 64)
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
  emit("setup", 1)?
  var cache = cache0
  for step in range(2) {
    let out = generation.forward_cached(cfg, quant, weights, [42], cache, dev)?
    generation.cache_retire(cache, out.cache)?
    cache = out.cache
  }
  for step in range(6) {
    let t0 = now_ms()?
    let out = generation.forward_cached(cfg, quant, weights, [42], cache, dev)?
    let t1 = now_ms()?
    generation.cache_retire(cache, out.cache)?
    cache = out.cache
    emit(f"whole.step{step}.ms", (t1 - t0))?
    emit(f"whole.step{step}.pick", out.argmax)?
  }
  # eval sync floor
  let tiny = tensor.zeros([1, hidden_size], "bf16", dev)?
  tensor.eval(tiny)?
  var floor_ms = 0.0
  for i in range(20) {
    let t0 = now_ms()?
    let y = tensor.add(tiny, tiny)?
    tensor.eval(y)?
    let t1 = now_ms()?
    floor_ms += (t1 - t0)
  }
  emit("floor.eval_add_ms", floor_ms / 20.0)?

  let x = tensor.zeros([1, hidden_size], "bf16", dev)?
  let xo = tensor.zeros([1, heads * dim], "bf16", dev)?
  let xdown = tensor.zeros([1, inter], "bf16", dev)?
  let ones = tensor.broadcast_to(tensor.from_f32([1], [1.0], dev)?, [hidden_size])?
  let input_w0 = glimmer.must_get(weights, "language_model.model.layers.0.input_layernorm.weight")?
  tensor.eval(x)?
  tensor.eval(xo)?
  tensor.eval(xdown)?
  tensor.eval(ones)?
  tensor.eval(input_w0)?
  var t0 = 0.0
  var t1 = 0.0

  # ---- qmm families across all real layers (one graph, one eval)
  var acc_q = tensor.zeros([1, heads * dim], "bf16", dev)?
  t0 = now_ms()?
  for li in range(layers_n) {
    let y = glimmer.linear(x, weights, quant, f"language_model.model.layers.{li}.self_attn.q_proj")?
    acc_q = tensor.add(acc_q, y)?
  }
  tensor.eval(acc_q)?
  t1 = now_ms()?
  emit("fam.q_proj_layer_ms", (t1 - t0) / layers_n.float())?

  var acc_k = tensor.zeros([1, kv_heads * dim], "bf16", dev)?
  t0 = now_ms()?
  for li in range(layers_n) {
    let y = glimmer.linear(x, weights, quant, f"language_model.model.layers.{li}.self_attn.k_proj")?
    acc_k = tensor.add(acc_k, y)?
  }
  tensor.eval(acc_k)?
  t1 = now_ms()?
  emit("fam.k_proj_layer_ms", (t1 - t0) / layers_n.float())?

  var acc_v = tensor.zeros([1, kv_heads * dim], "bf16", dev)?
  t0 = now_ms()?
  for li in range(layers_n) {
    let y = glimmer.linear(x, weights, quant, f"language_model.model.layers.{li}.self_attn.v_proj")?
    acc_v = tensor.add(acc_v, y)?
  }
  tensor.eval(acc_v)?
  t1 = now_ms()?
  emit("fam.v_proj_layer_ms", (t1 - t0) / layers_n.float())?

  var acc_g = tensor.zeros([1, heads * dim], "bf16", dev)?
  t0 = now_ms()?
  for li in range(layers_n) {
    let y = glimmer.linear(x, weights, quant, f"language_model.model.layers.{li}.self_attn.gate_proj")?
    acc_g = tensor.add(acc_g, y)?
  }
  tensor.eval(acc_g)?
  t1 = now_ms()?
  emit("fam.gate_proj_layer_ms", (t1 - t0) / layers_n.float())?

  var acc_o = tensor.zeros([1, hidden_size], "bf16", dev)?
  t0 = now_ms()?
  for li in range(layers_n) {
    let y = glimmer.linear(xo, weights, quant, f"language_model.model.layers.{li}.self_attn.o_proj")?
    acc_o = tensor.add(acc_o, y)?
  }
  tensor.eval(acc_o)?
  t1 = now_ms()?
  emit("fam.o_proj_layer_ms", (t1 - t0) / layers_n.float())?

  var acc_up = tensor.zeros([1, inter], "bf16", dev)?
  t0 = now_ms()?
  for li in range(layers_n) {
    let y = glimmer.linear(x, weights, quant, f"language_model.model.layers.{li}.mlp.up_proj")?
    acc_up = tensor.add(acc_up, y)?
  }
  tensor.eval(acc_up)?
  t1 = now_ms()?
  emit("fam.up_proj_layer_ms", (t1 - t0) / layers_n.float())?

  var acc_gm = tensor.zeros([1, inter], "bf16", dev)?
  t0 = now_ms()?
  for li in range(layers_n) {
    let y = glimmer.linear(x, weights, quant, f"language_model.model.layers.{li}.mlp.gate_proj")?
    acc_gm = tensor.add(acc_gm, y)?
  }
  tensor.eval(acc_gm)?
  t1 = now_ms()?
  emit("fam.gate_mlp_layer_ms", (t1 - t0) / layers_n.float())?

  var acc_d = tensor.zeros([1, hidden_size], "bf16", dev)?
  t0 = now_ms()?
  for li in range(layers_n) {
    let y = glimmer.linear(xdown, weights, quant, f"language_model.model.layers.{li}.mlp.down_proj")?
    acc_d = tensor.add(acc_d, y)?
  }
  tensor.eval(acc_d)?
  t1 = now_ms()?
  emit("fam.down_proj_layer_ms", (t1 - t0) / layers_n.float())?

  # ---- lm_head (6-bit, 202048 x 6656)
  let logits_raw = glimmer.linear(x, weights, quant, "language_model.lm_head")?
  tensor.eval(logits_raw)?
  t0 = now_ms()?
  let logits_raw2 = glimmer.linear(x, weights, quant, "language_model.lm_head")?
  tensor.eval(logits_raw2)?
  t1 = now_ms()?
  emit("fam.lm_head_ms", (t1 - t0))?

  # ---- centered norms: chain across 52 layers (all [1, 6656])
  var normed = glimmer.centered_norm(x, input_w0, cfg.rms_norm_eps, ones, dev)?
  tensor.eval(normed)?
  t0 = now_ms()?
  for li in range(layers_n) {
    let w = glimmer.must_get(weights, f"language_model.model.layers.{li}.input_layernorm.weight")?
    normed = glimmer.centered_norm(normed, w, cfg.rms_norm_eps, ones, dev)?
  }
  tensor.eval(normed)?
  t1 = now_ms()?
  emit("fam.centered_norm_layer_ms", (t1 - t0) / layers_n.float())?

  # ---- qk rms norms: 52 q ([1,32,128]) + 52 k ([1,2,128]) chained
  var q3 = glimmer.rms_core(tensor.zeros([1, heads, dim], "bf16", dev)?, cfg.rms_norm_eps, dev)?
  tensor.eval(q3)?
  t0 = now_ms()?
  for li in range(layers_n) {
    q3 = glimmer.rms_core(q3, cfg.rms_norm_eps, dev)?
  }
  tensor.eval(q3)?
  t1 = now_ms()?
  emit("fam.rms_norm_q_layer_ms", (t1 - t0) / layers_n.float())?
  var k3 = glimmer.rms_core(tensor.zeros([1, kv_heads, dim], "bf16", dev)?, cfg.rms_norm_eps, dev)?
  tensor.eval(k3)?
  t0 = now_ms()?
  for li in range(layers_n) {
    k3 = glimmer.rms_core(k3, cfg.rms_norm_eps, dev)?
  }
  tensor.eval(k3)?
  t1 = now_ms()?
  emit("fam.rms_norm_k_layer_ms", (t1 - t0) / layers_n.float())?

  # ---- sliding-window attention over [1,2,2048,128] zero KV, 39 layers
  let q4s = tensor.zeros([1, heads, 1, dim], "bf16", dev)?
  let k4s = tensor.zeros([1, kv_heads, window, dim], "bf16", dev)?
  let v4s = tensor.zeros([1, kv_heads, window, dim], "bf16", dev)?
  tensor.eval(q4s)?
  tensor.eval(k4s)?
  tensor.eval(v4s)?
  let ctx0 = tensor.sdpa_windowed(q4s, k4s, v4s, attn_scale, window)?
  tensor.eval(ctx0)?
  var sacc = ctx0
  t0 = now_ms()?
  for i in range(39) {
    let c = tensor.sdpa_windowed(q4s, k4s, v4s, attn_scale, window)?
    sacc = tensor.add(sacc, c)?
  }
  tensor.eval(sacc)?
  t1 = now_ms()?
  emit("fam.sdpa_sliding_layer_ms", (t1 - t0) / 39.0)?

  # ---- full attention over [1,2,offset,128] zero KV, 13 layers
  let q4f = tensor.zeros([1, heads, 1, dim], "bf16", dev)?
  let k4f = tensor.zeros([1, kv_heads, offset, dim], "bf16", dev)?
  let v4f = tensor.zeros([1, kv_heads, offset, dim], "bf16", dev)?
  tensor.eval(q4f)?
  tensor.eval(k4f)?
  tensor.eval(v4f)?
  let fctx0 = tensor.sdpa_windowed(q4f, k4f, v4f, attn_scale, -1)?
  tensor.eval(fctx0)?
  var facc = fctx0
  t0 = now_ms()?
  for i in range(13) {
    let c = tensor.sdpa_windowed(q4f, k4f, v4f, attn_scale, -1)?
    facc = tensor.add(facc, c)?
  }
  tensor.eval(facc)?
  t1 = now_ms()?
  emit("fam.sdpa_full_layer_ms", (t1 - t0) / 13.0)?

  # ---- sliding cache: concat [2048]+[1] then slice/transpose, 39 layers
  let sk_old = tensor.zeros([window, kv_heads, dim], "bf16", dev)?
  let k_new = tensor.zeros([1, kv_heads, dim], "bf16", dev)?
  tensor.eval(sk_old)?
  tensor.eval(k_new)?
  let cat0 = tensor.concatenate([sk_old, k_new], 0)?
  tensor.eval(cat0)?
  var cat_acc = tensor.zeros([window + 1, kv_heads, dim], "bf16", dev)?
  tensor.eval(cat_acc)?
  t0 = now_ms()?
  for i in range(39) {
    let c = tensor.concatenate([sk_old, k_new], 0)?
    cat_acc = tensor.add(cat_acc, c)?
  }
  tensor.eval(cat_acc)?
  t1 = now_ms()?
  emit("fam.concat_k_ms", (t1 - t0) / 39.0)?
  let kt = tensor.transpose(sk_old, [1, 0, 2])?
  tensor.eval(kt)?
  var tacc = tensor.zeros([kv_heads, window, dim], "bf16", dev)?
  tensor.eval(tacc)?
  t0 = now_ms()?
  for i in range(39) {
    let c = tensor.transpose(sk_old, [1, 0, 2])?
    tacc = tensor.add(tacc, c)?
  }
  tensor.eval(tacc)?
  t1 = now_ms()?
  emit("fam.transpose_k_ms", (t1 - t0) / 39.0)?
  var slacc = tensor.zeros([window, kv_heads, dim], "bf16", dev)?
  tensor.eval(slacc)?
  t0 = now_ms()?
  for i in range(39) {
    let c = tensor.slice(cat0, 0, 1, window + 1)?
    slacc = tensor.add(slacc, c)?
  }
  tensor.eval(slacc)?
  t1 = now_ms()?
  emit("fam.slice_k_ms", (t1 - t0) / 39.0)?

  # ---- kv_append in place on a [2, cap, 128] buffer, 13 appends at offset
  let cap = kv_capacity(offset + 64)
  let kb = tensor.zeros([kv_heads, cap, dim], "bf16", dev)?
  let ku = tensor.zeros([kv_heads, 1, dim], "bf16", dev)?
  tensor.eval(kb)?
  tensor.eval(ku)?
  t0 = now_ms()?
  for i in range(13) {
    tensor.kv_append(kb, ku, 1, offset)?
  }
  tensor.eval(kb)?
  t1 = now_ms()?
  emit("fam.kv_append_layer_ms", (t1 - t0) / 13.0)?

  # ---- qk_scale chain (3 ops: astype f32, scale, astype bf16), 52 layers
  var qs = glimmer.qk_scale(q3, cfg.qk_scale_factor, cfg)?
  tensor.eval(qs)?
  t0 = now_ms()?
  for li in range(layers_n) {
    qs = glimmer.qk_scale(qs, cfg.qk_scale_factor, cfg)?
  }
  tensor.eval(qs)?
  t1 = now_ms()?
  emit("fam.qk_scale_layer_ms", (t1 - t0) / layers_n.float())?

  # ---- rope over [32,1,128] and [2,1,128], 52 layers (sliding theta)
  let qh = tensor.zeros([heads, 1, dim], "bf16", dev)?
  tensor.eval(qh)?
  t0 = now_ms()?
  var qh_cur = glimmer.rope(qh, 500000.0, offset)?
  for li in range(layers_n) {
    qh_cur = glimmer.rope(qh_cur, 500000.0, offset)?
  }
  tensor.eval(qh_cur)?
  t1 = now_ms()?
  emit("fam.rope_q_layer_ms", (t1 - t0) / layers_n.float())?

  # ---- sigmoid/mul gate, swiglu: chain
  let gproj = tensor.zeros([1, heads * dim], "bf16", dev)?
  tensor.eval(gproj)?
  t0 = now_ms()?
  var gm_acc = gproj
  for li in range(layers_n) {
    let sig = tensor.sigmoid(gm_acc)?
    gm_acc = tensor.mul(gm_acc, sig)?
  }
  tensor.eval(gm_acc)?
  t1 = now_ms()?
  emit("fam.gate_sigmoid_mul_layer_ms", (t1 - t0) / layers_n.float())?
  let gm_in = tensor.zeros([1, inter], "bf16", dev)?
  let up_in = tensor.zeros([1, inter], "bf16", dev)?
  tensor.eval(gm_in)?
  tensor.eval(up_in)?
  var sw_acc = gm_in
  t0 = now_ms()?
  for li in range(layers_n) {
    let silu = tensor.mul(sw_acc, tensor.sigmoid(sw_acc)?)?
    sw_acc = tensor.mul(silu, up_in)?
  }
  tensor.eval(sw_acc)?
  t1 = now_ms()?
  emit("fam.swiglu_layer_ms", (t1 - t0) / layers_n.float())?

  # ---- final norm (weighted_norm, uncompiled), softcap, argmax+read
  let final_w = glimmer.must_get(weights, "language_model.model.norm.weight")?
  let fn0 = glimmer.weighted_norm(x, final_w, cfg.rms_norm_eps, dev)?
  tensor.eval(fn0)?
  t0 = now_ms()?
  let fn1 = glimmer.weighted_norm(x, final_w, cfg.rms_norm_eps, dev)?
  tensor.eval(fn1)?
  t1 = now_ms()?
  emit("fam.final_norm_ms", (t1 - t0))?
  let lr = tensor.reshape(tensor.slice(logits_raw, 0, 0, 1)?, [cfg.vocab_size])?
  tensor.eval(lr)?
  t0 = now_ms()?
  let sc = tensor.scale(logits_raw, cfg.output_multiplier)?
  let shape = tensor.shape(sc)?
  let capt = glimmer.act_cast(tensor.from_f32([1], [cfg.final_logit_softcapping], dev)?, cfg.dtype)?
  let capb = tensor.broadcast_to(capt, shape)?
  let lg = tensor.scale(tensor.tanh(tensor.div(sc, capb)?)?, cfg.final_logit_softcapping)?
  tensor.eval(lg)?
  t1 = now_ms()?
  emit("fam.softcap_ms", (t1 - t0))?
  t0 = now_ms()?
  let l32 = glimmer.act_f32(tensor.slice(lg, 0, 0, 1)?)?
  let am = tensor.argmax(l32, -1)?
  tensor.eval(am)?
  let pick = tensor.read_u32(am)?.get(0)?
  tensor.eval(l32)?
  let vals = tensor.read_f32(l32)?
  t1 = now_ms()?
  emit("fam.argmax_read_ms", (t1 - t0))?
  emit("fam.pick", pick)?
  Ok(())
}
