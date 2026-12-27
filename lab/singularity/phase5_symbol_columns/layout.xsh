##! Experimental exact column snapshot of actual XLD Symbol.
use src.contracts.object
use src.contracts.abi

## Exact typed experimental layout operation.
export type Columns = {name: List[Str], value: List[Int], size: List[Int], bind: List[Int], kind: List[Int],
  visibility: List[Int], place: List[object.Place], suffix: List[Str], variant_pcs: List[Bool], discarded_from: List[Int?]}
## Exact typed experimental layout operation.
export type Packed = {shell: object.Object, fields: Columns}

## Exact typed experimental layout operation.
export pure transpose(unit: object.Object) -> Packed {
  let rows = unit.symbols
  Packed(shell: {...unit, symbols: []}, fields: Columns(
    name: [row.name for row in rows], value: [row.value for row in rows],
    size: [row.size for row in rows], bind: [row.bind for row in rows],
    kind: [row.kind for row in rows], visibility: [row.visibility for row in rows],
    place: [row.place for row in rows], suffix: [row.suffix for row in rows],
    variant_pcs: [row.variant_pcs for row in rows], discarded_from: [row.discarded_from for row in rows]))
}

## Exact typed experimental layout operation.
export pure row(fields: Columns, at: Int) -> object.Symbol {
  object.Symbol(name: fields.name[at], value: fields.value[at], size: fields.size[at], bind: fields.bind[at],
    kind: fields.kind[at], visibility: fields.visibility[at], place: fields.place[at], suffix: fields.suffix[at],
    variant_pcs: fields.variant_pcs[at], discarded_from: fields.discarded_from[at])
}

## Exact typed experimental layout operation.
export pure restore(unit: Packed) -> object.Object {
  {...unit.shell, symbols: [row(unit.fields, i) for i in range(unit.fields.name.len())]}
}

## Exact typed experimental layout operation.
export pure rank(fields: Columns, at: Int, live: Bool) -> Int? {
  if fields.place[at] is object.Undefined { return null }
  if fields.place[at] is object.Common { return if live { 5 } else { 6 } }
  if fields.bind[at] == abi.STB_WEAK { return if live { 2 } else { 4 } }
  if live { 1 } else { 3 }
}

## Exact typed experimental layout operation.
export pure defined_names(unit: Packed) -> List[Str] {
  [unit.fields.name[index] for index in range(unit.shell.first_global, unit.fields.name.len()) if rank(unit.fields, index, false) != null]
}
