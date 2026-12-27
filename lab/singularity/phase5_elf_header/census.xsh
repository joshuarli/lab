## Parse real pinned Rust archive objects with unmodified XLD parser. Retain
## complete actual Objects while reporting shape/count/occupancy. No linking.
use src.elf.object as reader
use src.contracts.object
use src.contracts.request

type Census = {sections: Int, section_bytes: Int, symbols: Int, lists: Int, nonempty: Int, rows: Int,
  source_rows: Int, nonzero_offset: Int, nonzero_kind: Int, nonzero_symbol: Int, nonzero_addend: Int,
  suffixes: Int, variant_pcs: Int, discarded: Int, max_rows: Int}
pure census(unit: object.Object) -> Census {
  var stats = Census(sections: unit.sections.len(), section_bytes: 0, symbols: unit.symbols.len(), lists: unit.relocations.len(),
    nonempty: 0, rows: 0, source_rows: 0, nonzero_offset: 0, nonzero_kind: 0, nonzero_symbol: 0, nonzero_addend: 0,
    suffixes: 0, variant_pcs: 0, discarded: 0, max_rows: 0)
  for section in unit.sections { stats.section_bytes += section.data.len() }
  for symbol in unit.symbols {
    if symbol.suffix != "" { stats.suffixes += 1 }
    if symbol.variant_pcs { stats.variant_pcs += 1 }
    if symbol.discarded_from != null { stats.discarded += 1 }
  }
  for entries in unit.relocations {
    if !entries.is_empty() { stats.nonempty += 1 }
    stats.rows += entries.len()
    if entries.len() > stats.max_rows { stats.max_rows = entries.len() }
    for entry in entries {
      if entry.source != null { stats.source_rows += 1 }
      if entry.offset != 0 { stats.nonzero_offset += 1 }
      if entry.kind != 0 { stats.nonzero_kind += 1 }
      if entry.symbol != 0 { stats.nonzero_symbol += 1 }
      if entry.addend != 0 { stats.nonzero_addend += 1 }
    }
  }
  stats
}

var units: List[object.Object] = []
var rejected = 0
for arg in args {
  let path = Path(arg)
  let name = path.name()
  let input = path.read_bytes()?
  match reader.parse(name, input, request.Limits()) {
    Ok(unit) => { units += [unit] }
    Err(error) => {
      rejected += 1
      print (json.encode({name, refused: error.message})?)
    }
  }
}
for unit in units {
  print (json.encode({name: unit.name, counts: census(unit)})?)
}
print (json.encode({accepted: units.len(), rejected})?)
