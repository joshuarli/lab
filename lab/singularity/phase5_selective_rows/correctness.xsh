use src.contracts.object
use src.contracts.plan
use src.contracts.request
use src.contracts.failure
use src.contracts.abi
use src.elf.object as original_reader
use src.elf.lab72_direct_reader as direct
use src.elf.shared as elfshared
use src.io.inputs
use src.resolve.symbols
use src.linker.versioning
use src.version.names
use src.version.assign
use src.version.versions
use lab66_layout as columns
use lab79_resolution as projected
use lab87_e as fields
use lab87_g as selective

pure ask(kind: request.OutputKind, default_symver: Bool = false) -> request.Request {
  request.Request(inputs: [], limits: request.Limits(), output: "out/c.so", output_kind: kind, default_symver: default_symver)
}
pure script(text: Str) -> versioning.Sources {
  versioning.Sources(scripts: [assign.Script(source: "a.ver", versions: versions.parse("a.ver",text) ?? [])], lists: [])
}
pure listing(text: Str) -> versioning.Sources {
  versioning.Sources(scripts: [], lists: [assign.Listing(source: "a.list", patterns: versions.parse_dynamic_list("a.list",text) ?? [])])
}
pure verify(boxed: plan.Resolution, packed: projected.Resolution, libraries: List[inputs.DynamicInput], wanted: request.Request, sources: versioning.Sources) -> Bool {
  if projected.restore(packed) != boxed { return false }
  let expected = versioning.apply(boxed.objects,boxed.sites,libraries,wanted,sources)
  expected == fields.apply(packed.objects,packed.shell.sites,libraries,wanted,sources) and expected == selective.apply(packed.objects,packed.shell.sites,libraries,wanted,sources)
}
pure demand(boxed: plan.Resolution, packed: projected.Resolution) -> Int {
  var wanted = 0
  for owner, unit in boxed.objects {
    for index in range(unit.first_global, unit.symbols.len()) {
      let row = unit.symbols[index]
      if row.place is object.Undefined or row.place is object.Common { continue }
      guard let site = boxed.sites.get(row.name) else { continue }
      if site.object != owner or site.symbol != index { continue }
      if row != columns.row(packed.objects[owner].fields,index) { return -1 }
      wanted += 1
    }
  }
  wanted
}
pure symbol(name: Str, place: object.Place, bind: Int = 1, value: Int = 0, visibility: Int = 0) -> object.Symbol {
  object.Symbol(name: name, place: place, value: value, size: 9223372036854775807, bind: bind, kind: 2, visibility: visibility, variant_pcs: true, discarded_from: 7)
}
let blank = versioning.Sources(scripts: [], lists: [])
let imports: Map[Bool] = {external: true}
let template = object.Object(name: "a.o", machine: request.Amd64, sections: [], symbols: [], first_global: 1, relocations: [])
let at = object.InSection(1)
let low = -9223372036854775807 - 1
let high = 9223372036854775807
let plain = {...template, symbols: [symbol("local",at),symbol("foo",at,value: low),symbol("bar",object.Absolute,value: high),symbol("hidden",at,visibility: 2),symbol("undef",object.Undefined),symbol("common",object.Common),symbol("foo",at,bind: abi.STB_WEAK)]}
let conflict = names.normalize({...template, symbols: [symbol("local",at),symbol("foo@VER1",at),symbol("foo@@VER1",at)]})
let versioned = names.normalize({...template, symbols: [symbol("local",at),symbol("foo@VER1",at),symbol("foo@@VER2",at)]})
let lib = inputs.DynamicInput(path: "libx.so", library: elfshared.Library(name: "libx.so", soname: "libx.so", needed: [], machine: request.Amd64,
  symbols: [elfshared.Symbol(name: "foo", version: "", default_version: false, hidden: false, value: 0, size: 0, kind: 2, bind: 1, visibility: 0, undefined: false, align: 1, writable: false)]))
for fixture in [plain,conflict,versioned] {
  let a = symbols.resolve([fixture],allow_multiple: true,imports: imports)?
  let p = projected.resolve([columns.transpose(fixture)],allow_multiple: true,imports: imports)?
  assert demand(a,p) >= 0
  assert verify(a,p,[],ask(request.Static),blank)
  assert verify(a,p,[],ask(request.Shared),blank)
  assert verify(a,p,[],ask(request.Shared,default_symver: true),blank)
  assert verify(a,p,[lib],ask(request.Pie),listing("{ foo; };"))
  assert verify(a,p,[lib],ask(request.Shared),script("VER1 { global: *; }; VER2 { };"))
  assert verify(a,p,[],ask(request.Shared),script("VER1 { global: missing; };"))
  var changed = p.objects
  changed[0].fields.name[1] = "changed"
  assert changed[0].fields.name[1] == "changed" and projected.restore(p) == a
}
let cbox = symbols.resolve([conflict],allow_multiple: true,imports: imports)?
let cpack = projected.resolve([columns.transpose(conflict)],allow_multiple: true,imports: imports)?
let expected_conflict = versioning.apply(cbox.objects,cbox.sites,[],ask(request.Shared),script("VER1 { };"))
match expected_conflict {
  Err(failure.LinkError.Report {lines, ..}) => assert lines == ["duplicate symbol: a.o: a.o: foo@VER1"]
  else => { assert false }
}
assert verify(cbox,cpack,[],ask(request.Shared),script("VER1 { };"))
print "typed alias/complete rows/version conflict/warnings/list/library/control exact"
var boxed: List[object.Object] = []
var packed: List[columns.Packed] = []
var count = 0
for arg in args {
  let path = Path(arg)
  let data = path.read_bytes()?
  let a = original_reader.parse(path.name(),data,request.Limits())?
  let p = direct.parse_direct(path.name(),data,request.Limits())?
  assert columns.restore(p) == a
  count += a.symbols.len()
  boxed += [a]
  packed += [p]
  print path.name()
}
let a = symbols.resolve(boxed,allow_multiple: true,imports: imports)?
let p = projected.resolve(packed,allow_multiple: true,imports: imports)?
assert boxed.len() == 64 and count == 19850 and p.shell.sites.len() == 2830
let materialized = demand(a,p)
assert materialized > 0
assert verify(a,p,[],ask(request.Static),blank)
assert verify(a,p,[],ask(request.Shared),blank)
assert verify(a,p,[],ask(request.Shared,default_symver: true),blank)
assert verify(a,p,[],ask(request.Shared),script("V { global: *; };"))
print (json.encode({objects: boxed.len(), rows: count, sites: a.sites.len(), demanded_rows: materialized})?)
