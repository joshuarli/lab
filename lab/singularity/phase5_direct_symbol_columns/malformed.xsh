use src.contracts.object
use src.contracts.request
use src.contracts.abi
use src.elf.object as reader
use src.elf.lab72_direct_reader as direct
use src.resolve.lab66_original_select as original
use lab66_layout as columns
use tests.elf.build

pure replaced(spec: build.Spec, at: Int, section: build.Section) -> build.Spec {
  {...spec, sections: [if index == at { section } else { spec.sections[index] } for index in range(spec.sections.len())]}
}
pure expect_same(label: Str, spec: build.Spec, succeeds: Bool) -> Bool {
  let data = build.file(spec).data
  let a = reader.parse(label,data,request.Limits())
  let d = direct.parse(label,data,request.Limits())
  a == d and (a is Ok(_)) == succeeds
}
let sample = build.sample_spec(false)
let ext = build.sample_spec(true)
assert expect_same("sample",sample,true)
assert expect_same("extended",ext,true)
let empty = build.Spec(sections: [sample.sections[0]])
assert expect_same("no table",empty,true)
let malformed_str = replaced(sample,5,{...sample.sections[5], data: b"\0"})
assert expect_same("bad names",malformed_str,false)
let no_ext = {...ext, sections: ext.sections[..6]}
assert expect_same("missing extended",no_ext,false)
let bad_ext = replaced(ext,6,{...ext.sections[6], data: build.words([0,99,0,0])})
assert expect_same("bad extended",bad_ext,false)
let broken = build.symbol(9999,18,99,0,0)
let twice = replaced(sample,4,{...sample.sections[4], data: bytes.concat([sample.sections[4].data[..24],broken,sample.sections[4].data[48..]])})
let bad = build.file(twice).data
let original_error = reader.parse("two faults",bad,request.Limits())
assert original_error is Err(_)
assert direct.parse("two faults",bad,request.Limits()) == original_error
match original_error {
  Err(error) => { assert error.message.contains("symbol 1 names section 99") }
  else => { assert false }
}
let group = replaced(sample,3,{...sample.sections[3], info: 999})
assert expect_same("bad group",group,false)
let signature = replaced(sample,3,{...sample.sections[3], info: 0})
assert expect_same("empty group signature",signature,false)
let global = replaced(sample,4,{...sample.sections[4], info: 999})
assert expect_same("first global",global,false)
let bad_size = replaced(sample,4,{...sample.sections[4], data: sample.sections[4].data[..95]})
assert expect_same("misaligned symbol table",bad_size,false)
let invalid = build.strings([b"a\xffb", b"a\xef\x9f\xbfb"])
let names = replaced(replaced(sample,4,{...sample.sections[4], data: bytes.concat([
  build.symbol(0,0,0,0,0), build.symbol(invalid.offsets[0],17,1,0,0), build.symbol(invalid.offsets[1],17,1,0,0), build.symbol(0,16,0,0,0)])}),5,{...sample.sections[5],data: invalid.data})
assert expect_same("distinct invalid and PUA names",names,true)
print "12 exact parser controls including simultaneous section/name faults"
