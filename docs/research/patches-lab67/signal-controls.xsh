type Item = {value: Int}
var events: List[Str] = []
var paths: List[Path] = []

proc pred(x: Int, bad: Int) -> Result[Bool] {
  events += [f"pred:{x}"]
  defer { events += [f"defer:{x}"] }
  if x == bad { fail f"fault:{x}" }
  x == 1
}

proc materialized(xs: List[Int], bad: Int) -> Result[Bool] {
  defer { events += ["outer"] }
  ![x for x in xs if pred(x, bad)?].is_empty()
}
proc flag_all(xs: List[Int], bad: Int) -> Result[Bool] {
  defer { events += ["outer"] }
  var seen = false
  for x in xs {
    let yes = pred(x, bad)?
    if yes { seen = true }
  }
  seen
}
proc flag_short(xs: List[Int], bad: Int) -> Result[Bool] {
  defer { events += ["outer"] }
  for x in xs {
    if pred(x, bad)? { return true }
  }
  false
}
proc produce(x: Int, bad: Int) -> Result[Item] {
  events += [f"produce:{x}"]
  defer { events += [f"producer-defer:{x}"] }
  if x == bad { fail f"fault:{x}" }
  Item(value: x + 1)
}
proc consume(row: Item) {
  events += [f"consume:{row.value}"]
}
proc staged(xs: List[Int], bad: Int) -> Result[Int] {
  defer { events += ["outer"] }
  let raised = [produce(x, bad)? for x in xs]
  for row in raised { consume(row) }
  raised.len()
}
proc mixed(xs: List[Int], bad: Int) -> Result[Int] {
  defer { events += ["outer"] }
  var count = 0
  for x in xs {
    consume(produce(x, bad)?)
    count += 1
  }
  count
}
proc report_bool(outcome: Result[Bool]) {
  match outcome {
    Ok(value) => print f"ok:{value}"
    Err(e) => print f"err:{e.message}"
  }
  print events.join(",")
}
proc report_int(outcome: Result[Int]) {
  match outcome {
    Ok(value) => print f"ok:{value}"
    Err(e) => print f"err:{e.message}"
  }
  print events.join(",")
}
proc deferred_snapshot(bad: Bool) {
  var old = Item(value: 7)
  defer { print f"defer:{old.value}" }
  let retained = old
  if bad {
    old.value += 1
    print f"result:{old.value}; retained:{retained.value}"
  } else {
    var next = old
    next.value += 1
    print f"result:{next.value}; retained:{retained.value}"
  }
}
proc interrupt_pred(x: Int) -> Bool {
  print f"visit:{x}"
  defer { print f"cleanup:{x}" }
  if x == 2 {
    print "ready"
    p"./ready".write("ready")
    time.sleep(8s)
  }
  x == 1
}
proc interrupt_list() {
  defer { print "outer" }
  let result = ![x for x in [1, 2] if interrupt_pred(x)].is_empty()
  print f"ok:{result}"
}
proc interrupt_all() {
  defer { print "outer" }
  var seen = false
  for x in [1, 2] {
    let yes = interrupt_pred(x)
    if yes { seen = true }
  }
  print f"ok:{seen}"
}
proc interrupt_short() {
  defer { print "outer" }
  for x in [1, 2] {
    if interrupt_pred(x) { print "ok:true"; return }
  }
  print "ok:false"
}

proc root_pred(x: Int, bad: Int) -> Result[Bool] {
  let root = fs.tempdir_in(p"./scratch")?
  paths += [root.host_path()?]
  root.write(p"marker", f"{x}")
  events += [f"root:{x}"]
  defer {
    let marker = root.read_text(p"marker")?
    assert marker == f"{x}"
    events += [f"root-defer:{x}"]
  }
  if x == bad { fail f"root-fault:{x}" }
  x == 1
}
proc root_materialized(bad: Int) -> Result[Bool] {
  defer { events += ["outer"] }
  ![x for x in [1, 2] if root_pred(x, bad)?].is_empty()
}
proc root_all(bad: Int) -> Result[Bool] {
  defer { events += ["outer"] }
  var seen = false
  for x in [1, 2] {
    let yes = root_pred(x, bad)?
    if yes { seen = true }
  }
  seen
}
proc root_short(bad: Int) -> Result[Bool] {
  defer { events += ["outer"] }
  for x in [1, 2] {
    if root_pred(x, bad)? { return true }
  }
  false
}
proc root_report(outcome: Result[Bool]) {
  report_bool(outcome)
  for path in paths { assert !path.exists()? }
  print f"removed:{paths.len()}"
}

let mode = args[0]
let bad = args[1].parse_int() ?? 0
match mode {
  "list" => { report_bool(materialized([1, 2, 3], bad)) }
  "all" => { report_bool(flag_all([1, 2, 3], bad)) }
  "short" => { report_bool(flag_short([1, 2, 3], bad)) }
  "stage" => { report_int(staged([1, 2, 3], bad)) }
  "mix" => { report_int(mixed([1, 2, 3], bad)) }
  "root-list" => { root_report(root_materialized(bad)) }
  "root-all" => { root_report(root_all(bad)) }
  "root-short" => { root_report(root_short(bad)) }
  "snapshot" => { deferred_snapshot(false) }
  "overwrite" => { deferred_snapshot(true) }
  "interrupt-list" => { interrupt_list() }
  "interrupt-all" => { interrupt_all() }
  "interrupt-short" => { interrupt_short() }
  else => { assert false }
}
