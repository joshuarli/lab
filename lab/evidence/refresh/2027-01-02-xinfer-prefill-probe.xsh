##! Prefill chunk-forward split probe on the real Glimmer oQ4e weights (m1-max).
##! For each (context offset, M rows) case: times the real generation.forward_cached, and
##! decomposes the same layer loop into qmm-only (all seven linear calls per layer + lm_head),
##! trunk-without-attention (qmm + norms + MLP elementwise + lm_head), and attention-only
##! (rope + KV append/ring + SDPA per layer), each split into XSH graph build and device eval.
##! usage: xsh probe.xsh gpu MODEL CFGDIR [REPS]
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
      let k = tensor.zeros([kv_heads, generation.kv_capacity(offset + 512), dim], cfg.dtype, dev)?
      let v = tensor.zeros([kv_heads, generation.kv_capacity(offset + 512), dim], cfg.dtype, dev)?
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

proc kv_append_buffer(buffer: Tensor, positions: Int, update: Tensor, n: Int, kv_heads: Int, dim: Int,
                      dtype: Str, device: Str) -> Result[Tensor, Error] {
  let cap = tensor.shape(buffer)?.get(1)?
  if positions + n <= cap {
    tensor.kv_append(buffer, update, 1, positions)?
    return Ok(buffer)
  }
  let target = tensor.zeros([kv_heads, generation.kv_capacity(positions + n), dim], dtype, device)?
  if positions > 0 {
    let old_part = tensor.slice(buffer, 1, 0, positions)?
    tensor.kv_append(target, old_part, 1, 0)?
  }
  tensor.kv_append(target, update, 1, positions)?
  Ok(target)
}

proc full_attention_hf(q_h: Tensor, keys_hf: Tensor, values_hf: Tensor, n: Int, heads: Int,
                       kv_heads: Int, dim: Int, scale: Float) -> Result[Tensor, Error] {
  let k_shape = tensor.shape(keys_hf)?
  let len_all = k_shape.get(1)?
  let q4 = tensor.reshape(q_h, [1, heads, n, dim])?
  let k4 = tensor.reshape(keys_hf, [1, kv_heads, len_all, dim])?
  let v4 = tensor.reshape(values_hf, [1, kv_heads, len_all, dim])?
  let context4 = tensor.sdpa_windowed(q4, k4, v4, scale, -1)?
  let context_t = tensor.transpose(context4, [0, 2, 1, 3])?
  tensor.reshape(context_t, [n, heads * dim])
}

proc donor_window_attention(q_ready: Tensor, keys_all: Tensor, values_all: Tensor, old_len: Int, n: Int,
                            heads: Int, kv_heads: Int, dim: Int, window: Int, scale: Float) -> Result[Tensor, Error] {
  let keep_old = if window < 0 { old_len } else if old_len > window - 1 { window - 1 } else { old_len }
  let len_all = old_len + n
  var keys_attn = keys_all
  var values_attn = values_all
  if old_len > keep_old {
    keys_attn = tensor.slice(keys_all, 0, old_len - keep_old, len_all)?
    values_attn = tensor.slice(values_all, 0, old_len - keep_old, len_all)?
  }
  let kept = keep_old + n
  let q4 = tensor.reshape(tensor.transpose(q_ready, [1, 0, 2])?, [1, heads, n, dim])?
  let k4 = tensor.reshape(tensor.transpose(keys_attn, [1, 0, 2])?, [1, kv_heads, kept, dim])?
  let v4 = tensor.reshape(tensor.transpose(values_attn, [1, 0, 2])?, [1, kv_heads, kept, dim])?
  let context4 = tensor.sdpa_windowed(q4, k4, v4, scale, window)?
  let context_t = tensor.transpose(context4, [0, 2, 1, 3])?
  tensor.reshape(context_t, [n, heads * dim])
}

proc ring_temporal(ring: Tensor, offset: Int, window: Int) -> Result[Tensor, Error] {
  if offset <= window {
    return Ok(tensor.slice(ring, 1, 0, offset)?)
  }
  let start = offset % window
  if start == 0 {
    return Ok(ring)
  }
  tensor.concatenate([tensor.slice(ring, 1, start, window)?, tensor.slice(ring, 1, 0, start)?], 1)
}

proc ring_write(ring: Tensor, update_hf: Tensor, n: Int, offset: Int, window: Int) -> Result[Unit, Error] {
  let kept = if n > window { window } else { n }
  let skip = n - kept
  let first_slot = (offset + skip) % window
  let first = if kept < window - first_slot { kept } else { window - first_slot }
  let head = tensor.slice(update_hf, 1, skip, skip + first)?
  tensor.kv_append(ring, head, 1, first_slot)?
  if first < kept {
    let rest = tensor.slice(update_hf, 1, skip + first, n)?
    tensor.kv_append(ring, rest, 1, 0)?
  }
  Ok(())
}

type Attended = {layer: generation.LayerCache, joined: Tensor}

# Chunk-path attention for one lane (bf16, n >= 2): the bf16 branches of generation.attend_rows.
proc attend(cfg: glimmer.Config, kind: Str, theta: Float, q_rows: Tensor, k_rows: Tensor,
            v_rows: Tensor, old: generation.LayerCache, offset: Int, n: Int, device: Str) -> Result[Attended, Error] {
  let heads = cfg.num_attention_heads
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let window = cfg.sliding_window
  let attn_scale = 1.0 / dim.float().sqrt()
  if kind == "full_attention" {
    var q_hf = tensor.transpose(q_rows, [1, 0, 2])?
    var k_hf = tensor.transpose(k_rows, [1, 0, 2])?
    if theta > 0.0 {
      q_hf = glimmer.rope(q_hf, theta, offset)?
      k_hf = glimmer.rope(k_hf, theta, offset)?
    }
    let v_hf = tensor.transpose(v_rows, [1, 0, 2])?
    var keys_buf = old.keys ?? tensor.zeros([kv_heads, generation.kv_capacity(offset + n), dim], cfg.dtype, device)?
    var values_buf = old.values ?? tensor.zeros([kv_heads, generation.kv_capacity(offset + n), dim], cfg.dtype, device)?
    keys_buf = kv_append_buffer(keys_buf, old.length, k_hf, n, kv_heads, dim, cfg.dtype, device)?
    values_buf = kv_append_buffer(values_buf, old.length, v_hf, n, kv_heads, dim, cfg.dtype, device)?
    let len_all = old.length + n
    let k_view = tensor.slice(keys_buf, 1, 0, len_all)?
    let v_view = tensor.slice(values_buf, 1, 0, len_all)?
    let joined = full_attention_hf(q_hf, k_view, v_view, n, heads, kv_heads, dim, attn_scale)?
    return Ok(Attended(layer: generation.LayerCache(keys: keys_buf, values: values_buf, length: offset + n),
                       joined: joined))
  }
  var q_ready = q_rows
  var k_ready = k_rows
  if theta > 0.0 {
    let q_rot = glimmer.rope(tensor.transpose(q_rows, [1, 0, 2])?, theta, offset)?
    q_ready = tensor.transpose(q_rot, [1, 0, 2])?
    let k_rot = glimmer.rope(tensor.transpose(k_rows, [1, 0, 2])?, theta, offset)?
    k_ready = tensor.transpose(k_rot, [1, 0, 2])?
  }
  var keys_all = k_ready
  var values_all = v_rows
  if let old_keys = old.keys {
    let prior = tensor.transpose(ring_temporal(old_keys, offset, window)?, [1, 0, 2])?
    keys_all = tensor.concatenate([prior, k_ready], 0)?
  }
  if let old_values = old.values {
    let prior = tensor.transpose(ring_temporal(old_values, offset, window)?, [1, 0, 2])?
    values_all = tensor.concatenate([prior, v_rows], 0)?
  }
  let total = offset + n
  let stored_len = if total > window { window } else { total }
  let joined = donor_window_attention(q_ready, keys_all, values_all, old.length, n, heads, kv_heads,
                                      dim, window, attn_scale)?
  let keys_ring = old.keys ?? tensor.zeros([kv_heads, window, dim], cfg.dtype, device)?
  let values_ring = old.values ?? tensor.zeros([kv_heads, window, dim], cfg.dtype, device)?
  ring_write(keys_ring, tensor.transpose(k_ready, [1, 0, 2])?, n, offset, window)?
  ring_write(values_ring, tensor.transpose(v_rows, [1, 0, 2])?, n, offset, window)?
  Ok(Attended(layer: generation.LayerCache(keys: keys_ring, values: values_ring, length: stored_len),
              joined: joined))
}

type Split = {build_ms: Int, eval_ms: Int}

# Build the layer loop (mode "full": exact forward_core ops; "noattn": attention replaced by a
# reshape of q_scaled so the trunk qmm/elementwise graph keeps its shapes), then eval the final
# logits tensor and split XSH build time from device eval time.
proc run_core(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
              embedded: Tensor, n: Int, cache: generation.Cache, device: Str,
              mode: Str) -> Result[Split, Error] {
  let t0 = time.now()
  let hidden_size = cfg.hidden_size
  let heads = cfg.num_attention_heads
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  var hidden = glimmer.rms_core(embedded, cfg.rms_norm_eps, device)?
  let ones = tensor.broadcast_to(tensor.from_f32([1], [1.0], device)?, [hidden_size])?
  var new_layers: List[generation.LayerCache] = []
  for li in range(cfg.num_hidden_layers) {
    let prefix = f"language_model.model.layers.{li}"
    let input_w = glimmer.must_get(weights, prefix + ".input_layernorm.weight")?
    let normed = glimmer.centered_norm(hidden, input_w, cfg.rms_norm_eps, ones, device)?
    let q_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.q_proj")?
    let k_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.k_proj")?
    let v_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.v_proj")?
    let gate_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.gate_proj")?
    let q3 = glimmer.rms_core(tensor.reshape(q_proj, [n, heads, dim])?, cfg.rms_norm_eps, device)?
    let q_scaled = glimmer.qk_scale(q3, cfg.qk_scale_factor, cfg)?
    let k3 = glimmer.rms_core(tensor.reshape(k_proj, [n, kv_heads, dim])?, cfg.rms_norm_eps, device)?
    let v3 = tensor.reshape(v_proj, [n, kv_heads, dim])?
    let kind = cfg.layer_types.get(li)?
    let theta = glimmer.theta_float(cfg.layer_rope_theta.get(li)?)?
    var joined = tensor.reshape(q_scaled, [n, heads * dim])?
    if mode == "full" {
      let old = cache.layers.get(li)?
      let attended = attend(cfg, kind, theta, q_scaled, k3, v3, old, cache.offset, n, device)?
      new_layers += [attended.layer]
      joined = attended.joined
    }
    let sig = tensor.sigmoid(gate_proj)?
    let gated = tensor.mul(joined, sig)?
    let attn = glimmer.linear(gated, weights, quant, prefix + ".self_attn.o_proj")?
    let post_attn_w = glimmer.must_get(weights, prefix + ".post_attention_layernorm.weight")?
    let pre_ff_w = glimmer.must_get(weights, prefix + ".pre_feedforward_layernorm.weight")?
    let prep = tensor.prepare_mlp_input(hidden, attn, post_attn_w, pre_ff_w, ones,
                                        cfg.post_norm_eps, cfg.rms_norm_eps)?
    let residual = prep.get(0)?
    let mlp_in = prep.get(1)?
    let up = glimmer.linear(mlp_in, weights, quant, prefix + ".mlp.up_proj")?
    let gate_mlp = glimmer.linear(mlp_in, weights, quant, prefix + ".mlp.gate_proj")?
    let silu = tensor.mul(gate_mlp, tensor.sigmoid(gate_mlp)?)?
    let swiglu = tensor.mul(silu, up)?
    let down = glimmer.linear(swiglu, weights, quant, prefix + ".mlp.down_proj")?
    let post_ff_w = glimmer.must_get(weights, prefix + ".post_feedforward_layernorm.weight")?
    hidden = tensor.finish_mlp(residual, down, post_ff_w, ones, cfg.post_norm_eps)?
  }
  let final_w = glimmer.must_get(weights, "language_model.model.norm.weight")?
  let final_norm = glimmer.weighted_norm(hidden, final_w, cfg.rms_norm_eps, device)?
  let logits_raw = glimmer.linear(final_norm, weights, quant, "language_model.lm_head")?
  let scaled = tensor.scale(logits_raw, cfg.output_multiplier)?
  let shape = tensor.shape(scaled)?
  let cap = glimmer.act_cast(tensor.from_f32([1], [cfg.final_logit_softcapping], device)?, cfg.dtype)?
  let cap_b = tensor.broadcast_to(cap, shape)?
  let reduced = tensor.div(scaled, cap_b)?
  let capped = tensor.tanh(reduced)?
  let logits = tensor.scale(capped, cfg.final_logit_softcapping)?
  let t1 = time.now()
  tensor.eval(logits)?
  let t2 = time.now()
  let _nl = new_layers.len()
  Ok(Split(build_ms: t1 - t0, eval_ms: t2 - t1))
}

# All seven quantized linear calls per layer plus lm_head, chained with the right shapes.
proc run_qmm(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
             embedded: Tensor, n: Int, device: Str) -> Result[Split, Error] {
  let t0 = time.now()
  var hidden = embedded
  for li in range(cfg.num_hidden_layers) {
    let prefix = f"language_model.model.layers.{li}"
    let q_proj = glimmer.linear(hidden, weights, quant, prefix + ".self_attn.q_proj")?
    let _k = glimmer.linear(hidden, weights, quant, prefix + ".self_attn.k_proj")?
    let _v = glimmer.linear(hidden, weights, quant, prefix + ".self_attn.v_proj")?
    let _g = glimmer.linear(hidden, weights, quant, prefix + ".self_attn.gate_proj")?
    let attn = glimmer.linear(q_proj, weights, quant, prefix + ".self_attn.o_proj")?
    let _up = glimmer.linear(attn, weights, quant, prefix + ".mlp.up_proj")?
    let gate_mlp = glimmer.linear(attn, weights, quant, prefix + ".mlp.gate_proj")?
    hidden = glimmer.linear(gate_mlp, weights, quant, prefix + ".mlp.down_proj")?
  }
  let logits_raw = glimmer.linear(hidden, weights, quant, "language_model.lm_head")?
  let t1 = time.now()
  tensor.eval(logits_raw)?
  let t2 = time.now()
  Ok(Split(build_ms: t1 - t0, eval_ms: t2 - t1))
}

# Attention only: rope, KV append/ring write and SDPA for every layer of the selected kind
# ("all", "full" or "slide") with the real cache shapes and offset; acc sums the outputs.
proc run_attn(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
              embedded: Tensor, n: Int, cache: generation.Cache, device: Str,
              filter: Str) -> Result[Split, Error] {
  let t0 = time.now()
  let heads = cfg.num_attention_heads
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let q_dim = heads * dim
  let kv_dim = kv_heads * dim
  let q_rows = tensor.reshape(tensor.slice(embedded, 1, 0, q_dim)?, [n, heads, dim])?
  let k_rows = tensor.reshape(tensor.slice(embedded, 1, 0, kv_dim)?, [n, kv_heads, dim])?
  let v_rows = tensor.reshape(tensor.slice(embedded, 1, kv_dim, 2 * kv_dim)?, [n, kv_heads, dim])?
  var acc = tensor.zeros([n, q_dim], cfg.dtype, device)?
  for li in range(cfg.num_hidden_layers) {
    let kind = cfg.layer_types.get(li)?
    var take = filter == "all"
    if filter == "full" and kind == "full_attention" {
      take = true
    }
    if filter == "slide" and kind == "sliding_attention" {
      take = true
    }
    if take {
      let theta = glimmer.theta_float(cfg.layer_rope_theta.get(li)?)?
      let old = cache.layers.get(li)?
      let attended = attend(cfg, kind, theta, q_rows, k_rows, v_rows, old, cache.offset, n, device)?
      acc = tensor.add(acc, attended.joined)?
    }
  }
  let t1 = time.now()
  tensor.eval(acc)?
  let t2 = time.now()
  Ok(Split(build_ms: t1 - t0, eval_ms: t2 - t1))
}

# Final norm + lm_head on all n rows or on the last row only (what decode/sampling reads).
proc run_head(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
              embedded: Tensor, n: Int, device: Str, rows: Int) -> Result[Split, Error] {
  let t0 = time.now()
  let final_w = glimmer.must_get(weights, "language_model.model.norm.weight")?
  let last = tensor.slice(embedded, 0, n - rows, n)?
  let final_norm = glimmer.weighted_norm(last, final_w, cfg.rms_norm_eps, device)?
  let logits_raw = glimmer.linear(final_norm, weights, quant, "language_model.lm_head")?
  let t1 = time.now()
  tensor.eval(logits_raw)?
  let t2 = time.now()
  Ok(Split(build_ms: t1 - t0, eval_ms: t2 - t1))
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
  let reps = if argv.len() > 3 { argv.get(3)?.parse_int()? } else { 2 }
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

  # qmm-only is context independent: one measurement per row count.
  for m in [32, 64, 128, 256, 512] {
    let emb = tensor.zeros([m, cfg.hidden_size], cfg.dtype, dev)?
    tensor.eval(emb)?
    let _w = run_qmm(cfg, quant, weights, emb, m, dev)?
    var best = run_qmm(cfg, quant, weights, emb, m, dev)?
    for r in range(reps - 1) {
      let s = run_qmm(cfg, quant, weights, emb, m, dev)?
      if s.eval_ms < best.eval_ms {
        best = s
      }
    }
    emit(f"qmm.m{m}.build_ms", best.build_ms)?
    emit(f"qmm.m{m}.eval_ms", best.eval_ms)?
  }
  for m in [64, 256] {
    let emb = tensor.zeros([m, cfg.hidden_size], cfg.dtype, dev)?
    tensor.eval(emb)?
    let _hn = run_head(cfg, quant, weights, emb, m, dev, m)?
    let hn = run_head(cfg, quant, weights, emb, m, dev, m)?
    emit(f"head.m{m}.rows{m}.eval_ms", hn.eval_ms)?
    let h1 = run_head(cfg, quant, weights, emb, m, dev, 1)?
    emit(f"head.m{m}.rows1.eval_ms", h1.eval_ms)?
  }

  for offset in [1024, 4096, 8192] {
    var ms: List[Int] = [64, 128, 256]
    if offset == 1024 {
      ms = [32, 64, 128, 256, 512]
    }
    for m in ms {
      let tokens = tokens_of(m)
      let emb = tensor.zeros([m, cfg.hidden_size], cfg.dtype, dev)?
      tensor.eval(emb)?
      let cache_a = make_cache(cfg, offset, dev)?
      let _rt = generation.forward_cached(cfg, quant, weights, tokens, cache_a, dev)?
      var real_best = 1000000
      for r in range(reps) {
        let cache_r = make_cache(cfg, offset, dev)?
        let t0 = time.now()
        let out = generation.forward_cached(cfg, quant, weights, tokens, cache_r, dev)?
        let t1 = time.now()
        if t1 - t0 < real_best {
          real_best = t1 - t0
        }
        let _l = out.logits.len()
      }
      emit(f"case.ctx{offset}.m{m}.real_total_ms", real_best)?
      # full: probe-local copy of forward_core (build/eval split)
      let cache_f = make_cache(cfg, offset, dev)?
      let _wf = run_core(cfg, quant, weights, emb, m, cache_f, dev, "full")?
      var full_best = 1000000
      var full_eval = 1000000
      for r in range(reps) {
        let cache_r = make_cache(cfg, offset, dev)?
        let s = run_core(cfg, quant, weights, emb, m, cache_r, dev, "full")?
        if s.eval_ms < full_eval {
          full_eval = s.eval_ms
          full_best = s.build_ms
        }
      }
      emit(f"case.ctx{offset}.m{m}.full_build_ms", full_best)?
      emit(f"case.ctx{offset}.m{m}.full_eval_ms", full_eval)?
      # noattn: trunk without attention
      let _wn = run_core(cfg, quant, weights, emb, m, cache_f, dev, "noattn")?
      var noattn_eval = 1000000
      var noattn_build = 1000000
      for r in range(reps) {
        let s = run_core(cfg, quant, weights, emb, m, cache_f, dev, "noattn")?
        if s.eval_ms < noattn_eval {
          noattn_eval = s.eval_ms
          noattn_build = s.build_ms
        }
      }
      emit(f"case.ctx{offset}.m{m}.noattn_build_ms", noattn_build)?
      emit(f"case.ctx{offset}.m{m}.noattn_eval_ms", noattn_eval)?
      # attention only (all layers), and per kind at m=64
      let cache_g = make_cache(cfg, offset, dev)?
      let _wa = run_attn(cfg, quant, weights, emb, m, cache_g, dev, "all")?
      var attn_eval = 1000000
      var attn_build = 1000000
      for r in range(reps) {
        let cache_r = make_cache(cfg, offset, dev)?
        let s = run_attn(cfg, quant, weights, emb, m, cache_r, dev, "all")?
        if s.eval_ms < attn_eval {
          attn_eval = s.eval_ms
          attn_build = s.build_ms
        }
      }
      emit(f"case.ctx{offset}.m{m}.attn_build_ms", attn_build)?
      emit(f"case.ctx{offset}.m{m}.attn_eval_ms", attn_eval)?
      if m == 64 {
        let cache_h = make_cache(cfg, offset, dev)?
        let _waf = run_attn(cfg, quant, weights, emb, m, cache_h, dev, "full")?
        let saf = run_attn(cfg, quant, weights, emb, m, cache_h, dev, "full")?
        emit(f"case.ctx{offset}.m{m}.attnfull_eval_ms", saf.eval_ms)?
        let cache_i = make_cache(cfg, offset, dev)?
        let _was = run_attn(cfg, quant, weights, emb, m, cache_i, dev, "slide")?
        let sas = run_attn(cfg, quant, weights, emb, m, cache_i, dev, "slide")?
        emit(f"case.ctx{offset}.m{m}.attnslide_eval_ms", sas.eval_ms)?
      }
    }
  }
  Ok(())
}
