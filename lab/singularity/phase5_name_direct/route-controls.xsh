use src.elf.lab61_old_reader as old
use src.elf.lab61_fast_reader as fast
use src.elf.names
use src.contracts.failure

# Six proven ordinary raw names, then fifteen mandatory original-decoder route cases.
let controls = [b"", b"main", bytes.from_text("caf\u{e9}"), bytes.from_text("\u{20ac}"), bytes.from_text("\u{1f980}"), b"a-b_9", bytes.from_text("\u{f77f}"), bytes.from_text("\u{f800}"), bytes.from_text("\u{f780}"), bytes.from_text("\u{f7ff}"), bytes.from_text("a\u{f7ff}b"), b"\xff", b"\x80", b"a\xffb", b"\xc0\x80", b"\xed\xa0\x80", b"\xf4\x90\x80\x80", b"\xe2\x82", b"\xef\x9e", b"\xef\x9f\xff", b"\xef\x9e\x80\xff"]
var values: List[Str] = []
for i, raw in controls {
  let table = bytes.concat([b"\0",raw,b"\0"])
  let a = old.lab61_text_at("name",table,1)
  let b = fast.lab61_text_at("name",table,1)
  assert a == b and a is Ok(_)
  let text = b?
  assert names.encode(text) == raw
  values += [text]
  print (json.encode({route: if i < 6 { "ordinary" } else { "fallback" }, input: raw.hex(), text: bytes.from_text(text).hex(), roundtrip: names.encode(text).hex()})?)
}
assert values[0] == "" and values[1] == "main" and values[2] == "caf\u{e9}"
assert values[6] == "\u{f77f}" and values[7] == "\u{f800}"
assert values[9] != values[11] and values[11] == "\u{f7ff}" and values[12] == "\u{f780}"
assert values[13] == "a\u{f7ff}b" and values[14] == "\u{f7c0}\u{f780}"
assert values[15] == "\u{f7ed}\u{f7a0}\u{f780}" and values[16] == "\u{f7f4}\u{f790}\u{f780}\u{f780}" and values[17] == "\u{f7e2}\u{f782}"
let table = b"\0ab\0c\0"
for i, offset in [1,2,3,4] {
  let a = old.lab61_text_at("suffix",table,offset)
  let b = fast.lab61_text_at("suffix",table,offset)
  assert a == b and b? == ["ab","b","","c"][i]
}
assert old.lab61_text_at("zero",b"",0)? == ""
assert fast.lab61_text_at("zero",b"",0)? == ""
for offset in [(-9223372036854775807 - 1),-1,6,9223372036854775807] {
  let a = old.lab61_text_at("offset",table,offset)
  let b = fast.lab61_text_at("offset",table,offset)
  assert a == b and a is Err(failure.LinkError.Malformed {..})
}
let unterminated_a = old.lab61_text_at("unterminated",b"\0abc",1)
let unterminated_b = fast.lab61_text_at("unterminated",b"\0abc",1)
assert unterminated_a == unterminated_b and unterminated_a is Err(failure.LinkError.Malformed {..})
print "21 raw names, 4 suffix offsets, exact zero and 5 malformed controls"
