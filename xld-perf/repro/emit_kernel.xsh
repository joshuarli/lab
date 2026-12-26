##! Reduced reproduction of xld's relocation emission (src/reloc/apply.xsh relocated).
##! Reads synthetic loaded sections (5,716 sections, 6,827,608 bytes) and their
##! relocations (241,766), then builds each patched section as a List[Bytes] of
##! slices and fields and concatenates it.
##! Usage: xsh emit_kernel.xsh -- DATADIR [load|emit]

type Relocation = {offset: Int, kind: Int, symbol: Int, addend: Int}
type Section = {name: Str, kind: Int, data: Bytes}
type EmitGroup = {section: Section, entries: List[Relocation]}

pure u32(input: Str, data: Bytes, at: Int) -> Result[Int, Str] {
  match bytes.unpack_le(data, width: 4, offset: at) {
    Ok(value) => Ok(value)
    Err(_) => Err(f"outside: {input} at {at}")
  }
}

pure u64(input: Str, data: Bytes, at: Int) -> Result[Int, Str] {
  match bytes.unpack_le(data, width: 8, offset: at) {
    Ok(value) => Ok(value)
    Err(_) => Err(f"outside: {input} at {at}")
  }
}

pure relocated_section(section: Section, entries: List[Relocation]) -> Result[Bytes, Str] {
  if entries.is_empty() { return Ok(section.data) }
  var parts: List[Bytes] = []
  var cursor = 0
  let ordered = entries |> sort-by .offset
  for entry in ordered {
    let width = 8
    if entry.offset < cursor { return Err("overlap") }
    if entry.offset + width > section.data.len() { return Err("outside") }
    let before = section.data.slice(entry.offset, length: width)
    let base = before.byte_at(0) ?? 0
    let field = bytes.pack_le(entry.symbol * 8 + entry.addend + base, 8) ?? b""
    parts += [section.data.slice(cursor, length: entry.offset - cursor), field]
    cursor = entry.offset + width
  }
  Ok(bytes.concat(parts + [section.data.slice(cursor)]))
}

proc load_groups(dir: Str) -> Result[List[EmitGroup], Str] {
  let section_bytes = match fp"{dir}/emit_sections.bin".read_bytes() {
    Ok(data) => data
    Err(error) => { return Err(f"read sections: {error.message}") }
  }
  let data = match fp"{dir}/emit_relocs.bin".read_bytes() {
    Ok(data) => data
    Err(error) => { return Err(f"read relocs: {error.message}") }
  }
  let groups = u32("emit", data, 0)?
  var result: List[EmitGroup] = []
  var at = 8
  var offset = 0
  for g in range(groups) {
    let length = u32("emit", data, at)?
    let count = u32("emit", data, at + 4)?
    at += 8
    var entries: List[Relocation] = []
    for k in range(count) {
      let entry_offset = u64("emit", data, at)?
      let kind = u32("emit", data, at + 8)?
      let symbol = u32("emit", data, at + 12)?
      let addend = u64("emit", data, at + 16)?
      entries += [Relocation(offset: entry_offset, kind: kind, symbol: symbol, addend: addend)]
      at += 24
    }
    let section = Section(name: f"section{g}", kind: 1, data: section_bytes.slice(offset, length: length) ?? b"")
    result += [EmitGroup(section: section, entries: entries)]
    offset += length
  }
  Ok(result)
}

proc entrypoint() -> Result[Unit, Str] {
  if args.len() < 1 { return Err("usage: emit_kernel.xsh -- DATADIR [load|emit]") }
  let dir = args[0]
  let mode = if args.len() > 1 { args[1] } else { "load" }
  let groups = load_groups(dir)?
  var acc = 0
  var total = 0
  var relocations = 0
  for group in groups {
    relocations += group.entries.len()
    if mode == "emit" {
      let out = match relocated_section(group.section, group.entries) {
        Ok(data) => data
        Err(problem) => { return Err(problem) }
      }
      total += out.len()
      acc += out.byte_at(0) ?? 0
    } else {
      total += group.section.data.len()
      acc += group.entries.len()
    }
  }
  print f"groups={groups.len()} sections_bytes={total} relocations={relocations} acc={acc}"
  Ok(())
}

match entrypoint() {
  Ok(_) => ()
  Err(problem) => { eprint f"emit_kernel: {problem}"; exit 1 }
}
