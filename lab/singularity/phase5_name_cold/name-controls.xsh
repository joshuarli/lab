## Ordinary and genuine slow names from the original format contract; same file
## compiled in each original/candidate tree, separately profiled for activation.
use src.elf.names

let ordinary = [b"", b"main", bytes.from_text("caf\u{e9}"), bytes.from_text("\u{1f980}"), bytes.from_text("\u{f77f}"), bytes.from_text("\u{f800}"), b"a\0z"]
let slow = [b"\xff", b"\x80", b"a\xffb", b"\xc0\x80", b"\xed\xa0\x80", b"\xf4\x90\x80\x80", b"\xe2\x82", b"\xef\x9e", b"\xef\x9f\xff", bytes.from_text("\u{f780}"), bytes.from_text("\u{f7ff}"), bytes.from_text("a\u{f7ff}b"), b"\xef\x9e\x80\xff"]
for raw in ordinary {
  let text = names.decode(raw)
  assert text == raw.utf8()?
  assert names.encode(text) == raw
  print (json.encode({route: "ordinary", input: raw.hex(), text: bytes.from_text(text).hex(), roundtrip: names.encode(text).hex()})?)
}
for raw in slow {
  let text = names.decode(raw)
  assert names.encode(text) == raw
  print (json.encode({route: "slow", input: raw.hex(), text: bytes.from_text(text).hex(), roundtrip: names.encode(text).hex()})?)
}
let invalid = names.decode(b"\xff")
let lookalike = names.decode(bytes.from_text("\u{f7ff}"))
assert invalid == "\u{f7ff}" and invalid != lookalike
assert names.encode(invalid) == b"\xff"
assert names.encode(lookalike) == bytes.from_text("\u{f7ff}")
assert names.decode(b"a\xffb") == "a\u{f7ff}b"
assert names.decode(b"\x80") == "\u{f780}"
assert names.decode(b"\xc0\x80") == "\u{f7c0}\u{f780}"
assert names.decode(b"\xed\xa0\x80") == "\u{f7ed}\u{f7a0}\u{f780}"
assert names.decode(b"\xf4\x90\x80\x80") == "\u{f7f4}\u{f790}\u{f780}\u{f780}"
assert names.decode(b"\xe2\x82") == "\u{f7e2}\u{f782}"
print "20 exact raw roundtrips and 8 explicit additional slow decodes"
