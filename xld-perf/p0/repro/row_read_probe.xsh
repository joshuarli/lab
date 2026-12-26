##! Reduced reproduction of the xld layout row-clone cost.
##! Mirrors xld's two layout tables exactly: rows built by list comprehension
##! (xld src/layout/arrange.xsh:264) and then mutated by index assignment.
##! Usage: xsh row_read_probe.xsh -- MODE [OBJECTS [SECTIONS]]
##! Modes: base, row_len, cell, is_dead.

type Layout = {addresses: List[List[Int?]], positions: List[List[Int?]]}

pure build_layout(n: Int, sec: Int) -> Layout {
  var objects: List[Int] = [i for i in range(n)]
  var addresses: List[List[Int?]] = [[null for _ in range(sec)] for _ in objects]
  var positions: List[List[Int?]] = [[null for _ in range(sec)] for _ in objects]
  addresses[0][0] = 5
  positions[0][0] = 6
  Layout(addresses: addresses, positions: positions)
}

pure is_dead(layout: Layout, o: Int, i: Int) -> Bool {
  layout.addresses[o][i] == null and layout.positions[o][i] == null
}

proc main() {
  let mode = if args.is_empty() { "base" } else { args[0] }
  let n = if args.len() > 1 { args[1] as Int } else { 130 }
  let sec = if args.len() > 2 { args[2] as Int } else { 40 }
  let layout = build_layout(n, sec)
  var acc = 0
  if mode == "row_len" {
    for k in range(2000) { acc += layout.addresses[k % n].len() }
  } else if mode == "cell" {
    for k in range(2000) { if layout.addresses[k % n][k % sec] == null { acc += 1 } }
  } else if mode == "is_dead" {
    for k in range(2000) { if is_dead(layout, k % n, k % sec) { acc += 1 } }
  }
  print f"acc={acc}"
}

main()
