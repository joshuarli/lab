let db = sqlite.memory()?
let info = db.query("select sqlite_version(), sqlite_source_id()")?.rows
for row in info {
  for cell in row { if cell is Str { print cell } }
}
for row in db.query("pragma compile_options")?.rows {
  let cell: Any = row[0]
  if cell is Str { print f"option:{cell}" }
}
