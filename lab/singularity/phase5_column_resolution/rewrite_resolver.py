#!/usr/bin/env python3
"""Exact source extraction/projected resolver and independent boxed adapter."""
import hashlib,sys
from pathlib import Path
src, projected, adapter=map(Path,sys.argv[1:4])
raw=src.read_text()
assert hashlib.sha256(raw.encode()).hexdigest()=="30dab55cd292e991e7d4d80e25d38843d4b88da774498b7f5cf7774c3ca7750f"
start=raw.index("## Resolves names across objects in input order.")
end=raw.index("## One shared library symbol's name and type.")
block=raw[start:end]
def replace(a,b,n=1):
 global block
 assert block.count(a)==n,(a,block.count(a))
 block=block.replace(a,b)
replace("objects: List[object.Object]", "objects: List[columns.Packed]",2)
replace("Result[plan.Resolution, failure.LinkError]", "Result[Resolution, failure.LinkError]")
replace("unit.first_global, unit.symbols.len()", "unit.shell.first_global, unit.fields.name.len()",2)
replace("let symbol = unit.symbols[index]", "let symbol = unit.fields",2)
replace("symbol.place is object.Undefined", "symbol.place[index] is object.Undefined",2)
replace("symbol.place is object.Common", "symbol.place[index] is object.Common",2)
replace("symnames.symbol_key(symbol)", "projected_key(symbol,index)",2)
replace("let earlier = objects[site.object].symbols[site.symbol]", "let earlier = objects[site.object].fields",2)
replace("earlier.place == symbol.place", "earlier.place[site.symbol] == symbol.place[index]",2)
replace('earlier.suffix == "" and symbol.suffix != ""','earlier.suffix[site.symbol] == "" and symbol.suffix[index] != ""')
replace("symbol.bind == abi.STB_WEAK", "symbol.bind[index] == abi.STB_WEAK",2)
replace("earlier.bind != abi.STB_WEAK", "earlier.bind[site.symbol] != abi.STB_WEAK")
replace("{unit.name}: {objects[site.object].name}: {spelled.shown(symbol.name, demangle_enabled, objects[site.object].is_rust)}",
        "{unit.shell.name}: {objects[site.object].shell.name}: {spelled.shown(symbol.name[index], demangle_enabled, objects[site.object].shell.is_rust)}",2)
replace("Ok(plan.Resolution(objects: objects, sites: sites, imports: imports))",
        "Ok(Resolution(objects: objects, shell: plan.Resolution(objects: [], sites: sites, imports: imports)))")
header="""##! Exact source-bound projected experimental symbol resolver.
use src.contracts.abi
use src.contracts.failure
use src.contracts.object
use src.contracts.plan
use src.version.names as symnames
use src.demangle.demangle as spelled
use lab66_layout as columns

## Complete original plan metadata plus retained exact column objects.
export type Resolution = {objects: List[columns.Packed], shell: plan.Resolution}

# Same key/raw behavior as actual src/version/names.xsh; no reconstructed row.
pure projected_key(symbol: columns.Columns, index: Int) -> Str {
  let name = symbol.name[index]
  let suffix = symbol.suffix[index]
  if suffix == "" and name.find("@") == null { return name }
  symnames.key(if suffix == "" { name } else { name + suffix })
}

## Escape only at an original whole-row API boundary.
export pure restore(value: Resolution) -> plan.Resolution {
  {...value.shell, objects: [columns.restore(unit) for unit in value.objects]}
}

## Adapter for original escaping logical plan contract.
export pure resolve_escaping(objects: List[columns.Packed], allow_multiple: Bool = false, imports: Map[Bool] = {}, demangle_enabled: Bool = true) -> Result[plan.Resolution, failure.LinkError] {
  Ok(restore(resolve(objects, allow_multiple: allow_multiple, imports: imports, demangle_enabled: demangle_enabled)?))
}

"""
projected.write_text(header+block)
adapter_block="""## Resolves names at the original boxed API boundary via isolated projected resolver.
export pure resolve(objects: List[object.Object], allow_multiple: Bool = false, imports: Map[Bool] = {}, demangle_enabled: Bool = true) -> Result[plan.Resolution, failure.LinkError] {
  projected.resolve_escaping([columns.transpose(unit) for unit in objects], allow_multiple: allow_multiple, imports: imports, demangle_enabled: demangle_enabled)
}

## Every strong losing definition, through isolated projected resolver.
export pure duplicates(objects: List[object.Object], demangle_enabled: Bool = true) -> List[Str] {
  projected.duplicates([columns.transpose(unit) for unit in objects], demangle_enabled: demangle_enabled)
}

"""
adapter.write_text((raw[:start]+adapter_block+raw[end:]).replace(
    "use src.demangle.demangle as spelled\n","use src.demangle.demangle as spelled\nuse lab66_layout as columns\nuse lab79_resolution as projected\n"))
