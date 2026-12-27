
## Independent control-only entry; not included in A or B product modules.
export pure lab61_text_at(name: Str, table: Bytes, offset: Int) -> Result[Str, failure.LinkError] {
  text_at(name, table, offset)
}
