use alpha as a
proc show(r: Result[Int, a.Fault]) [io] {
  match r {
    Err(a.Fault.Shared {code}) => print $code
  }
}
