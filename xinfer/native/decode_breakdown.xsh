##! Reduced weight-free decode breakdown at Glimmer 1.5 30B oQ4e decode shapes: evaluates the
##! op families of one decode layer separately (graph build vs eval) so the 7.3x decode gap can
##! be attributed. Synthetic weights are contiguous (no broadcast views) unless a case says so.
##!
##! usage: xsh decode_breakdown.xsh gpu [LAYERS]

use glimmer

let dev = if args.len() > 0 { args.get(0)? } else { "gpu" }
let layers_arg = if args.len() > 1 { args.get(1)? } else { "4" }

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc bf16_const(shape: List[Int], device: Str) -> Result[Tensor, Error] {
  var n = 1
  for d in shape {
    n = n * d
  }
  let raw = tensor.from_f32(shape, [0.01 + (i % 13).float() * 0.001 for i in range(n)], device)?
  tensor.astype(raw, "bf16")
}

proc u32_const(shape: List[Int], device: Str) -> Result[Tensor, Error] {
  var n = 1
  for d in shape {
    n = n * d
  }
  tensor.from_u32(shape, [i + 1 for i in range(n)], device)
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let hidden = 6656
  let inter = 19968
  let heads = 32
  let kv_heads = 2
  let dim = 128
  let window = 2048
  let layers = layers_arg.parse_int()?
  let attn_scale = 1.0 / dim.float().sqrt()

  let x = bf16_const([1, hidden], dev)?
  let ones = tensor.from_f32([hidden], [1.0 for i in range(hidden)], dev)?
  tensor.eval(x)?

  # real-shape quantized weights (contiguous)
  let wq = u32_const([4096, hidden / 8], dev)?
  let sq = bf16_const([4096, hidden / 64], dev)?
  let bq = bf16_const([4096, hidden / 64], dev)?
  let wkv = u32_const([256, hidden / 8], dev)?
  let skv = bf16_const([256, hidden / 64], dev)?
  let bkv = bf16_const([256, hidden / 64], dev)?
  let wo = u32_const([hidden, 4096 / 8], dev)?
  let so = bf16_const([hidden, 4096 / 64], dev)?
  let bo = bf16_const([hidden, 4096 / 64], dev)?
  let wup = u32_const([inter, hidden / 8], dev)?
  let sup = bf16_const([inter, hidden / 64], dev)?
  let bup = bf16_const([inter, hidden / 64], dev)?
  let wdown = u32_const([hidden, inter / 8], dev)?
  let sdown = bf16_const([hidden, inter / 64], dev)?
  let bdown = bf16_const([hidden, inter / 64], dev)?
  let nw = bf16_const([hidden], dev)?
  tensor.eval(wq)?
  tensor.eval(sq)?
  tensor.eval(bq)?
  tensor.eval(wkv)?
  tensor.eval(skv)?
  tensor.eval(bkv)?
  tensor.eval(wo)?
  tensor.eval(so)?
  tensor.eval(bo)?
  tensor.eval(wup)?
  tensor.eval(sup)?
  tensor.eval(bup)?
  tensor.eval(wdown)?
  tensor.eval(sdown)?
  tensor.eval(bdown)?
  tensor.eval(nw)?
  tensor.eval(ones)?

  # A. The 8 quantized projections of one layer, evaluated per layer.
  var g_A_build = 0.0
  var g_A_eval = 0.0
  let na = 5
  for trial in range(na) {
    let b0 = time.now()
    var outs: List[Tensor] = []
    for li in range(layers) {
      let q = tensor.quantized_matmul(x, wq, sq, bq, true, 4, 64, "affine")?
      let k = tensor.quantized_matmul(x, wkv, skv, bkv, true, 4, 64, "affine")?
      let v = tensor.quantized_matmul(x, wkv, skv, bkv, true, 4, 64, "affine")?
      let g = tensor.quantized_matmul(x, wq, sq, bq, true, 4, 64, "affine")?
      let o = tensor.quantized_matmul(g, wo, so, bo, true, 4, 64, "affine")?
      let up = tensor.quantized_matmul(x, wup, sup, bup, true, 4, 64, "affine")?
      let gp = tensor.quantized_matmul(x, wup, sup, bup, true, 4, 64, "affine")?
      let dn = tensor.quantized_matmul(up, wdown, sdown, bdown, true, 4, 64, "affine")?
      outs += [q, k, v, g, o, up, gp, dn]
    }
    let b1 = time.now()
    for o in outs {
      tensor.eval(o)?
    }
    let b2 = time.now()
    if trial > 0 {
      g_A_build += (b1 - b0).float()
      g_A_eval += (b2 - b1).float()
    }
  }
  emit("A.qmm.build_us_per_layer", g_A_build * 1000.0 / (4.0 * layers.float()))?
  emit("A.qmm.eval_us_per_layer", g_A_eval * 1000.0 / (4.0 * layers.float()))?

  # A2. Eight same-shape qmms summed and evaluated once (no per-output sync).
  var g_a2_eval = 0.0
  for trial in range(na) {
    let b0 = time.now()
    var acc = tensor.quantized_matmul(x, wq, sq, bq, true, 4, 64, "affine")?
    for i in range(8 * layers - 1) {
      acc = tensor.add(acc, tensor.quantized_matmul(x, wq, sq, bq, true, 4, 64, "affine")?)?
    }
    tensor.eval(acc)?
    let b1 = time.now()
    if trial > 0 {
      g_a2_eval += (b1 - b0).float()
    }
  }
  emit("A2.qmm8_oneeval.eval_us_per_op", g_a2_eval * 1000.0 / (4.0 * 8.0 * layers.float()))?

  # B. Four centered norms of one layer, batched, one eval at end of the batch of layers.
  var g_B_build = 0.0
  var g_B_eval = 0.0
  for trial in range(na) {
    let b0 = time.now()
    var outs: List[Tensor] = []
    for li in range(layers) {
      for k in range(4) {
        outs += [glimmer.centered_norm(x, nw, 1.0e-5, ones, dev)?]
      }
    }
    let b1 = time.now()
    for o in outs {
      tensor.eval(o)?
    }
    let b2 = time.now()
    if trial > 0 {
      g_B_build += (b1 - b0).float()
      g_B_eval += (b2 - b1).float()
    }
  }
  emit("B.norms.build_us_per_layer", g_B_build * 1000.0 / (4.0 * layers.float()))?
  emit("B.norms.eval_us_per_layer", g_B_eval * 1000.0 / (4.0 * layers.float()))?

  # C. Attention block of one layer: transpose, concat, slice, rope, sdpa_windowed at 16K offset.
  let kold = bf16_const([window, kv_heads, dim], dev)?
  let vold = bf16_const([window, kv_heads, dim], dev)?
  let knew = bf16_const([1, kv_heads, dim], dev)?
  let vnew = bf16_const([1, kv_heads, dim], dev)?
  let q3 = bf16_const([1, heads, dim], dev)?
  tensor.eval(kold)?
  tensor.eval(vold)?
  tensor.eval(knew)?
  tensor.eval(vnew)?
  tensor.eval(q3)?
  var g_C_build = 0.0
  var g_C_eval = 0.0
  for trial in range(na) {
    let b0 = time.now()
    var outs: List[Tensor] = []
    for li in range(layers) {
      let q_rot = tensor.transpose(glimmer.rope(tensor.transpose(q3, [1, 0, 2])?, 500000.0, 16384)?, [1, 0, 2])?
      let keys_all = tensor.concatenate([kold, knew], 0)?
      let values_all = tensor.concatenate([vold, vnew], 0)?
      let start = window + 1 - window
      let sk = tensor.slice(keys_all, 0, start, window + 1)?
      let sv = tensor.slice(values_all, 0, start, window + 1)?
      let q4 = tensor.reshape(tensor.transpose(q_rot, [1, 0, 2])?, [1, heads, 1, dim])?
      let k4 = tensor.reshape(tensor.transpose(sk, [1, 0, 2])?, [1, kv_heads, window, dim])?
      let v4 = tensor.reshape(tensor.transpose(sv, [1, 0, 2])?, [1, kv_heads, window, dim])?
      let ctx = tensor.sdpa_windowed(q4, k4, v4, attn_scale, window)?
      outs += [tensor.reshape(tensor.transpose(ctx, [0, 2, 1, 3])?, [1, heads * dim])?]
    }
    let b1 = time.now()
    for o in outs {
      tensor.eval(o)?
    }
    let b2 = time.now()
    if trial > 0 {
      g_C_build += (b1 - b0).float()
      g_C_eval += (b2 - b1).float()
    }
  }
  emit("C.attn.build_us_per_layer", g_C_build * 1000.0 / (4.0 * layers.float()))?
  emit("C.attn.eval_us_per_layer", g_C_eval * 1000.0 / (4.0 * layers.float()))?

  # D. Elementwise misc of one layer: sigmoid, muls, adds, rms_core, qk_scale.
  let g1 = bf16_const([1, 4096], dev)?
  let u1 = bf16_const([1, inter], dev)?
  let gh = bf16_const([1, hidden], dev)?
  tensor.eval(g1)?
  tensor.eval(u1)?
  tensor.eval(gh)?
  let cfg1 = glimmer.Config(hidden_size: hidden, intermediate_size: inter, num_attention_heads: heads,
    num_key_value_heads: kv_heads, head_dim: dim, vocab_size: 202048, num_hidden_layers: 52,
    sliding_window: window, max_position_embeddings: 1048576, rms_norm_eps: 1.0e-5,
    post_norm_eps: 1.0e-8, qk_scale_factor: 0.19611613513818404, output_multiplier: 1.0,
    final_logit_softcapping: 20.0, layer_types: ["sliding_attention", "sliding_attention",
    "sliding_attention", "full_attention"], layer_rope_theta: [0, 0, 0, 500000], dtype: "bf16")
  var g_D_build = 0.0
  var g_D_eval = 0.0
  for trial in range(na) {
    let b0 = time.now()
    var outs: List[Tensor] = []
    for li in range(layers) {
      let sig = tensor.sigmoid(g1)?
      let gated = tensor.mul(g1, sig)?
      outs += [gated]
      let silu = tensor.mul(u1, tensor.sigmoid(u1)?)?
      let sw = tensor.mul(silu, u1)?
      outs += [sw]
      let res = tensor.add(x, gh)?
      outs += [res]
      outs += [glimmer.rms_core(g1, 1.0e-5, dev)?]
      outs += [glimmer.qk_scale(g1, 0.19611613513818404, cfg1)?]
    }
    let b1 = time.now()
    for o in outs {
      tensor.eval(o)?
    }
    let b2 = time.now()
    if trial > 0 {
      g_D_build += (b1 - b0).float()
      g_D_eval += (b2 - b1).float()
    }
  }
  emit("D.misc.build_us_per_layer", g_D_build * 1000.0 / (4.0 * layers.float()))?
  emit("D.misc.eval_us_per_layer", g_D_eval * 1000.0 / (4.0 * layers.float()))?

  # G. Per-node overhead: a chain of tiny adds on a [1, 150] tensor, one eval.
  let tiny = bf16_const([1, 150], dev)?
  tensor.eval(tiny)?
  var g_node_eval = 0.0
  for trial in range(3) {
    let b0 = time.now()
    var acc = tiny
    for i in range(4000) {
      acc = tensor.add(acc, tiny)?
    }
    let b1 = time.now()
    tensor.eval(acc)?
    let b2 = time.now()
    if trial > 0 {
      g_node_eval += (b2 - b1).float()
    }
  }
  emit("G.nodes4000.eval_us_per_node", g_node_eval * 1000.0 / 8000.0)?

  # E. one-shot eval of a DAG (the way forward_cached evaluates: a chain, no per-op eval).
  # XSH dispatch only (no eval) for the same chain to separate build from execution.
  let b0 = time.now()
  var acc = x
  for i in range(200) {
    acc = tensor.add(acc, x)?
  }
  let b1 = time.now()
  tensor.eval(acc)?
  let b2 = time.now()
  emit("E.chain200.build_us_per_op", (b1 - b0).float() * 1000.0 / 200.0)?
  emit("E.chain200.eval_us_per_op", (b2 - b1).float() * 1000.0 / 200.0)?
  emit("done", true)?
  Ok(())
}
