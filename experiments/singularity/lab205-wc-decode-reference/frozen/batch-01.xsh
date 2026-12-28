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

let d0 = decode(b"\x32")
print ${json.encode({id: "lab95:lead-50", clean: d0.clean, marked: d0.marked})?}
let d1 = decode(b"\x33")
print ${json.encode({id: "lab95:lead-51", clean: d1.clean, marked: d1.marked})?}
let d2 = decode(b"\x34")
print ${json.encode({id: "lab95:lead-52", clean: d2.clean, marked: d2.marked})?}
let d3 = decode(b"\x35")
print ${json.encode({id: "lab95:lead-53", clean: d3.clean, marked: d3.marked})?}
let d4 = decode(b"\x36")
print ${json.encode({id: "lab95:lead-54", clean: d4.clean, marked: d4.marked})?}
let d5 = decode(b"\x37")
print ${json.encode({id: "lab95:lead-55", clean: d5.clean, marked: d5.marked})?}
let d6 = decode(b"\x38")
print ${json.encode({id: "lab95:lead-56", clean: d6.clean, marked: d6.marked})?}
let d7 = decode(b"\x39")
print ${json.encode({id: "lab95:lead-57", clean: d7.clean, marked: d7.marked})?}
let d8 = decode(b"\x3a")
print ${json.encode({id: "lab95:lead-58", clean: d8.clean, marked: d8.marked})?}
let d9 = decode(b"\x3b")
print ${json.encode({id: "lab95:lead-59", clean: d9.clean, marked: d9.marked})?}
let d10 = decode(b"\x3c")
print ${json.encode({id: "lab95:lead-60", clean: d10.clean, marked: d10.marked})?}
let d11 = decode(b"\x3d")
print ${json.encode({id: "lab95:lead-61", clean: d11.clean, marked: d11.marked})?}
let d12 = decode(b"\x3e")
print ${json.encode({id: "lab95:lead-62", clean: d12.clean, marked: d12.marked})?}
let d13 = decode(b"\x3f")
print ${json.encode({id: "lab95:lead-63", clean: d13.clean, marked: d13.marked})?}
let d14 = decode(b"\x40")
print ${json.encode({id: "lab95:lead-64", clean: d14.clean, marked: d14.marked})?}
let d15 = decode(b"\x41")
print ${json.encode({id: "lab95:lead-65", clean: d15.clean, marked: d15.marked})?}
let d16 = decode(b"\x42")
print ${json.encode({id: "lab95:lead-66", clean: d16.clean, marked: d16.marked})?}
let d17 = decode(b"\x43")
print ${json.encode({id: "lab95:lead-67", clean: d17.clean, marked: d17.marked})?}
let d18 = decode(b"\x44")
print ${json.encode({id: "lab95:lead-68", clean: d18.clean, marked: d18.marked})?}
let d19 = decode(b"\x45")
print ${json.encode({id: "lab95:lead-69", clean: d19.clean, marked: d19.marked})?}
let d20 = decode(b"\x46")
print ${json.encode({id: "lab95:lead-70", clean: d20.clean, marked: d20.marked})?}
let d21 = decode(b"\x47")
print ${json.encode({id: "lab95:lead-71", clean: d21.clean, marked: d21.marked})?}
let d22 = decode(b"\x48")
print ${json.encode({id: "lab95:lead-72", clean: d22.clean, marked: d22.marked})?}
let d23 = decode(b"\x49")
print ${json.encode({id: "lab95:lead-73", clean: d23.clean, marked: d23.marked})?}
let d24 = decode(b"\x4a")
print ${json.encode({id: "lab95:lead-74", clean: d24.clean, marked: d24.marked})?}
let d25 = decode(b"\x4b")
print ${json.encode({id: "lab95:lead-75", clean: d25.clean, marked: d25.marked})?}
let d26 = decode(b"\x4c")
print ${json.encode({id: "lab95:lead-76", clean: d26.clean, marked: d26.marked})?}
let d27 = decode(b"\x4d")
print ${json.encode({id: "lab95:lead-77", clean: d27.clean, marked: d27.marked})?}
let d28 = decode(b"\x4e")
print ${json.encode({id: "lab95:lead-78", clean: d28.clean, marked: d28.marked})?}
let d29 = decode(b"\x4f")
print ${json.encode({id: "lab95:lead-79", clean: d29.clean, marked: d29.marked})?}
let d30 = decode(b"\x50")
print ${json.encode({id: "lab95:lead-80", clean: d30.clean, marked: d30.marked})?}
let d31 = decode(b"\x51")
print ${json.encode({id: "lab95:lead-81", clean: d31.clean, marked: d31.marked})?}
let d32 = decode(b"\x52")
print ${json.encode({id: "lab95:lead-82", clean: d32.clean, marked: d32.marked})?}
let d33 = decode(b"\x53")
print ${json.encode({id: "lab95:lead-83", clean: d33.clean, marked: d33.marked})?}
let d34 = decode(b"\x54")
print ${json.encode({id: "lab95:lead-84", clean: d34.clean, marked: d34.marked})?}
let d35 = decode(b"\x55")
print ${json.encode({id: "lab95:lead-85", clean: d35.clean, marked: d35.marked})?}
let d36 = decode(b"\x56")
print ${json.encode({id: "lab95:lead-86", clean: d36.clean, marked: d36.marked})?}
let d37 = decode(b"\x57")
print ${json.encode({id: "lab95:lead-87", clean: d37.clean, marked: d37.marked})?}
let d38 = decode(b"\x58")
print ${json.encode({id: "lab95:lead-88", clean: d38.clean, marked: d38.marked})?}
let d39 = decode(b"\x59")
print ${json.encode({id: "lab95:lead-89", clean: d39.clean, marked: d39.marked})?}
let d40 = decode(b"\x5a")
print ${json.encode({id: "lab95:lead-90", clean: d40.clean, marked: d40.marked})?}
let d41 = decode(b"\x5b")
print ${json.encode({id: "lab95:lead-91", clean: d41.clean, marked: d41.marked})?}
let d42 = decode(b"\x5c")
print ${json.encode({id: "lab95:lead-92", clean: d42.clean, marked: d42.marked})?}
let d43 = decode(b"\x5d")
print ${json.encode({id: "lab95:lead-93", clean: d43.clean, marked: d43.marked})?}
let d44 = decode(b"\x5e")
print ${json.encode({id: "lab95:lead-94", clean: d44.clean, marked: d44.marked})?}
let d45 = decode(b"\x5f")
print ${json.encode({id: "lab95:lead-95", clean: d45.clean, marked: d45.marked})?}
let d46 = decode(b"\x60")
print ${json.encode({id: "lab95:lead-96", clean: d46.clean, marked: d46.marked})?}
let d47 = decode(b"\x61")
print ${json.encode({id: "lab95:lead-97", clean: d47.clean, marked: d47.marked})?}
let d48 = decode(b"\x62")
print ${json.encode({id: "lab95:lead-98", clean: d48.clean, marked: d48.marked})?}
let d49 = decode(b"\x63")
print ${json.encode({id: "lab95:lead-99", clean: d49.clean, marked: d49.marked})?}
