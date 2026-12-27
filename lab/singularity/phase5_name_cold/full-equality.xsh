## Separate dual-module full Object and exact direct name controls, not timed.
use src.elf.lab52_old_reader as old
use src.elf.lab52_fast_reader as fast
use src.elf.lab52_old_names as old_names
use src.elf.lab52_fast_names as fast_names
use src.contracts.object
use src.contracts.abi
use src.contracts.request
use tests.elf.build

pure replaced(spec: build.Spec, index: Int, section: build.Section) -> build.Spec {
  {...spec, sections: [if at == index { section } else { spec.sections[at] } for at in range(spec.sections.len())]}
}

let controls = [b"", b"main", bytes.from_text("caf\u{e9}"), bytes.from_text("\u{1f980}"), bytes.from_text("\u{f77f}"), bytes.from_text("\u{f800}"), b"a\0z", b"\xff", b"\x80", b"a\xffb", b"\xc0\x80", b"\xed\xa0\x80", b"\xf4\x90\x80\x80", b"\xe2\x82", b"\xef\x9e", b"\xef\x9f\xff", bytes.from_text("\u{f780}"), bytes.from_text("\u{f7ff}"), bytes.from_text("a\u{f7ff}b"), b"\xef\x9e\x80\xff"]
for raw in controls {
  let a = old_names.decode(raw)
  let b = fast_names.decode(raw)
  assert a == b
  assert old_names.encode(a) == raw and fast_names.encode(b) == raw
  assert old_names.encode(b) == fast_names.encode(a)
}
assert old_names.decode(b"\xff") != old_names.decode(bytes.from_text("\u{f7ff}"))
assert fast_names.decode(b"\xff") != fast_names.decode(bytes.from_text("\u{f7ff}"))
print "20 independent exact fast/slow names and marker collision controls"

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
assert fast_names.encode(b.symbols[1].name) == b"a\xffb"
assert fast_names.encode(b.symbols[2].name) == b"a\xef\x9f\xbfb"
let c = old.parse("invalid section",build.file(odd_spec).data,request.Limits())?
let d = fast.parse("invalid section",build.file(odd_spec).data,request.Limits())?
assert c == d and fast_names.encode(d.sections[1].name) == b".te\x80xt"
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
