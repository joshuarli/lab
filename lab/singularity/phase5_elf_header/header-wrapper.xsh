
## Independent control-only entry. Never present in A or B product modules.
export pure lab42_header_fields(name: Str, data: Bytes, at: Int) -> Result[List[Int], failure.LinkError] {
  let h = header_at(name, data, at)?
  Ok([h.name, h.kind, h.flags, h.offset, h.size, h.link, h.info, h.align, h.entry_size])
}
