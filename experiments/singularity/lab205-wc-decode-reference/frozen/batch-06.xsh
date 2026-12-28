type Decoded = {clean: Str, marked: Str}

pure continuation(data: Bytes, at: Int) -> Bool {
  let byte = data.byte_at(at) ?? 0
  byte >= 128 and byte < 192
}

pure byte_in_range(data: Bytes, at: Int, low: Int, high: Int) -> Bool {
  let byte = data.byte_at(at) ?? 0
  byte >= low and byte <= high
}

# Length of the valid UTF-8 sequence starting at `at`, or 0.
pure sequence_width(data: Bytes, at: Int) -> Int {
  let lead = data.byte_at(at) ?? 0

  return 1 when lead < 128
  return 2 when lead >= 194 and lead <= 223 and continuation(data, at + 1)
  return 3 when lead == 224 and byte_in_range(data, at + 1, 160, 191) and continuation(data, at + 2)
  return 3 when ((lead >= 225 and lead <= 236) or lead == 238 or lead == 239) and continuation(data, at + 1) and continuation(
    data,
    at + 2,
  )
  return 3 when lead == 237 and byte_in_range(data, at + 1, 128, 159) and continuation(data, at + 2)
  return 4 when lead == 240 and byte_in_range(data, at + 1, 144, 191) and continuation(data, at + 2) and continuation(
    data,
    at + 3,
  )
  return 4 when lead >= 241 and lead <= 243 and continuation(data, at + 1) and continuation(data, at + 2) and continuation(
    data,
    at + 3,
  )
  return 4 when lead == 244 and byte_in_range(data, at + 1, 128, 143) and continuation(data, at + 2) and continuation(
    data,
    at + 3,
  )

  0
}

# Decode `data`; each byte that does not start a valid sequence counts as a
# word character and nothing else.
pure decode(data: Bytes) -> Decoded {
  if let Ok(text) = data.utf8() {
    return {clean: text, marked: text}
  }

  var start = 0
  var at = 0
  let total = data.len()

  let runs: List[Str] = collect {
    while at < total {
      guard (data.byte_at(at) ?? 0) >= 128 else {
        at += 1
        continue
      }

      let width = sequence_width(data, at)

      if width > 0 {
        at += width
      } else {
        yield data[start..at].utf8() ?? ""
        at += 1
        start = at
      }
    }

    yield data[start..total].utf8() ?? ""
  }

  {clean: runs.join(""), marked: runs.join("X")}
}

let d0 = decode(b"\xbf")
print ${json.encode({id: "lab95:range-max", clean: d0.clean, marked: d0.marked})?}
let d1 = decode(b"\x9f")
print ${json.encode({id: "lab95:range-out", clean: d1.clean, marked: d1.marked})?}
let d2 = decode(b"\x2a")
print ${json.encode({id: "lab95:range-absent-zero", clean: d2.clean, marked: d2.marked})?}
let d3 = decode(b"\x2a")
print ${json.encode({id: "lab95:range-absent-nonzero", clean: d3.clean, marked: d3.marked})?}
let d4 = decode(b"\x00\x41\xc2\xa2\xe0\xa0\x80\xff\xf0\x9f\x98\x80\xe2\x82")
print ${json.encode({id: "lab95:whole-scan", clean: d4.clean, marked: d4.marked})?}
let d5 = decode(b"\x2f\x2f\x2f\x20\x3c\x72\x65\x66\x65\x72\x65\x6e\x63\x65\x20\x70\x61\x74\x68\x3d\x22\x2e\x2e\x2f\x67\x6c\x6f\x62\x61\x6c\x73\x2e\x64\x2e\x74\x73\x22\x20\x2f\x3e\x0a\x64\x65\x63\x6c\x61\x72\x65\x20\x66\x75\x6e\x63\x74\x69\x6f\x6e\x20\x70\x72\x69\x6e\x74\x28")
print ${json.encode({id: "fleet:ambient.d.ts-000", clean: d5.clean, marked: d5.marked})?}
let d6 = decode(b"\x78\x3a\x20\x6e\x75\x6d\x62\x65\x72\x29\x3a\x20\x76\x6f\x69\x64\x3b\x0a")
print ${json.encode({id: "fleet:ambient.d.ts-064", clean: d6.clean, marked: d6.marked})?}
let d7 = decode(b"\x65\x78\x70\x6f\x72\x74\x20\x66\x75\x6e\x63\x74\x69\x6f\x6e\x20\x69\x64\x65\x6e\x74\x69\x74\x79\x3c\x54\x3e\x28\x78\x3a\x20\x54\x29\x3a\x20\x54\x20\x7b\x20\x72\x65\x74\x75\x72\x6e\x20\x78\x3b\x20\x7d\x0a")
print ${json.encode({id: "fleet:left.ts-000", clean: d7.clean, marked: d7.marked})?}
let d8 = decode(b"\x69\x6d\x70\x6f\x72\x74\x20\x7b\x20\x69\x64\x65\x6e\x74\x69\x74\x79\x20\x61\x73\x20\x6c\x65\x66\x74\x20\x7d\x20\x66\x72\x6f\x6d\x20\x22\x2e\x2f\x6c\x65\x66\x74\x22\x3b\x0a\x69\x6d\x70\x6f\x72\x74\x20\x7b\x20\x69\x64\x65\x6e\x74\x69\x74\x79\x20\x61\x73\x20")
print ${json.encode({id: "fleet:main.ts-000", clean: d8.clean, marked: d8.marked})?}
let d9 = decode(b"\x72\x69\x67\x68\x74\x20\x7d\x20\x66\x72\x6f\x6d\x20\x22\x2e\x2f\x72\x69\x67\x68\x74\x2e\x6a\x73\x22\x3b\x0a\x69\x6e\x74\x65\x72\x66\x61\x63\x65\x20\x53\x6f\x75\x72\x63\x65\x3c\x54\x3e\x20\x7b\x20\x69\x74\x65\x6d\x3a\x20\x54\x3b\x20\x6e\x65\x78\x74\x3a\x20")
print ${json.encode({id: "fleet:main.ts-064", clean: d9.clean, marked: d9.marked})?}
let d10 = decode(b"\x53\x6f\x75\x72\x63\x65\x3c\x54\x3e\x20\x7d\x0a\x69\x6e\x74\x65\x72\x66\x61\x63\x65\x20\x54\x61\x72\x67\x65\x74\x3c\x55\x3e\x20\x7b\x20\x69\x74\x65\x6d\x3a\x20\x55\x3b\x20\x6e\x65\x78\x74\x3a\x20\x54\x61\x72\x67\x65\x74\x3c\x55\x3e\x20\x7d\x0a\x64\x65\x63")
print ${json.encode({id: "fleet:main.ts-128", clean: d10.clean, marked: d10.marked})?}
let d11 = decode(b"\x6c\x61\x72\x65\x20\x63\x6f\x6e\x73\x74\x20\x69\x6e\x70\x75\x74\x3a\x20\x53\x6f\x75\x72\x63\x65\x3c\x6e\x75\x6d\x62\x65\x72\x3e\x3b\x0a\x63\x6f\x6e\x73\x74\x20\x63\x6f\x6d\x70\x61\x74\x69\x62\x6c\x65\x3a\x20\x54\x61\x72\x67\x65\x74\x3c\x6e\x75\x6d\x62\x65")
print ${json.encode({id: "fleet:main.ts-192", clean: d11.clean, marked: d11.marked})?}
let d12 = decode(b"\x72\x3e\x20\x3d\x20\x6c\x65\x66\x74\x28\x69\x6e\x70\x75\x74\x29\x3b\x0a\x63\x6f\x6e\x73\x74\x20\x61\x6e\x73\x77\x65\x72\x3a\x20\x6e\x75\x6d\x62\x65\x72\x20\x3d\x20\x72\x69\x67\x68\x74\x28\x63\x6f\x6d\x70\x61\x74\x69\x62\x6c\x65\x2e\x6e\x65\x78\x74\x2e\x69")
print ${json.encode({id: "fleet:main.ts-256", clean: d12.clean, marked: d12.marked})?}
let d13 = decode(b"\x74\x65\x6d\x29\x3b\x0a\x70\x72\x69\x6e\x74\x28\x61\x6e\x73\x77\x65\x72\x29\x3b\x0a")
print ${json.encode({id: "fleet:main.ts-320", clean: d13.clean, marked: d13.marked})?}
let d14 = decode(b"\x65\x78\x70\x6f\x72\x74\x20\x66\x75\x6e\x63\x74\x69\x6f\x6e\x20\x69\x64\x65\x6e\x74\x69\x74\x79\x3c\x55\x3e\x28\x69\x74\x65\x6d\x3a\x20\x55\x29\x3a\x20\x55\x20\x7b\x20\x72\x65\x74\x75\x72\x6e\x20\x69\x74\x65\x6d\x3b\x20\x7d\x0a")
print ${json.encode({id: "fleet:right.ts-000", clean: d14.clean, marked: d14.marked})?}
let d15 = decode(b"")
print ${json.encode({id: "owned:empty", clean: d15.clean, marked: d15.marked})?}
let d16 = decode(b"\x58")
print ${json.encode({id: "owned:literal-X", clean: d16.clean, marked: d16.marked})?}
let d17 = decode(b"\xef\xbb\xbf")
print ${json.encode({id: "owned:bom", clean: d17.clean, marked: d17.marked})?}
let d18 = decode(b"\x00\xff\x58\x00\x80")
print ${json.encode({id: "owned:nul-invalid-X", clean: d18.clean, marked: d18.marked})?}
let d19 = decode(b"\x41\xc2\xa2\xe2\x82\xac\xf0\x9f\x98\x80\x58")
print ${json.encode({id: "owned:valid-mixed", clean: d19.clean, marked: d19.marked})?}
let d20 = decode(b"\xed\xa0\x80")
print ${json.encode({id: "owned:surrogate", clean: d20.clean, marked: d20.marked})?}
let d21 = decode(b"\xc0\xaf\xe0\x80\xaf\xf0\x80\x80\xaf")
print ${json.encode({id: "owned:overlong", clean: d21.clean, marked: d21.marked})?}
let d22 = decode(b"\xc2")
print ${json.encode({id: "owned:short-2", clean: d22.clean, marked: d22.marked})?}
let d23 = decode(b"\xe2\x82")
print ${json.encode({id: "owned:short-3", clean: d23.clean, marked: d23.marked})?}
let d24 = decode(b"\xf0\x9f\x98")
print ${json.encode({id: "owned:short-4", clean: d24.clean, marked: d24.marked})?}
let d25 = decode(b"\xf4\x90\x80\x80\xf5\x80\x80\x80")
print ${json.encode({id: "owned:out-of-range", clean: d25.clean, marked: d25.marked})?}
let d26 = decode(b"\x41\xe2\x82\x42")
print ${json.encode({id: "owned:invalid-between", clean: d26.clean, marked: d26.marked})?}
let d27 = decode(b"\xe2\xc2\xa2")
print ${json.encode({id: "owned:restart", clean: d27.clean, marked: d27.marked})?}
let d28 = decode(b"\xff\xff\xc2\xa2\x58")
print ${json.encode({id: "owned:ff-then-valid", clean: d28.clean, marked: d28.marked})?}
let d29 = decode(b"\x41\xff\xfe\x42\xf0\x9f\x98\x80\xff\x43")
print ${json.encode({id: "owned:consecutive-inside", clean: d29.clean, marked: d29.marked})?}
let d30 = decode(b"\x58\xff\x58\x58")
print ${json.encode({id: "owned:literal-X-invalid", clean: d30.clean, marked: d30.marked})?}
let d31 = decode(b"\xf4\x8f\xbf\xbf")
print ${json.encode({id: "owned:scalar-max", clean: d31.clean, marked: d31.marked})?}
let d32 = decode(b"\xff\xe0\xa0\x80\xed\x9f\xbf")
print ${json.encode({id: "owned:boundary-after-error", clean: d32.clean, marked: d32.marked})?}
let d33 = decode(b"\xc2\xa2\xc2\xa2\x58")
print ${json.encode({id: "owned:repeated-valid", clean: d33.clean, marked: d33.marked})?}
let d34 = decode(b"\xf0\x90\x80\x41\xf0\x90\x80\x80")
print ${json.encode({id: "owned:split-invalid", clean: d34.clean, marked: d34.marked})?}
let d35 = decode(b"\xef\xbf\xbe\xef\xbf\xbf")
print ${json.encode({id: "owned:noncharacter", clean: d35.clean, marked: d35.marked})?}
let d36 = decode(b"\x80\x81\xc2\xa2\x80")
print ${json.encode({id: "owned:leading-continuations", clean: d36.clean, marked: d36.marked})?}
let d37 = decode(b"\x00\xef\xbb\xbf\x00")
print ${json.encode({id: "owned:nul-and-bom", clean: d37.clean, marked: d37.marked})?}
let d38 = decode(b"\x0d\x0a\xff\x0a\x58")
print ${json.encode({id: "owned:newlines", clean: d38.clean, marked: d38.marked})?}
