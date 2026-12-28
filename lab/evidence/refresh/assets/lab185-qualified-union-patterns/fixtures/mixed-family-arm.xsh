use alpha as a
use beta as b
type Failures = Union[a.Fault, b.Fault]
pure report(value: Failures) -> Str {
  match value {
    left is a.Fault => "alpha-family"
    b.Fault.Shared {detail} => f"beta:{detail}"
    b.Fault.Busy => "busy"
  }
}
