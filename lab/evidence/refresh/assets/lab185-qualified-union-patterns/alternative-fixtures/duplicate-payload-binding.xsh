use many as m
use beta as b
type Failures = Union[m.Fault, b.Fault]
pure report(value: Failures) -> Str {
  match value {
    m.Fault.Pair {left: same, right: same} => f"{same}"
    b.Fault.Shared {detail} => detail
    b.Fault.Busy => "busy"
  }
}
