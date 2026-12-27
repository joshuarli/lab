##! Private exact SQL Value arena; no shape-changing or SQL codec conversion.
use src.contracts.schema
use src.contracts.value
use src.contracts.failure

## Exact tag for one lane position, including distinct raw text and blob.
export enum Tag { NullValue, IntValue, RealValue, TextValue, BlobValue }
## Complete row table, row-major metadata, class payload lanes.
export type Arena = {width: Int, rowids: List[Int?], tags: List[Tag], ordinals: List[Int],
  ints: List[Int], reals: List[Float], octets: List[Bytes]}
## Explicit fallback for a pre-existing arbitrary row-list snapshot.
export enum Table { Packed(Arena), Boxed(List[schema.Row]) }

## Trusted catalog fixed-width stream; privately append exact typed cells.
export proc pack_known(rows: Stream[schema.Row], width: Int) -> Result[Arena, failure.DbError] {
  var rowids: List[Int?] = []
  var tags: List[Tag] = []
  var ordinals: List[Int] = []
  var ints: List[Int] = []
  var reals: List[Float] = []
  var octets: List[Bytes] = []
  for row in rows {
    if row.values.len() != width {
      return Err(failure.DbError.Mismatch(message: "non-exact private row width"))
    }
    for item in row.values {
      match item {
        value.SqlNull => { tags += [NullValue]; ordinals += [0] }
        value.SqlInt(n) => { tags += [IntValue]; ordinals += [ints.len()]; ints += [n] }
        value.SqlReal(n) => { tags += [RealValue]; ordinals += [reals.len()]; reals += [n] }
        value.SqlText(raw) => { tags += [TextValue]; ordinals += [octets.len()]; octets += [raw] }
        value.SqlBlob(raw) => { tags += [BlobValue]; ordinals += [octets.len()]; octets += [raw] }
      }
    }
    rowids += [row.rowid]
  }
  Ok(Arena(width: width,rowids: rowids,tags: tags,ordinals: ordinals,ints: ints,reals: reals,octets: octets))
}

stream list_rows(rows: List[schema.Row]) -> Stream[schema.Row] {
  for row in rows { yield row }
}

## Separate known snapshot admission; ragged or unknown width stays boxed.
export proc pack_snapshot(rows: List[schema.Row], width: Int?) -> Result[Table, failure.DbError] {
  if width == null or width < 0 { return Ok(Boxed(rows)) }
  let exact = width ?? 0
  for row in rows {
    if row.values.len() != exact { return Ok(Boxed(rows)) }
  }
  Ok(Packed(pack_known(list_rows(rows),exact)?))
}

## Materialize one exact verified cell, preserving raw Value class.
export pure cell_at(arena: Arena, row: Int, column: Int) -> value.Value {
  let at = row * arena.width + column
  let i = arena.ordinals[at]
  match arena.tags[at] {
    NullValue => value.SqlNull,
    IntValue => value.SqlInt(arena.ints[i]),
    RealValue => value.SqlReal(arena.reals[i]),
    TextValue => value.SqlText(arena.octets[i]),
    BlobValue => value.SqlBlob(arena.octets[i]),
  }
}

## Materialize one original whole row only at a full-value boundary.
export pure row_at(arena: Arena, row: Int) -> schema.Row {
  schema.Row(rowid: arena.rowids[row], values: [cell_at(arena,row,column) for column in range(arena.width)])
}

## Restore arbitrary fallback or admitted exact snapshot.
export pure restore(table: Table) -> List[schema.Row] {
  match table {
    Packed(arena) => [row_at(arena,i) for i in range(arena.rowids.len())],
    Boxed(rows) => rows,
  }
}
