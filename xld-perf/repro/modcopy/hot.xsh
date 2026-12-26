##! Reduced copies of two xld hot functions, unchanged except for the module they live in.
##! tombstone.is_dead (src/reloc/tombstone.xsh:16) and arrange.section_address (src/layout/arrange.xsh:369).

use contracts

## True when the symbol's section is in no output section, so it has neither an address nor an offset.
export pure is_dead(resolution: contracts.Resolution, layout: contracts.Layout, site: contracts.Site) -> Bool {
  let place = resolution.objects[site.object].symbols[site.symbol].place
  match place {
    contracts.InSection(index) => layout.addresses[site.object][index] == null and layout.positions[site.object][index] == null
    contracts.InObject(owner, index) => layout.addresses[owner][index] == null and layout.positions[owner][index] == null
    else => false
  }
}

## The run-time address a place gives; copy of xld arrange.section_address.
export pure section_address(resolution: contracts.Resolution, layout: contracts.Layout, owner: Int, index: Int, symbol: contracts.Symbol, in_file: Bool) -> Result[Int, Str] {
  var base = layout.addresses[owner][index]
  if base == null and in_file { base = layout.positions[owner][index] }
  let unit = resolution.objects[owner]
  if base == null { return Err(f"not loaded: {unit.name}") }
  Ok((base ?? 0) + symbol.value)
}

## Symbol address for a site; copy of xld arrange.address_of.
export pure address_of(resolution: contracts.Resolution, layout: contracts.Layout, site: contracts.Site, in_file: Bool) -> Result[Int, Str] {
  let unit = resolution.objects[site.object]
  let symbol = unit.symbols[site.symbol]
  match symbol.place {
    contracts.InSection(index) => section_address(resolution, layout, site.object, index, symbol, in_file)
    contracts.InObject(owner, index) => section_address(resolution, layout, owner, index, symbol, in_file)
    else => Ok(0)
  }
}

## Definition lookup; copy of xld symbols.definition.
export pure definition(resolution: contracts.Resolution, object_index: Int, index: Int) -> Result[contracts.Site?, Str] {
  let unit = resolution.objects[object_index]
  let symbol = unit.symbols[index]
  if index < unit.first_global { return Ok(contracts.Site(object: object_index, symbol: index)) }
  if let Ok(site) = resolution.sites.get(symbol.name) { return Ok(site) }
  Ok(null)
}
