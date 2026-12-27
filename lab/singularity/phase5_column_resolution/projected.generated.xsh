##! Exact source-bound projected experimental symbol resolver.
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

## Resolves names across objects in input order. A strong definition beats a weak one; two strong ones are an error
## unless `allow_multiple`, which keeps the first. Common symbols define nothing here: the linker's object defines the
## ones no input does. Duplicate definitions are reported for every loser, in input order, in one failure.
## imports names the globals a shared library defines, which satisfy a reference without a definition in the objects.
export pure resolve(objects: List[columns.Packed], allow_multiple: Bool = false, imports: Map[Bool] = {}, demangle_enabled: Bool = true) -> Result[Resolution, failure.LinkError] {
  var sites: Map[plan.Site] = {}
  var duplicates: List[Str] = []
  for object_index, unit in objects {
    for index in range(unit.shell.first_global, unit.fields.name.len()) {
      let symbol = unit.fields
      if symbol.place[index] is object.Undefined or symbol.place[index] is object.Common { continue }
      let name = projected_key(symbol,index)
      let known = sites.get(name)
      if let Ok(site) = known {
        let earlier = objects[site.object].fields
        # `foo` and `foo@@V` of one object name one place; the suffixed entry carries the version.
        if site.object == object_index and earlier.place[site.symbol] == symbol.place[index] {
          if earlier.suffix[site.symbol] == "" and symbol.suffix[index] != "" {
            sites[name] = plan.Site(object: object_index, symbol: index)
          }
          continue
        }
        if symbol.bind[index] == abi.STB_WEAK { continue }
        if earlier.bind[site.symbol] != abi.STB_WEAK {
          if !allow_multiple {
            duplicates += [f"duplicate symbol: {unit.shell.name}: {objects[site.object].shell.name}: {spelled.shown(symbol.name[index], demangle_enabled, objects[site.object].shell.is_rust)}"]
          }
          continue
        }
      }
      sites[name] = plan.Site(object: object_index, symbol: index)
    }
  }
  if !duplicates.is_empty() { return Err(failure.LinkError.Report(lines: duplicates)) }
  Ok(Resolution(objects: objects, shell: plan.Resolution(objects: [], sites: sites, imports: imports)))
}

## Every strong definition that loses to an earlier strong one, as the donor's `check_duplicate_symbols` names them.
export pure duplicates(objects: List[columns.Packed], demangle_enabled: Bool = true) -> List[Str] {
  var sites: Map[plan.Site] = {}
  var lines: List[Str] = []
  for object_index, unit in objects {
    for index in range(unit.shell.first_global, unit.fields.name.len()) {
      let symbol = unit.fields
      if symbol.place[index] is object.Undefined or symbol.place[index] is object.Common or symbol.bind[index] == abi.STB_WEAK { continue }
      let name = projected_key(symbol,index)
      let known = sites.get(name)
      if let Ok(site) = known {
        let earlier = objects[site.object].fields
        if site.object == object_index and earlier.place[site.symbol] == symbol.place[index] { continue }
        lines += [f"duplicate symbol: {unit.shell.name}: {objects[site.object].shell.name}: {spelled.shown(symbol.name[index], demangle_enabled, objects[site.object].shell.is_rust)}"]
      } else {
        sites[name] = plan.Site(object: object_index, symbol: index)
      }
    }
  }
  lines
}

