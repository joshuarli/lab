pure bytes_mutation_invalid(data: Bytes) -> Bytes {
  var output = data
  output[0] = 0
  output
}
proc main() [io, error] {
  let output = bytes_mutation_invalid(b"x")
  print f"{output.len()}"
}
