##! Elementwise-family timing probe for the prefill chunk forward on the real Glimmer oQ4e
##! weights (m1-max): times each non-qmm, non-attention op family of the 52-layer loop in
##! isolation (52 layers per family, chained so nothing is pruned), plus all-seven-qmm.
##! usage: xsh probe.xsh gpu MODEL CFGDIR
use glimmer
use generation

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

type Split = {build_ms: Int, eval_ms: Int}

# All seven quantized linear calls per layer (kept alive by accumulating into shape-matched
# sums) plus lm_head: the qmm floor of one chunk forward with no elementwise/attention work.
proc timed_qmm_all(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                   emb: Tensor, n: Int, dev: Str) -> Result[Split, Error] {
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
  let t0 = time.now()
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
  let t1 = time.now()
  tensor.eval(head)?
  tensor.eval(acc_q)?
  tensor.eval(acc_kv)?
  tensor.eval(acc_up)?
  tensor.eval(acc_gm)?
  let t2 = time.now()
  Ok(Split(build_ms: t1 - t0, eval_ms: t2 - t1))
}

# centered_norm chained over 52 layers: hidden = centered_norm(hidden, w_li, eps, ones).
proc timed_center(cfg: glimmer.Config, weights: Map[Str, Tensor], hidden0: Tensor, ones: Tensor,
                  dev: Str) -> Result[Split, Error] {
  let t0 = time.now()
  var hidden = hidden0
  for li in range(cfg.num_hidden_layers) {
    let w = glimmer.must_get(weights, f"language_model.model.layers.{li}.input_layernorm.weight")?
    hidden = glimmer.centered_norm(hidden, w, cfg.rms_norm_eps, ones, dev)?
  }
  let t1 = time.now()
  tensor.eval(hidden)?
  let t2 = time.now()
  Ok(Split(build_ms: t1 - t0, eval_ms: t2 - t1))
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
  let heads = cfg.num_attention_heads
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let inter = cfg.intermediate_size
  let q_dim = heads * dim
  let ones = tensor.broadcast_to(tensor.from_f32([1], [1.0], dev)?, [hidden_size])?
  let w0 = glimmer.must_get(weights, "language_model.model.layers.0.input_layernorm.weight")?
  let post_w = glimmer.must_get(weights, "language_model.model.layers.0.post_attention_layernorm.weight")?
  let pre_w = glimmer.must_get(weights, "language_model.model.layers.0.pre_feedforward_layernorm.weight")?
  let ff_w = glimmer.must_get(weights, "language_model.model.layers.0.post_feedforward_layernorm.weight")?
  let final_w = glimmer.must_get(weights, "language_model.model.norm.weight")?
  let rms0 = tensor.from_f32([1], [cfg.rms_norm_eps], dev)?

  for n in [64, 256] {
    let emb = tensor.zeros([n, hidden_size], cfg.dtype, dev)?
    let q_t = tensor.zeros([n, heads, dim], cfg.dtype, dev)?
    let k_t = tensor.zeros([n, kv_heads, dim], cfg.dtype, dev)?
    let inter_t = tensor.zeros([n, inter], cfg.dtype, dev)?
    let qd_t = tensor.zeros([n, q_dim], cfg.dtype, dev)?
    let acc_q = tensor.zeros([n, q_dim], cfg.dtype, dev)?
    let acc_i = tensor.zeros([n, inter], cfg.dtype, dev)?
    let zero_q = tensor.zeros([n, q_dim], cfg.dtype, dev)?
    tensor.eval(emb)?
    tensor.eval(ones)?
    tensor.eval(q_t)?
    tensor.eval(k_t)?
    tensor.eval(inter_t)?
    tensor.eval(qd_t)?
    tensor.eval(acc_q)?
    tensor.eval(acc_i)?
    tensor.eval(zero_q)?

    # 0. all qmm (7 linears per layer + lm_head)
    let _qa = timed_qmm_all(cfg, quant, weights, emb, n, dev)?
    let qa = timed_qmm_all(cfg, quant, weights, emb, n, dev)?
    emit(f"elem.n{n}.qmm_all.build_ms", qa.build_ms)?
    emit(f"elem.n{n}.qmm_all.eval_ms", qa.eval_ms)?

    # 1. centered_norm chain
    let _c = timed_center(cfg, weights, emb, ones, dev)?
    let c = timed_center(cfg, weights, emb, ones, dev)?
    emit(f"elem.n{n}.center_norm.ms", c.eval_ms)?

    # 2. q/k rms_norm + qk_scale per layer, accumulated
    let q3 = tensor.reshape(q_t, [n * heads, dim])?
    let k3 = tensor.reshape(k_t, [n * kv_heads, dim])?
    let acc_k = tensor.zeros([n, kv_heads * dim], cfg.dtype, dev)?
    tensor.eval(acc_k)?
    let t0 = time.now()
    var acc_qs = acc_q
    var acc_ks = acc_k
    for li in range(cfg.num_hidden_layers) {
      let qr = glimmer.rms_core(q3, cfg.rms_norm_eps, dev)?
      let qs = glimmer.qk_scale(tensor.reshape(qr, [n, heads, dim])?, cfg.qk_scale_factor, cfg)?
      let kr = glimmer.rms_core(k3, cfg.rms_norm_eps, dev)?
      acc_qs = tensor.add(acc_qs, tensor.reshape(qs, [n, q_dim])?)?
      acc_ks = tensor.add(acc_ks, tensor.reshape(kr, [n, kv_heads * dim])?)?
    }
    let t1 = time.now()
    tensor.eval(acc_qs)?
    tensor.eval(acc_ks)?
    let t2 = time.now()
    emit(f"elem.n{n}.qk_norm_scale.build_ms", t1 - t0)?
    emit(f"elem.n{n}.qk_norm_scale.eval_ms", t2 - t1)?

    # 3. sigmoid + mul (attention gate) on [n, q_dim] per layer
    let t3 = time.now()
    var acc_g = acc_q
    for li in range(cfg.num_hidden_layers) {
      let sig = tensor.sigmoid(zero_q)?
      acc_g = tensor.add(acc_g, tensor.mul(qd_t, sig)?)?
    }
    let t4 = time.now()
    tensor.eval(acc_g)?
    let t5 = time.now()
    emit(f"elem.n{n}.gate_sigmoid_mul.build_ms", t4 - t3)?
    emit(f"elem.n{n}.gate_sigmoid_mul.eval_ms", t5 - t4)?

    # 4. swiglu: sigmoid + 2 mul on [n, inter] per layer
    let t6 = time.now()
    var acc_s = acc_i
    for li in range(cfg.num_hidden_layers) {
      let sg = tensor.sigmoid(inter_t)?
      let silu = tensor.mul(inter_t, sg)?
      let sw = tensor.mul(silu, inter_t)?
      acc_s = tensor.add(acc_s, sw)?
    }
    let t7 = time.now()
    tensor.eval(acc_s)?
    let t8 = time.now()
    emit(f"elem.n{n}.swiglu.build_ms", t7 - t6)?
    emit(f"elem.n{n}.swiglu.eval_ms", t8 - t7)?

    # 5. prepare_mlp_input chain (three inputs: hidden, attn, plus weights/ones)
    let t9 = time.now()
    var hid = emb
    var att = emb
    for li in range(cfg.num_hidden_layers) {
      let prep = tensor.prepare_mlp_input(hid, att, post_w, pre_w, ones, cfg.post_norm_eps,
                                          cfg.rms_norm_eps)?
      hid = prep.get(0)?
      att = prep.get(1)?
    }
    let t10 = time.now()
    tensor.eval(hid)?
    tensor.eval(att)?
    let t11 = time.now()
    emit(f"elem.n{n}.prepare_mlp.build_ms", t10 - t9)?
    emit(f"elem.n{n}.prepare_mlp.eval_ms", t11 - t10)?

    # 6. finish_mlp chain
    let t12 = time.now()
    var h2 = emb
    for li in range(cfg.num_hidden_layers) {
      h2 = tensor.finish_mlp(h2, h2, ff_w, ones, cfg.post_norm_eps)?
    }
    let t13 = time.now()
    tensor.eval(h2)?
    let t14 = time.now()
    emit(f"elem.n{n}.finish_mlp.build_ms", t13 - t12)?
    emit(f"elem.n{n}.finish_mlp.eval_ms", t14 - t13)?

    # 7. final norm + softcap on [n, vocab] (lm_head itself is in the main probe)
    let t15 = time.now()
    let fn = glimmer.weighted_norm(h2, final_w, cfg.rms_norm_eps, dev)?
    let logits_raw = tensor.zeros([n, cfg.vocab_size], cfg.dtype, dev)?
    let scaled = tensor.scale(logits_raw, cfg.output_multiplier)?
    let cap = glimmer.act_cast(tensor.from_f32([1], [cfg.final_logit_softcapping], dev)?, cfg.dtype)?
    let cap_b = tensor.broadcast_to(cap, tensor.shape(scaled)?)?
    let reduced = tensor.div(scaled, cap_b)?
    let capped = tensor.tanh(reduced)?
    let logits = tensor.scale(capped, cfg.final_logit_softcapping)?
    let t16 = time.now()
    tensor.eval(logits)?
    let t17 = time.now()
    emit(f"elem.n{n}.softcap.build_ms", t16 - t15)?
    emit(f"elem.n{n}.softcap.eval_ms", t17 - t16)?
    tensor.eval(fn)?
    tensor.eval(rms0)?
    let _qb = quant.bits
  }
  Ok(())
}
