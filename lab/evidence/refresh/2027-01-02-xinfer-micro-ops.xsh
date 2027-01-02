proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc noop(a: Int, b: Int) -> Result[Int, Error] {
  Ok(a + b)
}

proc glimmer_like_get(weights: Map[Str, Tensor], key: Str) -> Result[Tensor, Error] {
  match weights.get(key) {
    Err(_) => Err(error.failure("missing")),
    Ok(value) => Ok(value)
  }
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let d = argv.get(0)?
  let a = tensor.from_f32([1, 4096], [0.5 for i in range(4096)], d)?
  let b = tensor.from_f32([1, 4096], [0.25 for i in range(4096)], d)?
  # warm
  let w = tensor.add(a, b)?
  tensor.eval(w)?
  let t0 = time.now()
  var x = a
  for i in range(2000) {
    x = tensor.add(x, b)?
  }
  let t1 = time.now()
  emit("add_per_op_us", ((t1 - t0).float() / 2000.0))?  
  let t2 = time.now()
  var s = 0
  for i in range(2000) {
    s = (noop(s, 1)?)
  }
  let t3 = time.now()
  emit("proc_call_us", ((t3 - t2).float() / 2000.0))?   
  let t4 = time.now()
  var holder = a
  let m = map.empty()
  let m2 = m.set("language_model.model.layers.0.self_attn.q_proj.weight", a)
  for i in range(2000) {
    holder = (glimmer_like_get(m2, "language_model.model.layers.0.self_attn.q_proj.weight")?)
  }
  let t5 = time.now()
  emit("map_get_us", ((t5 - t4).float() / 2000.0))?
  tensor.close(holder)?
  let h = tensor.from_f32([1, 32, 128], [0.01 * (i % 7).float() for i in range(4096)], d)?
  let nw = tensor.from_f32([128], [1.0 for i in range(128)], d)?
  let ones = tensor.from_f32([128], [1.0 for i in range(128)], d)?
  let _w0 = tensor.rms_norm(h, 1.0e-5)?
  let t6 = time.now()
  var r = h
  for i in range(500) {
    r = tensor.rms_norm(r, 1.0e-5)?
  }
  let t7 = time.now()
  emit("rms_norm_compiled_per_call_us", ((t7 - t6).float() * 1000.0 / 500.0))?
  let _c0 = tensor.centered_rms_norm(h, nw, ones, 1.0e-5)?
  let t8 = time.now()
  var c = h
  for i in range(500) {
    c = tensor.centered_rms_norm(c, nw, ones, 1.0e-5)?
  }
  let t9 = time.now()
  emit("centered_compiled_per_call_us", ((t9 - t8).float() * 1000.0 / 500.0))?
  let t10 = time.now()
  var mm = h
  for i in range(500) {
    mm = tensor.mul(mm, mm)?
    mm = tensor.sum(mm, -1)?
  }
  let t11 = time.now()
  emit("plain_2ops_per_iter_us", ((t11 - t10).float() * 1000.0 / 500.0))?
  Ok(())
}
