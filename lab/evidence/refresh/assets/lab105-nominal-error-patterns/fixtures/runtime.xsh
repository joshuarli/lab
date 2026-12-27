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
pure flat_statement(r: Result[Int, a.Fault]) -> Str {
  var label = "unmatched"
  match r {
    Ok(v) => label = f"ok:{v}"
    Err(a.Fault.Shared {code}) if code == 1 => label = f"special:{code}"
    Err(a.Fault.Shared {code}) => label = f"shared:{code}"
    Err(is NotFound) => label = "missing"
  }
  label
}
pure union_label(r: Result[Int, Union[a.Fault, b.Fault]]) -> Str {
  match r {
    Ok(v) => f"ok:{v}"
    Err(problem) => match problem {
      left is a.Fault => match left {
        a.Fault.Shared {code} => f"a:{code}"
        a.Fault.Missing {message} => f"a:{message}"
      }
      right is b.Fault => match right {
        b.Fault.Shared {detail} => f"b:{detail}"
        b.Fault.Busy => "b:busy"
      }
    }
  }
}
for i in [0, 1, 2, 3, 4, 5] {
  let from_nested = nested(one(i))
  let from_flat = flat_statement(one(i))
  assert from_nested == from_flat
  print f"{from_nested}|{union_label(both(i))}"
}
