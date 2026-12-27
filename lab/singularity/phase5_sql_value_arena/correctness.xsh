use src.contracts.schema
use src.contracts.value
use src.contracts.failure
use src.catalog.catalog
use src.storage.tree.source
use src.storage.tree.index
use src.storage.tree.types as tree
use src.rel.operators.sort
use lab96_layout as arena
use lab96_consumer as consumer

pure same_table(original: List[schema.Row], packed: arena.Arena) -> Bool {
  if original.len() != packed.rowids.len() or packed.tags.len() != packed.width * original.len() or packed.ordinals.len() != packed.tags.len() { return false }
  for i in range(original.len()) {
    let before = original[i]
    let after = arena.row_at(packed,i)
    if before.rowid != after.rowid or !consumer.same_row(before.values,after.values) { return false }
  }
  true
}
type Counts = {nulls: Int, integers: Int, reals: Int, texts: Int, blobs: Int}
pure payload_count(table: arena.Arena) -> Counts {
  var counts = Counts(nulls: 0, integers: 0, reals: 0, texts: 0, blobs: 0)
  for tag in table.tags {
    match tag {
      arena.NullValue => counts.nulls += 1,
      arena.IntValue => counts.integers += 1,
      arena.RealValue => counts.reals += 1,
      arena.TextValue => counts.texts += 1,
      arena.BlobValue => counts.blobs += 1,
    }
  }
  counts
}
let min_int = -9223372036854775807 - 1
let nan = bytes.unpack_float(bytes.from_ints([127,248,0,0,0,0,0,1])?,offset: 0,format: "binary64",endian: "big")?
let pos_inf = bytes.unpack_float(bytes.from_ints([127,240,0,0,0,0,0,0])?,offset: 0,format: "binary64",endian: "big")?
let subnormal = bytes.unpack_float(bytes.from_ints([0,0,0,0,0,0,0,1])?,offset: 0,format: "binary64",endian: "big")?
let control = [
  schema.Row(rowid: null, values: [value.SqlNull,value.SqlInt(min_int),value.SqlReal(-0.0),value.SqlText(b"\xff\x00"),value.SqlBlob(b"\xff\x00")]),
  schema.Row(rowid: 9223372036854775807, values: [value.SqlReal(nan),value.SqlReal(pos_inf),value.SqlReal(subnormal),value.SqlText(b""),value.SqlBlob(b"")]),
]
let qualified = arena.pack_snapshot(control,5)?
match qualified {
  arena.Packed(table) => {
    assert same_table(control,table)
    var copy = table
    copy.ints[0] = 17
    copy.octets[0] = b"changed"
    assert arena.cell_at(copy,0,1) == value.SqlInt(17)
    assert arena.cell_at(copy,0,3) == value.SqlText(b"changed")
    assert same_table(control,table)
  }
  else => { assert false }
}
let ragged = [schema.Row(rowid: 2, values: [value.SqlInt(1)]),schema.Row(rowid: null,values: [])]
assert arena.pack_snapshot(ragged,1)? == arena.Boxed(ragged)
assert arena.pack_snapshot(ragged,null)? == arena.Boxed(ragged)
let empty = arena.pack_snapshot([],4)?
assert arena.restore(empty).is_empty()
print "variant raw bits/NaN/Inf/subnormal/null/text/blob/extrema, alias, empty and ragged fallback exact"

assert args.len() == 1
let snapshot = source.open_quiescent(Path(args[0]))?
let limits = consumer.limits()
let state = catalog.load_catalog(snapshot,limits)?
let t = state.schema.tables.get("t")?
let w = state.schema.tables.get("w")?
let a_t = consumer.collect_table(catalog.scan_rows(snapshot,t,limits.value_bytes))?
let a_w = consumer.collect_table(catalog.scan_rows(snapshot,w,limits.value_bytes))?
let b_t = arena.pack_known(catalog.scan_rows(snapshot,t,limits.value_bytes),t.columns.len())?
let b_w = arena.pack_known(catalog.scan_rows(snapshot,w,limits.value_bytes),w.columns.len())?
assert a_t.len() == 3637 and a_w.len() == 4000 and same_table(a_t,b_t) and same_table(a_w,b_w)
assert t.columns.len() == 4 and w.columns.len() == 3
for row in a_t { assert row.rowid != null and row.values[3] == value.SqlInt(5) }
for row in a_w { assert row.rowid == null }
let t_a = consumer.collect(sort.sort(consumer.boxed(a_t,"t"),consumer.t_keys(),limits))?
let t_b = consumer.collect(sort.sort(consumer.packed(b_t,"t"),consumer.t_keys(),limits))?
let w_a = consumer.collect(sort.sort(consumer.boxed(a_w,"w"),consumer.w_keys(),limits))?
let w_b = consumer.collect(sort.sort(consumer.packed(b_w,"w"),consumer.w_keys(),limits))?
assert consumer.same_rows(t_a,t_b) and consumer.same_rows(w_a,w_b)
let exact_i1 = [ix for ix in t.indexes if ix.name == "i1"][0]
let key_parts = catalog.index_key_parts(t,exact_i1)?
var index_rows: List[List[value.Value]] = []
for entry in index.scan(snapshot,exact_i1.root_page,key_parts,tree.Forward,limits.value_bytes) { index_rows += [entry.values] }
assert consumer.same_rows(t_a,index_rows)
let want_w = consumer.collect(consumer.boxed(a_w,"w"))?
assert consumer.same_rows(w_a,want_w)
let bad_keys = [sort.SortKey(column: 99,collation: value.Binary,direction: sort.Ascending,nulls: sort.NullsFirst)]
let bad_a = consumer.collect(sort.sort(consumer.boxed(a_t,"t"),bad_keys,limits))
let bad_b = consumer.collect(sort.sort(consumer.packed(b_t,"t"),bad_keys,limits))
assert bad_a is Err(_) and bad_a == bad_b
let cap_a = consumer.collect(sort.sort(consumer.boxed(a_t,"t"),consumer.t_keys(),consumer.limits(5)))
let cap_b = consumer.collect(sort.sort(consumer.packed(b_t,"t"),consumer.t_keys(),consumer.limits(5)))
assert cap_a is Err(_) and cap_a == cap_b
let too_small = consumer.collect_table(catalog.scan_rows(snapshot,t,1))
match too_small {
  Err(error) => assert arena.pack_known(catalog.scan_rows(snapshot,t,1),t.columns.len()) == Err(error)
  else => { assert false }
}
print (json.encode({t_rows: a_t.len(),w_rows: a_w.len(),t: payload_count(b_t),w: payload_count(b_w),index_rows: index_rows.len(),ordered_w: want_w.len(),errors: 3})?)
