##! Probes when XSH copies aggregate values: record fields hold Lists and Bytes,
##! and the shapes follow the xld hot functions (is_dead, address_of, fields.u32).
##! Usage: xsh copy_probe2.xsh -- MODE [OBJECTS [SYMBOLS_PER_OBJECT]]

enum Place { Undefined, InSection(Int), InObject(Int, Int), Else }

type Section = {name: Str, kind: Int, data: Bytes}
type Symbol = {name: Str, value: Int, kind: Int, place: Place}
type Obj = {name: Str, sections: List[Section], symbols: List[Symbol]}
type Site = {object: Int, symbol: Int}
type Resolution = {objects: List[Obj], sites: Map[Site]}
type Layout = {addresses: List[List[Int?]], positions: List[List[Int?]], chunks: List[Section]}
type Built = {res: Resolution, layout: Layout, blob: Bytes}

pure get_blob_len(t: Layout) -> Int { t.positions.len() }

pure get_blob_len_result(t: Layout) -> Result[Int, Str] { Ok(t.positions.len()) }

pure get_blob_len_loop(t: Layout) -> Int {
  var total = 0
  for i in range(1) { total += t.positions.len() }
  total
}

pure get_blob_len_branch(t: Layout, flag: Bool) -> Int {
  if flag { t.positions.len() } else { 0 }
}

pure u32_like(input: Str, data: Bytes, at: Int) -> Result[Int, Str] {
  match bytes.unpack_le(data, width: 4, offset: at) {
    Ok(value) => Ok(value)
    Err(_) => Err(f"outside: {input}")
  }
}

pure sum_gen(x: Bytes) -> Result[Int, Str] {
  var total = 0
  for i in range(x.len()) { total += x.byte_at(i) ?? 0 }
  Ok(total)
}

pure is_dead_like(res: Resolution, layout: Layout, site: Site) -> Bool {
  let place = res.objects[site.object].symbols[site.symbol].place
  match place {
    InSection(index) => layout.addresses[site.object][index] == null and layout.positions[site.object][index] == null
    InObject(owner, index) => layout.addresses[owner][index] == null and layout.positions[owner][index] == null
    else => false
  }
}

pure address_like(res: Resolution, layout: Layout, site: Site) -> Result[Int, Str] {
  let unit = res.objects[site.object]
  let symbol = unit.symbols[site.symbol]
  match symbol.place {
    InSection(index) => {
      let base = layout.addresses[site.object][index]
      if base == null { return Err("not loaded") }
      Ok((base ?? 0) + symbol.value)
    }
    else => Ok(0)
  }
}

pure section_like(res: Resolution, layout: Layout, site: Site) -> Result[Int, Str] {
  let unit = res.objects[site.object]
  let section = unit.sections[0]
  let loaded = layout.addresses[site.object][0]
  if loaded == null { return Err(section.name) }
  Ok((loaded ?? 0) + site.symbol)
}

proc build(n: Int, sym_n: Int, sec_n: Int) -> Built {
  var objects: List[Obj] = []
  var addresses: List[List[Int?]] = []
  var positions: List[List[Int?]] = []
  for o in range(n) {
    var sections: List[Section] = []
    for s in range(sec_n) { sections += [Section(name: f"{o}.{s}", kind: 1, data: b"0123456789abcdef")] }
    var symbols: List[Symbol] = []
    for k in range(sym_n) {
      let place: Place = if k % 3 == 0 { InSection(k % sec_n) } else { InObject(k % n, k % sec_n) }
      symbols += [Symbol(name: f"sym{o}_{k}", value: k * 8, kind: 1, place: place)]
    }
    objects += [Obj(name: f"obj{o}", sections: sections, symbols: symbols)]
    var row: List[Int?] = []
    var pos: List[Int?] = []
    for s in range(sec_n) {
      if s % 5 == 0 { row += [null] } else { row += [1000 + s * 8] }
      if s % 5 == 0 { pos += [2000 + s * 8] } else { pos += [null] }
    }
    addresses += [row]
    positions += [pos]
  }
  var chunks: List[Section] = []
  for c in range(300) { chunks += [Section(name: f".c{c}", kind: 1, data: b"x")] }
  let sites: Map[Site] = {}
  let res = Resolution(objects: objects, sites: sites)
  let layout = Layout(addresses: addresses, positions: positions, chunks: chunks)
  let blob = bytes.from_ints([1 + i % 7 for i in range(4096)]) ?? b""
  {res: res, layout: layout, blob: blob}
}

proc main() {
  let n = if args.len() > 1 { args[1] as Int } else { 130 }
  let sym_n = if args.len() > 2 { args[2] as Int } else { 200 }
  let sec_n = if args.len() > 3 { args[3] as Int } else { 40 }
  let built = build(n, sym_n, sec_n)
  let res = built.res
  let layout = built.layout
  let blob = built.blob
  let site = Site(object: n * 3 / 5, symbol: 11)
  let mode = if args.is_empty() { "base" } else { args[0] }
  var acc = 0
  if mode == "layout_simple" {
    for i in range(2000) { acc += get_blob_len(layout) }
  } else if mode == "layout_result" {
    for i in range(2000) { acc += get_blob_len_result(layout) ?? 0 }
  } else if mode == "layout_loop" {
    for i in range(2000) { acc += get_blob_len_loop(layout) }
  } else if mode == "layout_branch" {
    for i in range(2000) { acc += get_blob_len_branch(layout, true) }
  } else if mode == "is_dead" {
    for i in range(2000) { if is_dead_like(res, layout, site) { acc += 1 } }
  } else if mode == "address" {
    for i in range(2000) { acc += address_like(res, layout, site) ?? 0 }
  } else if mode == "section" {
    for i in range(2000) { acc += section_like(res, layout, site) ?? 0 }
  } else if mode == "u32_bytes" {
    for i in range(4000) { acc += u32_like("blob", blob, i) ?? 0 }
  } else if mode == "sum_gen" {
    for i in range(100) { acc += sum_gen(blob) ?? 0 }
  } else if mode == "inline_chain" {
    for i in range(2000) { if res.objects[site.object].symbols[site.symbol].kind == 1 { acc += 1 } }
  } else if mode == "symbols_len" {
    for i in range(2000) { acc += res.objects[site.object].symbols.len() }
  } else if mode == "place_only" {
    for i in range(2000) {
      let place = res.objects[site.object].symbols[site.symbol].place
      match place {
        InSection(index) => { if index == 99 { acc += 1 } }
        InObject(owner, index) => { if owner == index { acc += 1 } }
        else => ()
      }
    }
  } else if mode == "name_len" {
    for i in range(2000) { acc += res.objects[site.object].symbols[site.symbol].name.byte_len() }
  }
  print f"acc={acc}"
}

main()
