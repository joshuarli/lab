##! Muse Glimmer 1.5 text-only graph over the generic tensor substrate.

## Pinned text_config fields used by the Graph.
export type Config = {
  hidden_size: Int,
  intermediate_size: Int,
  num_attention_heads: Int,
  num_key_value_heads: Int,
  head_dim: Int,
  vocab_size: Int,
  num_hidden_layers: Int,
  sliding_window: Int,
  max_position_embeddings: Int,
  rms_norm_eps: Float,
  post_norm_eps: Float,
  qk_scale_factor: Float,
  output_multiplier: Float,
  final_logit_softcapping: Float,
  layer_types: List[Str],
  layer_rope_theta: List[Union[Int, Float]],
}

type ConfigFile = {text_config: Config}

## Quantization policy for every affine module.
export type Quant = {bits: Map[Str, Int], group_size: Int, mode: Str}

## Forward result with optional traced activations.
export type Trace = {logits: List[Float], trace: Map[Str, List[Float]]}

type GraphOutput = {logits: Tensor, trace: Map[Str, List[Float]]}

pure canonical_key(key: Str) -> Str {
  if key.starts_with("model.language_model.") {
    return "language_model.model." + key.byte_slice(21)
  }
  if key.starts_with("model.") {
    return key.byte_slice(6)
  }
  if key.starts_with("lm_head.") {
    return "language_model." + key
  }
  key
}

proc must_get(weights: Map[Str, Tensor], key: Str) -> Result[Tensor, Error] {
  match weights.get(key) {
    Err(_) => Err(error.failure(f"weight-missing:{key}")),
    Ok(value) => Ok(value)
  }
}

## Parse and validate the pinned text_config projection.
export proc parse_config(text: Str) -> Result[Config, Error] {
  let raw = match json.decode(text) {
    Err(_) => {
      return Err(error.failure("config-json"))
    },
    Ok(value) => value
  }
  let file = match raw.require(ConfigFile) {
    Err(_) => {
      return Err(error.failure("config-schema"))
    },
    Ok(value) => value
  }
  let cfg = file.text_config
  if cfg.hidden_size <= 0 or cfg.intermediate_size <= 0 or cfg.num_attention_heads <= 0
     or cfg.num_key_value_heads <= 0 or cfg.head_dim <= 0 or cfg.vocab_size <= 0
     or cfg.num_hidden_layers <= 0 or cfg.sliding_window <= 0 or cfg.max_position_embeddings <= 0 {
    return Err(error.failure("config-dimension"))
  }
  if cfg.hidden_size % 64 != 0 or cfg.intermediate_size % 64 != 0 {
    return Err(error.failure("config-group"))
  }
  if cfg.num_attention_heads % cfg.num_key_value_heads != 0 {
    return Err(error.failure("config-heads"))
  }
  if cfg.num_attention_heads * cfg.head_dim % 64 != 0 {
    return Err(error.failure("config-attention-width"))
  }
  if cfg.rms_norm_eps <= 0.0 or cfg.post_norm_eps <= 0.0 {
    return Err(error.failure("config-eps"))
  }
  if cfg.qk_scale_factor <= 0.0 or cfg.output_multiplier <= 0.0 or cfg.final_logit_softcapping <= 0.0 {
    return Err(error.failure("config-scale"))
  }
  if cfg.layer_types.len() != cfg.num_hidden_layers or cfg.layer_rope_theta.len() != cfg.num_hidden_layers {
    return Err(error.failure("config-layer-count"))
  }
  var full_found = false
  for kind in cfg.layer_types {
    if kind == "full_attention" {
      full_found = true
    } else if kind != "sliding_attention" {
      return Err(error.failure("config-layer-type"))
    }
  }
  if !full_found {
    return Err(error.failure("config-full-layer"))
  }
  for theta in cfg.layer_rope_theta {
    let value = match theta {
      i is Int => i.float(),
      f is Float => f
    }
    if value < 0.0 {
      return Err(error.failure("config-theta"))
    }
  }
  Ok(cfg)
}

## Parse the quantization policy for every affine module.
export proc parse_quant(text: Str) -> Result[Quant, Error] {
  let raw = match json.decode(text) {
    Err(_) => {
      return Err(error.failure("quant-json"))
    },
    Ok(value) => value
  }
  let quant = match raw.require(Quant) {
    Err(_) => {
      return Err(error.failure("quant-schema"))
    },
    Ok(value) => value
  }
  if quant.group_size != 64 or quant.mode != "affine" {
    return Err(error.failure("quant-layout"))
  }
  if quant.bits.len() == 0 {
    return Err(error.failure("quant-empty"))
  }
  for module in quant.bits.keys() {
    let bits = quant.bits.get(module)?
    if bits != 4 and bits != 5 and bits != 6 {
      return Err(error.failure("quant-bits"))
    }
  }
  Ok(quant)
}

## Rewrite checkpoint tensor names into canonical graph names.
export proc sanitize(weights: Map[Str, Tensor]) -> Result[Map[Str, Tensor], Error] {
  var out: Map[Str, Tensor] = map.empty()
  for key in weights.keys() {
    if "rotary_emb.inv_freq" in key {
      continue
    }
    let target = canonical_key(key)
    if let Ok(_) = out.get(target) {
      return Err(error.failure(f"weight-duplicate:{target}"))
    }
    out = out.set(target, must_get(weights, key)?)
  }
  Ok(out)
}

proc theta_float(value: Union[Int, Float]) -> Result[Float, Error] {
  match value {
    i is Int => Ok(i.float()),
    f is Float => Ok(f)
  }
}

pure layer_key(index: Int, suffix: Str) -> Str {
  f"language_model.model.layers.{index}.{suffix}"
}

proc check_quant(weights: Map[Str, Tensor], quant: Quant, module: Str, rows: Int, cols: Int,
                 seen: Set[Str]) -> Result[Set[Str], Error] {
  let bits = match quant.bits.get(module) {
    Err(_) => {
      return Err(error.failure(f"weight-bits:{module}"))
    },
    Ok(value) => value
  }
  let weight = must_get(weights, module + ".weight")?
  let scales = must_get(weights, module + ".scales")?
  let biases = must_get(weights, module + ".biases")?
  if tensor.dtype(weight)? != "u32" or tensor.dtype(scales)? != "f32" or tensor.dtype(biases)? != "f32" {
    return Err(error.failure(f"weight-dtype:{module}"))
  }
  if tensor.shape(weight)? != [rows, cols * bits / 32] {
    return Err(error.failure(f"weight-shape:{module}"))
  }
  if tensor.shape(scales)? != [rows, cols / 64] or tensor.shape(biases)? != [rows, cols / 64] {
    return Err(error.failure(f"weight-scale-shape:{module}"))
  }
  var out = seen.add(module + ".weight")
  out = out.add(module + ".scales")
  out = out.add(module + ".biases")
  Ok(out)
}

proc check_norm(weights: Map[Str, Tensor], name: Str, hidden: Int, seen: Set[Str]) -> Result[Set[Str], Error] {
  let weight = must_get(weights, name)?
  if tensor.dtype(weight)? != "f32" {
    return Err(error.failure(f"norm-dtype:{name}"))
  }
  if tensor.shape(weight)? != [hidden] {
    return Err(error.failure(f"norm-shape:{name}"))
  }
  Ok(seen.add(name))
}

## Validate canonical weights against the config and quantization policy.
export proc validate(cfg: Config, quant: Quant, weights: Map[Str, Tensor]) -> Result[Unit, Error] {
  var seen: Set[Str] = set.empty()
  seen = check_quant(weights, quant, "language_model.model.embed_tokens", cfg.vocab_size, cfg.hidden_size, seen)?
  seen = check_quant(weights, quant, "language_model.lm_head", cfg.vocab_size, cfg.hidden_size, seen)?
  for i in range(cfg.num_hidden_layers) {
    let prefix = f"language_model.model.layers.{i}"
    seen = check_quant(weights, quant, prefix + ".self_attn.q_proj", cfg.num_attention_heads * cfg.head_dim, cfg.hidden_size, seen)?
    seen = check_quant(weights, quant, prefix + ".self_attn.k_proj", cfg.num_key_value_heads * cfg.head_dim, cfg.hidden_size, seen)?
    seen = check_quant(weights, quant, prefix + ".self_attn.v_proj", cfg.num_key_value_heads * cfg.head_dim, cfg.hidden_size, seen)?
    seen = check_quant(weights, quant, prefix + ".self_attn.o_proj", cfg.hidden_size, cfg.num_attention_heads * cfg.head_dim, seen)?
    seen = check_quant(weights, quant, prefix + ".self_attn.gate_proj", cfg.num_attention_heads * cfg.head_dim, cfg.hidden_size, seen)?
    seen = check_quant(weights, quant, prefix + ".mlp.gate_proj", cfg.intermediate_size, cfg.hidden_size, seen)?
    seen = check_quant(weights, quant, prefix + ".mlp.up_proj", cfg.intermediate_size, cfg.hidden_size, seen)?
    seen = check_quant(weights, quant, prefix + ".mlp.down_proj", cfg.hidden_size, cfg.intermediate_size, seen)?
    for suffix in ["input_layernorm", "post_attention_layernorm", "pre_feedforward_layernorm", "post_feedforward_layernorm"] {
      seen = check_norm(weights, prefix + "." + suffix + ".weight", cfg.hidden_size, seen)?
    }
  }
  seen = check_norm(weights, "language_model.model.norm.weight", cfg.hidden_size, seen)?
  for key in weights.keys() {
    if !(key in seen) {
      return Err(error.failure(f"weight-extra:{key}"))
    }
  }
  Ok(())
}

pure ones_list(count: Int) -> List[Float] {
  [1.0 for i in range(count)]
}

proc linear(x: Tensor, weights: Map[Str, Tensor], quant: Quant, module: Str) -> Result[Tensor, Error] {
  let bits = match quant.bits.get(module) {
    Err(_) => {
      return Err(error.failure(f"weight-bits:{module}"))
    },
    Ok(value) => value
  }
  let weight = must_get(weights, module + ".weight")?
  let scales = must_get(weights, module + ".scales")?
  let biases = must_get(weights, module + ".biases")?
  tensor.quantized_matmul(x, weight, scales, biases, true, bits, quant.group_size, quant.mode)
}

proc rms_core(x: Tensor, eps: Float, device: Str) -> Result[Tensor, Error] {
  let shape = tensor.shape(x)?
  let rank = shape.len()
  let last = shape.get(rank - 1)?
  let sq = tensor.mul(x, x)?
  let summed = tensor.sum(sq, -1)?
  let mean = tensor.scale(summed, 1.0 / last.float())?
  var prefix: List[Int] = []
  for j in range(rank - 1) {
    prefix += [shape.get(j)?]
  }
  let eps_t = tensor.from_f32([1], [eps], device)?
  let eps_b = tensor.broadcast_to(eps_t, prefix)?
  let var_eps = tensor.add(mean, eps_b)?
  let inv = tensor.rsqrt(var_eps)?
  var inv_shape: List[Int] = []
  for j in range(rank - 1) {
    inv_shape += [shape.get(j)?]
  }
  inv_shape += [1]
  let inv_r = tensor.reshape(inv, inv_shape)?
  let inv_b = tensor.broadcast_to(inv_r, shape)?
  tensor.mul(x, inv_b)
}

proc centered_norm(x: Tensor, weight: Tensor, eps: Float, ones: Tensor, device: Str) -> Result[Tensor, Error] {
  let base = rms_core(x, eps, device)?
  let scale = tensor.add(weight, ones)?
  let shape = tensor.shape(x)?
  let rank = shape.len()
  let last = shape.get(rank - 1)?
  var w_shape: List[Int] = []
  for j in range(rank - 1) {
    w_shape += [1]
  }
  w_shape += [last]
  let w_r = tensor.reshape(scale, w_shape)?
  let w_b = tensor.broadcast_to(w_r, shape)?
  tensor.mul(base, w_b)
}

proc weighted_norm(x: Tensor, weight: Tensor, eps: Float, device: Str) -> Result[Tensor, Error] {
  let base = rms_core(x, eps, device)?
  let shape = tensor.shape(x)?
  let rank = shape.len()
  let last = shape.get(rank - 1)?
  var w_shape: List[Int] = []
  for j in range(rank - 1) {
    w_shape += [1]
  }
  w_shape += [last]
  let w_r = tensor.reshape(weight, w_shape)?
  let w_b = tensor.broadcast_to(w_r, shape)?
  tensor.mul(base, w_b)
}

proc rope(x: Tensor, theta: Float, device: Str) -> Result[Tensor, Error] {
  let shape = tensor.shape(x)?
  let seq = shape.get(0)?
  let heads_dim = shape.get(1)?
  let dim = shape.get(2)?
  let half = dim / 2
  let log_theta = theta.ln()
  var cos_values: List[Float] = []
  var sin_values: List[Float] = []
  for pos in range(seq) {
    for i in range(half) {
      let freq = (log_theta * (-2.0 * i.float() / dim.float())).exp()
      let angle = pos.float() * freq
      cos_values += [angle.cos()]
      sin_values += [angle.sin()]
    }
  }
  let cos = tensor.from_f32([seq, 1, half], cos_values, device)?
  let sin = tensor.from_f32([seq, 1, half], sin_values, device)?
  let cos_b = tensor.broadcast_to(cos, [seq, heads_dim, half])?
  let sin_b = tensor.broadcast_to(sin, [seq, heads_dim, half])?
  let x1 = tensor.slice(x, 2, 0, half)?
  let x2 = tensor.slice(x, 2, half, dim)?
  let r1 = tensor.sub(tensor.mul(x1, cos_b)?, tensor.mul(x2, sin_b)?)?
  let r2 = tensor.add(tensor.mul(x2, cos_b)?, tensor.mul(x1, sin_b)?)?
  tensor.concatenate([r1, r2], 2)
}

proc attention_mask(seq: Int, window: Int, full: Bool, device: Str) -> Result[Tensor, Error] {
  var values: List[Float] = []
  for t in range(seq) {
    let start = if full or window == 0 or window >= t + 1 { 0 } else { t + 1 - window }
    for s in range(seq) {
      if s >= start and s <= t {
        values += [0.0]
      } else {
        values += [-1.0e30]
      }
    }
  }
  tensor.from_f32([seq, seq], values, device)
}

proc record(trace: Map[Str, List[Float]], name: Str, value: Tensor) -> Result[Map[Str, List[Float]], Error] {
  tensor.eval(value)?
  let values = tensor.read_f32(value)?
  Ok(trace.set(name, values))
}

proc graph(cfg: Config, quant: Quant, weights: Map[Str, Tensor], tokens: List[Int], device: Str,
           trace: Bool) -> Result[GraphOutput, Error] {
  var tr: Map[Str, List[Float]] = map.empty()
  let seq = tokens.len()
  if seq == 0 {
    return Err(error.failure("token-empty"))
  }
  let hidden_size = cfg.hidden_size
  let heads = cfg.num_attention_heads
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let embed_module = "language_model.model.embed_tokens"
  let embed_bits = match quant.bits.get(embed_module) {
    Err(_) => {
      return Err(error.failure("weight-bits:embed"))
    },
    Ok(value) => value
  }
  let embed_weight = must_get(weights, embed_module + ".weight")?
  let embed_scales = must_get(weights, embed_module + ".scales")?
  let embed_biases = must_get(weights, embed_module + ".biases")?
  var rows: List[Tensor] = []
  for token in tokens {
    if token < 0 or token >= cfg.vocab_size {
      return Err(error.failure("token-range"))
    }
    let pw = tensor.slice(embed_weight, 0, token, token + 1)?
    let ps = tensor.slice(embed_scales, 0, token, token + 1)?
    let pb = tensor.slice(embed_biases, 0, token, token + 1)?
    let deq = tensor.dequantize(pw, ps, pb, embed_bits, quant.group_size, quant.mode)?
    rows += [tensor.reshape(deq, [1, hidden_size])?]
  }
  let embedded = tensor.concatenate(rows, 0)?
  var hidden = rms_core(embedded, cfg.rms_norm_eps, device)?
  if trace {
    tr = record(tr, "embedding", hidden)?
  }
  let ones = tensor.from_f32([hidden_size], ones_list(hidden_size), device)?
  let mask_full = attention_mask(seq, cfg.sliding_window, true, device)?
  let mask_sliding = attention_mask(seq, cfg.sliding_window, false, device)?
  let group = heads / kv_heads
  let attn_scale = 1.0 / dim.float().sqrt()
  for li in range(cfg.num_hidden_layers) {
    let prefix = f"language_model.model.layers.{li}"
    let input_w = must_get(weights, prefix + ".input_layernorm.weight")?
    let normed = centered_norm(hidden, input_w, cfg.rms_norm_eps, ones, device)?
    if trace {
      tr = record(tr, f"layer{li}.normed", normed)?
    }
    let q_proj = linear(normed, weights, quant, prefix + ".self_attn.q_proj")?
    let k_proj = linear(normed, weights, quant, prefix + ".self_attn.k_proj")?
    let v_proj = linear(normed, weights, quant, prefix + ".self_attn.v_proj")?
    let gate_proj = linear(normed, weights, quant, prefix + ".self_attn.gate_proj")?
    if trace {
      tr = record(tr, f"layer{li}.gate", gate_proj)?
    }
    let q3 = rms_core(tensor.reshape(q_proj, [seq, heads, dim])?, cfg.rms_norm_eps, device)?
    let q_scaled = tensor.scale(q3, cfg.qk_scale_factor)?
    let k3 = rms_core(tensor.reshape(k_proj, [seq, kv_heads, dim])?, cfg.rms_norm_eps, device)?
    let v3 = tensor.reshape(v_proj, [seq, kv_heads, dim])?
    let kind = cfg.layer_types.get(li)?
    let theta = theta_float(cfg.layer_rope_theta.get(li)?)?
    var q_ready = q_scaled
    var k_ready = k3
    if theta > 0.0 {
      q_ready = rope(q_scaled, theta, device)?
      k_ready = rope(k3, theta, device)?
    }
    let q_h = tensor.transpose(q_ready, [1, 0, 2])?
    let k_h = tensor.transpose(k_ready, [1, 0, 2])?
    let v_h = tensor.transpose(v3, [1, 0, 2])?
    if trace {
      tr = record(tr, f"layer{li}.q", q_h)?
      tr = record(tr, f"layer{li}.k", k_h)?
      tr = record(tr, f"layer{li}.v", v_h)?
    }
    let k_rep = if group > 1 { tensor.repeat(k_h, 0, group)? } else { k_h }
    let v_rep = if group > 1 { tensor.repeat(v_h, 0, group)? } else { v_h }
    let k_t = tensor.transpose(k_rep, [0, 2, 1])?
    let scores_raw = tensor.matmul(q_h, k_t)?
    let scores_scaled = tensor.scale(scores_raw, attn_scale)?
    let mask = if kind == "full_attention" { mask_full } else { mask_sliding }
    let mask_3 = tensor.broadcast_to(tensor.reshape(mask, [1, seq, seq])?, [heads, seq, seq])?
    let scores = tensor.add(scores_scaled, mask_3)?
    let maximum = tensor.max(scores, -1)?
    let max_3 = tensor.broadcast_to(tensor.reshape(maximum, [heads, seq, 1])?, [heads, seq, seq])?
    let shifted = tensor.sub(scores, max_3)?
    let exps = tensor.exp(shifted)?
    let denom = tensor.sum(exps, -1)?
    let denom_3 = tensor.broadcast_to(tensor.reshape(denom, [heads, seq, 1])?, [heads, seq, seq])?
    let probs = tensor.div(exps, denom_3)?
    let context = tensor.matmul(probs, v_rep)?
    let context_t = tensor.transpose(context, [1, 0, 2])?
    let joined = tensor.reshape(context_t, [seq, heads * dim])?
    let sig = tensor.sigmoid(gate_proj)?
    let gated = tensor.mul(joined, sig)?
    let attn = linear(gated, weights, quant, prefix + ".self_attn.o_proj")?
    if trace {
      tr = record(tr, f"layer{li}.attn", attn)?
    }
    let post_attn_w = must_get(weights, prefix + ".post_attention_layernorm.weight")?
    let post_attn_norm = centered_norm(attn, post_attn_w, cfg.post_norm_eps, ones, device)?
    let residual = tensor.add(hidden, post_attn_norm)?
    if trace {
      tr = record(tr, f"layer{li}.post_attn", residual)?
    }
    let pre_ff_w = must_get(weights, prefix + ".pre_feedforward_layernorm.weight")?
    let mlp_in = centered_norm(residual, pre_ff_w, cfg.rms_norm_eps, ones, device)?
    let up = linear(mlp_in, weights, quant, prefix + ".mlp.up_proj")?
    let gate_mlp = linear(mlp_in, weights, quant, prefix + ".mlp.gate_proj")?
    let silu = tensor.mul(gate_mlp, tensor.sigmoid(gate_mlp)?)?
    let swiglu = tensor.mul(silu, up)?
    if trace {
      tr = record(tr, f"layer{li}.swiglu", swiglu)?
    }
    let down = linear(swiglu, weights, quant, prefix + ".mlp.down_proj")?
    if trace {
      tr = record(tr, f"layer{li}.mlp", down)?
    }
    let post_ff_w = must_get(weights, prefix + ".post_feedforward_layernorm.weight")?
    let post_ff_norm = centered_norm(down, post_ff_w, cfg.post_norm_eps, ones, device)?
    hidden = tensor.add(residual, post_ff_norm)?
    if trace {
      tr = record(tr, f"layer{li}.out", hidden)?
    }
  }
  let final_w = must_get(weights, "language_model.model.norm.weight")?
  let final_norm = weighted_norm(hidden, final_w, cfg.rms_norm_eps, device)?
  if trace {
    tr = record(tr, "final_norm", final_norm)?
  }
  let logits_raw = linear(final_norm, weights, quant, "language_model.lm_head")?
  let scaled = tensor.scale(logits_raw, cfg.output_multiplier)?
  let reduced = tensor.scale(scaled, 1.0 / cfg.final_logit_softcapping)?
  let capped = tensor.tanh(reduced)?
  let logits = tensor.scale(capped, cfg.final_logit_softcapping)?
  if trace {
    tr = record(tr, "logits", logits)?
  }
  Ok(GraphOutput(logits: logits, trace: tr))
}

## Run the graph and return the lazy logits tensor for every token.
export proc forward(cfg: Config, quant: Quant, weights: Map[Str, Tensor], tokens: List[Int],
                    device: Str) -> Result[Tensor, Error] {
  let out = graph(cfg, quant, weights, tokens, device, false)?
  Ok(out.logits)
}

## Run the graph and return read-back logits and traced activations.
export proc forward_trace(cfg: Config, quant: Quant, weights: Map[Str, Tensor], tokens: List[Int],
                          device: Str) -> Result[Trace, Error] {
  let out = graph(cfg, quant, weights, tokens, device, true)?
  tensor.eval(out.logits)?
  let logits = tensor.read_f32(out.logits)?
  Ok(Trace(logits: logits, trace: out.trace))
}
