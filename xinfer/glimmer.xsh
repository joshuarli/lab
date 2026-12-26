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
  dtype: Str,
}

type RopeParameters = {rope_theta: Float?}

type RawConfig = {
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
  layer_types: List[Str]?,
  layer_rope_theta: List[Union[Int, Float]]?,
  rope_parameters: RopeParameters?,
}

type ConfigFile = {text_config: RawConfig, dtype: Str?}

## One module override from the pinned quantization object.
export type QuantOverride = {bits: Int, group_size: Int, mode: Str}

## Quantization policy for every affine module, matching the pinned metadata object.
export type Quant = {bits: Int, group_size: Int, mode: Str, overrides: Map[Str, QuantOverride]}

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

## Fetch one canonical weight or fail with `weight-missing:<key>`.
export proc must_get(weights: Map[Str, Tensor], key: Str) -> Result[Tensor, Error] {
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
  var default_theta = 500000.0
  if cfg.rope_parameters != null {
    let parameters = cfg.rope_parameters
    let candidate = parameters.rope_theta ?? 500000.0
    default_theta = candidate
  }
  if default_theta < 0.0 {
    return Err(error.failure("config-theta"))
  }
  var layer_types: List[Str] = []
  if cfg.layer_types != null {
    layer_types = cfg.layer_types
  } else {
    for index in range(cfg.num_hidden_layers) {
      if (cfg.num_hidden_layers - 1 - index) % 4 == 0 {
        layer_types += ["full_attention"]
      } else {
        layer_types += ["sliding_attention"]
      }
    }
  }
  if layer_types.len() != cfg.num_hidden_layers {
    return Err(error.failure("config-layer-count"))
  }
  var full_found = false
  for kind in layer_types {
    if kind == "full_attention" {
      full_found = true
    } else if kind != "sliding_attention" {
      return Err(error.failure("config-layer-type"))
    }
  }
  if !full_found {
    return Err(error.failure("config-full-layer"))
  }
  var layer_theta: List[Union[Int, Float]] = []
  if cfg.layer_rope_theta != null {
    let items = cfg.layer_rope_theta
    if items.len() != cfg.num_hidden_layers {
      return Err(error.failure("config-layer-count"))
    }
    for value in items {
      let theta = match value {
        i is Int => i.float(),
        f is Float => f
      }
      if theta < 0.0 {
        return Err(error.failure("config-theta"))
      }
    }
    layer_theta = items
  } else {
    for kind in layer_types {
      if kind == "full_attention" {
        layer_theta += [0]
      } else {
        layer_theta += [default_theta]
      }
    }
  }
  var dtype = "f32"
  if let declared = file.dtype {
    if declared == "bfloat16" or declared == "bf16" {
      dtype = "bf16"
    } else if declared != "float32" and declared != "f32" {
      return Err(error.failure("config-dtype"))
    }
  }
  Ok(Config(hidden_size: cfg.hidden_size, intermediate_size: cfg.intermediate_size,
            num_attention_heads: cfg.num_attention_heads, num_key_value_heads: cfg.num_key_value_heads,
            head_dim: cfg.head_dim, vocab_size: cfg.vocab_size, num_hidden_layers: cfg.num_hidden_layers,
            sliding_window: cfg.sliding_window, max_position_embeddings: cfg.max_position_embeddings,
            rms_norm_eps: cfg.rms_norm_eps, post_norm_eps: cfg.post_norm_eps,
            qk_scale_factor: cfg.qk_scale_factor, output_multiplier: cfg.output_multiplier,
            final_logit_softcapping: cfg.final_logit_softcapping,
            layer_types: layer_types, layer_rope_theta: layer_theta, dtype: dtype))
}

## Parse the quantization policy for every affine module.
export proc parse_quant(text: Str) -> Result[Quant, Error] {
  let raw = match json.decode(text) {
    Err(_) => {
      return Err(error.failure("quant-json"))
    },
    Ok(value) => value
  }
  let source = json.get(raw, ["quantization"], raw)
  let fields = match source.require(Map[Str, Any]) {
    Err(_) => {
      return Err(error.failure("quant-schema"))
    },
    Ok(value) => value
  }
  let bits = match fields.get("bits") {
    Err(_) => {
      return Err(error.failure("quant-schema"))
    },
    Ok(value) => match value.require(Int) {
      Err(_) => {
        return Err(error.failure("quant-schema"))
      },
      Ok(number) => number
    }
  }
  let group_size = match fields.get("group_size") {
    Err(_) => {
      return Err(error.failure("quant-schema"))
    },
    Ok(value) => match value.require(Int) {
      Err(_) => {
        return Err(error.failure("quant-schema"))
      },
      Ok(number) => number
    }
  }
  let mode = match fields.get("mode") {
    Err(_) => {
      return Err(error.failure("quant-schema"))
    },
    Ok(value) => match value.require(Str) {
      Err(_) => {
        return Err(error.failure("quant-schema"))
      },
      Ok(text_value) => text_value
    }
  }
  if group_size != 64 or mode != "affine" {
    return Err(error.failure("quant-layout"))
  }
  if bits != 4 and bits != 5 and bits != 6 {
    return Err(error.failure("quant-bits"))
  }
  var overrides: Map[Str, QuantOverride] = map.empty()
  for key in fields.keys() {
    if key == "bits" or key == "group_size" or key == "mode" {
      continue
    }
    let value = fields.get(key)?
    let override = match value.require(QuantOverride) {
      Err(_) => {
        return Err(error.failure("quant-schema"))
      },
      Ok(item) => item
    }
    if override.group_size != 64 or override.mode != "affine" {
      return Err(error.failure("quant-layout"))
    }
    if override.bits != 4 and override.bits != 5 and override.bits != 6 {
      return Err(error.failure("quant-bits"))
    }
    overrides = overrides.set(key, override)
  }
  Ok(Quant(bits: bits, group_size: group_size, mode: mode, overrides: overrides))
}

## Effective bit width for one module.
export proc quant_bits(quant: Quant, module: Str) -> Result[Int, Error] {
  match quant.overrides.get(module) {
    Err(_) => Ok(quant.bits),
    Ok(value) => Ok(value.bits)
  }
}

pure vision_key(key: Str) -> Bool {
  for component in ["vision_tower.", "vision_adapter.", "vision_projection.", "perception_emb_norm."] {
    if key.starts_with(component) {
      return true
    }
  }
  false
}

## Rewrite checkpoint tensor names into canonical graph names and drop vision tensors.
export proc sanitize(weights: Map[Str, Tensor]) -> Result[Map[Str, Tensor], Error] {
  var out: Map[Str, Tensor] = map.empty()
  for key in weights.keys() {
    if "rotary_emb.inv_freq" in key {
      continue
    }
    let target = canonical_key(key)
    if vision_key(target) {
      continue
    }
    if let Ok(_) = out.get(target) {
      return Err(error.failure(f"weight-duplicate:{target}"))
    }
    out = out.set(target, must_get(weights, key)?)
  }
  Ok(out)
}

## Cast every weight tensor to f32 for the graph's arithmetic.
export proc to_f32(weights: Map[Str, Tensor]) -> Result[Map[Str, Tensor], Error] {
  var out: Map[Str, Tensor] = map.empty()
  for key in weights.keys() {
    let value = must_get(weights, key)?
    let dt = tensor.dtype(value)?
    if dt == "f32" or dt == "u32" {
      out = out.set(key, value)
    } else if dt == "bf16" or dt == "f16" {
      out = out.set(key, tensor.astype(value, "f32")?)
    } else {
      return Err(error.failure(f"cast-dtype:{key}"))
    }
  }
  Ok(out)
}

## Keep native weights for bf16 configs; cast f16/f32 fixtures to f32 otherwise.
export proc prepare_weights(cfg: Config, weights: Map[Str, Tensor]) -> Result[Map[Str, Tensor], Error] {
  if cfg.dtype == "bf16" {
    return Ok(weights)
  }
  to_f32(weights)
}

## Convert a layer theta entry to float.
export proc theta_float(value: Union[Int, Float]) -> Result[Float, Error] {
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
  let bits = quant_bits(quant, module)?
  let weight = must_get(weights, module + ".weight")?
  let scales = must_get(weights, module + ".scales")?
  let biases = must_get(weights, module + ".biases")?
  let scale_dtype = tensor.dtype(scales)?
  let bias_dtype = tensor.dtype(biases)?
  if tensor.dtype(weight)? != "u32" or (scale_dtype != "f32" and scale_dtype != "bf16") or (bias_dtype != "f32" and bias_dtype != "bf16") {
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
  let dt = tensor.dtype(weight)?
  if dt != "f32" and dt != "bf16" {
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
  var modules: Set[Str] = set.empty()
  modules = modules.add("language_model.model.embed_tokens")
  modules = modules.add("language_model.lm_head")
  seen = check_quant(weights, quant, "language_model.model.embed_tokens", cfg.vocab_size, cfg.hidden_size, seen)?
  seen = check_quant(weights, quant, "language_model.lm_head", cfg.vocab_size, cfg.hidden_size, seen)?
  for i in range(cfg.num_hidden_layers) {
    let prefix = f"language_model.model.layers.{i}"
    modules = modules.add(prefix + ".self_attn.q_proj")
    modules = modules.add(prefix + ".self_attn.k_proj")
    modules = modules.add(prefix + ".self_attn.v_proj")
    modules = modules.add(prefix + ".self_attn.o_proj")
    modules = modules.add(prefix + ".self_attn.gate_proj")
    modules = modules.add(prefix + ".mlp.gate_proj")
    modules = modules.add(prefix + ".mlp.up_proj")
    modules = modules.add(prefix + ".mlp.down_proj")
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
  for key in quant.overrides.keys() {
    if !(key in modules) {
      return Err(error.failure(f"quant-unknown:{key}"))
    }
  }
  for key in weights.keys() {
    if !(key in seen) {
      return Err(error.failure(f"weight-extra:{key}"))
    }
  }
  Ok(())
}

## List of `count` ones.
export pure ones_list(count: Int) -> List[Float] {
  [1.0 for i in range(count)]
}

## Affine dequantized projection through one canonical module.
export proc linear(x: Tensor, weights: Map[Str, Tensor], quant: Quant, module: Str) -> Result[Tensor, Error] {
  let bits = quant_bits(quant, module)?
  let weight = must_get(weights, module + ".weight")?
  let scales = must_get(weights, module + ".scales")?
  let biases = must_get(weights, module + ".biases")?
  tensor.quantized_matmul(x, weight, scales, biases, true, bits, quant.group_size, quant.mode)
}

proc to_f32_act(x: Tensor) -> Result[Tensor, Error] {
  if tensor.dtype(x)? == "f32" {
    Ok(x)
  } else {
    tensor.astype(x, "f32")
  }
}

proc cast_act(x: Tensor, dtype: Str) -> Result[Tensor, Error] {
  if dtype == "f32" {
    Ok(x)
  } else {
    tensor.astype(x, dtype)
  }
}

proc rms_core_f32(x32: Tensor, eps: Float, device: Str) -> Result[Tensor, Error] {
  let shape = tensor.shape(x32)?
  let rank = shape.len()
  let last = shape.get(rank - 1)?
  let sq = tensor.mul(x32, x32)?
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
  tensor.mul(x32, inv_b)
}

## RMS-normalize the last axis with the given epsilon, keeping the activation dtype.
export proc rms_core(x: Tensor, eps: Float, device: Str) -> Result[Tensor, Error] {
  let dtype = tensor.dtype(x)?
  let x32 = to_f32_act(x)?
  let normalized = rms_core_f32(x32, eps, device)?
  cast_act(normalized, dtype)
}

## Centered norm: scale by `1 + weight` after RMS normalization in FP32 then round to the input dtype.
export proc centered_norm(x: Tensor, weight: Tensor, eps: Float, ones: Tensor, device: Str) -> Result[Tensor, Error] {
  let dtype = tensor.dtype(x)?
  let x32 = to_f32_act(x)?
  let base = rms_core_f32(x32, eps, device)?
  let weight32 = to_f32_act(weight)?
  let scale = tensor.add(weight32, ones)?
  let shape = tensor.shape(x32)?
  let rank = shape.len()
  let last = shape.get(rank - 1)?
  var w_shape: List[Int] = []
  for j in range(rank - 1) {
    w_shape += [1]
  }
  w_shape += [last]
  let w_r = tensor.reshape(scale, w_shape)?
  let w_b = tensor.broadcast_to(w_r, shape)?
  let out = tensor.mul(base, w_b)?
  cast_act(out, dtype)
}

## Weighted norm: RMS-normalize, round the normalized activation to the input dtype, then scale by `weight`.
export proc weighted_norm(x: Tensor, weight: Tensor, eps: Float, device: Str) -> Result[Tensor, Error] {
  let dtype = tensor.dtype(x)?
  let x32 = to_f32_act(x)?
  var base = rms_core_f32(x32, eps, device)?
  if dtype == "bf16" {
    let rounded = tensor.astype(base, "bf16")?
    base = tensor.astype(rounded, "f32")?
  }
  let weight32 = to_f32_act(weight)?
  let shape = tensor.shape(x32)?
  let rank = shape.len()
  let last = shape.get(rank - 1)?
  var w_shape: List[Int] = []
  for j in range(rank - 1) {
    w_shape += [1]
  }
  w_shape += [last]
  let w_r = tensor.reshape(weight32, w_shape)?
  let w_b = tensor.broadcast_to(w_r, shape)?
  let out = tensor.mul(base, w_b)?
  cast_act(out, dtype)
}

## Cast an activation tensor to FP32 for reduced-precision math.
export proc act_f32(x: Tensor) -> Result[Tensor, Error] {
  to_f32_act(x)
}

## Cast an FP32 result back to the requested activation dtype.
export proc act_cast(x: Tensor, dtype: Str) -> Result[Tensor, Error] {
  cast_act(x, dtype)
}

## Q/K scaling: FP32 multiply then round to the activation dtype.
export proc qk_scale(x: Tensor, factor: Float, cfg: Config) -> Result[Tensor, Error] {
  if cfg.dtype == "bf16" {
    let x32 = to_f32_act(x)?
    tensor.astype(tensor.scale(x32, factor)?, "bf16")
  } else {
    tensor.scale(x, factor)
  }
}

## Half-split RoPE starting at absolute position `start` through MLX fast RoPE.
export proc rope(x: Tensor, theta: Float, start: Int) -> Result[Tensor, Error] {
  let shape = tensor.shape(x)?
  let rank = shape.len()
  if rank != 3 {
    return Err(error.failure("rope-rank"))
  }
  let dim = shape.get(2)?
  tensor.rope(x, dim, theta, start)
}

## Causal windowed attention over heads-first q/k/v through the donor fast attention op (no mask tensor).
export proc attention_windowed(q_h: Tensor, k_h: Tensor, v_h: Tensor, window: Int, scale: Float,
                               heads: Int, rows: Int, dim: Int) -> Result[Tensor, Error] {
  let k_shape = tensor.shape(k_h)?
  let kv_heads = k_shape.get(0)?
  let cols = k_shape.get(1)?
  let q4 = tensor.reshape(q_h, [1, heads, rows, dim])?
  let k4 = tensor.reshape(k_h, [1, kv_heads, cols, dim])?
  let v4 = tensor.reshape(v_h, [1, kv_heads, cols, dim])?
  let context4 = tensor.sdpa_windowed(q4, k4, v4, scale, window)?
  let context_t = tensor.transpose(context4, [0, 2, 1, 3])?
  tensor.reshape(context_t, [rows, heads * dim])
}

## Attention over heads-first q/k/v with an explicit additive mask and FP32 softmax (FP32 fixtures).
export proc attention_joined(q_h: Tensor, k_h: Tensor, v_h: Tensor, mask: Tensor, scale: Float,
                             heads: Int, rows: Int, dim: Int, group: Int) -> Result[Tensor, Error] {
  let k_shape = tensor.shape(k_h)?
  let cols = k_shape.get(1)?
  let k_rep = if group > 1 { tensor.repeat(k_h, 0, group)? } else { k_h }
  let v_rep = if group > 1 { tensor.repeat(v_h, 0, group)? } else { v_h }
  let k_t = tensor.transpose(k_rep, [0, 2, 1])?
  let scores_raw = tensor.matmul(q_h, k_t)?
  let scores_scaled = tensor.scale(scores_raw, scale)?
  let mask_3 = tensor.broadcast_to(tensor.reshape(mask, [1, rows, cols])?, [heads, rows, cols])?
  let scores = tensor.add(scores_scaled, mask_3)?
  let maximum = tensor.max(scores, -1)?
  let max_3 = tensor.broadcast_to(tensor.reshape(maximum, [heads, rows, 1])?, [heads, rows, cols])?
  let shifted = tensor.sub(scores, max_3)?
  let exps = tensor.exp(shifted)?
  let denom = tensor.sum(exps, -1)?
  let denom_3 = tensor.broadcast_to(tensor.reshape(denom, [heads, rows, 1])?, [heads, rows, cols])?
  let probs = tensor.div(exps, denom_3)?
  let context = tensor.matmul(probs, v_rep)?
  let context_t = tensor.transpose(context, [1, 0, 2])?
  tensor.reshape(context_t, [rows, heads * dim])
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
  let v32 = to_f32_act(value)?
  tensor.eval(v32)?
  let values = tensor.read_f32(v32)?
  Ok(trace.set(name, values))
}

proc record_last(trace: Map[Str, List[Float]], name: Str, value: Tensor, axis: Int) -> Result[Map[Str, List[Float]], Error] {
  let shape = tensor.shape(value)?
  let length = shape.get(axis)?
  let tail = tensor.slice(value, axis, length - 1, length)?
  record(trace, name, tail)
}

proc record_mode(trace: Map[Str, List[Float]], name: Str, value: Tensor, mode: Int, axis: Int) -> Result[Map[Str, List[Float]], Error] {
  if mode == 1 {
    return record(trace, name, value)
  }
  if mode == 2 {
    return record_last(trace, name, value, axis)
  }
  Ok(trace)
}

proc graph(cfg: Config, quant: Quant, weights: Map[Str, Tensor], tokens: List[Int], device: Str,
           trace: Int, trace_layers: Int) -> Result[GraphOutput, Error] {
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
  let embed_bits = quant_bits(quant, embed_module)?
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
  tr = record_mode(tr, "embedding", hidden, trace, 0)?
  let ones = tensor.from_f32([hidden_size], ones_list(hidden_size), device)?
  let attn_scale = 1.0 / dim.float().sqrt()
  let group = heads / kv_heads
  for li in range(cfg.num_hidden_layers) {
    let prefix = f"language_model.model.layers.{li}"
    let input_w = must_get(weights, prefix + ".input_layernorm.weight")?
    let normed = centered_norm(hidden, input_w, cfg.rms_norm_eps, ones, device)?
    if li < trace_layers {
      tr = record_mode(tr, f"layer{li}.normed", normed, trace, 0)?
    }
    let q_proj = linear(normed, weights, quant, prefix + ".self_attn.q_proj")?
    let k_proj = linear(normed, weights, quant, prefix + ".self_attn.k_proj")?
    let v_proj = linear(normed, weights, quant, prefix + ".self_attn.v_proj")?
    let gate_proj = linear(normed, weights, quant, prefix + ".self_attn.gate_proj")?
    if li < trace_layers {
      tr = record_mode(tr, f"layer{li}.gate", gate_proj, trace, 0)?
    }
    let q3 = rms_core(tensor.reshape(q_proj, [seq, heads, dim])?, cfg.rms_norm_eps, device)?
    let q_scaled = qk_scale(q3, cfg.qk_scale_factor, cfg)?
    let k3 = rms_core(tensor.reshape(k_proj, [seq, kv_heads, dim])?, cfg.rms_norm_eps, device)?
    let v3 = tensor.reshape(v_proj, [seq, kv_heads, dim])?
    let kind = cfg.layer_types.get(li)?
    let theta = theta_float(cfg.layer_rope_theta.get(li)?)?
    let q_t = tensor.transpose(q_scaled, [1, 0, 2])?
    let k_t = tensor.transpose(k3, [1, 0, 2])?
    var q_h = q_t
    var k_h = k_t
    if theta > 0.0 {
      q_h = rope(q_t, theta, 0)?
      k_h = rope(k_t, theta, 0)?
    }
    let v_h = tensor.transpose(v3, [1, 0, 2])?
    if li < trace_layers {
      tr = record_mode(tr, f"layer{li}.q", q_h, trace, 1)?
      tr = record_mode(tr, f"layer{li}.k", k_h, trace, 1)?
      tr = record_mode(tr, f"layer{li}.v", v_h, trace, 1)?
    }
    let joined = if cfg.dtype == "bf16" {
      let attn_window = if kind == "full_attention" { seq } else { cfg.sliding_window }
      attention_windowed(q_h, k_h, v_h, attn_window, attn_scale, heads, seq, dim)?
    } else {
      let mask = attention_mask(seq, cfg.sliding_window, kind == "full_attention", device)?
      attention_joined(q_h, k_h, v_h, mask, attn_scale, heads, seq, dim, group)?
    }
    let sig = tensor.sigmoid(gate_proj)?
    let gated = tensor.mul(joined, sig)?
    let attn = linear(gated, weights, quant, prefix + ".self_attn.o_proj")?
    if li < trace_layers {
      tr = record_mode(tr, f"layer{li}.attn", attn, trace, 0)?
    }
    let post_attn_w = must_get(weights, prefix + ".post_attention_layernorm.weight")?
    let post_attn_norm = centered_norm(attn, post_attn_w, cfg.post_norm_eps, ones, device)?
    let residual = tensor.add(hidden, post_attn_norm)?
    if li < trace_layers {
      tr = record_mode(tr, f"layer{li}.post_attn", residual, trace, 0)?
    }
    let pre_ff_w = must_get(weights, prefix + ".pre_feedforward_layernorm.weight")?
    let mlp_in = centered_norm(residual, pre_ff_w, cfg.rms_norm_eps, ones, device)?
    let up = linear(mlp_in, weights, quant, prefix + ".mlp.up_proj")?
    let gate_mlp = linear(mlp_in, weights, quant, prefix + ".mlp.gate_proj")?
    let silu = tensor.mul(gate_mlp, tensor.sigmoid(gate_mlp)?)?
    let swiglu = tensor.mul(silu, up)?
    if li < trace_layers {
      tr = record_mode(tr, f"layer{li}.swiglu", swiglu, trace, 0)?
    }
    let down = linear(swiglu, weights, quant, prefix + ".mlp.down_proj")?
    if li < trace_layers {
      tr = record_mode(tr, f"layer{li}.mlp", down, trace, 0)?
    }
    let post_ff_w = must_get(weights, prefix + ".post_feedforward_layernorm.weight")?
    let post_ff_norm = centered_norm(down, post_ff_w, cfg.post_norm_eps, ones, device)?
    hidden = tensor.add(residual, post_ff_norm)?
    if li < trace_layers {
      tr = record_mode(tr, f"layer{li}.out", hidden, trace, 0)?
    }
  }
  let final_w = must_get(weights, "language_model.model.norm.weight")?
  let final_norm = weighted_norm(hidden, final_w, cfg.rms_norm_eps, device)?
  tr = record_mode(tr, "final_norm", final_norm, trace, 0)?
  let logits_raw = linear(final_norm, weights, quant, "language_model.lm_head")?
  let scaled = tensor.scale(logits_raw, cfg.output_multiplier)?
  let shape = tensor.shape(scaled)?
  let cap = cast_act(tensor.from_f32([1], [cfg.final_logit_softcapping], device)?, cfg.dtype)?
  let cap_b = tensor.broadcast_to(cap, shape)?
  let reduced = tensor.div(scaled, cap_b)?
  let capped = tensor.tanh(reduced)?
  let logits = tensor.scale(capped, cfg.final_logit_softcapping)?
  if trace != 0 {
    tr = record_mode(tr, "logits", logits, trace, 0)?
  }
  Ok(GraphOutput(logits: logits, trace: tr))
}

## Run the graph and return the lazy logits tensor for every token.
export proc forward(cfg: Config, quant: Quant, weights: Map[Str, Tensor], tokens: List[Int],
                    device: Str) -> Result[Tensor, Error] {
  let out = graph(cfg, quant, weights, tokens, device, 0, 0)?
  Ok(out.logits)
}

## Run the graph and return read-back logits and traced activations.
export proc forward_trace(cfg: Config, quant: Quant, weights: Map[Str, Tensor], tokens: List[Int],
                          device: Str) -> Result[Trace, Error] {
  let out = graph(cfg, quant, weights, tokens, device, 1, cfg.num_hidden_layers)?
  let logits32 = to_f32_act(out.logits)?
  tensor.eval(logits32)?
  let logits = tensor.read_f32(logits32)?
  Ok(Trace(logits: logits, trace: out.trace))
}

## Run the graph and return the last-token row of each activation for the first `layers` layers.
export proc forward_trace_last(cfg: Config, quant: Quant, weights: Map[Str, Tensor], tokens: List[Int],
                               device: Str, layers: Int) -> Result[Trace, Error] {
  let out = graph(cfg, quant, weights, tokens, device, 2, layers)?
  let last = tensor.slice(out.logits, 0, tokens.len() - 1, tokens.len())?
  let logits32 = to_f32_act(last)?
  tensor.eval(logits32)?
  let logits = tensor.read_f32(logits32)?
  Ok(Trace(logits: logits, trace: out.trace))
}
