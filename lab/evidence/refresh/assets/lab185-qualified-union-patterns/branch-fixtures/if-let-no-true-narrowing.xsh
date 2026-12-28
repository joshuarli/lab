use alpha as a
use beta as b
type Failures = Union[a.Fault, b.Fault]
pure narrowed(value: Failures) -> a.Fault {
  if let a.Fault.Shared {code} = value {
    let selected: a.Fault = value
    return selected
  }
  a.Fault.Missing(message: "fallback")
}
