##! Drives the reduced xld hot functions over a synthetic object closure shaped like
##! the runtime fixture: objects with many sections and symbols, rows indexed by section.
##! Usage: xsh main.xsh -- MODE [OBJECTS [SECTIONS [SYMBOLS]]]
##! Modes: is_dead, address_of, definition, base.

use contracts
use hot

type Built = {resolution: contracts.Resolution, layout: contracts.Layout}

proc build(n: Int, sections_per: Int, symbols_per: Int) -> Built {
  var objects: List[contracts.Object] = []
  var addresses: List[List[Int?]] = []
  var positions: List[List[Int?]] = []
  for o in range(n) {
    var sections: List[contracts.Section] = []
    for s in range(sections_per) {
      sections += [contracts.Section(name: f".s{o}.{s}", kind: 1, flags: 2, align: 8, entry_size: 0, size: 16, link: 0, info: 0, data: b"0123456789abcdef")]
    }
    var symbols: List[contracts.Symbol] = []
    for k in range(symbols_per) {
      let place: contracts.Place = if k % 3 == 0 { contracts.InSection(k % sections_per) } else if k % 3 == 1 { contracts.InObject(k % n, k % sections_per) } else { contracts.Undefined }
      symbols += [contracts.Symbol(name: f"sym{o}_{k}", value: k * 8, size: 4, bind: 1, kind: 1, visibility: 0, place: place)]
    }
    objects += [contracts.Object(name: f"obj{o}", sections: sections, symbols: symbols, first_global: symbols.len() / 2, relocations: [])]
    var row: List[Int?] = []
    var pos: List[Int?] = []
    for s in range(sections_per) {
      if s % 5 == 0 { row += [null] } else { row += [1000 + s * 8] }
      if s % 5 == 0 { pos += [2000 + s * 8] } else { pos += [null] }
    }
    addresses += [row]
    positions += [pos]
  }
  let sites: Map[contracts.Site] = {}
  let resolution = contracts.Resolution(objects: objects, sites: sites)
  let layout = contracts.Layout(addresses: addresses, positions: positions, file_size: 6827608)
  {resolution: resolution, layout: layout}
}

pure in_debug(name: Str) -> Bool {
  name.starts_with(".debug_")
}

pure tombstone_value(machine_kind: Int, section: Str) -> Int? {
  if machine_kind != 257 { return null }
  if section == ".debug_loc" or section == ".debug_ranges" { 1 } else { 0 }
}

proc main() {
  let n = if args.len() > 1 { args[1] as Int } else { 130 }
  let sections_per = if args.len() > 2 { args[2] as Int } else { 40 }
  let symbols_per = if args.len() > 3 { args[3] as Int } else { 200 }
  let mode = if args.is_empty() { "base" } else { args[0] }
  let built = build(n, sections_per, symbols_per)
  let resolution = built.resolution
  let layout = built.layout
  let site = contracts.Site(object: n * 3 / 5, symbol: 11)
  var acc = 0
  if mode == "is_dead" {
    for i in range(2000) {
      let s = contracts.Site(object: i % n, symbol: 11)
      if hot.is_dead(resolution, layout, s) { acc += 1 }
    }
  } else if mode == "address_of" {
    for i in range(2000) {
      let s = contracts.Site(object: i % n, symbol: 11)
      acc += hot.address_of(resolution, layout, s, false) ?? 0
    }
  } else if mode == "is_dead_ctx" {
    var target = 0
    var addend = 5
    var cursor = 0
    var position = 0
    let section_name = ".debug_info"
    for i in range(2000) {
      let s = contracts.Site(object: i % n, symbol: 11)
      let site: contracts.Site? = s
      if site != null and in_debug(section_name) and hot.is_dead(resolution, layout, s) {
        let mark = tombstone_value(257, section_name)
        if mark != null {
          target = mark ?? 0
          addend = 0
        }
        acc += target + addend + 1
      }
      cursor += 1
      position += 1
    }
  } else if mode == "definition" {
    for i in range(2000) {
      let s = hot.definition(resolution, i % n, 11) ?? null
      if s != null { acc += s.symbol }
    }
  }
  print f"acc={acc}"
}

main()
