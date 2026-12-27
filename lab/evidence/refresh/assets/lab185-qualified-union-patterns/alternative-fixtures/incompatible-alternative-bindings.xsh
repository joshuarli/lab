use alpha as a
use beta as b
type Failures = Union[a.Fault, b.Fault]
pure report(value: Failures) -> Str {
  match value {
    a.Fault.Shared {code} | a.Fault.Missing {message} => "alpha"
    b.Fault.Shared {detail} => detail
    b.Fault.Busy => "busy"
  }
}
