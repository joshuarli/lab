use alpha as a
use beta as b
type Failures = Union[a.Fault, b.Fault]
pure report(value: Failures) -> Str {
  match value {
    a.Fault.Shared {code} => { return f"alpha:{code}" }
    a.Fault.Missing {message} => { return f"missing:{message}" }
    b.Fault.Shared {detail} => { return f"beta:{detail}" }
    b.Fault.Busy => { return "busy" }
  }
}
let samples: List[Failures] = [a.Fault.Shared(code: 7), a.Fault.Missing(message: "gone"), b.Fault.Shared(detail: "seven"), b.Fault.Busy()]
for sample in samples { print report(sample) }
