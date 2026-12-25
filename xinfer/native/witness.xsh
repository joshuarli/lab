proc sum_after_close() -> Result[Tensor] {
  let a = tensor.from_f32([2], [1.0, 2.0], "cpu")?
  let b = tensor.from_f32([2], [3.0, -2.0], "cpu")?
  let total = tensor.add(a, b)?
  tensor.close(a)?
  tensor.close(b)?
  total
}

let sum = sum_after_close()?
match tensor.read_f32(sum) {
  Err(e) => print (e.message)
  Ok(_) => exit 1
}
tensor.eval(sum)?
print (json.encode(tensor.read_f32(sum)?)?)
let alias = sum
tensor.close(sum)?
match tensor.eval(alias) {
  Err(e) => print (e.message)
  Ok(_) => exit 1
}

let a = tensor.from_f32([2, 2], [1.25, 0.5, -2.0, 16777216.0], "cpu")?
let b = tensor.from_f32([2, 2], [0.25, -1.0, 3.0, 1.0], "cpu")?
let c = tensor.add(a, b)?
let d = tensor.add(c, c)?
tensor.close(c)?
tensor.eval(d)?
print (json.encode(tensor.read_f32(d)?)?)
tensor.close(d)?

let flat = tensor.from_f32([4], [0.0, 1.0, 2.0, 3.0], "cpu")?
match tensor.add(a, flat) {
  Err(e) => print (e.message)
  Ok(_) => exit 1
}
match tensor.from_f32([1, 2], [0.0], "cpu") {
  Err(e) => print (e.message)
  Ok(_) => exit 1
}
match tensor.from_f32([0], [1.0], "cpu") {
  Err(e) => print (e.message)
  Ok(_) => exit 1
}
match tensor.from_f32([], [1.0], "cpu") {
  Err(e) => print (e.message)
  Ok(_) => exit 1
}
match tensor.from_f32([2147483647, 2147483647, 8], [1.0], "cpu") {
  Err(e) => print (e.message)
  Ok(_) => exit 1
}
match tensor.from_f32([1], [1.0e100], "cpu") {
  Err(e) => print (e.message)
  Ok(_) => exit 1
}
let large = tensor.from_f32([1], [3.0e38], "cpu")?
let overflow = tensor.add(large, large)?
tensor.eval(overflow)?
match tensor.read_f32(overflow) {
  Err(e) => print (e.message)
  Ok(_) => exit 1
}
let stale = with t = tensor.from_f32([1], [3.0], "cpu")? { t }?
with current = tensor.from_f32([1], [5.0], "cpu")? {
  match tensor.eval(stale) {
    Err(e) => print (e.message)
    Ok(_) => exit 1
  }
  tensor.close(current)?
}
