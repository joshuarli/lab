##! Reduced reproduction of xld's ELF symbol and relocation table parsing.
##! Reads synthetic tables shaped like the runtime-fixture closure (78,053 symbols,
##! 311,448 relocations in 15,361 sections) and builds record Lists the way
##! src/elf/object.xsh does.
##! Usage: xsh parse_kernel.xsh -- DATADIR [symbols|relocs]

type Symbol = {name: Str, value: Int, size: Int, bind: Int, kind: Int, visibility: Int, section: Int}
type Relocation = {offset: Int, kind: Int, symbol: Int, addend: Int}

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

pure text_at(input: Str, table: Bytes, offset: Int) -> Result[Str, Str] {
  if offset == 0 { return Ok("") }
  if offset < 0 or offset >= table.len() { return Err(input) }
  let end = table.find(b"\0", start: offset)
  if end == null { return Err(input) }
  Ok(table[offset..end].utf8() ?? "")
}

pure parse_symbols(symtab: Bytes, strtab: Bytes) -> Result[List[Symbol], Str] {
  var symbols: List[Symbol] = []
  let count = symtab.len() / 24
  for index in range(count) {
    let at = index * 24
    let name = text_at("symtab", strtab, u32("symtab", symtab, at)?)?
    let value = u64("symtab", symtab, at + 8)?
    let size = u64("symtab", symtab, at + 16)?
    let info = symtab.byte_at(at + 4) ?? 0
    let other = symtab.byte_at(at + 5) ?? 0
    let section = bytes.unpack_le(symtab, width: 2, offset: at + 6) ?? 0
    symbols += [Symbol(name: name, value: value, size: size, bind: info / 16, kind: info % 16, visibility: other % 4, section: section)]
  }
  Ok(symbols)
}

pure parse_relocs(data: Bytes) -> Result[List[List[Relocation]], Str] {
  let groups = u32("relocs", data, 0)?
  var all: List[List[Relocation]] = []
  var at = 8
  for g in range(groups) {
    let count = u32("relocs", data, at + 4)?
    at += 8
    var entries: List[Relocation] = []
    for k in range(count) {
      let offset = u64("relocs", data, at)?
      let kind = u32("relocs", data, at + 8)?
      let symbol = u32("relocs", data, at + 12)?
      let addend = u64("relocs", data, at + 16)?
      entries += [Relocation(offset: offset, kind: kind, symbol: symbol, addend: addend)]
      at += 24
    }
    all += [entries]
  }
  Ok(all)
}

proc entrypoint() -> Result[Unit, Str] {
  if args.len() < 1 { return Err("usage: parse_kernel.xsh -- DATADIR [symbols|relocs]") }
  let dir = args[0]
  let mode = if args.len() > 1 { args[1] } else { "symbols" }
  if mode == "symbols" {
    let symtab = match fp"{dir}/symtab.bin".read_bytes() {
      Ok(data) => data
      Err(error) => { return Err(f"read symtab: {error.message}") }
    }
    let strtab = match fp"{dir}/strtab.bin".read_bytes() {
      Ok(data) => data
      Err(error) => { return Err(f"read strtab: {error.message}") }
    }
    let symbols = parse_symbols(symtab, strtab)?
    var acc = 0
    for symbol in symbols { acc += symbol.value + symbol.size + symbol.name.byte_len() }
    print f"symbols={symbols.len()} acc={acc}"
  } else {
    let data = match fp"{dir}/relocs.bin".read_bytes() {
      Ok(bytes) => bytes
      Err(error) => { return Err(f"read relocs: {error.message}") }
    }
    let all = parse_relocs(data)?
    var acc = 0
    var count = 0
    for entries in all {
      count += entries.len()
      for entry in entries { acc += entry.offset + entry.symbol + entry.addend }
    }
    print f"groups={all.len()} relocations={count} acc={acc}"
  }
  Ok(())
}

match entrypoint() {
  Ok(_) => ()
  Err(problem) => { eprint f"parse_kernel: {problem}"; exit 1 }
}
