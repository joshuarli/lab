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

let d0 = decode(b"\xc8")
print ${json.encode({id: "lab95:lead-200", clean: d0.clean, marked: d0.marked})?}
let d1 = decode(b"\xc9")
print ${json.encode({id: "lab95:lead-201", clean: d1.clean, marked: d1.marked})?}
let d2 = decode(b"\xca")
print ${json.encode({id: "lab95:lead-202", clean: d2.clean, marked: d2.marked})?}
let d3 = decode(b"\xcb")
print ${json.encode({id: "lab95:lead-203", clean: d3.clean, marked: d3.marked})?}
let d4 = decode(b"\xcc")
print ${json.encode({id: "lab95:lead-204", clean: d4.clean, marked: d4.marked})?}
let d5 = decode(b"\xcd")
print ${json.encode({id: "lab95:lead-205", clean: d5.clean, marked: d5.marked})?}
let d6 = decode(b"\xce")
print ${json.encode({id: "lab95:lead-206", clean: d6.clean, marked: d6.marked})?}
let d7 = decode(b"\xcf")
print ${json.encode({id: "lab95:lead-207", clean: d7.clean, marked: d7.marked})?}
let d8 = decode(b"\xd0")
print ${json.encode({id: "lab95:lead-208", clean: d8.clean, marked: d8.marked})?}
let d9 = decode(b"\xd1")
print ${json.encode({id: "lab95:lead-209", clean: d9.clean, marked: d9.marked})?}
let d10 = decode(b"\xd2")
print ${json.encode({id: "lab95:lead-210", clean: d10.clean, marked: d10.marked})?}
let d11 = decode(b"\xd3")
print ${json.encode({id: "lab95:lead-211", clean: d11.clean, marked: d11.marked})?}
let d12 = decode(b"\xd4")
print ${json.encode({id: "lab95:lead-212", clean: d12.clean, marked: d12.marked})?}
let d13 = decode(b"\xd5")
print ${json.encode({id: "lab95:lead-213", clean: d13.clean, marked: d13.marked})?}
let d14 = decode(b"\xd6")
print ${json.encode({id: "lab95:lead-214", clean: d14.clean, marked: d14.marked})?}
let d15 = decode(b"\xd7")
print ${json.encode({id: "lab95:lead-215", clean: d15.clean, marked: d15.marked})?}
let d16 = decode(b"\xd8")
print ${json.encode({id: "lab95:lead-216", clean: d16.clean, marked: d16.marked})?}
let d17 = decode(b"\xd9")
print ${json.encode({id: "lab95:lead-217", clean: d17.clean, marked: d17.marked})?}
let d18 = decode(b"\xda")
print ${json.encode({id: "lab95:lead-218", clean: d18.clean, marked: d18.marked})?}
let d19 = decode(b"\xdb")
print ${json.encode({id: "lab95:lead-219", clean: d19.clean, marked: d19.marked})?}
let d20 = decode(b"\xdc")
print ${json.encode({id: "lab95:lead-220", clean: d20.clean, marked: d20.marked})?}
let d21 = decode(b"\xdd")
print ${json.encode({id: "lab95:lead-221", clean: d21.clean, marked: d21.marked})?}
let d22 = decode(b"\xde")
print ${json.encode({id: "lab95:lead-222", clean: d22.clean, marked: d22.marked})?}
let d23 = decode(b"\xdf")
print ${json.encode({id: "lab95:lead-223", clean: d23.clean, marked: d23.marked})?}
let d24 = decode(b"\xe0")
print ${json.encode({id: "lab95:lead-224", clean: d24.clean, marked: d24.marked})?}
let d25 = decode(b"\xe1")
print ${json.encode({id: "lab95:lead-225", clean: d25.clean, marked: d25.marked})?}
let d26 = decode(b"\xe2")
print ${json.encode({id: "lab95:lead-226", clean: d26.clean, marked: d26.marked})?}
let d27 = decode(b"\xe3")
print ${json.encode({id: "lab95:lead-227", clean: d27.clean, marked: d27.marked})?}
let d28 = decode(b"\xe4")
print ${json.encode({id: "lab95:lead-228", clean: d28.clean, marked: d28.marked})?}
let d29 = decode(b"\xe5")
print ${json.encode({id: "lab95:lead-229", clean: d29.clean, marked: d29.marked})?}
let d30 = decode(b"\xe6")
print ${json.encode({id: "lab95:lead-230", clean: d30.clean, marked: d30.marked})?}
let d31 = decode(b"\xe7")
print ${json.encode({id: "lab95:lead-231", clean: d31.clean, marked: d31.marked})?}
let d32 = decode(b"\xe8")
print ${json.encode({id: "lab95:lead-232", clean: d32.clean, marked: d32.marked})?}
let d33 = decode(b"\xe9")
print ${json.encode({id: "lab95:lead-233", clean: d33.clean, marked: d33.marked})?}
let d34 = decode(b"\xea")
print ${json.encode({id: "lab95:lead-234", clean: d34.clean, marked: d34.marked})?}
let d35 = decode(b"\xeb")
print ${json.encode({id: "lab95:lead-235", clean: d35.clean, marked: d35.marked})?}
let d36 = decode(b"\xec")
print ${json.encode({id: "lab95:lead-236", clean: d36.clean, marked: d36.marked})?}
let d37 = decode(b"\xed")
print ${json.encode({id: "lab95:lead-237", clean: d37.clean, marked: d37.marked})?}
let d38 = decode(b"\xee")
print ${json.encode({id: "lab95:lead-238", clean: d38.clean, marked: d38.marked})?}
let d39 = decode(b"\xef")
print ${json.encode({id: "lab95:lead-239", clean: d39.clean, marked: d39.marked})?}
let d40 = decode(b"\xf0")
print ${json.encode({id: "lab95:lead-240", clean: d40.clean, marked: d40.marked})?}
let d41 = decode(b"\xf1")
print ${json.encode({id: "lab95:lead-241", clean: d41.clean, marked: d41.marked})?}
let d42 = decode(b"\xf2")
print ${json.encode({id: "lab95:lead-242", clean: d42.clean, marked: d42.marked})?}
let d43 = decode(b"\xf3")
print ${json.encode({id: "lab95:lead-243", clean: d43.clean, marked: d43.marked})?}
let d44 = decode(b"\xf4")
print ${json.encode({id: "lab95:lead-244", clean: d44.clean, marked: d44.marked})?}
let d45 = decode(b"\xf5")
print ${json.encode({id: "lab95:lead-245", clean: d45.clean, marked: d45.marked})?}
let d46 = decode(b"\xf6")
print ${json.encode({id: "lab95:lead-246", clean: d46.clean, marked: d46.marked})?}
let d47 = decode(b"\xf7")
print ${json.encode({id: "lab95:lead-247", clean: d47.clean, marked: d47.marked})?}
let d48 = decode(b"\xf8")
print ${json.encode({id: "lab95:lead-248", clean: d48.clean, marked: d48.marked})?}
let d49 = decode(b"\xf9")
print ${json.encode({id: "lab95:lead-249", clean: d49.clean, marked: d49.marked})?}
