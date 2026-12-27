type Patch = {id: Int, at: Int, data: Bytes}

var events: List[Str] = []
var paths: List[Path] = []

pure valid(n: Int, item: Patch) -> Bool {
  n >= 0 and item.at >= 0 and item.at <= n and item.data.len() <= n - item.at
}
pure disjoint(n: Int, items: List[Patch]) -> Bool {
  for item in items {
    if !valid(n, item) { return false }
  }
  let ordered = items |> sort-by .at
  var cursor = 0
  for item in ordered {
    continue when item.data.len() == 0
    if item.at < cursor { return false }
    cursor = item.at + item.data.len()
  }
  true
}
proc root_prepare(item: Patch, bad: Int) -> Result[Patch] {
  let root = fs.tempdir_in(p"./scratch")?
  paths += [root.host_path()?]
  root.write(p"marker", f"{item.id}")
  events += [f"root:{item.id}"]
  defer {
    let marker = root.read_text(p"marker")?
    assert marker == f"{item.id}"
    events += [f"root-defer:{item.id}"]
  }
  if item.id == bad { fail f"fault:{item.id}" }
  item
}
proc prepare(item: Patch, bad: Int, mode: Str) -> Result[Patch] {
  if mode == "root" { return root_prepare(item, bad) }
  events += [f"prepare:{item.id}"]
  if mode == "signal" { print f"prepare:{item.id}" }
  defer {
    events += [f"defer:{item.id}"]
    if mode == "signal" { print f"defer:{item.id}" }
  }
  if mode == "signal" and item.id == 1 {
    print "ready"
    p"./ready".write("ready")
    time.sleep(8s)
  }
  if item.id == bad { fail f"fault:{item.id}" }
  item
}
proc reference(n: Int, items: List[Patch], bad: Int, mode: Str) -> Result[Bytes] {
  defer {
    events += ["outer"]
    if mode == "signal" { print "outer" }
  }
  var out = bytes.zero(n)?
  for item in items {
    let staged = prepare(item, bad, mode)?
    let changed = bytes.with_bytes(out, staged.at, staged.data)
    if changed == null { fail f"bounds:{staged.id}" }
    out = changed ?? out
  }
  out
}
proc planned(n: Int, items: List[Patch], bad: Int, mode: Str) -> Result[Bytes] {
  if !disjoint(n, items) { return reference(n, items, bad, mode) }
  defer {
    events += ["outer"]
    if mode == "signal" { print "outer" }
  }
  let reservation = bytes.zero(n)?
  assert reservation.len() == n
  var frozen: List[Patch] = []
  for item in items {
    let staged = prepare(item, bad, mode)?
    if !valid(n, staged) { fail f"bounds:{staged.id}" }
    frozen += [staged]
  }
  let ordered = frozen |> sort-by .at
  var parts: List[Bytes] = []
  var cursor = 0
  for item in ordered {
    continue when item.data.len() == 0
    assert item.at >= cursor
    parts += [bytes.zero(item.at - cursor)?, item.data]
    cursor = item.at + item.data.len()
  }
  parts += [bytes.zero(n - cursor)?]
  bytes.concat(parts)
}
proc report(outcome: Result[Bytes]) {
  match outcome {
    Ok(value) => print f"ok:{value.hex()}"
    Err(e) => print f"err:{e.message}"
  }
  print events.join(",")
  for p in paths { assert !p.exists()? }
  if !paths.is_empty() { print f"removed:{paths.len()}" }
}
proc feedback(early: Bool) -> Result[Unit] {
  var out = bytes.zero(4)?
  let saved = out
  let before = out[..1]
  out = bytes.with_bytes(out, 0, b"\x07") ?? out
  let patch = if early { before } else { out[..1] }
  out = bytes.with_bytes(out, 2, patch) ?? out
  print f"image:{out.hex()}; old:{saved.hex()}"
}
let mode = args[0]
let bad = args[1].parse_int() ?? -1
let backing = b"\x00\x01\x02\x09"
let left = backing[1..3]
let right = backing[3..4]
let items = [Patch(id: 0, at: 4, data: right), Patch(id: 1, at: 0, data: left), Patch(id: 2, at: 5, data: b"")]
let overlap = [Patch(id: 0, at: 1, data: b"\x02\x03"), Patch(id: 1, at: 2, data: b"\x09")]
let malformed = [Patch(id: 0, at: 6, data: b"\x02"), Patch(id: 1, at: -1, data: b"\x03")]
let empty = [Patch(id: 0, at: 0, data: b"")]
match mode {
  "ref" => { report(reference(5, items, bad, "")) }
  "plan" => { report(planned(5, items, bad, "")) }
  "root-ref" => { report(reference(5, items, bad, "root")) }
  "root-plan" => { report(planned(5, items, bad, "root")) }
  "overlap-ref" => { report(reference(4, overlap, -1, "")) }
  "overlap-plan" => { report(planned(4, overlap, -1, "")) }
  "invalid-ref" => { report(reference(5, malformed, -1, "")) }
  "invalid-plan" => { report(planned(5, malformed, -1, "")) }
  "invalid-sorted" => { report(reference(5, malformed |> sort-by .at, -1, "")) }
  "empty-ref" => { report(reference(0, empty, -1, "")) }
  "empty-plan" => { report(planned(0, empty, -1, "")) }
  "negative-ref" => { report(reference(-1, empty, -1, "")) }
  "negative-plan" => { report(planned(-1, empty, -1, "")) }
  "feedback" => { feedback(false)? }
  "feedback-early" => { feedback(true)? }
  "signal-ref" => { report(reference(5, items, -1, "signal")) }
  "signal-plan" => { report(planned(5, items, -1, "signal")) }
  "signal-short" => { report(reference(5, items[..1], -1, "signal")) }
  else => { assert false }
}
assert backing.hex() == "00010209" and left.hex() == "0102" and right.hex() == "09"
