use glimmer

let dev = if args.len() > 0 { args.get(0)? } else { "cpu" }
let root = fs.open_root(p".")?

proc any_rotary(weights: Map[Str, Tensor]) -> Bool {
  var found = false
  for key in weights.keys() {
    if "rotary_emb.inv_freq" in key {
      found = true
    }
  }
  found
}

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  let text = json.encode(value)?
  print (name + " " + text)
}

proc theta_value(value: Union[Int, Float]) -> Result[Float, Error] {
  match value {
    i is Int => Ok(i.float()),
    f is Float => Ok(f)
  }
}

proc emit_config(prefix: Str, cfg: glimmer.Config) -> Result[Unit, Error] {
  emit(prefix + ".hidden_size", cfg.hidden_size)?
  emit(prefix + ".intermediate_size", cfg.intermediate_size)?
  emit(prefix + ".num_attention_heads", cfg.num_attention_heads)?
  emit(prefix + ".num_key_value_heads", cfg.num_key_value_heads)?
  emit(prefix + ".head_dim", cfg.head_dim)?
  emit(prefix + ".vocab_size", cfg.vocab_size)?
  emit(prefix + ".num_hidden_layers", cfg.num_hidden_layers)?
  emit(prefix + ".sliding_window", cfg.sliding_window)?
  emit(prefix + ".max_position_embeddings", cfg.max_position_embeddings)?
  emit(prefix + ".rms_norm_eps", cfg.rms_norm_eps)?
  emit(prefix + ".post_norm_eps", cfg.post_norm_eps)?
  emit(prefix + ".qk_scale_factor", cfg.qk_scale_factor)?
  emit(prefix + ".output_multiplier", cfg.output_multiplier)?
  emit(prefix + ".final_logit_softcapping", cfg.final_logit_softcapping)?
  emit(prefix + ".layer_types", cfg.layer_types)?
  var thetas: List[Float] = []
  for value in cfg.layer_rope_theta {
    thetas += [theta_value(value)?]
  }
  emit(prefix + ".layer_rope_theta", thetas)
}

## Config parsing and rejections.
for name in ["mini-a", "mini-b"] {
  let text = root.read_text(fp"{name}.json".require(RelPath)?)?
  let cfg = glimmer.parse_config(text)?
  emit_config(f"config.{name}", cfg)?
}
for name in ["mini-a-defaults", "mini-a-rope-param"] {
  let text = root.read_text(fp"{name}.json".require(RelPath)?)?
  let cfg = glimmer.parse_config(text)?
  emit(f"config.{name}.types", cfg.layer_types)?
  var thetas: List[Float] = []
  for value in cfg.layer_rope_theta {
    thetas += [theta_value(value)?]
  }
  emit(f"config.{name}.thetas", thetas)?
}
for name in ["bad-config-json.json", "bad-config-schema.json", "bad-config-layer-count.json",
              "bad-config-layer-type.json", "bad-config-full-layer.json", "bad-config-theta.json",
              "bad-config-group.json", "bad-config-heads.json", "bad-config-eps.json",
              "bad-config-attn-width.json"] {
  let text = root.read_text(fp"{name}".require(RelPath)?)?
  let message = match glimmer.parse_config(text) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("error.config." + name, message)?
}

## Quant parsing and rejections.
let quant_a_text = root.read_text(p"mini-a.quant.json")?
let quant_a = glimmer.parse_quant(quant_a_text)?
for name in ["mini-a", "mini-b"] {
  let quant_text = root.read_text(fp"{name}.quant.json".require(RelPath)?)?
  let quant = glimmer.parse_quant(quant_text)?
  emit(f"quant.{name}.bits", quant.bits)?
  emit(f"quant.{name}.group_size", quant.group_size)?
  emit(f"quant.{name}.mode", quant.mode)?
  emit(f"quant.{name}.override_count", quant.overrides.len())?
  emit(f"quant.{name}.overrides", quant.overrides.keys())?
}
let quant_b_text = root.read_text(p"mini-b.quant.json")?
let quant_b = glimmer.parse_quant(quant_b_text)?
let cfg_a_text = root.read_text(p"mini-a.json")?
let cfg_a = glimmer.parse_config(cfg_a_text)?
let cfg_b_text = root.read_text(p"mini-b.json")?
let cfg_b = glimmer.parse_config(cfg_b_text)?
for name in ["bad-quant-json.json", "bad-quant-schema.json", "bad-quant-layout.json",
              "bad-quant-mode.json", "bad-quant-bits.json", "bad-quant-empty.json",
              "bad-quant-override.json", "bad-quant-override-layout.json",
              "bad-quant-override-schema.json"] {
  let text = root.read_text(fp"{name}".require(RelPath)?)?
  let message = match glimmer.parse_quant(text) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("error.quant." + name, message)?
}

## Pinned metadata accepts the real Glimmer config and quantization object.
let real_text = root.read_text(p"glimmer.json")?
let real_cfg = glimmer.parse_config(real_text)?
emit("real.config.layers", real_cfg.num_hidden_layers)?
emit("real.config.hidden", real_cfg.hidden_size)?
emit("real.config.layer0", real_cfg.layer_types.get(0)?)?
emit("real.config.layer3", real_cfg.layer_types.get(3)?)?
emit("real.config.theta3", theta_value(real_cfg.layer_rope_theta.get(3)?)?)?
emit("real.config.eps", real_cfg.rms_norm_eps)?
emit("real.config.post_eps", real_cfg.post_norm_eps)?
let real_quant = glimmer.parse_quant(real_text)?
emit("real.quant.bits", real_quant.bits)?
emit("real.quant.group_size", real_quant.group_size)?
emit("real.quant.override_count", real_quant.overrides.len())?
emit("real.quant.embed_bits", glimmer.quant_bits(real_quant, "language_model.model.embed_tokens")?)?
emit("real.quant.head_bits", glimmer.quant_bits(real_quant, "language_model.lm_head")?)?

## Sanitize rules in isolation.
let scratch = tensor.from_f32([1], [1.0], dev)?
var rules_raw: Map[Str, Tensor] = map.empty()
for key in ["model.language_model.a", "model.b", "lm_head.c",
            "layers.0.self_attn.rotary_emb.inv_freq", "other.d",
            "vision_tower.layers.0.weight", "model.vision_projection.weight"] {
  rules_raw = rules_raw.set(key, scratch)
}
let rules = glimmer.sanitize(rules_raw)?
emit("sanitize.rules_names", rules.keys())?
emit("sanitize.rules_dropped", !("layers.0.self_attn.rotary_emb.inv_freq" in rules) and ("layers.0.self_attn.rotary_emb.inv_freq" in rules_raw))?
var dup_raw: Map[Str, Tensor] = map.empty()
dup_raw = dup_raw.set("model.x", scratch)
dup_raw = dup_raw.set("x", scratch)
let dup_message = match glimmer.sanitize(dup_raw) {
  Err(e) => e.message,
  Ok(_) => "UNEXPECTED"
}
emit("sanitize.duplicate", dup_message)?

## Load, sanitize and validate both configs.
let raw_a = tensor.load_safetensors(root, p"mini-a.safetensors", dev)?
let weights_a = glimmer.sanitize(raw_a)?
emit("sanitize.mini-a.keys", weights_a.keys())?
emit("sanitize.mini-a.raw_has_rotary", any_rotary(raw_a))?
emit("sanitize.mini-a.canon_has_rotary", any_rotary(weights_a))?
let check_a = match glimmer.validate(cfg_a, quant_a, weights_a) {
  Err(e) => e.message,
  Ok(_) => "weight-ok"
}
emit("weight.mini-a.valid", check_a)?
let raw_b = tensor.load_safetensors(root, p"mini-b.safetensors", dev)?
let weights_b = glimmer.sanitize(raw_b)?
emit("sanitize.mini-b.keys", weights_b.keys())?
emit("sanitize.mini-b.raw_has_rotary", any_rotary(raw_b))?
emit("sanitize.mini-b.canon_has_rotary", any_rotary(weights_b))?
let check_b = match glimmer.validate(cfg_b, quant_b, weights_b) {
  Err(e) => e.message,
  Ok(_) => "weight-ok"
}
emit("weight.mini-b.valid", check_b)?

## Real-checkpoint dtype layout: bf16 scales/biases/norms cast to f32 before the graph.
let raw_bf = tensor.load_safetensors(root, p"mini-a-bf16.safetensors", dev)?
let weights_bf_sanitized = glimmer.sanitize(raw_bf)?
let check_bf = match glimmer.validate(cfg_a, quant_a, weights_bf_sanitized) {
  Err(e) => e.message,
  Ok(_) => "weight-ok"
}
emit("bf16.mini-a.valid", check_bf)?
let weights_bf = glimmer.to_f32(weights_bf_sanitized)?
emit("bf16.mini-a.cast_dtype", tensor.dtype(glimmer.must_get(weights_bf, "language_model.model.norm.weight")?)?)?
let traced_bf = glimmer.forward_trace(cfg_a, quant_a, weights_bf, [3, 1, 4, 1, 5], dev)?
emit("bf16.mini-a.cross.logits", traced_bf.logits)?
let raw_vision = tensor.load_safetensors(root, p"mini-a-vision.safetensors", dev)?
let weights_vision = glimmer.sanitize(raw_vision)?
emit("vision.mini-a.dropped", !("vision_tower.layers.0.weight" in weights_vision) and !("vision_projection.weight" in weights_vision))?
let check_vision = match glimmer.validate(cfg_a, quant_a, weights_vision) {
  Err(e) => e.message,
  Ok(_) => "weight-ok"
}
emit("vision.mini-a.valid", check_vision)?

## Weight validation rejections.
for kind in ["missing", "extra", "shape", "dtype", "qshape"] {
  let raw = tensor.load_safetensors(root, fp"mini-a-{kind}.safetensors".require(RelPath)?, dev)?
  let canonical = glimmer.sanitize(raw)?
  let message = match glimmer.validate(cfg_a, quant_a, canonical) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("error.weight." + kind, message)?
}
let unknown_quant_text = root.read_text(p"mini-a-unknown-quant.json")?
let unknown_quant = glimmer.parse_quant(unknown_quant_text)?
let bits_message = match glimmer.validate(cfg_a, unknown_quant, weights_a) {
  Err(e) => e.message,
  Ok(_) => "UNEXPECTED"
}
emit("error.weight.bits", bits_message)?

## Pinned checkpoint layout fixtures: index-derived tensor table and pin digests.
let layout_text = root.read_text(p"glimmer-tensors.json")?
let layout_raw = json.decode(layout_text)?
let table = json.get(layout_raw, ["tensors"])?.require(Map[Str, Any])?
emit("layout.tensors", table.len())?
var vision_count = 0
var quant_count = 0
var norm_count = 0
for key in table.keys() {
  if key.starts_with("vision_") {
    vision_count += 1
  } else if key.ends_with(".scales") {
    quant_count += 1
  } else if key.ends_with("norm.weight") {
    norm_count += 1
  }
}
emit("layout.vision", vision_count)?
emit("layout.quant", quant_count)?
emit("layout.norms", norm_count)?
emit("layout.revision", json.get(layout_raw, ["revision"])?.require(Str)?)?
let pin_raw = json.decode(root.read_text(p"glimmer-pin.json")?)?
let pin_files = json.get(pin_raw, ["files"])?.require(List[Any])?
emit("pin.files", pin_files.len())?
var shard_bytes = 0
for entry in pin_files {
  let path = json.get(entry, ["path"])?.require(Str)?
  if path.ends_with(".safetensors") {
    shard_bytes += json.get(entry, ["size"])?.require(Int)?
  }
}
emit("pin.shard_bytes", shard_bytes)?

## Forward graph traces on the fixed sequences.
for tag in ["cross", "single"] {
  let tokens = if tag == "cross" { [3, 1, 4, 1, 5] } else { [0] }
  for name in ["mini-a", "mini-b"] {
    let cfg = if name == "mini-a" { cfg_a } else { cfg_b }
    let quant = if name == "mini-a" { quant_a } else { quant_b }
    let weights = if name == "mini-a" { weights_a } else { weights_b }
    let traced = glimmer.forward_trace(cfg, quant, weights, tokens, dev)?
    emit(f"logits.{name}.{tag}", traced.logits)?
    for key in traced.trace.keys() {
      emit(f"trace.{name}.{tag}.{key}", traced.trace.get(key)?)?
    }
    let logits = glimmer.forward(cfg, quant, weights, tokens, dev)?
    tensor.eval(logits)?
    emit(f"forward.{name}.{tag}.logits", tensor.read_f32(logits)?)?
    tensor.close(logits)?
  }
}

root.close()?
