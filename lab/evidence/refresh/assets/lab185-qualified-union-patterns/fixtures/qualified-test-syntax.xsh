use alpha as a
use beta as b
type Failures = Union[a.Fault, b.Fault]
pure check(value: Failures) -> Bool { value is a.Fault.Shared }
