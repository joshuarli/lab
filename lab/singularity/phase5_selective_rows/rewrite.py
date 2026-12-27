#!/usr/bin/env python3
"""Exact original version/export consumer, two selective field/materialization sites."""
import hashlib,sys
from pathlib import Path
src,ep,gp,adapter=map(Path,sys.argv[1:])
raw=src.read_text()
assert hashlib.sha256(raw.encode()).hexdigest()=="b49ca7771d4212217d8e847db7941ab27b99c053571ad02594529b7843abda1d"
def transform(mode):
 out=raw
 for name,end in (("collect","pure definition_name"),("plain_exports","## Decides versions and exports")):
  begin=out.index("pure "+name+"("); finish=out.index(end,begin)
  b=out[begin:finish]
  def replace(a,c,n=1):
   nonlocal b
   assert b.count(a)==n,(mode,name,a,b.count(a))
   b=b.replace(a,c)
  replace("objects: List[object.Object]","objects: List[columns.Packed]")
  replace("unit.first_global, unit.symbols.len()","unit.shell.first_global, unit.fields.name.len()")
  prefix="""      let symbol = unit.symbols[index]
      if symbol.place is object.Undefined or symbol.place is object.Common { continue }
      guard let site = sites.get(symbol.name) else { continue }
      if site.object != object_index or site.symbol != index { continue }
"""
  if mode=="G":
   replace(prefix,"""      let fields = unit.fields
      if fields.place[index] is object.Undefined or fields.place[index] is object.Common { continue }
      guard let site = sites.get(fields.name[index]) else { continue }
      if site.object != object_index or site.symbol != index { continue }
      let symbol = columns.row(fields,index)
""")
  else:
   replace("let symbol = unit.symbols[index]","let symbol = unit.fields")
   # All uses of these exact row fields in selected function bodies, including guard.
   fields={"place":2,"name":2 if name=="collect" else 4,"visibility":2,
           "kind":2,"suffix":0 if name=="collect" else 1,"bind":1 if name=="collect" else 0}
   # Plain guard/name/raw_name/referenced references = four, collect guard and referenced.
   for field,count in fields.items():
    if count: replace("symbol."+field,"symbol."+field+"[index]",count)
   if name=="collect":
    replace("symnames.raw(symbol)","projected_raw(symbol,index)")
    replace("place_of(symbol)","projected_place(symbol,index)")
  if name=="collect":
   replace("unit.name","unit.shell.name",2)
  out=out[:begin]+b+out[finish:]
 start=out.index("export pure apply(")
 after=out[start:]
 assert after.count("objects: List[object.Object]")==1
 out=out[:start]+after.replace("objects: List[object.Object]","objects: List[columns.Packed]")
 out=out.replace("use src.version.versions\n","use src.version.versions\nuse lab66_layout as columns\n")
 if mode=="E":
  out+="""\n# Original raw/place helpers projected, preserving checked arithmetic position.
pure projected_raw(symbol: columns.Columns, index: Int) -> Str {
  if symbol.suffix[index] == "" { symbol.name[index] } else { symbol.name[index] + symbol.suffix[index] }
}
pure projected_place(symbol: columns.Columns, at: Int) -> Int {
  match symbol.place[at] {
    object.InSection(index) => index * 4294967296 + symbol.value[at],
    else => 0
  }
}
"""
 return out
ep.write_text(transform("E")); gp.write_text(transform("G"))
start=raw.index("export pure apply(")
# Keep actual original public type declarations and other functions; isolated
# compatibility adapter only for known exact fixture-produced Object records.
adapter.write_text((raw[:start]+"""export pure apply(objects: List[object.Object], sites: Map[plan.Site], libraries: List[inputs.DynamicInput], wanted: request.Request, sources: Sources) -> Result[Applied, failure.LinkError] {
  selective.apply([columns.transpose(unit) for unit in objects], sites, libraries, wanted, sources)
}
""").replace("use src.version.versions\n","use src.version.versions\nuse lab66_layout as columns\nuse lab87_g as selective\n"))
