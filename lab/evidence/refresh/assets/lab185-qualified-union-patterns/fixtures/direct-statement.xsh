use alpha as a
use beta as b
type Failures = Union[a.Fault, b.Fault]
proc report(value: Failures) [io] {
  match value {
    a.Fault.Shared {code} => print f"alpha:{code}"
    a.Fault.Missing {message} => print f"missing:{message}"
    b.Fault.Shared {detail} => print f"beta:{detail}"
    b.Fault.Busy => print "busy"
  }
  print "done"
}
