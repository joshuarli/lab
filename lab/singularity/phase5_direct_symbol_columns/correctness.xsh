use src.contracts.object
use src.contracts.request
use src.contracts.failure
use src.contracts.abi
use src.elf.object as reader
use src.elf.lab72_direct_reader as direct
use src.resolve.lab66_original_select as original
use lab66_layout as columns
use tests.elf.build

pure check(unit: object.Object) -> Bool {
  let packed = columns.transpose(unit)
  if columns.restore(packed) != unit or !packed.shell.symbols.is_empty() { return false }
  if columns.defined_names(packed) != original.lab66_defined(unit) { return false }
  for index, item in unit.symbols {
    if columns.rank(packed.fields,index,true) != original.lab66_rank(item,true) { return false }
    if columns.rank(packed.fields,index,false) != original.lab66_rank(item,false) { return false }
  }
  true
}
pure converted(name: Str, data: Bytes) -> Result[object.Object, failure.LinkError] {
  direct.parse(name,data,request.Limits())
}

let places: List[object.Place] = [object.Undefined, object.Absolute, object.Common, object.InSection(7),
  object.InObject(2,3), object.ChunkStart("chunk"), object.ChunkEnd("chunk"), object.ChunkSize("chunk"),
  object.ImageStart, object.ImageEnd, object.TextEnd, object.DataEnd, object.BssStart, object.OrderSymbol("ordered"),
  object.PhysChunkStart("physical"), object.PhysChunkEnd("physical"), object.TlsBlockStart]
let template = object.Object(name: "semantic control", machine: request.Amd64, sections: [], symbols: [],
  first_global: 0, relocations: [])
assert check(template)
let low = -9223372036854775807 - 1
let high = 9223372036854775807
let controls = [object.Symbol(name: if index % 2 == 0 { "duplicate" } else { "name雪" },
  value: if index % 2 == 0 { low } else { high }, size: index, bind: if index % 3 == 0 { 2 } else { 1 },
  kind: index, visibility: index % 4, place: places[index], suffix: if index % 2 == 0 { "@@V" } else { "" },
  variant_pcs: index % 2 == 0, discarded_from: if index % 2 == 0 { index } else { null }) for index in range(places.len())]
let sample = {...template, first_global: 2, symbols: controls}
assert check(sample)
let packed = columns.transpose(sample)
var altered = packed.fields
altered.value[0] = 99
altered.name[1] = "different"
assert columns.restore(packed) == sample
assert columns.row(altered,0).value == 99 and columns.row(altered,1).name == "different"
assert columns.row(packed.fields,0).value == low and columns.row(packed.fields,1).name == controls[1].name
let valid = build.file(build.sample_spec(false)).data
let spec = build.sample_spec(false)
let short = {...spec, sections: [if index == 5 { build.Section(name: b".strtab", kind: abi.SHT_STRTAB, data: b"\0") } else { spec.sections[index] } for index in range(spec.sections.len())]}
let bad = [b"", valid[..16], valid[..63], build.file(short).data]
for data in bad {
  let expected = reader.parse("bad",data,request.Limits())
  assert expected is Err(_)
  assert converted("bad",data) == expected
}
print "17 Place variants, optional/extrema/order/alias controls and 4 parser errors"
var total = 0
for arg in args {
  let path = Path(arg)
  let unit = reader.parse(path.name(),path.read_bytes()?,request.Limits())?
  assert check(unit), path.name()
  let actual = direct.parse_direct(path.name(),path.read_bytes()?,request.Limits())?
  assert columns.restore(actual) == unit and actual == columns.transpose(unit), path.name()
  assert columns.defined_names(actual) == original.lab66_defined(unit), path.name()
  for index, item in unit.symbols {
    assert columns.rank(actual.fields,index,true) == original.lab66_rank(item,true)
    assert columns.rank(actual.fields,index,false) == original.lab66_rank(item,false)
  }
  total += unit.symbols.len()
  print path.name()
}
assert args.len() == 64
print f"64 complete Objects, exact rank/name projection and {total} symbol rows"
