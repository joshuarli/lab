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

let d0 = decode(b"\xfa")
print ${json.encode({id: "lab95:lead-250", clean: d0.clean, marked: d0.marked})?}
let d1 = decode(b"\xfb")
print ${json.encode({id: "lab95:lead-251", clean: d1.clean, marked: d1.marked})?}
let d2 = decode(b"\xfc")
print ${json.encode({id: "lab95:lead-252", clean: d2.clean, marked: d2.marked})?}
let d3 = decode(b"\xfd")
print ${json.encode({id: "lab95:lead-253", clean: d3.clean, marked: d3.marked})?}
let d4 = decode(b"\xfe")
print ${json.encode({id: "lab95:lead-254", clean: d4.clean, marked: d4.marked})?}
let d5 = decode(b"\xff")
print ${json.encode({id: "lab95:lead-255", clean: d5.clean, marked: d5.marked})?}
let d6 = decode(b"\xc2\x80")
print ${json.encode({id: "lab95:two-low", clean: d6.clean, marked: d6.marked})?}
let d7 = decode(b"\xdf\xbf")
print ${json.encode({id: "lab95:two-high", clean: d7.clean, marked: d7.marked})?}
let d8 = decode(b"\xc2\x7f")
print ${json.encode({id: "lab95:two-bad-low", clean: d8.clean, marked: d8.marked})?}
let d9 = decode(b"\xdf\xc0")
print ${json.encode({id: "lab95:two-bad-high", clean: d9.clean, marked: d9.marked})?}
let d10 = decode(b"\xe0\xa0\x80")
print ${json.encode({id: "lab95:three-e0-low", clean: d10.clean, marked: d10.marked})?}
let d11 = decode(b"\xe0\x9f\xbf")
print ${json.encode({id: "lab95:three-e0-overlong", clean: d11.clean, marked: d11.marked})?}
let d12 = decode(b"\xe0\xbf\xbf")
print ${json.encode({id: "lab95:three-e0-max", clean: d12.clean, marked: d12.marked})?}
let d13 = decode(b"\xe1\x80\x80")
print ${json.encode({id: "lab95:three-e1", clean: d13.clean, marked: d13.marked})?}
let d14 = decode(b"\xec\xbf\xbf")
print ${json.encode({id: "lab95:three-ec", clean: d14.clean, marked: d14.marked})?}
let d15 = decode(b"\xed\x80\x80")
print ${json.encode({id: "lab95:three-ed-low", clean: d15.clean, marked: d15.marked})?}
let d16 = decode(b"\xed\x9f\xbf")
print ${json.encode({id: "lab95:three-ed-max", clean: d16.clean, marked: d16.marked})?}
let d17 = decode(b"\xed\xa0\x80")
print ${json.encode({id: "lab95:three-ed-surrogate", clean: d17.clean, marked: d17.marked})?}
let d18 = decode(b"\xee\xbf\xbf")
print ${json.encode({id: "lab95:three-ee", clean: d18.clean, marked: d18.marked})?}
let d19 = decode(b"\xef\xbf\xbf")
print ${json.encode({id: "lab95:three-ef", clean: d19.clean, marked: d19.marked})?}
let d20 = decode(b"\xef\xbb\xbf")
print ${json.encode({id: "lab95:three-bom", clean: d20.clean, marked: d20.marked})?}
let d21 = decode(b"\xe2\x82\x41")
print ${json.encode({id: "lab95:three-bad-third", clean: d21.clean, marked: d21.marked})?}
let d22 = decode(b"\xe2\x82")
print ${json.encode({id: "lab95:three-truncated", clean: d22.clean, marked: d22.marked})?}
let d23 = decode(b"\xf0\x90\x80\x80")
print ${json.encode({id: "lab95:four-f0-low", clean: d23.clean, marked: d23.marked})?}
let d24 = decode(b"\xf0\x8f\xbf\xbf")
print ${json.encode({id: "lab95:four-f0-overlong", clean: d24.clean, marked: d24.marked})?}
let d25 = decode(b"\xf1\x80\x80\x80")
print ${json.encode({id: "lab95:four-f1", clean: d25.clean, marked: d25.marked})?}
let d26 = decode(b"\xf3\xbf\xbf\xbf")
print ${json.encode({id: "lab95:four-f3", clean: d26.clean, marked: d26.marked})?}
let d27 = decode(b"\xf4\x8f\xbf\xbf")
print ${json.encode({id: "lab95:four-f4-max", clean: d27.clean, marked: d27.marked})?}
let d28 = decode(b"\xf4\x90\x80\x80")
print ${json.encode({id: "lab95:four-f4-too-high", clean: d28.clean, marked: d28.marked})?}
let d29 = decode(b"\xf5\x80\x80\x80")
print ${json.encode({id: "lab95:four-f5", clean: d29.clean, marked: d29.marked})?}
let d30 = decode(b"\xf0\x90\x80\x7f")
print ${json.encode({id: "lab95:four-bad-fourth", clean: d30.clean, marked: d30.marked})?}
let d31 = decode(b"\xf0\x90\x80")
print ${json.encode({id: "lab95:four-truncated", clean: d31.clean, marked: d31.marked})?}
let d32 = decode(b"\xf0\x9f\x98\x80")
print ${json.encode({id: "lab95:four-emoji", clean: d32.clean, marked: d32.marked})?}
let d33 = decode(b"\xc0\x80")
print ${json.encode({id: "lab95:overlong-two", clean: d33.clean, marked: d33.marked})?}
let d34 = decode(b"\xc1\xbf")
print ${json.encode({id: "lab95:overlong-two-2", clean: d34.clean, marked: d34.marked})?}
let d35 = decode(b"\x00\xff")
print ${json.encode({id: "lab95:raw-nul", clean: d35.clean, marked: d35.marked})?}
let d36 = decode(b"\xff\x00\x80")
print ${json.encode({id: "lab95:raw-invalid", clean: d36.clean, marked: d36.marked})?}
let d37 = decode(b"\x41\xc2\xa2")
print ${json.encode({id: "lab95:offset-two", clean: d37.clean, marked: d37.marked})?}
let d38 = decode(b"\x00\xf0\x9f\x98\x80")
print ${json.encode({id: "lab95:offset-four", clean: d38.clean, marked: d38.marked})?}
let d39 = decode(b"\xc2\xa2")
print ${json.encode({id: "lab95:offset-continuation", clean: d39.clean, marked: d39.marked})?}
let d40 = decode(b"\x41")
print ${json.encode({id: "lab95:offset-negative", clean: d40.clean, marked: d40.marked})?}
let d41 = decode(b"\x41")
print ${json.encode({id: "lab95:offset-end", clean: d41.clean, marked: d41.marked})?}
let d42 = decode(b"\xff")
print ${json.encode({id: "lab95:offset-far", clean: d42.clean, marked: d42.marked})?}
let d43 = decode(b"")
print ${json.encode({id: "lab95:offset-empty", clean: d43.clean, marked: d43.marked})?}
let d44 = decode(b"\x80")
print ${json.encode({id: "lab95:continuation-low", clean: d44.clean, marked: d44.marked})?}
let d45 = decode(b"\xbf")
print ${json.encode({id: "lab95:continuation-high", clean: d45.clean, marked: d45.marked})?}
let d46 = decode(b"\x7f")
print ${json.encode({id: "lab95:continuation-below", clean: d46.clean, marked: d46.marked})?}
let d47 = decode(b"\xc0")
print ${json.encode({id: "lab95:continuation-above", clean: d47.clean, marked: d47.marked})?}
let d48 = decode(b"\x80")
print ${json.encode({id: "lab95:continuation-absent", clean: d48.clean, marked: d48.marked})?}
let d49 = decode(b"\xa0")
print ${json.encode({id: "lab95:range-min", clean: d49.clean, marked: d49.marked})?}
