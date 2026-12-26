##! Reduced reproduction of aggregate copy costs in XSH.
##! Builds a record holding a List of rows and a Bytes blob, then runs one access
##! pattern chosen by args[0] and prints a checksum. xsht runtime-stats reports the
##! allocation count and bytes for each pattern; the Rust reference kernel prints
##! its own elapsed time and allocation totals for the same shapes.

type Row = {id: Int, name: Str, data: Bytes}
type Table = {rows: List[Row], blob: Bytes}

pure get_blob_len(t: Table) -> Int { t.blob.len() }

pure get_blob_byte(t: Table, at: Int) -> Int { t.blob.byte_at(at) ?? 0 }

pure get_row_id(t: Table, i: Int) -> Int { t.rows[i % 2048].id }

pure sum_blob(x: Bytes) -> Int {
  var total = 0
  for i in range(x.len()) { total += x.byte_at(i) ?? 0 }
  total
}

proc main() {
  let blob = bytes.from_ints([1 + i % 7 for i in range(4096)]) ?? b""
  var rows: List[Row] = []
  for i in range(2048) { rows += [Row(id: i, name: f"row{i}", data: b"0123456789abcdef")] }
  let table = Table(rows: rows, blob: blob)
  let mode = if args.is_empty() { "inline_blob_len" } else { args[0] }
  var acc = 0
  if mode == "inline_blob_len" {
    for i in range(2000) { acc += table.blob.len() }
  } else if mode == "inline_blob_byte" {
    for i in range(2000) { acc += table.blob.byte_at(i) ?? 0 }
  } else if mode == "inline_row_id" {
    for i in range(2000) { acc += table.rows[i % 2048].id }
  } else if mode == "call_blob_len" {
    for i in range(2000) { acc += get_blob_len(table) }
  } else if mode == "call_blob_byte" {
    for i in range(2000) { acc += get_blob_byte(table, i) }
  } else if mode == "call_row_id" {
    for i in range(2000) { acc += get_row_id(table, i) }
  } else if mode == "call_sum_blob" {
    for i in range(2000) { acc += sum_blob(table.blob) }
  } else if mode == "hoisted_field" {
    let blob = table.blob
    let rows = table.rows
    for i in range(2000) { acc += rows[i % 2048].id + (blob.byte_at(i) ?? 0) }
  }
  print f"acc={acc}"
}

main()
