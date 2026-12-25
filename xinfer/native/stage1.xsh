##! XINF-1 tensor substrate checks. args[0] is cpu or gpu.
let dev = if args.len() > 0 { args[0] } else { "cpu" }

proc emit_ints(name: Str, values: List[Int]) -> Result[Unit] {
  let text = json.encode(values)?
  print (name + " " + text)
}

proc emit_floats(name: Str, values: List[Float]) -> Result[Unit] {
  let text = json.encode(values)?
  print (name + " " + text)
}

proc emit_str(name: Str, value: Str) -> Result[Unit] {
  let text = json.encode(value)?
  print (name + " " + text)
}

proc emit_float(name: Str, value: Float) -> Result[Unit] {
  let text = json.encode(value)?
  print (name + " " + text)
}

pure codes_for(index: Int, bits: Int) -> List[Int] {
  let span = 1.word_shl(bits)
  let mask = span - 1
  [(i * 37 + index * 11 + 5).word_and(mask) for i in range(64)]
}

pure pack_codes(codes: List[Int], bits: Int) -> List[Int] {
  var words: List[Int] = []
  var acc = 0
  var have = 0
  for code in codes {
    acc = acc.word_or(code.word_shl(have))
    have += bits
    if have >= 32 {
      words += [acc.word_and(4294967295)]
      acc = acc.word_shr(32)
      have -= 32
    }
  }
  if have > 0 {
    words += [acc.word_and(4294967295)]
  }
  words
}

pure row_codes(row: Int, groups: Int, bits: Int) -> List[Int] {
  var codes: List[Int] = []
  for g in range(groups) {
    codes += codes_for(row * groups + g, bits)
  }
  codes
}

pure packed_rows(rows: Int, groups: Int, bits: Int) -> List[Int] {
  var packed: List[Int] = []
  for row in range(rows) {
    packed += pack_codes(row_codes(row, groups, bits), bits)
  }
  packed
}

pure group_scales(rows: Int, groups: Int) -> List[Float] {
  var scales: List[Float] = []
  for row in range(rows) {
    for g in range(groups) {
      if g % 2 == 0 {
        scales += [0.00390625]
      } else {
        scales += [0.001953125]
      }
    }
  }
  scales
}

pure group_biases(rows: Int, groups: Int) -> List[Float] {
  var biases: List[Float] = []
  for row in range(rows) {
    for g in range(groups) {
      if g % 2 == 0 {
        biases += [-0.125]
      } else {
        biases += [0.25]
      }
    }
  }
  biases
}

# Handles
let a = tensor.from_f32([2, 2], [1.0, 0.0, 2.0, 3.0], dev)?
let alias = a
tensor.eval(a)?
emit_floats("handles_read", tensor.read_f32(a)?)?
tensor.close(a)?
emit_str("handles_alias_closed", match tensor.eval(alias) {
  Err(e) => e.message
  Ok(_) => "UNEXPECTED"
})?
emit_str("handles_double_close", match tensor.close(alias) {
  Err(e) => e.message
  Ok(_) => "UNEXPECTED"
})?

let stale = with t = tensor.from_f32([1], [3.0], dev)? { t }?
emit_str("handles_scope_closed", match tensor.eval(stale) {
  Err(e) => e.message
  Ok(_) => "UNEXPECTED"
})?

let x1 = tensor.from_f32([1], [1.0], dev)?
let x2 = tensor.from_f32([1], [1.0], dev)?
emit_str("handles_distinct", if x1 == x2 { "same" } else { "distinct" })?
tensor.close(x1)?
tensor.close(x2)?

# Shape and dtype
let rank32 = tensor.from_f32([1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1], [42.0], dev)?
tensor.eval(rank32)?
emit_ints("shape_rank32_shape", tensor.shape(rank32)?)?
emit_floats("shape_rank32_read", tensor.read_f32(rank32)?)?
emit_str("shape_rank32_dtype", tensor.dtype(rank32)?)?
emit_str("shape_rank32_device", tensor.device(rank32)?)?
tensor.close(rank32)?

emit_str("shape_rank33", match tensor.from_f32([1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1], [1.0], dev) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
emit_str("shape_zero", match tensor.from_f32([0], [1.0], dev) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
emit_str("shape_negative", match tensor.from_f32([-1], [1.0], dev) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
emit_str("shape_overflow", match tensor.from_f32([2147483647, 2147483647, 8], [1.0], dev) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
emit_str("shape_count", match tensor.from_f32([1, 2], [0.0], dev) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
emit_str("shape_nonfinite", match tensor.from_f32([1], [1.0e100], dev) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
emit_str("shape_device", match tensor.from_f32([1], [1.0], "tpu") {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?

let u32s = tensor.from_u32([2], [1, 4294967295], dev)?
emit_str("dtype_u32_pending", match tensor.read_u32(u32s) {
  Err(e) => e.message
  Ok(_) => "UNEXPECTED"
})?
tensor.eval(u32s)?
emit_ints("dtype_u32_shape", tensor.shape(u32s)?)?
emit_ints("dtype_u32_read", tensor.read_u32(u32s)?)?
emit_str("dtype_u32_name", tensor.dtype(u32s)?)?
emit_str("dtype_u32_device", tensor.device(u32s)?)?
let u32f = tensor.astype(u32s, "f32")?
tensor.eval(u32f)?
emit_floats("dtype_astype_f32", tensor.read_f32(u32f)?)?
tensor.close(u32f)?
tensor.close(u32s)?
emit_str("dtype_u32_neg", match tensor.from_u32([1], [-1], dev) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
emit_str("dtype_u32_over", match tensor.from_u32([1], [4294967296], dev) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?

let half_bytes = bytes.pack_float(1.5, "binary16", "little")?
let half = tensor.from_le_bytes([1], "f16", half_bytes, dev)?
let half32 = tensor.astype(half, "f32")?
tensor.eval(half32)?
emit_floats("dtype_f16_le", tensor.read_f32(half32)?)?
tensor.close(half32)?
tensor.close(half)?

let bf_bytes = bytes.pack_float(1.5, "bfloat16", "little")?
let bf = tensor.from_le_bytes([1], "bf16", bf_bytes, dev)?
let bf32 = tensor.astype(bf, "f32")?
tensor.eval(bf32)?
emit_floats("dtype_bf16_le", tensor.read_f32(bf32)?)?
tensor.close(bf32)?
tensor.close(bf)?

emit_str("dtype_le_count", match tensor.from_le_bytes([2], "f32", half_bytes, dev) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
emit_str("dtype_le_dtype", match tensor.from_le_bytes([8], "i64", bytes.zero(8)?, dev) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?

let rawbytes = bytes.concat([bytes.from_ints([0])?, bytes.pack_float(1.5, "binary32", "little")?, bytes.pack_float(-2.5, "binary32", "little")?])
let tail = rawbytes.slice(1, 8)?
let unaligned = tensor.from_le_bytes([2], "f32", tail, dev)?
emit_str("dtype_le_unaligned", "loaded")?
tensor.eval(unaligned)?
emit_floats("dtype_le_unaligned_values", tensor.read_f32(unaligned)?)?
tensor.close(unaligned)?

# Lazy evaluation
let l1 = tensor.from_f32([4], [1.0, 2.0, 3.0, 4.0], dev)?
let l2 = tensor.from_f32([4], [0.5, -1.0, 2.0, 0.25], dev)?
let l3 = tensor.mul(l1, l2)?
let l4 = tensor.sub(l3, l1)?
let l5 = tensor.scale(l4, 2.0)?
emit_str("lazy_pending", match tensor.read_f32(l5) {
  Err(e) => e.message
  Ok(_) => "UNEXPECTED"
})?
tensor.close(l1)?
tensor.close(l2)?
tensor.close(l3)?
tensor.close(l4)?
tensor.eval(l5)?
emit_floats("lazy_chain", tensor.read_f32(l5)?)?
tensor.eval(l5)?
emit_floats("lazy_double_eval", tensor.read_f32(l5)?)?
tensor.close(l5)?

let u1 = tensor.from_u32([2], [7, 8], dev)?
let u2 = tensor.from_u32([2], [1, 2], dev)?
let u3 = tensor.add(u1, u2)?
emit_str("lazy_pending_u32", match tensor.read_u32(u3) {
  Err(e) => e.message
  Ok(_) => "UNEXPECTED"
})?
tensor.eval(u3)?
emit_ints("lazy_u32_add", tensor.read_u32(u3)?)?
tensor.close(u1)?
tensor.close(u2)?
tensor.close(u3)?

emit_str("errors_recover", match tensor.from_f32([0], [1.0], dev) {
  Err(e) => {
    let good = tensor.from_f32([1], [7.0], dev)?
    tensor.eval(good)?
    let read = tensor.read_f32(good)?
    tensor.close(good)?
    json.encode(read)?
  }
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?

# Streams stability
let s1 = tensor.from_f32([3], [1.0, 2.0, 3.0], dev)?
let s2 = tensor.add(s1, s1)?
tensor.eval(s2)?
let first_read = tensor.read_f32(s2)?
tensor.eval(s2)?
let second_read = tensor.read_f32(s2)?
emit_str("streams_stable", if first_read == second_read { "stable" } else { "unstable" })?
emit_floats("streams_values", second_read)?
tensor.close(s1)?
tensor.close(s2)?

# Matmul, reshape, transpose, broadcast, slice, concatenate
let m1 = tensor.from_f32([2, 3], [1.0, 2.0, 3.0, 4.0, 5.0, 6.0], dev)?
let m2 = tensor.from_f32([3, 2], [7.0, 8.0, 9.0, 10.0, 11.0, 12.0], dev)?
let m3 = tensor.matmul(m1, m2)?
tensor.eval(m3)?
emit_ints("matmul_shape", tensor.shape(m3)?)?
emit_floats("matmul_values", tensor.read_f32(m3)?)?
tensor.close(m3)?
let m4 = tensor.reshape(m1, [3, 2])?
tensor.eval(m4)?
emit_floats("reshape_values", tensor.read_f32(m4)?)?
tensor.close(m4)?
let m5 = tensor.reshape(m1, [-1])?
tensor.eval(m5)?
emit_ints("reshape_infer_shape", tensor.shape(m5)?)?
emit_floats("reshape_infer_values", tensor.read_f32(m5)?)?
tensor.close(m5)?
emit_str("reshape_bad", match tensor.reshape(m1, [4]) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
emit_str("reshape_two_infer", match tensor.reshape(m1, [-1, -1]) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
let t1 = tensor.transpose(m1, [1, 0])?
tensor.eval(t1)?
emit_floats("transpose_values", tensor.read_f32(t1)?)?
tensor.close(t1)?
emit_str("transpose_bad", match tensor.transpose(m1, [0, 0]) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
let b1 = tensor.from_f32([1, 3], [1.0, 2.0, 3.0], dev)?
let b2 = tensor.broadcast_to(b1, [2, 3])?
tensor.eval(b2)?
emit_floats("broadcast_values", tensor.read_f32(b2)?)?
tensor.close(b2)?
emit_str("broadcast_bad", match tensor.broadcast_to(b1, [2, 2]) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
tensor.close(b1)?
let sl = tensor.slice(m1, 1, 0, 2)?
tensor.eval(sl)?
emit_ints("slice_shape", tensor.shape(sl)?)?
emit_floats("slice_values", tensor.read_f32(sl)?)?
tensor.close(sl)?
emit_str("slice_bad", match tensor.slice(m1, 1, 2, 1) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
let c1 = tensor.from_f32([2, 2], [1.0, 2.0, 3.0, 4.0], dev)?
let c2 = tensor.from_f32([2, 2], [5.0, 6.0, 7.0, 8.0], dev)?
let c3 = tensor.concatenate([c1, c2], 1)?
tensor.eval(c3)?
emit_ints("concat_shape", tensor.shape(c3)?)?
emit_floats("concat_values", tensor.read_f32(c3)?)?
tensor.close(c3)?
let c4 = tensor.from_f32([1, 4], [1.0, 2.0, 3.0, 4.0], dev)?
emit_str("concat_bad", match tensor.concatenate([c1, c4], 1) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
tensor.close(c4)?
tensor.close(c2)?
tensor.close(c1)?
let rsum = tensor.sum(m1, 1)?
tensor.eval(rsum)?
emit_floats("sum_values", tensor.read_f32(rsum)?)?
tensor.close(rsum)?
let rmax = tensor.max(m1, 0)?
tensor.eval(rmax)?
emit_floats("max_values", tensor.read_f32(rmax)?)?
tensor.close(rmax)?
let rarg = tensor.argmax(m1, -1)?
tensor.eval(rarg)?
emit_ints("argmax_shape", tensor.shape(rarg)?)?
emit_str("argmax_dtype", tensor.dtype(rarg)?)?
let argu = tensor.astype(rarg, "u32")?
tensor.eval(argu)?
emit_ints("argmax_values", tensor.read_u32(argu)?)?
tensor.close(argu)?
tensor.close(rarg)?

let v4 = tensor.from_f32([4], [0.5, -1.5, 2.25, 0.75], dev)?
let r0sum = tensor.sum(v4, 0)?
tensor.eval(r0sum)?
emit_ints("rank0_sum_shape", tensor.shape(r0sum)?)?
emit_floats("rank0_sum", tensor.read_f32(r0sum)?)?
tensor.close(r0sum)?
let r0max = tensor.max(v4, 0)?
tensor.eval(r0max)?
emit_ints("rank0_max_shape", tensor.shape(r0max)?)?
emit_floats("rank0_max", tensor.read_f32(r0max)?)?
tensor.close(r0max)?
let r0arg = tensor.argmax(v4, 0)?
tensor.eval(r0arg)?
emit_ints("rank0_argmax_shape", tensor.shape(r0arg)?)?
let r0argu = tensor.astype(r0arg, "u32")?
tensor.eval(r0argu)?
emit_ints("rank0_argmax", tensor.read_u32(r0argu)?)?
tensor.close(r0argu)?
tensor.close(r0arg)?
tensor.close(v4)?

# Unary and binary elementwise
let e1 = tensor.from_f32([4], [0.25, -0.5, 1.0, -1.5], dev)?
let e2 = tensor.from_f32([4], [2.0, 3.0, 4.0, 5.0], dev)?
let e3 = tensor.div(e1, e2)?
tensor.eval(e3)?
emit_floats("div_values", tensor.read_f32(e3)?)?
tensor.close(e3)?
let dz = tensor.from_f32([1], [0.0], dev)?
let do1 = tensor.from_f32([1], [1.0], dev)?
let dq = tensor.div(do1, dz)?
tensor.eval(dq)?
let divzero = match tensor.read_f32(dq) {
  Err(e) => e.message
  Ok(values) => json.encode(values)?
}
emit_str("div_by_zero", divzero)?
tensor.close(dq)?
tensor.close(do1)?
tensor.close(dz)?
let neg = tensor.negative(e1)?
tensor.eval(neg)?
emit_floats("unary_negative", tensor.read_f32(neg)?)?
tensor.close(neg)?
let sig = tensor.sigmoid(e1)?
tensor.eval(sig)?
emit_floats("unary_sigmoid", tensor.read_f32(sig)?)?
tensor.close(sig)?
let ex = tensor.exp(e1)?
tensor.eval(ex)?
emit_floats("unary_exp", tensor.read_f32(ex)?)?
tensor.close(ex)?
let lo = tensor.log(e2)?
tensor.eval(lo)?
emit_floats("unary_log", tensor.read_f32(lo)?)?
tensor.close(lo)?
let sq = tensor.sqrt(e2)?
tensor.eval(sq)?
emit_floats("unary_sqrt", tensor.read_f32(sq)?)?
tensor.close(sq)?
let th = tensor.tanh(e1)?
tensor.eval(th)?
emit_floats("unary_tanh", tensor.read_f32(th)?)?
tensor.close(th)?
tensor.close(e1)?
tensor.close(e2)?

let f1 = tensor.from_f32([2], [0.1, -96.0], dev)?
let h1 = tensor.astype(f1, "f16")?
let f2 = tensor.astype(h1, "f32")?
tensor.eval(f2)?
emit_floats("astype_f16_roundtrip", tensor.read_f32(f2)?)?
tensor.close(f2)?
tensor.close(h1)?
tensor.close(f1)?

let flat6 = tensor.from_f32([6], [1.0,1.0,1.0,1.0,1.0,1.0], dev)?
emit_str("shape_mismatch_add", match tensor.add(m1, flat6) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
tensor.close(flat6)?
let w23 = tensor.from_u32([2, 3], [0,0,0,0,0,0], dev)?
emit_str("dtype_mismatch_add", match tensor.add(m1, w23) {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
tensor.close(w23)?
tensor.close(m1)?
tensor.close(m2)?

if dev == "gpu" {
  let cpu_t = tensor.from_f32([1], [1.0], "cpu")?
  let gpu_t = tensor.from_f32([1], [2.0], "gpu")?
  emit_str("device_mismatch_add", match tensor.add(cpu_t, gpu_t) {
    Err(e) => e.message
    Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
  })?
  tensor.close(cpu_t)?
  tensor.close(gpu_t)?
}

# Quantized affine 4, 5, 6 on small rows
for bits in [4, 5, 6] {
  let rows = 2
  let cols = 128
  let groups = cols / 64
  let packed = tensor.from_u32([rows, cols * bits / 32], packed_rows(rows, groups, bits), dev)?
  let scales = tensor.from_f32([rows, groups], group_scales(rows, groups), dev)?
  let biases = tensor.from_f32([rows, groups], group_biases(rows, groups), dev)?
  let deq = tensor.dequantize(packed, scales, biases, bits, 64, "affine")?
  tensor.eval(deq)?
  let suffix = f"{bits}"
  emit_ints(f"affine{suffix}_deq_shape", tensor.shape(deq)?)?
  emit_floats(f"affine{suffix}_deq", tensor.read_f32(deq)?)?
  let x = tensor.from_f32([1, cols], [((i % 7) - 3).float() for i in range(cols)], dev)?
  let mm = tensor.quantized_matmul(x, packed, scales, biases, true, bits, 64, "affine")?
  tensor.eval(mm)?
  emit_ints(f"affine{suffix}_mm_shape", tensor.shape(mm)?)?
  emit_floats(f"affine{suffix}_mm", tensor.read_f32(mm)?)?
  tensor.close(mm)?
  tensor.close(x)?
  tensor.close(deq)?
  tensor.close(biases)?
  tensor.close(scales)?
  tensor.close(packed)?
}

# Quantized argument errors
let qpacked = tensor.from_u32([2, 16], packed_rows(2, 2, 4), dev)?
let qscales = tensor.from_f32([2, 2], group_scales(2, 2), dev)?
let qbiases = tensor.from_f32([2, 2], group_biases(2, 2), dev)?
emit_str("quant_bits_bad", match tensor.dequantize(qpacked, qscales, qbiases, 3, 64, "affine") {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
emit_str("quant_mode_bad", match tensor.dequantize(qpacked, qscales, qbiases, 4, 64, "mxfp4") {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
let u32x = tensor.from_u32([1, 128], [1 for i in range(128)], dev)?
emit_str("quant_activation_dtype", match tensor.quantized_matmul(u32x, qpacked, qscales, qbiases, true, 4, 64, "affine") {
  Err(e) => e.message
  Ok(t) => {
    tensor.close(t)?
    "UNEXPECTED"
  }
})?
tensor.close(u32x)?
tensor.close(qbiases)?
tensor.close(qscales)?
tensor.close(qpacked)?

# Production-width quantized matmul on small rows
let w6656 = tensor.from_u32([1, 6656 * 5 / 32], packed_rows(1, 104, 5), dev)?
let s6656 = tensor.from_f32([1, 104], group_scales(1, 104), dev)?
let b6656 = tensor.from_f32([1, 104], group_biases(1, 104), dev)?
let x6656 = tensor.from_f32([1, 6656], [((i % 5) - 2).float() for i in range(6656)], dev)?
let mm6656 = tensor.quantized_matmul(x6656, w6656, s6656, b6656, true, 5, 64, "affine")?
tensor.eval(mm6656)?
emit_floats("production_6656", tensor.read_f32(mm6656)?)?
tensor.close(mm6656)?
tensor.close(x6656)?
tensor.close(b6656)?
tensor.close(s6656)?
tensor.close(w6656)?

let w19968 = tensor.from_u32([1, 19968 * 6 / 32], packed_rows(1, 312, 6), dev)?
let s19968 = tensor.from_f32([1, 312], group_scales(1, 312), dev)?
let b19968 = tensor.from_f32([1, 312], group_biases(1, 312), dev)?
let x19968 = tensor.from_f32([1, 19968], [((i % 5) - 2).float() for i in range(19968)], dev)?
let mm19968 = tensor.quantized_matmul(x19968, w19968, s19968, b19968, true, 6, 64, "affine")?
tensor.eval(mm19968)?
emit_floats("production_19968", tensor.read_f32(mm19968)?)?
tensor.close(mm19968)?
tensor.close(x19968)?
tensor.close(b19968)?
tensor.close(s19968)?
tensor.close(w19968)?

# Safetensors container
let files = fs.open_root(p".")?
let loaded = tensor.load_safetensors(files, p"valid.safetensors", dev)?
emit_ints("st_keys_len", [loaded.len()])?
emit_str("st_names", json.encode(loaded.keys())?)?
let ta = loaded.get("a")?
let tb = loaded.get("b")?
emit_str("st_a_dtype", tensor.dtype(ta)?)?
emit_ints("st_a_shape", tensor.shape(ta)?)?
tensor.eval(ta)?
emit_floats("st_a_values", tensor.read_f32(ta)?)?
emit_str("st_b_dtype", tensor.dtype(tb)?)?
emit_ints("st_b_shape", tensor.shape(tb)?)?
tensor.eval(tb)?
emit_ints("st_b_values", tensor.read_u32(tb)?)?
for name in loaded.keys() {
  let item = loaded.get(name)?
  tensor.close(item)?
}

let empty_range = tensor.load_safetensors(files, p"valid-empty-range.safetensors", dev)?
emit_str("st_valid_empty_range_names", json.encode(empty_range.keys())?)?
for name in empty_range.keys() {
  let item = empty_range.get(name)?
  tensor.close(item)?
}

for bad in ["bad-truncated.safetensors", "bad-header-len.safetensors", "bad-json.safetensors",
             "bad-offset.safetensors", "bad-dtype.safetensors", "bad-size.safetensors",
             "bad-overlap.safetensors", "bad-hole.safetensors", "bad-trailing.safetensors",
             "bad-duplicate.safetensors", "empty.safetensors", "bad-header-bounds.safetensors",
             "missing.safetensors"] {
  let result = match tensor.load_safetensors(files, fp"{bad}".require(RelPath)?, dev) {
    Err(e) => e.message
    Ok(m) => {
      for name in m.keys() {
        let item = m.get(name)?
        tensor.close(item)?
      }
      "UNEXPECTED"
    }
  }
  emit_str("st_" + bad, result)?
}
files.close()?
