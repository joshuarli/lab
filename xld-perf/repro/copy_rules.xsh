##! Isolates which record field and parameter operations copy in the pinned XSH
##! runtime. Each mode runs one expression in a loop 2000 times and prints a checksum.
##! Usage: xsh copy_rules.xsh -- MODE

enum Place { Undefined, InSection(Int), InObject(Int, Int), Else }

type Section = {name: Str, kind: Int, data: Bytes}
type Symbol = {name: Str, value: Int, kind: Int, place: Place}
type Obj = {name: Str, sections: List[Section], symbols: List[Symbol]}
type Site = {object: Int, symbol: Int}
type Resolution = {objects: List[Obj], sites: Map[Site]}
type Layout = {addresses: List[List[Int?]], positions: List[List[Int?]], chunks: List[Section]}
type Built = {res: Resolution, layout: Layout, blob: Bytes}

pure f_res_len(res: Resolution) -> Int { res.objects.len() }
pure f_obj_name(res: Resolution, o: Int) -> Int { res.objects[o].name.byte_len() }
pure f_symbol_value(res: Resolution, o: Int, i: Int) -> Int { res.objects[o].symbols[i].value }
pure f_symbols_len(res: Resolution, o: Int) -> Int { res.objects[o].symbols.len() }
pure f_unit_symbol(unit: Obj, i: Int) -> Int { unit.symbols[i].value }
pure f_row(layout: Layout, o: Int, i: Int) -> Bool { layout.addresses[o][i] == null }
pure f_row_let(layout: Layout, o: Int, i: Int) -> Bool {
  let row = layout.addresses[o]
  row[i] == null
}
pure f_positions_len(layout: Layout) -> Int { layout.positions.len() }
pure f_list_arg(rows: List[List[Int?]], o: Int, i: Int) -> Bool { rows[o][i] == null }
pure f_int_list(row: List[Int?], i: Int) -> Bool { row[i] == null }
pure f_sections_data_len(layout: Layout) -> Int { layout.chunks[0].data.len() }
pure f_bytes_len(b: Bytes) -> Int { b.len() }
pure f_bytes_byte(b: Bytes, i: Int) -> Int { b.byte_at(i) ?? 0 }
pure f_bytes_unpack(b: Bytes, at: Int) -> Result[Int, Str] {
  match bytes.unpack_le(b, width: 4, offset: at) {
    Ok(value) => Ok(value)
    Err(_) => Err("outside")
  }
}

proc build() -> Built {
  var objects: List[Obj] = []
  var addresses: List[List[Int?]] = []
  var positions: List[List[Int?]] = []
  for o in range(130) {
    var sections: List[Section] = []
    for s in range(40) { sections += [Section(name: f"{o}.{s}", kind: 1, data: b"0123456789abcdef")] }
    var symbols: List[Symbol] = []
    for k in range(200) {
      let place: Place = if k % 3 == 0 { InSection(k % 40) } else { InObject(k % 130, k % 40) }
      symbols += [Symbol(name: f"sym{o}_{k}", value: k * 8, kind: 1, place: place)]
    }
    objects += [Obj(name: f"obj{o}", sections: sections, symbols: symbols)]
    var row: List[Int?] = []
    var pos: List[Int?] = []
    for s in range(40) {
      if s % 5 == 0 { row += [null] } else { row += [1000 + s * 8] }
      if s % 5 == 0 { pos += [2000 + s * 8] } else { pos += [null] }
    }
    addresses += [row]
    positions += [pos]
  }
  var chunks: List[Section] = []
  for c in range(300) { chunks += [Section(name: f".c{c}", kind: 1, data: b"x")] }
  let sites: Map[Site] = {}
  {res: Resolution(objects: objects, sites: sites), layout: Layout(addresses: addresses, positions: positions, chunks: chunks), blob: bytes.from_ints([1 + i % 7 for i in range(4096)]) ?? b""}
}

proc main() {
  let built = build()
  let res = built.res
  let layout = built.layout
  let blob = built.blob
  let mode = if args.is_empty() { "base" } else { args[0] }
  var acc = 0
  if mode == "f_res_len" {
    for i in range(2000) { acc += f_res_len(res) }
  } else if mode == "f_obj_name" {
    for i in range(2000) { acc += f_obj_name(res, 77) }
  } else if mode == "f_symbol_value" {
    for i in range(2000) { acc += f_symbol_value(res, 77, 11) }
  } else if mode == "f_symbols_len" {
    for i in range(2000) { acc += f_symbols_len(res, 77) }
  } else if mode == "f_unit_symbol" {
    for i in range(2000) { acc += f_unit_symbol(res.objects[77], 11) }
  } else if mode == "f_row" {
    for i in range(2000) { if f_row(layout, 11, 23) { acc += 1 } }
  } else if mode == "f_row_let" {
    for i in range(2000) { if f_row_let(layout, 11, 23) { acc += 1 } }
  } else if mode == "f_positions_len" {
    for i in range(2000) { acc += f_positions_len(layout) }
  } else if mode == "f_list_arg" {
    for i in range(2000) { if f_list_arg(layout.addresses, 11, 23) { acc += 1 } }
  } else if mode == "f_int_list" {
    for i in range(2000) { if f_int_list(layout.addresses[11], 23) { acc += 1 } }
  } else if mode == "f_sections_data_len" {
    for i in range(2000) { acc += f_sections_data_len(layout) }
  } else if mode == "f_bytes_len" {
    for i in range(2000) { acc += f_bytes_len(blob) }
  } else if mode == "f_bytes_byte" {
    for i in range(2000) { acc += f_bytes_byte(blob, i) }
  } else if mode == "f_bytes_unpack" {
    for i in range(2000) { acc += f_bytes_unpack(blob, i) ?? 0 }
  } else if mode == "inline_symbol" {
    for i in range(2000) { acc += res.objects[77].symbols[11].value }
  } else if mode == "inline_row" {
    for i in range(2000) { if layout.addresses[11][23] == null { acc += 1 } }
  }
  print f"acc={acc}"
}

main()
