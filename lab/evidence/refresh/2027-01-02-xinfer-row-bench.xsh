proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc argmax_get(row: List[Float]) -> Result[Int, Error] {
  var best = 0
  var top = row.get(0)?
  for i in range(row.len()) {
    let value = row.get(i)?
    if value > top {
      best = i
      top = value
    }
  }
  Ok(best)
}

proc argmax_iter(row: List[Float]) -> Result[Int, Error] {
  var best = 0
  var top = -1.0e30
  var idx = 0
  for value in row {
    if value > top {
      best = idx
      top = value
    }
    idx += 1
  }
  Ok(best)
}

proc argmax_get_mut(row: List[Float]) -> Result[Int, Error] {
  let n = row.len()
  var best = 0
  var top = row.get(0)?
  var i = 1
  while i < n {
    let value = row.get(i)?
    if value > top {
      best = i
      top = value
    }
    i += 1
  }
  Ok(best)
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let dev = argv.get(0)?
  let n = 202048
  let raw = tensor.from_f32([1, n], [((i * 37) % 1000).float() * 0.001 for i in range(n)], dev)?
  let bf = tensor.astype(raw, "bf16")?
  let row32 = tensor.astype(bf, "f32")?
  tensor.eval(row32)?
  let row = tensor.read_f32(row32)?
  emit("len", row.len())?
  for trial in range(2) {
    let t0 = time.now()
    let a = argmax_get(row)?
    let t1 = time.now()
    let b = argmax_iter(row)?
    let t2 = time.now()
    let c = argmax_get_mut(row)?
    let t3 = time.now()
    emit(f"t{trial}.get_ms", t1 - t0)?
    emit(f"t{trial}.iter_ms", t2 - t1)?
    emit(f"t{trial}.while_ms", t3 - t2)?
    emit(f"t{trial}.best", [a, b, c])?
  }
  let am = tensor.argmax(row32, -1)?
  tensor.eval(am)?
  let u = tensor.read_u32(am)?
  emit("tensor_argmax_dtype", tensor.dtype(am)?)?
  emit("tensor_argmax", u)?
  Ok(())
}
