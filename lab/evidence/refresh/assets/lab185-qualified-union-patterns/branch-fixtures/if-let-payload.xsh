use alpha as a
use beta as b
type Failures = Union[a.Fault, b.Fault]
pure read(value: Failures) -> Int {
  if let a.Fault.Shared {code} = value { return code }
  0
}
let aa: Failures = a.Fault.Shared(code: 7)
let bb: Failures = b.Fault.Shared(detail: "seven")
let am: Failures = a.Fault.Missing(message: "gone")
print read(aa)
print read(bb)
print read(am)
