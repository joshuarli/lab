##! Memory/alloc probe for dense-table element costs on current XSH.
##! Usage: xsht runtime-stats --json out.json table_probe.xsh -- KIND N
##! KIND: ints, opts, rows (N rows x 40 Int?), row_big (N rows x 4000 Int?)

pure row_width(n: Int) -> Int { if n > 0 { 40 } else { 0 } }

proc main() {
  let kind = if args.is_empty() { "ints" } else { args[0] }
  let n = if args.len() > 1 { args[1] as Int } else { 1000000 }
  var total = 0
  if kind == "ints" {
    let xs = [i for i in range(n)]
    total = xs.len()
  } else if kind == "opts" {
    let xs: List[Int?] = [if i % 3 == 0 { null } else { i } for i in range(n)]
    total = xs.len()
  } else if kind == "rows" {
    let objects = [i for i in range(n)]
    let rows: List[List[Int?]] = [[if (i + j) % 3 == 0 { null } else { j } for j in range(40)] for i in objects]
    total = rows.len()
    total += (rows[0][0] ?? 1) - (rows[0][0] ?? 1)
  } else if kind == "rows_append" {
    var rows: List[List[Int?]] = []
    for i in range(n) {
      var row: List[Int?] = []
      for j in range(40) { row += [if (i + j) % 3 == 0 { null } else { j }] }
      rows += [row]
    }
    total = rows.len()
  } else if kind == "row_big" {
    let rows: List[List[Int?]] = [[if (i + j) % 3 == 0 { null } else { j } for j in range(4000)] for i in range(n)]
    total = rows.len()
  } else if kind == "read_index" {
    let rows: List[List[Int?]] = [[if (i + j) % 3 == 0 { null } else { j } for j in range(40)] for i in range(n)]
    for k in range(100000) { total += rows[k % n][k % 40] ?? 0 }
  }
  print f"total={total}"
}
main()
