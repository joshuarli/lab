from pathlib import Path
src = Path('xinfer/generation.xsh').read_text()

def rep(old, new):
    global src
    assert src.count(old) >= 1, old[:80]
    src = src.replace(old, new, 1)

rep("""  let n = tokens.len()
  if n == 0 {
    return Err(error.failure("token-empty"))
  }
  if cache.layers.len() != cfg.num_hidden_layers {""",
"""  let _pt0 = time.now()
  var t_lin = 0.0
  var t_qkn = 0.0
  var t_rope = 0.0
  var t_kv = 0.0
  var t_att = 0.0
  var t_post = 0.0
  var t_mlp = 0.0
  var t_emb = 0.0
  let n = tokens.len()
  if n == 0 {
    return Err(error.failure("token-empty"))
  }
  if cache.layers.len() != cfg.num_hidden_layers {""")

rep("""  var new_layers: List[LayerCache] = []
  var full_masks: List[Tensor] = []
  var slide_masks: List[Tensor] = []
  for li in range(cfg.num_hidden_layers) {
    let prefix = f"language_model.model.layers.{li}"
    let input_w = glimmer.must_get(weights, prefix + ".input_layernorm.weight")?
    let normed = glimmer.centered_norm(hidden, input_w, cfg.rms_norm_eps, ones, device)?
    let q_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.q_proj")?
    let k_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.k_proj")?
    let v_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.v_proj")?
    let gate_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.gate_proj")?
""",
"""  var new_layers: List[LayerCache] = []
  var full_masks: List[Tensor] = []
  var slide_masks: List[Tensor] = []
  t_emb = (time.now() - _pt0).float()
  for li in range(cfg.num_hidden_layers) {
    let _ma = time.now()
    let prefix = f"language_model.model.layers.{li}"
    let input_w = glimmer.must_get(weights, prefix + ".input_layernorm.weight")?
    let normed = glimmer.centered_norm(hidden, input_w, cfg.rms_norm_eps, ones, device)?
    let q_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.q_proj")?
    let k_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.k_proj")?
    let v_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.v_proj")?
    let gate_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.gate_proj")?
    let _mb = time.now()
""")

rep("""    let v3 = tensor.reshape(v_proj, [n, kv_heads, dim])?
    let kind = cfg.layer_types.get(li)?
    let theta = glimmer.theta_float(cfg.layer_rope_theta.get(li)?)?
    var q_ready = q_scaled
    var k_ready = k3
    if theta > 0.0 {
      let q_rot = glimmer.rope(tensor.transpose(q_scaled, [1, 0, 2])?, theta, cache.offset)?
      q_ready = tensor.transpose(q_rot, [1, 0, 2])?
      let k_rot = glimmer.rope(tensor.transpose(k3, [1, 0, 2])?, theta, cache.offset)?
      k_ready = tensor.transpose(k_rot, [1, 0, 2])?
    }
    let old = cache.layers.get(li)?
""",
"""    let v3 = tensor.reshape(v_proj, [n, kv_heads, dim])?
    let _mc = time.now()
    let kind = cfg.layer_types.get(li)?
    let theta = glimmer.theta_float(cfg.layer_rope_theta.get(li)?)?
    var q_ready = q_scaled
    var k_ready = k3
    if theta > 0.0 {
      let q_rot = glimmer.rope(tensor.transpose(q_scaled, [1, 0, 2])?, theta, cache.offset)?
      q_ready = tensor.transpose(q_rot, [1, 0, 2])?
      let k_rot = glimmer.rope(tensor.transpose(k3, [1, 0, 2])?, theta, cache.offset)?
      k_ready = tensor.transpose(k_rot, [1, 0, 2])?
    }
    let _md = time.now()
    let old = cache.layers.get(li)?
""")

rep("""    new_layers += [LayerCache(keys: stored_k, values: stored_v, length: stored_len)]
    let joined = if cfg.dtype == "bf16" {""",
"""    new_layers += [LayerCache(keys: stored_k, values: stored_v, length: stored_len)]
    let _me = time.now()
    let joined = if cfg.dtype == "bf16" {""")

rep("""    let sig = tensor.sigmoid(gate_proj)?
    let gated = tensor.mul(joined, sig)?
    let attn = glimmer.linear(gated, weights, quant, prefix + ".self_attn.o_proj")?
    let post_attn_w = glimmer.must_get(weights, prefix + ".post_attention_layernorm.weight")?
    let post_attn_norm = glimmer.centered_norm(attn, post_attn_w, cfg.post_norm_eps, ones, device)?
    let residual = tensor.add(hidden, post_attn_norm)?
    let pre_ff_w = glimmer.must_get(weights, prefix + ".pre_feedforward_layernorm.weight")?
    let mlp_in = glimmer.centered_norm(residual, pre_ff_w, cfg.rms_norm_eps, ones, device)?
""",
"""    let _mf = time.now()
    let sig = tensor.sigmoid(gate_proj)?
    let gated = tensor.mul(joined, sig)?
    let attn = glimmer.linear(gated, weights, quant, prefix + ".self_attn.o_proj")?
    let post_attn_w = glimmer.must_get(weights, prefix + ".post_attention_layernorm.weight")?
    let post_attn_norm = glimmer.centered_norm(attn, post_attn_w, cfg.post_norm_eps, ones, device)?
    let residual = tensor.add(hidden, post_attn_norm)?
    let pre_ff_w = glimmer.must_get(weights, prefix + ".pre_feedforward_layernorm.weight")?
    let mlp_in = glimmer.centered_norm(residual, pre_ff_w, cfg.rms_norm_eps, ones, device)?
    let _mg = time.now()
""")

rep("""    let post_ff_norm = glimmer.centered_norm(down, post_ff_w, cfg.post_norm_eps, ones, device)?
    hidden = tensor.add(residual, post_ff_norm)?
  }
  let final_w = glimmer.must_get(weights, "language_model.model.norm.weight")?
""",
"""    let post_ff_norm = glimmer.centered_norm(down, post_ff_w, cfg.post_norm_eps, ones, device)?
    hidden = tensor.add(residual, post_ff_norm)?
    let _mh = time.now()
    t_lin += (_mb - _ma).float()
    t_qkn += (_mc - _mb).float()
    t_rope += (_md - _mc).float()
    t_kv += (_me - _md).float()
    t_att += (_mf - _me).float()
    t_post += (_mg - _mf).float()
    t_mlp += (_mh - _mg).float()
  }
  let _mhead = time.now()
  let final_w = glimmer.must_get(weights, "language_model.model.norm.weight")?
""")

rep("""  let last32 = glimmer.act_f32(last)?
  let am = tensor.argmax(last32, -1)?
  tensor.eval(am)?
  let argmax = tensor.read_u32(am)?.get(0)?
  tensor.eval(last32)?
  let values = tensor.read_f32(last32)?
  Ok(Chunk(cache: Cache(layers: new_layers, offset: cache.offset + n),
           logits: values, argmax: argmax))""",
"""  let last32 = glimmer.act_f32(last)?
  let _mpre_eval = time.now()
  let t_head = (_mpre_eval - _mhead).float()
  if n == 1 {
    print --flush ("BUILD n=1 total_ms=" + f"{(_mpre_eval - _pt0).float()}" + " emb=" + f"{t_emb}" + " lin=" + f"{t_lin}" + " qkn=" + f"{t_qkn}" + " rope=" + f"{t_rope}" + " kv=" + f"{t_kv}" + " att=" + f"{t_att}" + " post=" + f"{t_post}" + " mlp=" + f"{t_mlp}" + " head=" + f"{t_head}")
  }
  let am = tensor.argmax(last32, -1)?
  tensor.eval(am)?
  let argmax = tensor.read_u32(am)?.get(0)?
  tensor.eval(last32)?
  let values = tensor.read_f32(last32)?
  Ok(Chunk(cache: Cache(layers: new_layers, offset: cache.offset + n),
           logits: values, argmax: argmax))""")

Path('.work/tmp/decprof/generation.xsh').write_text(src)
print("instrumented")
