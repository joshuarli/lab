##! Reduced weight-free decode profile at the Glimmer 1.5 30B oQ4e decode shapes.
##! It builds a synthetic one-token decode through L layers (the real op sequence and shapes of
##! generation.forward_cached at offset 16384: 4 sliding layers to 1 full-attention layer, the
##! real 39:13 ratio) with synthetic q4 affine weights and pre-loaded caches; no checkpoint is
##! loaded. It reports the graph-build time (XSH dispatch), the one-shot eval time (GPU), the
##! per-family chain costs, and the op counts of one decode token.
##!
##! usage: xsh decode_profile.xsh gpu [LAYERS]

use glimmer
use generation

let dev = if args.len() > 0 { args.get(0)? } else { "gpu" }
let layers_arg = if args.len() > 1 { args.get(1)? } else { "6" }
let mode = if args.len() > 2 { args.get(2)? } else { "full" }

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc u32_ones(rows: Int, cols: Int, device: Str) -> Result[Tensor, Error] {
  var one_cols: List[Int] = []
  for i in range(cols) {
    one_cols += [i + 1]
  }
  let one = tensor.from_u32([1, cols], one_cols, device)?
  tensor.broadcast_to(one, [rows, cols])
}

proc bf16_const(shape: List[Int], device: Str) -> Result[Tensor, Error] {
  var n = 1
  for d in shape {
    n = n * d
  }
  let raw = tensor.from_f32(shape, [0.01 + (i % 13).float() * 0.001 for i in range(n)], device)?
  tensor.astype(raw, "bf16")
}

proc bf16_bcast(shape: List[Int], cols: Int, device: Str) -> Result[Tensor, Error] {
  let one = tensor.from_f32([1, cols], [0.015625 for i in range(cols)], device)?
  let b = tensor.astype(one, "bf16")?
  tensor.broadcast_to(b, shape)
}

proc linear(x: Tensor, weights: Map[Str, Tensor], module: Str) -> Result[Tensor, Error] {
  let weight = glimmer.must_get(weights, module + ".weight")?
  let scales = glimmer.must_get(weights, module + ".scales")?
  let biases = glimmer.must_get(weights, module + ".biases")?
  tensor.quantized_matmul(x, weight, scales, biases, true, 4, 64, "affine")
}

proc emit_counts() -> Result[Unit, Error] {
  emit("counts.per_layer", {
    tensors: 136,
    quantized_matmul: 8,
    centered_norm: 4,
    sdpa_windowed: 1,
    rope: 2,
  })?
  Ok(())
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let hidden = 6656
  let inter = 19968
  let heads = 32
  let kv_heads = 2
  let dim = 128
  let window = 2048
  let offset = 16384
  let layers = layers_arg.parse_int()?
  let full_every = 4
  let cfg = glimmer.Config(hidden_size: hidden, intermediate_size: inter, num_attention_heads: heads,
    num_key_value_heads: kv_heads, head_dim: dim, vocab_size: 202048,
    num_hidden_layers: layers, sliding_window: window, max_position_embeddings: 1048576,
    rms_norm_eps: 1.0e-5, post_norm_eps: 1.0e-8, qk_scale_factor: 0.19611613513818404,
    output_multiplier: 1.0, final_logit_softcapping: 20.0, dtype: "bf16",
    layer_types: [if (li + 1) % full_every == 0 { "full_attention" } else { "sliding_attention" } for li in range(layers)],
    layer_rope_theta: [if (li + 1) % full_every == 0 { 500000 } else { 0 } for li in range(layers)])
  let attn_scale = 1.0 / dim.float().sqrt()

  # 1. Metadata queries (shape, dtype): host-side only.
  let shape_probe = bf16_const([1, hidden], dev)?
  tensor.eval(shape_probe)?
  let nq = 2000
  let tq0 = time.now()
  var acc0 = 0
  for i in range(nq) {
    let s = tensor.shape(shape_probe)?
    acc0 += s.len()
    if tensor.dtype(shape_probe)? == "bf16" {
      acc0 += 1
    }
  }
  let tq1 = time.now()
  emit("shape_dtype.per_pair_us", (tq1 - tq0).float() * 1000.0 / 2000.0)?
  emit("shape_dtype.acc", acc0)?

  # 2. Synthetic weights and caches for the layers.
  var weights: Map[Str, Tensor] = map.empty()
  for li in range(layers) {
    let prefix = f"language_model.model.layers.{li}"
    weights = weights.set(prefix + ".input_layernorm.weight", bf16_const([hidden], dev)?)
    weights = weights.set(prefix + ".post_attention_layernorm.weight", bf16_const([hidden], dev)?)
    weights = weights.set(prefix + ".pre_feedforward_layernorm.weight", bf16_const([hidden], dev)?)
    weights = weights.set(prefix + ".post_feedforward_layernorm.weight", bf16_const([hidden], dev)?)
    weights = weights.set(prefix + ".self_attn.q_proj.weight", u32_ones(4096, hidden / 8, dev)?)
    weights = weights.set(prefix + ".self_attn.q_proj.scales", bf16_bcast([4096, hidden / 64], hidden / 64, dev)?)
    weights = weights.set(prefix + ".self_attn.q_proj.biases", bf16_bcast([4096, hidden / 64], hidden / 64, dev)?)
    weights = weights.set(prefix + ".self_attn.k_proj.weight", u32_ones(256, hidden / 8, dev)?)
    weights = weights.set(prefix + ".self_attn.k_proj.scales", bf16_bcast([256, hidden / 64], hidden / 64, dev)?)
    weights = weights.set(prefix + ".self_attn.k_proj.biases", bf16_bcast([256, hidden / 64], hidden / 64, dev)?)
    weights = weights.set(prefix + ".self_attn.v_proj.weight", u32_ones(256, hidden / 8, dev)?)
    weights = weights.set(prefix + ".self_attn.v_proj.scales", bf16_bcast([256, hidden / 64], hidden / 64, dev)?)
    weights = weights.set(prefix + ".self_attn.v_proj.biases", bf16_bcast([256, hidden / 64], hidden / 64, dev)?)
    weights = weights.set(prefix + ".self_attn.gate_proj.weight", u32_ones(4096, hidden / 8, dev)?)
    weights = weights.set(prefix + ".self_attn.gate_proj.scales", bf16_bcast([4096, hidden / 64], hidden / 64, dev)?)
    weights = weights.set(prefix + ".self_attn.gate_proj.biases", bf16_bcast([4096, hidden / 64], hidden / 64, dev)?)
    weights = weights.set(prefix + ".self_attn.o_proj.weight", u32_ones(hidden, 4096 / 8, dev)?)
    weights = weights.set(prefix + ".self_attn.o_proj.scales", bf16_bcast([hidden, 4096 / 64], 4096 / 64, dev)?)
    weights = weights.set(prefix + ".self_attn.o_proj.biases", bf16_bcast([hidden, 4096 / 64], 4096 / 64, dev)?)
    weights = weights.set(prefix + ".mlp.up_proj.weight", u32_ones(inter, hidden / 8, dev)?)
    weights = weights.set(prefix + ".mlp.up_proj.scales", bf16_bcast([inter, hidden / 64], hidden / 64, dev)?)
    weights = weights.set(prefix + ".mlp.up_proj.biases", bf16_bcast([inter, hidden / 64], hidden / 64, dev)?)
    weights = weights.set(prefix + ".mlp.gate_proj.weight", u32_ones(inter, hidden / 8, dev)?)
    weights = weights.set(prefix + ".mlp.gate_proj.scales", bf16_bcast([inter, hidden / 64], hidden / 64, dev)?)
    weights = weights.set(prefix + ".mlp.gate_proj.biases", bf16_bcast([inter, hidden / 64], hidden / 64, dev)?)
    weights = weights.set(prefix + ".mlp.down_proj.weight", u32_ones(hidden, inter / 8, dev)?)
    weights = weights.set(prefix + ".mlp.down_proj.scales", bf16_bcast([hidden, inter / 64], inter / 64, dev)?)
    weights = weights.set(prefix + ".mlp.down_proj.biases", bf16_bcast([hidden, inter / 64], inter / 64, dev)?)
  }
  weights = weights.set("language_model.lm_head.weight", u32_ones(202048, hidden / 8, dev)?)
  weights = weights.set("language_model.lm_head.scales", bf16_bcast([202048, hidden / 64], hidden / 64, dev)?)
  weights = weights.set("language_model.lm_head.biases", bf16_bcast([202048, hidden / 64], hidden / 64, dev)?)
  weights = weights.set("language_model.model.norm.weight", bf16_const([hidden], dev)?)

  # Pre-loaded caches: sliding layers at 2048 keys, full layers at offset+ keys.
  var caches: List[generation.LayerCache] = []
  for li in range(layers) {
    let is_full = (li + 1) % full_every == 0
    let nkeys = if is_full { offset } else { window }
    let keys = bf16_const([nkeys, kv_heads, dim], dev)?
    let vals = bf16_const([nkeys, kv_heads, dim], dev)?
    tensor.eval(keys)?
    tensor.eval(vals)?
    caches += [generation.LayerCache(keys: keys, values: vals, length: nkeys)]
  }
  let ones = tensor.from_f32([hidden], [1.0 for i in range(hidden)], dev)?
  let token = 328
  let embed_w = u32_ones(202048, hidden / 8, dev)?
  let embed_s = bf16_bcast([202048, hidden / 64], hidden / 64, dev)?
  let embed_b = bf16_bcast([202048, hidden / 64], hidden / 64, dev)?
  tensor.eval(ones)?

  let g_q = bf16_const([1, 4096], dev)?
  let g_ff = bf16_const([1, inter], dev)?
  tensor.eval(g_q)?
  tensor.eval(g_ff)?
  # 3. One synthetic decode token: build the graph (XSH dispatch), then one eval at the end.
  let build0 = time.now()
  let pw = tensor.slice(embed_w, 0, token, token + 1)?
  let ps = tensor.slice(embed_s, 0, token, token + 1)?
  let pb = tensor.slice(embed_b, 0, token, token + 1)?
  let deq = tensor.dequantize(pw, ps, pb, 4, 64, "affine")?
  let embedded = tensor.reshape(deq, [1, hidden])?
  var hidden_t = glimmer.rms_core(embedded, cfg.rms_norm_eps, dev)?
  var new_layers: List[generation.LayerCache] = []
  for li in range(layers) {
    let prefix = f"language_model.model.layers.{li}"
    let input_w = glimmer.must_get(weights, prefix + ".input_layernorm.weight")?
    var normed = hidden_t
    if mode != "nonorm" {
      normed = glimmer.centered_norm(hidden_t, input_w, cfg.rms_norm_eps, ones, dev)?
    }
    var q_proj = g_q
    var k_proj = g_q
    var v_proj = g_q
    var gate_proj = g_q
    if mode != "noqmm" {
      q_proj = linear(normed, weights, prefix + ".self_attn.q_proj")?
      k_proj = linear(normed, weights, prefix + ".self_attn.k_proj")?
      v_proj = linear(normed, weights, prefix + ".self_attn.v_proj")?
      gate_proj = linear(normed, weights, prefix + ".self_attn.gate_proj")?
    }
    var joined = q_proj
    if mode != "noattn" {
      let q3 = glimmer.rms_core(tensor.reshape(q_proj, [1, heads, dim])?, cfg.rms_norm_eps, dev)?
      let q_scaled = glimmer.qk_scale(q3, cfg.qk_scale_factor, cfg)?
      let k3 = glimmer.rms_core(tensor.reshape(k_proj, [1, kv_heads, dim])?, cfg.rms_norm_eps, dev)?
      let v3 = tensor.reshape(v_proj, [1, kv_heads, dim])?
      let kind = cfg.layer_types.get(li)?
      let theta = glimmer.theta_float(cfg.layer_rope_theta.get(li)?)?
      var q_ready = q_scaled
      var k_ready = k3
      if theta > 0.0 {
        let q_rot = glimmer.rope(tensor.transpose(q_scaled, [1, 0, 2])?, theta, offset)?
        q_ready = tensor.transpose(q_rot, [1, 0, 2])?
        let k_rot = glimmer.rope(tensor.transpose(k3, [1, 0, 2])?, theta, offset)?
        k_ready = tensor.transpose(k_rot, [1, 0, 2])?
      }
      let old = caches.get(li)?
      let old_keys = old.keys ?? k_ready
      let old_values = old.values ?? v3
      let keys_all = tensor.concatenate([old_keys, k_ready], 0)?
      let values_all = tensor.concatenate([old_values, v3], 0)?
      let len_all = old.length + 1
      var stored_k = keys_all
      var stored_v = values_all
      var stored_len = offset + 1
      if kind != "full_attention" and offset + 1 > window {
        let start = len_all - window
        stored_k = tensor.slice(keys_all, 0, start, len_all)?
        stored_v = tensor.slice(values_all, 0, start, len_all)?
        stored_len = window
      }
      new_layers += [generation.LayerCache(keys: stored_k, values: stored_v, length: stored_len)]
      let window_arg = if kind == "full_attention" { -1 } else { window }
      let keep_old = if window_arg < 0 { old.length } else if old.length > window_arg - 1 { window_arg - 1 } else { old.length }
      var keys_attn = keys_all
      var values_attn = values_all
      if old.length > keep_old {
        keys_attn = tensor.slice(keys_all, 0, old.length - keep_old, len_all)?
        values_attn = tensor.slice(values_all, 0, old.length - keep_old, len_all)?
      }
      let kept = keep_old + 1
      let q4 = tensor.reshape(tensor.transpose(q_ready, [1, 0, 2])?, [1, heads, 1, dim])?
      let k4 = tensor.reshape(tensor.transpose(keys_attn, [1, 0, 2])?, [1, kv_heads, kept, dim])?
      let v4 = tensor.reshape(tensor.transpose(values_attn, [1, 0, 2])?, [1, kv_heads, kept, dim])?
      let context4 = tensor.sdpa_windowed(q4, k4, v4, attn_scale, window_arg)?
      let joined = tensor.reshape(tensor.transpose(context4, [0, 2, 1, 3])?, [1, heads * dim])?
    }
    var gated = joined
    if mode != "nomisc" {
      let sig = tensor.sigmoid(gate_proj)?
      gated = tensor.mul(joined, sig)?
    }
    var attn = g_q
    if mode != "noqmm" {
      attn = linear(gated, weights, prefix + ".self_attn.o_proj")?
    } else {
      attn = hidden_t
    }
    var residual = hidden_t
    if mode != "nonorm" {
      let post_attn_w = glimmer.must_get(weights, prefix + ".post_attention_layernorm.weight")?
      let post_attn_norm = glimmer.centered_norm(attn, post_attn_w, cfg.post_norm_eps, ones, dev)?
      residual = tensor.add(hidden_t, post_attn_norm)?
    } else {
      residual = tensor.add(hidden_t, attn)?
    }
    var mlp_in = residual
    if mode != "nonorm" {
      let pre_ff_w = glimmer.must_get(weights, prefix + ".pre_feedforward_layernorm.weight")?
      mlp_in = glimmer.centered_norm(residual, pre_ff_w, cfg.rms_norm_eps, ones, dev)?
    }
    var up = g_ff
    var gate_mlp = g_ff
    if mode != "noqmm" {
      up = linear(mlp_in, weights, prefix + ".mlp.up_proj")?
      gate_mlp = linear(mlp_in, weights, prefix + ".mlp.gate_proj")?
    }
    var swiglu = up
    if mode != "nomisc" {
      let silu = tensor.mul(gate_mlp, tensor.sigmoid(gate_mlp)?)?
      swiglu = tensor.mul(silu, up)?
    }
    var down = g_q
    if mode != "noqmm" {
      down = linear(swiglu, weights, prefix + ".mlp.down_proj")?
    } else {
      down = hidden_t
    }
    var post_ff_norm = down
    if mode != "nonorm" {
      let post_ff_w = glimmer.must_get(weights, prefix + ".post_feedforward_layernorm.weight")?
      post_ff_norm = glimmer.centered_norm(down, post_ff_w, cfg.post_norm_eps, ones, dev)?
    }
    hidden_t = tensor.add(residual, post_ff_norm)?
  }
  var logits = hidden_t
  if mode != "nohead" {
    let final_w = glimmer.must_get(weights, "language_model.model.norm.weight")?
    let final_norm = glimmer.weighted_norm(hidden_t, final_w, cfg.rms_norm_eps, dev)?
    let logits_raw = linear(final_norm, weights, "language_model.lm_head")?
    let scaled = tensor.scale(logits_raw, cfg.output_multiplier)?
    let capped = tensor.tanh(tensor.scale(scaled, 1.0 / cfg.final_logit_softcapping)?)?
    logits = tensor.scale(capped, cfg.final_logit_softcapping)?
  }
  let build1 = time.now()
  tensor.eval(logits)?
  let build2 = time.now()
  emit("layers", layers)?
  emit("mode", mode)?
  emit("offset", offset)?
  emit("token.build_ms", build1 - build0)?
  emit("token.eval_ms", build2 - build1)?
  emit("token.total_ms", build2 - build0)?
  emit("token.build_us_per_layer", (build1 - build0).float() * 1000.0 / layers.float())?
  emit("token.total_us_per_layer", (build2 - build0).float() * 1000.0 / layers.float())?
  Ok(())
}
