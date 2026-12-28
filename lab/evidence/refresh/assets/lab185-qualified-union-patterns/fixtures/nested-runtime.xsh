use alpha as a
use beta as b
type Failures = Union[a.Fault, b.Fault]
pure report(value: Failures) -> Str {
  match value {
    left is a.Fault => match left {
      a.Fault.Shared {code} => f"alpha:{code}"
      a.Fault.Missing {message} => f"missing:{message}"
    }
    right is b.Fault => match right {
      b.Fault.Shared {detail} => f"beta:{detail}"
      b.Fault.Busy => "busy"
    }
  }
}
let samples: List[Failures] = [a.Fault.Shared(code: 7), a.Fault.Missing(message: "gone"), b.Fault.Shared(detail: "seven"), b.Fault.Busy()]
for sample in samples { print report(sample) }
