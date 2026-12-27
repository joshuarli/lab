##! Unchanged sort operator input projections and bit-exact original value witness.
use src.contracts.failure
use src.contracts.schema
use src.contracts.transaction
use src.contracts.value
use src.rel.operators.sort
use lab96_layout as rows

## Original coherent limits with full existing 4,000 row fixture admitted.
export pure limits(sorted: Int = 10000) -> transaction.Limits {
  transaction.Limits(value_bytes: 1000000, sql_bytes: 10000000, expression_depth: 200, compound_terms: 200,
    columns: 500, parameters: 200, trigger_depth: 20, dirty_pages: 1000, sort_rows: sorted)
}

## Original i1 complete key ordering: a ASC, b RTRIM DESC, rowid ASC.
export pure t_keys() -> List[sort.SortKey] {
  [sort.SortKey(column: 0,collation: value.Binary,direction: sort.Ascending,nulls: sort.NullsFirst),
   sort.SortKey(column: 1,collation: value.RTrim,direction: sort.Descending,nulls: sort.NullsLast),
   sort.SortKey(column: 2,collation: value.Binary,direction: sort.Ascending,nulls: sort.NullsFirst)]
}

## Original w primary ordering: y NOCASE DESC then x ASC.
export pure w_keys() -> List[sort.SortKey] {
  [sort.SortKey(column: 0,collation: value.NoCase,direction: sort.Descending,nulls: sort.NullsLast),
   sort.SortKey(column: 1,collation: value.Binary,direction: sort.Ascending,nulls: sort.NullsFirst)]
}

pure rowid_value(id: Int?) -> value.Value {
  if id == null { value.SqlNull } else { value.SqlInt(id ?? 0) }
}

## Existing exact input projections over retained boxed schema rows.
export stream boxed(input: List[schema.Row], table: Str) -> Stream[List[value.Value]] {
  for row in input {
    if table == "t" { yield [row.values[0],row.values[1],rowid_value(row.rowid)] } else { yield [row.values[1],row.values[0],row.values[2]] }
  }
}

## Same typed exact cell demands, no whole-row reconstruction.
export stream packed(input: rows.Arena, table: Str) -> Stream[List[value.Value]] {
  for i in range(input.rowids.len()) {
    if table == "t" { yield [rows.cell_at(input,i,0),rows.cell_at(input,i,1),rowid_value(input.rowids[i])] } else { yield [rows.cell_at(input,i,1),rows.cell_at(input,i,0),rows.cell_at(input,i,2)] }
  }
}

## Collect original sort or raw projected rows (original stream error propagation).
export proc collect(input: Stream[List[value.Value]]) -> Result[List[List[value.Value]], failure.DbError] {
  var out: List[List[value.Value]] = []
  for row in input { out += [row] }
  Ok(out)
}

## Full actual stored table row snapshot.
export proc collect_table(input: Stream[schema.Row]) -> Result[List[schema.Row], failure.DbError] {
  var out: List[schema.Row] = []
  for row in input { out += [row] }
  Ok(out)
}

pure real_bits(value_in: Float) -> Bytes {
  bytes.pack_float(value_in, "binary64", "big") ?? b""
}

## Exact original independent class and real-bit comparator.
export pure same_value(left: value.Value, right: value.Value) -> Bool {
  match left {
    value.SqlNull => match right { value.SqlNull => true, else => false },
    value.SqlInt(left_integer) => match right { value.SqlInt(right_integer) => left_integer == right_integer, else => false },
    value.SqlReal(left_real) => match right { value.SqlReal(right_real) => real_bits(left_real) == real_bits(right_real), else => false },
    value.SqlText(left_text) => match right { value.SqlText(right_text) => left_text == right_text, else => false },
    value.SqlBlob(left_blob) => match right { value.SqlBlob(right_blob) => left_blob == right_blob, else => false },
  }
}

## Exact original independent raw class display, real bit hex.
export pure show_value(item: value.Value) -> Str {
  match item {
    value.SqlNull => "NULL",
    value.SqlInt(integer) => f"I:{integer}",
    value.SqlReal(real_value) => "R:" + real_bits(real_value).hex(),
    value.SqlText(data) => "T:" + data.hex(),
    value.SqlBlob(data) => "B:" + data.hex(),
  }
}


## Complete raw typed row vector exact, not structural float equality.
export pure same_row(left: List[value.Value], right: List[value.Value]) -> Bool {
  if left.len() != right.len() { return false }
  for i in range(left.len()) { if !same_value(left[i],right[i]) { return false } }
  true
}

## Actual full ordered row vectors exact.
export pure same_rows(left: List[List[value.Value]], right: List[List[value.Value]]) -> Bool {
  if left.len() != right.len() { return false }
  for i in range(left.len()) { if !same_row(left[i],right[i]) { return false } }
  true
}

## Emit every original sorted projected key using exact class/bit witness.
export proc emit(input: Stream[List[value.Value]], keys: List[sort.SortKey]) -> Result[Unit, failure.DbError] {
  for row in sort.sort(input,keys,limits()) {
    print ([show_value(cell) for cell in row].join("|"))
  }
  Ok(())
}
