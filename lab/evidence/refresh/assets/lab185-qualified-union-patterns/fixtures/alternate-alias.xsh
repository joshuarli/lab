use alpha as a
use beta as b
use alpha as other
type Failures = Union[a.Fault, b.Fault]
pure report(value: Failures) -> Str {
  match value {
    other.Fault.Shared {code} => f"alpha:{code}"
    a.Fault.Missing {message} => f"missing:{message}"
    b.Fault.Shared {detail} => f"beta:{detail}"
    b.Fault.Busy => "busy"
  }
}
