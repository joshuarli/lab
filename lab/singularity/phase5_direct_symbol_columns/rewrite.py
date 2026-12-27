#!/usr/bin/env python3
"""Exact parser-local direct column producer; never touch original file."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2])
raw=p.read_text()
assert hashlib.sha256(raw.encode()).hexdigest()=="f313ae9ea154a63a94c5dac4b145e74d8417287cb46769f99833a04a5b7f9a3c"
def replace(a,b,n=1):
 global raw
 assert raw.count(a)==n,(a,raw.count(a))
 raw=raw.replace(a,b)
replace("use src.elf.names\n","use src.elf.names\nuse lab66_layout as columns\n")
replace("-> Result[List[object.Symbol], failure.LinkError] {","-> Result[columns.Columns, failure.LinkError] {")
replace("  var symbols: List[object.Symbol] = []\n","""  var col_name: List[Str] = []
  var col_value: List[Int] = []
  var col_size: List[Int] = []
  var col_bind: List[Int] = []
  var col_kind: List[Int] = []
  var col_visibility: List[Int] = []
  var col_place: List[object.Place] = []
  var col_suffix: List[Str] = []
  var col_variant: List[Bool] = []
  var col_discarded: List[Int?] = []
""", n=2) # Correct second declaration below, exact original occurrences.
replace("""    symbols += [object.Symbol(
      name: text_at(name, strings, bytes.read_le(table, 4, at) ?? -1)?,
      value: bytes.read_le(table, 8, at + 8) ?? 0,
      size: bytes.read_le(table, 8, at + 16) ?? 0,
      bind: info / 16,
      kind: info % 16,
      visibility: other % 4,
      place: place,
      variant_pcs: other.word_and(128) != 0,
    )]
  }
  Ok(symbols)""","""    # Evaluate original named fields in original order before any append.
    let sym_name = text_at(name, strings, bytes.read_le(table, 4, at) ?? -1)?
    let sym_value = bytes.read_le(table, 8, at + 8) ?? 0
    let sym_size = bytes.read_le(table, 8, at + 16) ?? 0
    let sym_bind = info / 16
    let sym_kind = info % 16
    let sym_visibility = other % 4
    let sym_variant = other.word_and(128) != 0
    # Private append-only columns; nothing is observable before successful return.
    col_name += [sym_name]
    col_value += [sym_value]
    col_size += [sym_size]
    col_bind += [sym_bind]
    col_kind += [sym_kind]
    col_visibility += [sym_visibility]
    col_place += [place]
    col_suffix += [""]
    col_variant += [sym_variant]
    col_discarded += [null]
  }
  Ok(columns.Columns(name: col_name, value: col_value, size: col_size,
    bind: col_bind, kind: col_kind, visibility: col_visibility, place: col_place,
    suffix: col_suffix, variant_pcs: col_variant, discarded_from: col_discarded))""")
replace("symbols: List[object.Symbol], symbol_table: Int?","symbols: columns.Columns, symbol_table: Int?")
replace("symbols.len()","symbols.name.len()",4)
replace("""  let symbol = symbols[section.info]
  let signature = match symbol.place {
    object.InSection(target) => if symbol.kind == abi.STT_SECTION { sections[target].name } else { symbol.name }
    else => symbol.name
  }""","""  let signature = match symbols.place[section.info] {
    object.InSection(target) => if symbols.kind[section.info] == abi.STT_SECTION { sections[target].name } else { symbols.name[section.info] }
    else => symbols.name[section.info]
  }""")
replace("export pure parse(name: Str, data: Bytes, limits: request.Limits) -> Result[object.Object, failure.LinkError] {",
        "export pure parse_direct(name: Str, data: Bytes, limits: request.Limits) -> Result[columns.Packed, failure.LinkError] {")
replace("""  var col_name: List[Str] = []
  var col_value: List[Int] = []
  var col_size: List[Int] = []
  var col_bind: List[Int] = []
  var col_kind: List[Int] = []
  var col_visibility: List[Int] = []
  var col_place: List[object.Place] = []
  var col_suffix: List[Str] = []
  var col_variant: List[Bool] = []
  var col_discarded: List[Int?] = []
  var first_global = 0""",
"""  var symbols = columns.Columns(name: [], value: [], size: [], bind: [], kind: [],
    visibility: [], place: [], suffix: [], variant_pcs: [], discarded_from: [])
  var first_global = 0""")
replace("Ok(object.Object(name: name, machine: machine, sections: sections, symbols: symbols, first_global: first_global, relocations: relocations, groups: groups, is_rust: is_rust))",
"Ok(columns.Packed(shell: object.Object(name: name, machine: machine, sections: sections, symbols: [], first_global: first_global, relocations: relocations, groups: groups, is_rust: is_rust), fields: symbols))")
raw+="""

## Compatibility adapter for actual escaping full-row consumer.
export pure parse(name: Str, data: Bytes, limits: request.Limits) -> Result[object.Object, failure.LinkError] {
  Ok(columns.restore(parse_direct(name, data, limits)?))
}
"""
out.write_text(raw)
