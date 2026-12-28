use alpha as a
use beta as b
use beta as alpha
type Failures = Union[a.Fault, b.Fault]
pure report(value: Failures) -> Str {
  match value {
    a.Fault.Shared {code} => f"alpha:{code}"
    a.Fault.Missing {message} => f"missing:{message}"
    b.Fault.Shared {detail} => f"beta:{detail}"
    b.Fault.Busy => "busy"
  }
}
