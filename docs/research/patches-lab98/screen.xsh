##! Reference comparison of the native window operator with SQLite 3.54.1 over fixed and seeded random frames.

use src.contracts.failure
use src.contracts.transaction
use src.contracts.value
use src.rel.operators.sort
use src.rel.operators.window
use sqlite

type SqlCell = Union[Int, Float, Str, Bytes]?
type Tally = {comparisons: Int, mismatches: Int, reported: Int}
type DrawInt = {value: Int, state: Int}
type Dataset = {name: Str, rows: List[List[value.Value]]}

enum ValueSource { SourceColumn(Int), SourceLiteral(value.Value) }

type CallPlan = {kind: window.WindowKind, args: List[ValueSource], collation: value.Collation, filter: ValueSource?}

type BuiltCalls = {calls: List[window.WindowCall], extras: List[value.Value]}

pure limits(sort_rows: Int) -> transaction.Limits {
  transaction.Limits(value_bytes: 1000000, sql_bytes: 10000000, expression_depth: 200, compound_terms: 200, columns: 500, parameters: 200, trigger_depth: 20, dirty_pages: 1000, sort_rows: sort_rows)
}

pure next_random(state: Int) -> Int {
  (state * 1103515245 + 12345).word_and(2147483647)
}

pure draw_below(state_in: Int, bound: Int) -> DrawInt {
  let state = next_random(state_in)
  DrawInt(value: state % bound, state: state)
}

stream rows_of(input: List[List[value.Value]]) -> Stream[List[value.Value]] {
  for row in input {
    yield row
  }
}

pure text(content: Str) -> value.Value {
  value.SqlText(bytes.from_text(content))
}

pure text_bytes(ints: List[Int]) -> value.Value {
  value.SqlText(bytes.from_ints(ints) ?? b"")
}

pure blob(ints: List[Int]) -> value.Value {
  value.SqlBlob(bytes.from_ints(ints) ?? b"")
}

pure row_of(id: Int, p: value.Value, k: value.Value, v: value.Value, s: value.Value) -> List[value.Value] {
  [value.SqlInt(id), p, k, v, s]
}

pure dataset_nums() -> List[List[value.Value]] {
  [
    row_of(1, value.SqlInt(1), value.SqlInt(1), value.SqlInt(1), text("a")),
    row_of(2, value.SqlInt(1), value.SqlInt(1), value.SqlInt(1), text("b")),
    row_of(3, value.SqlInt(2), value.SqlInt(2), value.SqlInt(2), text("c")),
    row_of(4, value.SqlInt(2), value.SqlInt(2), value.SqlReal(1.5), text("d")),
    row_of(5, value.SqlInt(1), value.SqlNull, value.SqlNull, text("e")),
    row_of(6, value.SqlInt(2), value.SqlInt(3), text("x"), text("a")),
    row_of(7, value.SqlInt(1), value.SqlReal(1.0), text("Y"), text("B")),
    row_of(8, value.SqlInt(2), value.SqlReal(2.5), value.SqlReal(-2.0), text("h")),
    row_of(9, value.SqlNull, value.SqlNull, value.SqlInt(0), text("")),
    row_of(10, value.SqlNull, value.SqlInt(3), value.SqlInt(3), text("j")),
    row_of(11, value.SqlInt(1), value.SqlInt(1), text("x "), text("k")),
    row_of(12, value.SqlInt(2), value.SqlInt(2), blob([0, 255]), text("l")),
  ]
}

pure dataset_texts() -> List[List[value.Value]] {
  [
    row_of(1, text("a"), text("a"), value.SqlInt(1), text("x")),
    row_of(2, text("A"), text("A"), value.SqlInt(2), text("X")),
    row_of(3, text("a"), text("a "), value.SqlReal(2.5), text("x ")),
    row_of(4, text("b"), text("b"), value.SqlInt(4), text("y")),
    row_of(5, text("b"), text("B"), value.SqlInt(5), text("Y")),
    row_of(6, text("c"), text("b "), value.SqlNull, value.SqlNull),
    row_of(7, text("a"), text("a"), value.SqlInt(7), text("a")),
    row_of(8, text("b"), text("c"), value.SqlInt(8), text("A ")),
    row_of(9, text("A"), text(""), value.SqlInt(9), text("")),
    row_of(10, text("c"), value.SqlNull, value.SqlReal(10.0), text("é")),
    row_of(11, value.SqlNull, text("b"), value.SqlInt(-1), text("z")),
    row_of(12, value.SqlNull, text("a"), value.SqlInt(12), text("x")),
  ]
}

pure dataset_mixed() -> List[List[value.Value]] {
  [
    row_of(1, value.SqlInt(1), value.SqlInt(1), value.SqlInt(1), text("m")),
    row_of(2, value.SqlInt(1), value.SqlReal(1.0), value.SqlInt(2), text("n")),
    row_of(3, value.SqlInt(1), value.SqlInt(2), value.SqlInt(3), text("m")),
    row_of(4, value.SqlInt(2), value.SqlNull, value.SqlNull, text("N")),
    row_of(5, value.SqlInt(2), value.SqlNull, value.SqlInt(5), text("o")),
    row_of(6, value.SqlInt(2), value.SqlReal(2.5), value.SqlReal(0.5), value.SqlNull),
    row_of(7, value.SqlInt(1), value.SqlInt(4), text("p"), text("p ")),
    row_of(8, value.SqlInt(1), value.SqlInt(5), value.SqlInt(8), text("P")),
    row_of(9, value.SqlInt(1), text("1"), value.SqlInt(9), text("")),
    row_of(10, value.SqlInt(2), text("x"), value.SqlReal(1.25), text("q")),
    row_of(11, value.SqlInt(1), blob([1]), blob([10]), text("r")),
    row_of(12, value.SqlInt(2), value.SqlInt(3), value.SqlInt(-3), text("s")),
  ]
}

pure cell_string(cell: SqlCell) -> Str {
  let dynamic: Any = cell
  if dynamic is Str { return dynamic }
  ""
}

pure hex_digit(code: Int) -> Int {
  if code >= 48 and code <= 57 { return code - 48 }
  if code >= 97 and code <= 102 { return code - 87 }
  if code >= 65 and code <= 70 { return code - 55 }
  0
}

pure decode_hex(hex_text: Str) -> Bytes {
  var result: List[Int] = []
  var index = 0
  let length = hex_text.byte_len()
  while index + 1 < length {
    let high = hex_digit(hex_text.byte_at(index) ?? 0)
    let low = hex_digit(hex_text.byte_at(index + 1) ?? 0)
    result += [high * 16 + low]
    index += 2
  }
  bytes.from_ints(result) ?? b""
}

pure sql_literal(item: value.Value) -> Str {
  match item {
    value.SqlNull => "NULL"
    value.SqlInt(integer) => f"{integer}"
    value.SqlReal(real_value) => {
      let text_value = f"{real_value}"
      let has_dot = text_value.find(".") != null
      let has_exponent = text_value.find("e") != null or text_value.find("E") != null
      if has_dot or has_exponent { text_value } else { text_value + ".0" }
    }
    value.SqlText(data) => f"(+CAST(X'{data.hex()}' AS TEXT))"
    value.SqlBlob(data) => f"X'{data.hex()}'"
  }
}

pure offset_sql(item: value.Value) -> Str {
  match item {
    value.SqlNull => "NULL"
    value.SqlInt(integer) => f"{integer}"
    value.SqlReal(real_value) => sql_literal(item)
    value.SqlText(data) => f"CAST(X'{data.hex()}' AS TEXT)"
    value.SqlBlob(data) => f"X'{data.hex()}'"
  }
}

pure build_insert(table_name: Str, rows: List[List[value.Value]]) -> Str {
  var clauses: List[Str] = []
  for row in rows {
    var parts: List[Str] = []
    for item in row {
      parts += [sql_literal(item)]
    }
    clauses += ["(" + parts.join(", ") + ")"]
  }
  f"INSERT INTO {table_name}(id, p, k, v, s) VALUES " + clauses.join(", ")
}

pure decode_cell(type_cell: SqlCell, value_cell: SqlCell, hex_cell: SqlCell) -> value.Value {
  let kind = cell_string(type_cell)
  if kind == "null" { return value.SqlNull }
  if kind == "integer" {
    let dynamic: Any = value_cell
    if dynamic is Int { return value.SqlInt(dynamic) }
    return value.SqlNull
  }
  if kind == "real" {
    let dynamic: Any = value_cell
    if dynamic is Float { return value.SqlReal(dynamic) }
    return value.SqlNull
  }
  let data = decode_hex(cell_string(hex_cell))
  if kind == "text" { return value.SqlText(data) }
  if kind == "blob" { return value.SqlBlob(data) }
  value.SqlNull
}

pure decode_rows(query_rows: List[List[SqlCell]], ncols: Int) -> List[List[value.Value]] {
  var rows: List[List[value.Value]] = []
  for row in query_rows {
    var out_row: List[value.Value] = []
    var column = 0
    while column < ncols {
      let type_cell = row[column * 3]
      let value_cell = row[column * 3 + 1]
      let hex_cell = row[column * 3 + 2]
      out_row += [decode_cell(type_cell, value_cell, hex_cell)]
      column += 1
    }
    rows += [out_row]
  }
  rows
}

pure real_bits_equal(left: Float, right: Float) -> Bool {
  match bytes.pack_float(left, "binary64", "big") {
    Ok(a) => match bytes.pack_float(right, "binary64", "big") {
      Ok(b) => a == b
      Err(_) => false
    }
    Err(_) => false
  }
}

pure same_value(left: value.Value, right: value.Value) -> Bool {
  match left {
    value.SqlNull => match right {
      value.SqlNull => true
      else => false
    }
    value.SqlInt(left_integer) => match right {
      value.SqlInt(right_integer) => left_integer == right_integer
      else => false
    }
    value.SqlReal(left_real) => match right {
      value.SqlReal(right_real) => real_bits_equal(left_real, right_real)
      else => false
    }
    value.SqlText(left_text) => match right {
      value.SqlText(right_text) => left_text == right_text
      else => false
    }
    value.SqlBlob(left_blob) => match right {
      value.SqlBlob(right_blob) => left_blob == right_blob
      else => false
    }
  }
}

pure show_value(item: value.Value) -> Str {
  match item {
    value.SqlNull => "NULL"
    value.SqlInt(integer) => f"INT:{integer}"
    value.SqlReal(real_value) => {
      let hex = (bytes.pack_float(real_value, "binary64", "big") ?? b"").hex()
      f"REAL:{hex}"
    }
    value.SqlText(data) => f"TEXT:{data.hex()}"
    value.SqlBlob(data) => f"BLOB:{data.hex()}"
  }
}

proc compare_rows(label: Str, native_rows: List[List[value.Value]], oracle_rows: List[List[value.Value]], tally_in: Tally) -> Tally {
  var tally = tally_in
  tally.comparisons += 1
  if native_rows.len() != oracle_rows.len() {
    tally.mismatches += 1
    if tally.reported < 10 {
      print f"MISMATCH {label}: row counts native={native_rows.len()} sqlite={oracle_rows.len()}"
      tally.reported += 1
    }
    return tally
  }
  var row_index = 0
  while row_index < oracle_rows.len() {
    let native_row = native_rows[row_index]
    let oracle_row = oracle_rows[row_index]
    tally.comparisons += 1
    if native_row.len() != oracle_row.len() {
      tally.mismatches += 1
      if tally.reported < 10 {
        print f"MISMATCH {label}: row {row_index} widths native={native_row.len()} sqlite={oracle_row.len()}"
        tally.reported += 1
      }
    } else {
      var column = 0
      while column < oracle_row.len() {
        tally.comparisons += 1
        if !same_value(native_row[column], oracle_row[column]) {
          tally.mismatches += 1
          if tally.reported < 10 {
            print f"MISMATCH {label}: row {row_index} column {column} native={show_value(native_row[column])} sqlite={show_value(oracle_row[column])}"
            tally.reported += 1
          }
        }
        column += 1
      }
    }
    row_index += 1
  }
  tally
}

pure collation_sql(collation: value.Collation) -> Str {
  match collation {
    value.Binary => "BINARY"
    value.NoCase => "NOCASE"
    value.RTrim => "RTRIM"
  }
}

pure direction_sql(direction: sort.Direction) -> Str {
  match direction {
    sort.Ascending => "ASC"
    sort.Descending => "DESC"
  }
}

pure nulls_sql(nulls: sort.NullsOrder) -> Str {
  match nulls {
    sort.NullsFirst => "NULLS FIRST"
    sort.NullsLast => "NULLS LAST"
  }
}

pure column_name(column: Int) -> Str {
  if column == 0 { return "id" }
  if column == 1 { return "p" }
  if column == 2 { return "k" }
  if column == 3 { return "v" }
  if column == 4 { return "s" }
  "id"
}

pure source_sql(source: ValueSource) -> Str {
  match source {
    SourceColumn(column) => column_name(column)
    SourceLiteral(item) => sql_literal(item)
  }
}

pure bound_sql(bound: window.FrameBound) -> Str {
  match bound {
    window.UnboundedPreceding => "UNBOUNDED PRECEDING"
    window.Preceding(offset) => offset_sql(offset) + " PRECEDING"
    window.CurrentRow => "CURRENT ROW"
    window.Following(offset) => offset_sql(offset) + " FOLLOWING"
    window.UnboundedFollowing => "UNBOUNDED FOLLOWING"
  }
}

pure empty_frame() -> window.Frame {
  window.Frame(unit: window.Range, start: window.UnboundedPreceding, end: window.UnboundedFollowing, exclude: window.ExcludeNoOthers)
}

pure frame_sql(frame: window.Frame) -> Str {
  let unit = match frame.unit {
    window.Rows => "ROWS"
    window.Range => "RANGE"
    window.Groups => "GROUPS"
  }
  let exclude = match frame.exclude {
    window.ExcludeNoOthers => "EXCLUDE NO OTHERS"
    window.ExcludeCurrentRow => "EXCLUDE CURRENT ROW"
    window.ExcludeGroup => "EXCLUDE GROUP"
    window.ExcludeTies => "EXCLUDE TIES"
  }
  f"{unit} BETWEEN {bound_sql(frame.start)} AND {bound_sql(frame.end)} {exclude}"
}

pure window_body_sql(spec: window.WindowSpec) -> Str {
  var parts: List[Str] = []
  if spec.partition_by.len() > 0 {
    var items: List[Str] = []
    for key in spec.partition_by {
      items += [column_name(key.column) + " COLLATE " + collation_sql(key.collation)]
    }
    parts += ["PARTITION BY " + items.join(", ")]
  }
  if spec.order_by.len() > 0 {
    var items: List[Str] = []
    for key in spec.order_by {
      items += [column_name(key.column) + " COLLATE " + collation_sql(key.collation) + " " + direction_sql(key.direction) + " " + nulls_sql(key.nulls)]
    }
    parts += ["ORDER BY " + items.join(", ")]
  }
  if spec.frame != null {
    let frame = spec.frame ?? empty_frame()
    parts += [frame_sql(frame)]
  }
  parts.join(" ")
}

pure joined_args(args: List[ValueSource]) -> Str {
  var parts: List[Str] = []
  for source in args {
    parts += [source_sql(source)]
  }
  parts.join(", ")
}

pure aggregate_sql(name: Str, args: List[ValueSource], collation: value.Collation) -> Str {
  if name.lower() == "count" and args.len() == 0 {
    return "count(*)"
  }
  if (name.lower() == "min" or name.lower() == "max") and args.len() == 1 {
    return name + "(" + source_sql(args[0]) + " COLLATE " + collation_sql(collation) + ")"
  }
  name + "(" + joined_args(args) + ")"
}

pure call_expression_sql(plan: CallPlan, spec: window.WindowSpec) -> Str {
  let base = match plan.kind {
    window.RowNumber => "row_number(" + joined_args(plan.args) + ")"
    window.Rank => "rank(" + joined_args(plan.args) + ")"
    window.DenseRank => "dense_rank(" + joined_args(plan.args) + ")"
    window.PercentRank => "percent_rank(" + joined_args(plan.args) + ")"
    window.CumeDist => "cume_dist(" + joined_args(plan.args) + ")"
    window.Ntile => "ntile(" + joined_args(plan.args) + ")"
    window.Lag => "lag(" + joined_args(plan.args) + ")"
    window.Lead => "lead(" + joined_args(plan.args) + ")"
    window.FirstValue => "first_value(" + joined_args(plan.args) + ")"
    window.LastValue => "last_value(" + joined_args(plan.args) + ")"
    window.NthValue => "nth_value(" + joined_args(plan.args) + ")"
    window.Aggregate(name) => aggregate_sql(name, plan.args, plan.collation)
  }
  var filtered = base
  if plan.filter != null {
    let filter_source = plan.filter ?? SourceLiteral(value.SqlNull)
    filtered += " FILTER (WHERE " + source_sql(filter_source) + ")"
  }
  filtered + " OVER (" + window_body_sql(spec) + ")"
}

pure encode_expr(expression: Str) -> Str {
  f"typeof({expression}), CASE typeof({expression}) WHEN 'integer' THEN {expression} WHEN 'real' THEN {expression} ELSE NULL END, CASE typeof({expression}) WHEN 'text' THEN lower(hex(CAST({expression} AS BLOB))) WHEN 'blob' THEN lower(hex({expression})) ELSE '' END"
}

pure encode_columns(expressions: List[Str]) -> Str {
  var parts: List[Str] = []
  for expression in expressions {
    parts += [encode_expr(expression)]
  }
  parts.join(", ")
}

pure native_sort_keys(partitions: List[window.PartitionKey], orders: List[sort.SortKey]) -> List[sort.SortKey] {
  var keys: List[sort.SortKey] = []
  for key in partitions {
    keys += [sort.SortKey(column: key.column, collation: key.collation, direction: sort.Ascending, nulls: sort.NullsFirst)]
  }
  for key in orders {
    keys += [key]
  }
  keys
}

pure build_calls(plans: List[CallPlan]) -> BuiltCalls {
  var extras: List[value.Value] = []
  var calls: List[window.WindowCall] = []
  for plan in plans {
    var arg_columns: List[Int] = []
    for source in plan.args {
      match source {
        SourceColumn(column) => arg_columns += [column]
        SourceLiteral(item) => {
          arg_columns += [5 + extras.len()]
          extras += [item]
        }
      }
    }
    var filter_column: Int? = null
    if plan.filter != null {
      let filter_source = plan.filter ?? SourceLiteral(value.SqlNull)
      match filter_source {
        SourceColumn(column) => filter_column = column
        SourceLiteral(item) => {
          filter_column = 5 + extras.len()
          extras += [item]
        }
      }
    }
    calls += [window.WindowCall(kind: plan.kind, args: arg_columns, collation: plan.collation, filter: filter_column)]
  }
  BuiltCalls(calls: calls, extras: extras)
}

pure extend_rows(rows: List[List[value.Value]], extras: List[value.Value]) -> List[List[value.Value]] {
  var out: List[List[value.Value]] = []
  for row in rows {
    out += [row + extras]
  }
  out
}

proc collect_sorted(rows: List[List[value.Value]], keys: List[sort.SortKey], bounds: transaction.Limits) -> Result[List[List[value.Value]]] {
  var out: List[List[value.Value]] = []
  for row in sort.sort(rows_of(rows), keys, bounds) {
    out += [row]
  }
  Ok(out)
}

proc collect_window(rows: List[List[value.Value]], spec: window.WindowSpec, calls: List[window.WindowCall], bounds: transaction.Limits) -> Result[List[List[value.Value]]] {
  var out: List[List[value.Value]] = []
  for row in window.window(rows_of(rows), spec, calls, bounds) {
    out += [row]
  }
  Ok(out)
}

proc load_table(db, table_name: Str, rows: List[List[value.Value]]) -> Result[Unit] {
  let _ = db.execute(f"CREATE TABLE {table_name}(id INTEGER PRIMARY KEY, p, k, v, s)", [])?
  if rows.len() > 0 {
    let _ = db.execute(build_insert(table_name, rows), [])?
  }
  Ok(())
}

proc run_plan_case(label: Str, db, table_name: Str, rows: List[List[value.Value]], spec: window.WindowSpec, plans: List[CallPlan], tally_in: Tally) -> Result[Tally] {
  let built = build_calls(plans)
  let extended = extend_rows(rows, built.extras)
  let sorted = collect_sorted(extended, native_sort_keys(spec.partition_by, spec.order_by), limits(1000))?
  let output = collect_window(sorted, spec, built.calls, limits(1000))?
  let start = 5 + built.extras.len()
  var native_result: List[List[value.Value]] = []
  for row in output {
    let tail = row[start..start + plans.len()]
    native_result += [[row[0]] + tail]
  }
  let id_keys: List[sort.SortKey] = [sort.SortKey(column: 0, collation: value.Binary, direction: sort.Ascending, nulls: sort.NullsFirst)]
  let native_sorted = collect_sorted(native_result, id_keys, limits(1000))?
  var expressions: List[Str] = ["id"]
  for plan in plans {
    expressions += [call_expression_sql(plan, spec)]
  }
  let query = f"SELECT {encode_columns(expressions)} FROM {table_name} ORDER BY id"
  match db.query(query, []) {
    Err(error_value) => {
      var tally = tally_in
      tally.comparisons += 1
      tally.mismatches += 1
      if tally.reported < 10 {
        print f"MISMATCH {label}: sqlite failed: {error_value.message}"
        print f"SQL {query}"
        tally.reported += 1
      }
      Ok(tally)
    }
    Ok(query_output) => {
      let oracle = decode_rows(query_output.rows, 1 + plans.len())
      Ok(compare_rows(label, native_sorted, oracle, tally_in))
    }
  }
}

proc expect_sql_error(label: Str, outcome: Result[List[List[value.Value]]], expected: Str, tally_in: Tally) -> Tally {
  var tally = tally_in
  tally.comparisons += 1
  match outcome {
    Ok(_) => {
      tally.mismatches += 1
      if tally.reported < 10 {
        print f"MISMATCH {label}: expected error {expected} but succeeded"
        tally.reported += 1
      }
    }
    Err(failure.DbError.Sql {message}) => {
      tally.comparisons += 1
      if message != expected {
        tally.mismatches += 1
        if tally.reported < 10 {
          print f"MISMATCH {label}: error native={message} expected={expected}"
          tally.reported += 1
        }
      }
    }
    Err(other) => {
      tally.mismatches += 1
      if tally.reported < 10 {
        print f"MISMATCH {label}: expected Sql error {expected} but got another DbError"
        tally.reported += 1
      }
    }
  }
  tally
}

proc expect_mismatch(label: Str, outcome: Result[List[List[value.Value]]], tally_in: Tally) -> Tally {
  var tally = tally_in
  tally.comparisons += 1
  match outcome {
    Ok(_) => {
      tally.mismatches += 1
      if tally.reported < 10 {
        print f"MISMATCH {label}: expected Mismatch but succeeded"
        tally.reported += 1
      }
    }
    Err(failure.DbError.Mismatch {..}) => tally.comparisons += 1
    Err(_) => {
      tally.mismatches += 1
      if tally.reported < 10 {
        print f"MISMATCH {label}: expected Mismatch but failed differently"
        tally.reported += 1
      }
    }
  }
  tally
}

proc expect_resource_limit(label: Str, outcome: Result[List[List[value.Value]]], tally_in: Tally) -> Tally {
  var tally = tally_in
  tally.comparisons += 1
  match outcome {
    Ok(_) => {
      tally.mismatches += 1
      if tally.reported < 10 {
        print f"MISMATCH {label}: expected ResourceLimit but succeeded"
        tally.reported += 1
      }
    }
    Err(failure.DbError.ResourceLimit {limit, ..}) => {
      tally.comparisons += 1
      if limit != "sort_rows" {
        tally.mismatches += 1
        if tally.reported < 10 {
          print f"MISMATCH {label}: ResourceLimit limit={limit}"
          tally.reported += 1
        }
      }
    }
    Err(_) => {
      tally.mismatches += 1
      if tally.reported < 10 {
        print f"MISMATCH {label}: expected ResourceLimit but failed differently"
        tally.reported += 1
      }
    }
  }
  tally
}

pure detail_of_sqlite_error(message: Str) -> Str {
  let parts = message.split(separator: "SQL logic error: ")
  if parts.len() > 1 { return parts[parts.len() - 1] }
  message
}

proc expect_error_with_oracle(label: Str, db, rows: List[List[value.Value]], spec: window.WindowSpec, plans: List[CallPlan], oracle_sql: Str, expected: Str, tally_in: Tally) -> Result[Tally] {
  var tally = tally_in
  let built = build_calls(plans)
  let extended = extend_rows(rows, built.extras)
  let sorted = collect_sorted(extended, native_sort_keys(spec.partition_by, spec.order_by), limits(1000))?
  let outcome = collect_window(sorted, spec, built.calls, limits(1000))
  tally = expect_sql_error(label, outcome, expected, tally)
  match db.query(oracle_sql, []) {
    Ok(_) => {
      tally.comparisons += 1
      tally.mismatches += 1
      if tally.reported < 10 {
        print f"MISMATCH {label}: oracle accepted error case {oracle_sql}"
        tally.reported += 1
      }
    }
    Err(error_value) => {
      let oracle_message = detail_of_sqlite_error(error_value.message)
      tally.comparisons += 1
      if oracle_message != expected {
        tally.mismatches += 1
        if tally.reported < 10 {
          print f"MISMATCH {label}: oracle error={oracle_message} expected={expected}"
          tally.reported += 1
        }
      }
    }
  }
  Ok(tally)
}

pure pk(column: Int, collation: value.Collation) -> window.PartitionKey {
  window.PartitionKey(column: column, collation: collation)
}

pure sk(column: Int, collation: value.Collation, direction: sort.Direction, nulls: sort.NullsOrder) -> sort.SortKey {
  sort.SortKey(column: column, collation: collation, direction: direction, nulls: nulls)
}

pure call_plan(kind: window.WindowKind, args: List[ValueSource], collation: value.Collation) -> CallPlan {
  CallPlan(kind: kind, args: args, collation: collation, filter: null)
}

pure filtered_call(kind: window.WindowKind, args: List[ValueSource], collation: value.Collation, filter: ValueSource) -> CallPlan {
  CallPlan(kind: kind, args: args, collation: collation, filter: filter)
}

pure arg_col(column: Int) -> ValueSource {
  SourceColumn(column)
}

pure arg_lit(item: value.Value) -> ValueSource {
  SourceLiteral(item)
}

pure spec(partitions: List[window.PartitionKey], orders: List[sort.SortKey], frame: window.Frame?) -> window.WindowSpec {
  window.WindowSpec(partition_by: partitions, order_by: orders, frame: frame)
}

pure rows_frame(unit: window.FrameUnit, start: window.FrameBound, end: window.FrameBound, exclude: window.FrameExclude) -> window.Frame {
  window.Frame(unit: unit, start: start, end: end, exclude: exclude)
}

proc main() -> Result[Unit] {
  let db = sqlite.memory()?
  let version_query = db.query("SELECT sqlite_version()", [])?
  assert cell_string(version_query.rows[0][0]) == "3.54.1"
  let nums = dataset_nums()
  let texts = dataset_texts()
  let mixed = dataset_mixed()
  let _ = load_table(db, "t_num", nums)?
  let _ = load_table(db, "t_txt", texts)?
  let _ = load_table(db, "t_mix", mixed)?
  var tally = Tally(comparisons: 0, mismatches: 0, reported: 0)
  var fixed_cases = 0
  let k_asc = sk(2, value.Binary, sort.Ascending, sort.NullsFirst)
  let k_desc = sk(2, value.Binary, sort.Descending, sort.NullsLast)
  let id_asc = sk(0, value.Binary, sort.Ascending, sort.NullsFirst)
  let whole_rows = rows_frame(window.Rows, window.UnboundedPreceding, window.UnboundedFollowing, window.ExcludeNoOthers)
  if args[0] == "default" {
    let plans_default: List[CallPlan] = [
      call_plan(window.RowNumber, [], value.Binary),
      call_plan(window.Rank, [], value.Binary),
      call_plan(window.DenseRank, [], value.Binary),
      call_plan(window.PercentRank, [], value.Binary),
      call_plan(window.CumeDist, [], value.Binary),
      call_plan(window.Aggregate("sum"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("count"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("avg"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("min"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("max"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("group_concat"), [arg_col(4)], value.Binary),
      call_plan(window.Aggregate("string_agg"), [arg_col(4), arg_lit(text("-"))], value.Binary),
    ]
    tally = run_plan_case("fixed_default_numeric", db, "t_num", nums, spec([], [k_asc], null), plans_default, tally)?
    fixed_cases += 1
  }
  if args[0] == "ties" {
    let plans_desc: List[CallPlan] = [
      call_plan(window.Rank, [], value.Binary),
      call_plan(window.DenseRank, [], value.Binary),
      call_plan(window.PercentRank, [], value.Binary),
      call_plan(window.CumeDist, [], value.Binary),
      call_plan(window.Aggregate("total"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("min"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("max"), [arg_col(3)], value.Binary),
      call_plan(window.FirstValue, [arg_col(3)], value.Binary),
      call_plan(window.LastValue, [arg_col(3)], value.Binary),
      call_plan(window.NthValue, [arg_col(3), arg_lit(value.SqlInt(2))], value.Binary),
      call_plan(window.Aggregate("json_group_array"), [arg_col(4)], value.Binary),
    ]
    let desc_frame = rows_frame(window.Range, window.UnboundedPreceding, window.CurrentRow, window.ExcludeTies)
    tally = run_plan_case("fixed_desc_exclude_ties", db, "t_num", nums, spec([], [k_desc], desc_frame), plans_desc, tally)?
    fixed_cases += 1
  }
  if args[0] == "groups" {
    let plans_groups: List[CallPlan] = [
      call_plan(window.RowNumber, [], value.Binary),
      call_plan(window.Rank, [], value.Binary),
      call_plan(window.DenseRank, [], value.Binary),
      call_plan(window.PercentRank, [], value.Binary),
      call_plan(window.CumeDist, [], value.Binary),
      call_plan(window.Aggregate("sum"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("min"), [arg_col(4)], value.NoCase),
      call_plan(window.Aggregate("max"), [arg_col(4)], value.NoCase),
      call_plan(window.Aggregate("count"), [arg_col(4)], value.Binary),
    ]
    let groups_frame = rows_frame(window.Groups, window.Preceding(value.SqlInt(1)), window.Following(value.SqlInt(1)), window.ExcludeTies)
    tally = run_plan_case("fixed_groups_exclude_ties", db, "t_txt", texts, spec([], [sk(2, value.NoCase, sort.Ascending, sort.NullsFirst)], groups_frame), plans_groups, tally)?
    fixed_cases += 1
  }
  if args[0] == "real" {
    let plans_range_real: List[CallPlan] = [
      call_plan(window.Aggregate("group_concat"), [arg_col(0), arg_lit(text("-"))], value.Binary),
      call_plan(window.Aggregate("sum"), [arg_col(3)], value.Binary),
      call_plan(window.FirstValue, [arg_col(0)], value.Binary),
      call_plan(window.LastValue, [arg_col(0)], value.Binary),
      call_plan(window.NthValue, [arg_col(0), arg_lit(value.SqlInt(3))], value.Binary),
      call_plan(window.Lag, [arg_col(0), arg_lit(value.SqlInt(2)), arg_lit(value.SqlInt(-7))], value.Binary),
      call_plan(window.Lead, [arg_col(0), arg_lit(value.SqlInt(-1)), arg_lit(value.SqlInt(8))], value.Binary),
    ]
    let range_real = rows_frame(window.Range, window.Preceding(value.SqlReal(0.5)), window.Following(value.SqlReal(1.5)), window.ExcludeNoOthers)
    tally = run_plan_case("fixed_range_real_offset", db, "t_num", nums, spec([], [k_asc], range_real), plans_range_real, tally)?
    fixed_cases += 1
  }
  if args[0] == "text" {
    let plans_range_text: List[CallPlan] = [
      call_plan(window.Aggregate("group_concat"), [arg_col(0), arg_lit(text("-"))], value.Binary),
      call_plan(window.Aggregate("sum"), [arg_col(3)], value.Binary),
      call_plan(window.FirstValue, [arg_col(3)], value.Binary),
      call_plan(window.Rank, [], value.Binary),
    ]
    let range_one = rows_frame(window.Range, window.Preceding(value.SqlInt(1)), window.Following(value.SqlInt(1)), window.ExcludeNoOthers)
    tally = run_plan_case("fixed_range_text_order", db, "t_txt", texts, spec([], [sk(2, value.Binary, sort.Ascending, sort.NullsFirst)], range_one), plans_range_text, tally)?
    fixed_cases += 1
  }
  if args[0] == "mixeddesc" {
    let plans_range_mixed: List[CallPlan] = [
      call_plan(window.Aggregate("group_concat"), [arg_col(0), arg_lit(text(","))], value.Binary),
      call_plan(window.Aggregate("sum"), [arg_col(3)], value.Binary),
      call_plan(window.Rank, [], value.Binary),
      call_plan(window.DenseRank, [], value.Binary),
      call_plan(window.CumeDist, [], value.Binary),
      call_plan(window.PercentRank, [], value.Binary),
    ]
    let range_mix_desc = rows_frame(window.Range, window.Preceding(value.SqlInt(1)), window.Following(value.SqlInt(2)), window.ExcludeCurrentRow)
    tally = run_plan_case("fixed_range_mixed_desc", db, "t_mix", mixed, spec([], [sk(2, value.Binary, sort.Descending, sort.NullsLast)], range_mix_desc), plans_range_mixed, tally)?
    fixed_cases += 1
  }
  if args[0] == "filter" {
    let plans_filter: List[CallPlan] = [
      filtered_call(window.Aggregate("count"), [], value.Binary, arg_col(3)),
      filtered_call(window.Aggregate("sum"), [arg_col(3)], value.Binary, arg_lit(value.SqlInt(1))),
      filtered_call(window.Aggregate("sum"), [arg_col(3)], value.Binary, arg_lit(value.SqlInt(0))),
      filtered_call(window.Aggregate("sum"), [arg_col(3)], value.Binary, arg_lit(value.SqlNull)),
      filtered_call(window.Aggregate("count"), [], value.Binary, arg_col(4)),
      filtered_call(window.Aggregate("sum"), [arg_col(3)], value.Binary, arg_col(4)),
    ]
    tally = run_plan_case("fixed_filter_window", db, "t_num", nums, spec([], [k_asc], null), plans_filter, tally)?
    fixed_cases += 1
  }
  if args[0] == "named" {
    let plans_named_style: List[CallPlan] = [
      call_plan(window.Aggregate("sum"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("count"), [], value.Binary),
      call_plan(window.Lag, [arg_col(3)], value.Binary),
      call_plan(window.Rank, [], value.Binary),
      call_plan(window.FirstValue, [arg_col(4)], value.Binary),
    ]
    let named_frame = rows_frame(window.Groups, window.CurrentRow, window.UnboundedFollowing, window.ExcludeNoOthers)
    tally = run_plan_case("fixed_groups_unbounded_following", db, "t_txt", texts, spec([pk(1, value.NoCase)], [sk(4, value.NoCase, sort.Ascending, sort.NullsFirst)], named_frame), plans_named_style, tally)?
    fixed_cases += 1
  }
  if args[0] == "whole" {
    let plans_all_aggs: List[CallPlan] = [
      call_plan(window.Aggregate("count"), [], value.Binary),
      call_plan(window.Aggregate("count"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("sum"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("total"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("avg"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("min"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("max"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("group_concat"), [arg_col(3)], value.Binary),
      call_plan(window.Aggregate("group_concat"), [arg_col(3), arg_lit(text(";"))], value.Binary),
      call_plan(window.Aggregate("string_agg"), [arg_col(3), arg_lit(text("|"))], value.Binary),
      call_plan(window.Aggregate("json_group_array"), [arg_col(4)], value.Binary),
      call_plan(window.Aggregate("json_group_object"), [arg_col(0), arg_col(4)], value.Binary),
    ]
    tally = run_plan_case("fixed_all_aggregates", db, "t_num", nums, spec([], [], whole_rows), plans_all_aggs, tally)?
    fixed_cases += 1
  }
  if args[0] == "collation" {
    let plans_collation: List[CallPlan] = [
      call_plan(window.Aggregate("min"), [arg_col(4)], value.Binary),
      call_plan(window.Aggregate("max"), [arg_col(4)], value.Binary),
      call_plan(window.Aggregate("min"), [arg_col(4)], value.NoCase),
      call_plan(window.Aggregate("max"), [arg_col(4)], value.NoCase),
      call_plan(window.Aggregate("min"), [arg_col(4)], value.RTrim),
      call_plan(window.Aggregate("max"), [arg_col(4)], value.RTrim),
    ]
    tally = run_plan_case("fixed_minmax_collations", db, "t_txt", texts, spec([], [id_asc], whole_rows), plans_collation, tally)?
    fixed_cases += 1
  }
  if args[0] == "nth" {
    let plans_nth_dynamic: List[CallPlan] = [
      call_plan(window.NthValue, [arg_col(3), arg_col(0)], value.Binary),
      call_plan(window.NthValue, [arg_col(3), arg_lit(value.SqlInt(2))], value.Binary),
      call_plan(window.NthValue, [arg_col(3), arg_lit(text("2"))], value.Binary),
      call_plan(window.NthValue, [arg_col(3), arg_lit(value.SqlReal(2.0))], value.Binary),
      call_plan(window.NthValue, [arg_col(3), arg_lit(value.SqlInt(99))], value.Binary),
      call_plan(window.FirstValue, [arg_col(3)], value.Binary),
      call_plan(window.LastValue, [arg_col(3)], value.Binary),
    ]
    tally = run_plan_case("fixed_nth_dynamic", db, "t_num", nums, spec([], [k_asc], whole_rows), plans_nth_dynamic, tally)?
    fixed_cases += 1
  }
  if args[0] == "noorder" {
    let plans_groups_no_order: List[CallPlan] = [
      call_plan(window.Aggregate("count"), [], value.Binary),
      call_plan(window.Aggregate("group_concat"), [arg_col(0), arg_lit(text(","))], value.Binary),
      call_plan(window.Rank, [], value.Binary),
    ]
    let groups_current = rows_frame(window.Groups, window.CurrentRow, window.CurrentRow, window.ExcludeNoOthers)
    tally = run_plan_case("fixed_groups_no_order", db, "t_num", nums, spec([], [], groups_current), plans_groups_no_order, tally)?
    fixed_cases += 1
  }
  if args[0] == "lagonly" {
    let plans_lag_lead: List[CallPlan] = [
      call_plan(window.Lag, [arg_col(3)], value.Binary),
      call_plan(window.Lag, [arg_col(3), arg_lit(value.SqlInt(0)), arg_lit(value.SqlInt(-9))], value.Binary),
      call_plan(window.Lag, [arg_col(3), arg_lit(value.SqlInt(2)), arg_lit(text("d"))], value.Binary),
      call_plan(window.Lag, [arg_col(3), arg_col(3), arg_lit(value.SqlInt(-9))], value.Binary),
      call_plan(window.Lead, [arg_col(3), arg_lit(value.SqlInt(-1)), arg_lit(value.SqlInt(-9))], value.Binary),
      call_plan(window.Lead, [arg_col(3), arg_lit(value.SqlInt(-2)), arg_lit(value.SqlInt(-9))], value.Binary),
      call_plan(window.Lead, [arg_col(3), arg_lit(value.SqlInt(1)), arg_col(4)], value.Binary),
      call_plan(window.Lag, [arg_col(4), arg_lit(value.SqlInt(1)), arg_lit(value.SqlNull)], value.Binary),
      call_plan(window.Lag, [arg_col(0), arg_lit(value.SqlInt(-1))], value.Binary),
    ]
    tally = run_plan_case("fixed_lag_lead_offsets", db, "t_num", nums, spec([], [k_asc], null), plans_lag_lead, tally)?
    fixed_cases += 1
  }
  db.close()?
  assert fixed_cases == 1 and tally.comparisons > 0 and tally.mismatches == 0
  print f"{args[0]} comparisons={tally.comparisons} mismatches={tally.mismatches}"
}
main()?
