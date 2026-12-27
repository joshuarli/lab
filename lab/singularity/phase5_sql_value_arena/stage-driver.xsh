use src.contracts.failure
use src.catalog.catalog
use src.storage.tree.source
use lab96_layout as arena
use lab96_consumer as consumer

proc fence(label: Str) -> Result[Unit] {
  io.write_stderr(label + "\n")
  io.flush_stderr()?
  assert io.stdin_line()? == "go"
  Ok(())
}
assert args.len() == 2
let mode = args[0]
assert mode == "A" or mode == "B"
fence("before")?
let snapshot = source.open_quiescent(Path(args[1]))?
let limits = consumer.limits()
let state = catalog.load_catalog(snapshot,limits)?
let t = state.schema.tables.get("t")?
let w = state.schema.tables.get("w")?
assert t.columns.len() == 4 and w.columns.len() == 3
fence("catalog")?
if mode == "A" {
  let first = consumer.collect_table(catalog.scan_rows(snapshot,t,limits.value_bytes))?
  let second = consumer.collect_table(catalog.scan_rows(snapshot,w,limits.value_bytes))?
  assert first.len() == 3637 and second.len() == 4000
  fence("retained")?
  print "t"
  consumer.emit(consumer.boxed(first,"t"),consumer.t_keys())?
  print "w"
  consumer.emit(consumer.boxed(second,"w"),consumer.w_keys())?
} else {
  let first = arena.pack_known(catalog.scan_rows(snapshot,t,limits.value_bytes),t.columns.len())?
  let second = arena.pack_known(catalog.scan_rows(snapshot,w,limits.value_bytes),w.columns.len())?
  assert first.rowids.len() == 3637 and second.rowids.len() == 4000
  fence("retained")?
  print "t"
  consumer.emit(consumer.packed(first,"t"),consumer.t_keys())?
  print "w"
  consumer.emit(consumer.packed(second,"w"),consumer.w_keys())?
}
