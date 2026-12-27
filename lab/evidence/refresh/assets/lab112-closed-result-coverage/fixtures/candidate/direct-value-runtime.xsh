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
pure nested(r: Result[Int, a.Fault]) -> Str {
  match r {
    Ok(v) => f"ok:{v}"
    Err(problem) => match problem {
      a.Fault.Shared {code} if code == 1 => f"special:{code}"
      a.Fault.Shared {code} => f"shared:{code}"
      is NotFound => "missing"
    }
  }
}
pure direct_tail(r: Result[Int, a.Fault]) -> Str {
  match r {
    Ok(v) => f"ok:{v}"
    Err(a.Fault.Shared {code}) if code == 1 => f"special:{code}"
    Err(a.Fault.Shared {code}) => f"shared:{code}"
    Err(is NotFound) => "missing"
  }
}
proc observe(flag: Int) [io] -> Result[Int, a.Fault] {
  print f"subject:{flag}"
  one(flag)
}
proc gate(code: Int) [io] -> Bool {
  print f"guard:{code}"
  code == 1
}
proc direct_expr(flag: Int) [io] -> Str {
  let result = match observe(flag) {
    Ok(v) => f"ok:{v}"
    Err(a.Fault.Shared {code}) if gate(code) => f"special:{code}"
    Err(a.Fault.Shared {code}) => f"shared:{code}"
    Err(a.Fault.Missing {..}) => "missing"
  }
  result
}
for i in [0, 1, 2, 3, 4, 5] {
  let expected = nested(one(i))
  assert direct_tail(one(i)) == expected
  let observed = direct_expr(i)
  assert observed == expected
  print $observed
}
