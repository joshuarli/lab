error Fault =
  Broken(message: Str)
let value = Fault.Broken(message: "x")
print $value.message
