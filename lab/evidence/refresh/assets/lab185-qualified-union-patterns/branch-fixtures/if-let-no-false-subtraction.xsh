use alpha as a
use beta as b
type Failures = Union[a.Fault, b.Fault]
pure narrowed(value: Failures) -> b.Fault {
  if let a.Fault.Shared {code} = value { return b.Fault.Busy() }
  value
}
