## Separate dual-module full Object and exact direct name controls, not timed.
use src.elf.lab61_old_reader as old
use src.elf.lab61_fast_reader as fast
use src.elf.names
use src.contracts.object
use src.contracts.abi
use src.contracts.request
use tests.elf.build

pure replaced(spec: build.Spec, index: Int, section: build.Section) -> build.Spec {
  {...spec, sections: [if at == index { section } else { spec.sections[at] } for at in range(spec.sections.len())]}
}

# Actual existing ELF fixture constructions for invalid and genuine private-use name collision.
let table = build.strings([b"a\xffb", b"a\xef\x9f\xbfb"])
let symbols = bytes.concat([build.symbol(0, 0, 0, 0, 0), build.symbol(table.offsets[0], 17, 1, 0, 0), build.symbol(table.offsets[1], 17, 1, 0, 0), build.symbol(0, 16, 0, 0, 0)])
let spec = build.sample_spec(false)
let renamed = replaced(replaced(spec, 4, build.Section(name: b".symtab", kind: abi.SHT_SYMTAB, align: 8, entry_size: 24, link: 6, info: 1, data: symbols)), 5, build.Section(name: b".strtab", kind: abi.SHT_STRTAB, data: table.data))
let odd = build.Section(name: b".te\x80xt", kind: abi.SHT_PROGBITS, flags: 6, align: 16, data: b"\x90\x90\x90\x90\x90\x90\x90\x90")
let odd_spec = replaced(spec,0,odd)
let direct = build.file(renamed).data
let a = old.parse("invalid names",direct,request.Limits())?
let b = fast.parse("invalid names",direct,request.Limits())?
assert a == b and a.symbols[1].name != a.symbols[2].name
assert names.encode(b.symbols[1].name) == b"a\xffb"
assert names.encode(b.symbols[2].name) == b"a\xef\x9f\xbfb"
let c = old.parse("invalid section",build.file(odd_spec).data,request.Limits())?
let d = fast.parse("invalid section",build.file(odd_spec).data,request.Limits())?
assert c == d and names.encode(d.sections[1].name) == b".te\x80xt"
# Exact malformed string-table boundary: offsets point beyond this replacement table.
let short = replaced(renamed,5,build.Section(name: b".strtab", kind: abi.SHT_STRTAB, data: b"\0"))
let malformed = build.file(short).data
let fail_a = old.parse("bad string table",malformed,request.Limits())
let fail_b = fast.parse("bad string table",malformed,request.Limits())
assert fail_a == fail_b and fail_a is Err(_)
print "actual invalid/PUA names, invalid section and malformed string table complete results"
var accepted = 0
for arg in args {
  let path = Path(arg)
  let data = path.read_bytes()?
  let expected = old.parse(path.name(), data, request.Limits())
  let actual = fast.parse(path.name(), data, request.Limits())
  assert expected == actual, path.name()
  assert expected is Ok(_), path.name()
  accepted += 1
  print path.name()
}
assert accepted == 64
print "64 exact complete typed Object results"
