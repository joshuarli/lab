## Actual XLD row contracts, enough rows to cross default threshold16.
use src.contracts.object
use src.contracts.failure

type Narrow = {offset: Int, kind: Int}
type Wrapped = {rows: List[object.Relocation]}

pure make_rows() -> List[object.Relocation] {
  var rows: List[object.Relocation] = []
  for i in range(24) {
    rows += [object.Relocation(offset: i * 4, kind: 19, symbol: i + 1, addend: i - 12)]
  }
  rows
}

pure narrowed(row: object.Relocation) -> Narrow { row }
pure indexed(rows: List[object.Relocation], index: Int) -> object.Relocation { rows[index] }
pure checked(row: object.Relocation) -> Result[object.Relocation] {
  Err(failure.malformed("packed.o", f"reject kind {row.kind}"))
}

proc cleanup(state: Wrapped) [io, error] {
  var current = state
  defer { print f"defer: {current.rows[0].kind} / {current.rows[0].source == null}" }
  errdefer { print f"errdefer: {current.rows[0].kind}" }
  current.rows[0].kind = 42
  current.rows[0] = checked(current.rows[0])?
}

let original = make_rows()
let saved = Wrapped(rows: original)
let mode = args[0] ?? "normal"
if mode == "bounds" or mode == "negative" {
  let bad = indexed(saved.rows, if mode == "bounds" {24} else {-1})
  print f"unexpected {bad.offset}"
} else if mode == "cleanup" {
  cleanup(saved)
} else {
  var edited = saved
  let before = edited
  edited.rows[0] = object.Relocation(offset: 4294967297, kind: 23, symbol: -9223372036854775807 - 1, addend: 9223372036854775807,
    source: object.SourceRelocation(offset: -9223372036854775807 - 1, kind: 9223372036854775807, symbol: 0, addend: -4294967297))
  edited.rows[1].symbol = 100
  edited.rows[2].kind += 3
  let extra = object.Relocation(offset: 7, kind: 4, symbol: 9, addend: -3)
  edited.rows += [extra]
  let ordered = edited.rows |> sort-by .offset
  let joined = [@ordered, @before.rows]
  assert saved == before and saved.rows == original
  assert saved.rows[0].source == null and saved.rows[1].symbol == 2 and saved.rows[2].kind == 19
  assert edited.rows[0].offset == 4294967297
  assert edited.rows[0].symbol == -9223372036854775807 - 1 and edited.rows[0].addend == 9223372036854775807
  assert edited.rows[0].source == object.SourceRelocation(offset: -9223372036854775807 - 1, kind: 9223372036854775807, symbol: 0, addend: -4294967297)
  assert edited.rows[1].symbol == 100 and edited.rows[2].kind == 22
  assert edited.rows[-1] == extra
  assert ordered[-1] == edited.rows[0] and joined.len() == 49 and joined[-1] == saved.rows[-1]
  let opaque: Any = narrowed(edited.rows[0])
  assert opaque.require(object.Relocation)? == edited.rows[0]
  assert opaque.require_exact(Narrow) is Err(_)
  assert opaque.require_stripped(Narrow)? == Narrow(offset: 4294967297, kind: 23)
  let whole: Any = saved.rows
  assert whole.require(List[object.Relocation])? == original
  assert whole.require_exact(List[Narrow]) is Err(_)
  let wide = {...edited.rows[0], extra: true}
  var mixed: List[object.Relocation] = original
  mixed += [wide]
  let opaque_wide: Any = mixed[-1]
  assert opaque_wide.require_exact(object.Relocation) is Err(_)
  assert opaque_wide.require_stripped(object.Relocation)? == edited.rows[0]
  assert original.len() == 24 and mixed.len() == 25
  print (json.encode({saved, edited, ordered, joined, mixed})?)
}
