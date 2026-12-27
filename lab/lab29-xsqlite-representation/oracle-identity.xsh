let db = sqlite.memory()?
let version_rows = db.query("select sqlite_version()")?.rows
for row in version_rows {
  let cell: Any = row[0]
  if cell is Str { print f"{cell}" }
}
let source_rows = db.query("select sqlite_source_id()")?.rows
for row in source_rows {
  let cell: Any = row[0]
  if cell is Str { print f"{cell}" }
}
for row in db.query("pragma compile_options")?.rows {
  let cell: Any = row[0]
  if cell is Str { print f"option:{cell}" }
}
