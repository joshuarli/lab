##! Reduced weight-free decode microbenchmark: per-op dispatch and graph-build overhead vs GPU
##! execution at the Glimmer 1.5 30B oQ4e decode shapes (bf16, q4 affine). No checkpoint is
##! loaded: the tensors are synthesized at those shapes.
##!
##! usage: xsh decode_bench.xsh gpu > out.jsonl

let dev = if args.len() > 0 { args.get(0)? } else { "gpu" }

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc rows_of(count: Int, value: Int) -> List[Int] {
  var out: List[Int] = []
  for i in range(count) {
    out += [value]
  }
  out
}

proc floats_zero(count: Int) -> List[Float] {
  [i.float() * 0.0 for i in range(count)]
}

proc constant_bf16(shape: List[Int], device: Str) -> Result[Tensor, Error] {
  var n = 1
  for d in shape {
    n = n * d
  }
  let raw = tensor.from_f32(shape, [0.01 + (i % 7).float() * 0.001 for i in range(n)], device)?
  tensor.astype(raw, "bf16")
}

proc broadcast_u32(rows: Int, cols: Int, device: Str) -> Result[Tensor, Error] {
  let one = tensor.from_u32([1, cols], rows_of(cols, 7), device)?
  tensor.broadcast_to(one, [rows, cols])
}

proc broadcast_f32(rows: Int, cols: Int, device: Str) -> Result[Tensor, Error] {
  let one = tensor.from_f32([1, cols], [0.015625 for i in range(cols)], device)?
  tensor.broadcast_to(one, [rows, cols])
}

proc broadcast_bf16(rows: Int, cols: Int, device: Str) -> Result[Tensor, Error] {
  let one = tensor.from_f32([1, cols], [0.015625 for i in range(cols)], device)?
  let b = tensor.astype(one, "bf16")?
  tensor.broadcast_to(b, [rows, cols])
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let hidden = 6656
  let q_out = 4096
  let kv_out = 256
  let inter = 19968
  let heads = 32
  let kv_heads = 2
  let dim = 128
  let bf = "bf16"
  # --- tiny op loop: add on the hidden row, graph build vs eval.
  let x = constant_bf16([1, hidden], dev)?
  let y = constant_bf16([1, hidden], dev)?
  let n1 = 1024
  var acc = x
  let t0 = time.now()
  for i in range(n1) {
    acc = tensor.add(acc, y)?
  }
  let t1 = time.now()
  tensor.eval(acc)?
  let t2 = time.now()
  emit("add.build_ms", t1 - t0)?
  emit("add.eval_ms", t2 - t1)?
  let a_span = (t1 - t0).float()
  emit("add.per_op_us", a_span * 1000.0 / 1024.0)?
  tensor.close(acc)?
  # --- quantized matmul at the decode shapes: q4 affine, group 64.
  let wq = broadcast_u32(q_out, hidden / 8, dev)?
  let sq = broadcast_bf16(q_out, hidden / 64, dev)?
  let bq = broadcast_bf16(q_out, hidden / 64, dev)?
  let wkv = broadcast_u32(kv_out, hidden / 8, dev)?
  let skv = broadcast_bf16(kv_out, hidden / 64, dev)?
  let bkv = broadcast_bf16(kv_out, hidden / 64, dev)?
  let wup = broadcast_u32(inter, hidden / 8, dev)?
  let sup = broadcast_bf16(inter, hidden / 64, dev)?
  let bup = broadcast_bf16(inter, hidden / 64, dev)?
  let wd = broadcast_u32(hidden, inter / 8, dev)?
  let sd = broadcast_bf16(hidden, inter / 64, dev)?
  let bd = broadcast_bf16(hidden, inter / 64, dev)?
  tensor.eval(wq)?
  tensor.eval(sq)?
  tensor.eval(bq)?
  tensor.eval(wkv)?
  tensor.eval(wup)?
  tensor.eval(wd)?
  let nm = 26
  # 52 layers: per layer q(4096), k(256), v(256), gate(4096), o(4096), up(19968), gate_mlp(19968), down(6656)
  let tm0 = time.now()
  var outs: List[Tensor] = []
  var h = x
  for i in range(nm) {
    let q = tensor.quantized_matmul(h, wq, sq, bq, true, 4, 64, "affine")?
    let k = tensor.quantized_matmul(h, wkv, skv, bkv, true, 4, 64, "affine")?
    let v = tensor.quantized_matmul(h, wkv, skv, bkv, true, 4, 64, "affine")?
    let g = tensor.quantized_matmul(h, wq, sq, bq, true, 4, 64, "affine")?
    outs += [q, k, v, g]
  }
  let tm1 = time.now()
  for o in outs {
    tensor.eval(o)?
  }
  let tm2 = time.now()
  emit("mlp_build.proj4x26_ms", tm1 - tm0)?
  emit("mlp_eval.proj4x26_ms", tm2 - tm1)?
  let m_span = (tm1 - tm0).float()
  emit("qmm.per_op_build_us", m_span * 1000.0 / 104.0)?
  let m2_span = (tm2 - tm0).float()
  emit("qmm.per_op_total_us", m2_span * 1000.0 / 104.0)?
  # --- up/down matmul shape (bigger).
  let td0 = time.now()
  var outs2: List[Tensor] = []
  for i in range(26) {
    let u = tensor.quantized_matmul(h, wup, sup, bup, true, 4, 64, "affine")?
    let d = tensor.quantized_matmul(u, wd, sd, bd, true, 4, 64, "affine")?
    outs2 += [u, d]
  }
  let td1 = time.now()
  for o in outs2 {
    tensor.eval(o)?
  }
  let td2 = time.now()
  emit("updown.build_ms", td1 - td0)?
  emit("updown.eval_ms", td2 - td1)?
  # --- sdpa_windowed decode shape.
  let qd = constant_bf16([1, heads, 1, dim], dev)?
  let kd = constant_bf16([1, kv_heads, 2048, dim], dev)?
  let vd = constant_bf16([1, kv_heads, 2048, dim], dev)?
  tensor.eval(qd)?
  tensor.eval(kd)?
  tensor.eval(vd)?
  let ns = 52
  var attn: List[Tensor] = []
  let ts0 = time.now()
  for i in range(ns) {
    attn += [tensor.sdpa_windowed(qd, kd, vd, 0.08838834764831845, 2048)?]
  }
  let ts1 = time.now()
  for o in attn {
    tensor.eval(o)?
  }
  let ts2 = time.now()
  emit("sdpa.build_ms", ts1 - ts0)?
  emit("sdpa.eval_ms", ts2 - ts1)?
  let s_span = (ts2 - ts0).float()
  emit("sdpa.per_op_total_us", s_span * 1000.0 / 52.0)?
  # --- rope decode shape.
  let rq = constant_bf16([1, heads, 1, dim], dev)?
  tensor.eval(rq)?
  let nr = 52 * 2
  var roped: List[Tensor] = []
  let tr0 = time.now()
  for i in range(nr) {
    roped += [tensor.rope(rq, dim, 500000.0, i * 64)?]
  }
  let tr1 = time.now()
  for o in roped {
    tensor.eval(o)?
  }
  let tr2 = time.now()
  emit("rope.build_ms", tr1 - tr0)?
  emit("rope.eval_ms", tr2 - tr1)?
  let r_span = (tr2 - tr0).float()
  emit("rope.per_op_total_us", r_span * 1000.0 / 104.0)?
  emit("done", true)?
  Ok(())
}
