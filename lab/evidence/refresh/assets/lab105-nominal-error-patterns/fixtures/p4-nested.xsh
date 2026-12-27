use alpha as a
use beta as b
type Pair = {code: Int, note: Str}
error Local = Record(payload: Pair) | Other
pure one(flag: Int) -> Result[Int, a.Fault] {
  return Err(a.Fault.Shared(code: flag)) when flag <= 1
  return Err(a.Fault.Missing(message: "gone")) when flag == 2
  Ok(flag)
}
pure both(flag: Int) -> Result[Int, Union[a.Fault, b.Fault]] {
  return Err(a.Fault.Shared(code: flag)) when flag <= 1
  return Err(a.Fault.Missing(message: "gone")) when flag == 2
  return Err(b.Fault.Shared(detail: "bee")) when flag == 3
  return Err(b.Fault.Busy("busy")) when flag == 4
  Ok(flag)
}
pure local(flag: Bool) -> Result[Int, Local] {
  return Err(Local.Record(payload: Pair(code: 1, note: "note"))) when flag
  Err(Local.Other())
}
pure classify(r: Result[Int, Union[a.Fault, b.Fault]]) -> Str {
  match r {
    Ok(_) => "ok"
    Err(problem) => match problem {
      left is a.Fault => match left {
        a.Fault.Shared {code} => f"a:{code}"
        a.Fault.Missing {..} => "missing"
      }
      right is b.Fault => match right {
        b.Fault.Shared {detail} => detail
        b.Fault.Busy => "busy"
      }
    }
  }
}
