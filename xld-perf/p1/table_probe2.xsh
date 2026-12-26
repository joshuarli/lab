##! Iteration, index and slice costs for dense-table element shapes on current XSH.
##! Usage: xsht runtime-stats --json out.json table_probe2.xsh -- KIND N
##! KIND: sum_ints, sum_opts, iter_rows, slice_row, mutate_rows

proc main() {
  let kind = if args.is_empty() { "sum_ints" } else { args[0] }
  let n = if args.len() > 1 { args[1] as Int } else { 1000000 }
  var total: Int = 0
  if kind == "sum_ints" {
    let xs = [i for i in range(n)]
    for x in xs { total += x }
  } else if kind == "sum_opts" {
    let xs: List[Int?] = [if i % 3 == 0 { null } else { i } for i in range(n)]
    for x in xs { total += x ?? 0 }
  } else if kind == "iter_rows" {
    let rows: List[List[Int?]] = [[if (i + j) % 3 == 0 { null } else { j } for j in range(40)] for i in range(n)]
    for row in rows { for x in row { total += x ?? 0 } }
  } else if kind == "slice_row" {
    let rows: List[List[Int?]] = [[if (i + j) % 3 == 0 { null } else { j } for j in range(40)] for i in range(n)]
    for k in range(10000) {
      let part = rows[k % n][4..20]
      total += part.len()
    }
  } else if kind == "mutate_rows" {
    var rows: List[List[Int?]] = [[if (i + j) % 3 == 0 { null } else { j } for j in range(40)] for i in range(n)]
    for k in range(10000) {
      rows[k % n][2] = k
    }
    total = rows[0][2] ?? 0
  }
  print f"total={total}"
}
main()
