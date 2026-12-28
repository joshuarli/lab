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

let d0 = decode(b"\x00")
print ${json.encode({id: "lab95:lead-0", clean: d0.clean, marked: d0.marked})?}
let d1 = decode(b"\x01")
print ${json.encode({id: "lab95:lead-1", clean: d1.clean, marked: d1.marked})?}
let d2 = decode(b"\x02")
print ${json.encode({id: "lab95:lead-2", clean: d2.clean, marked: d2.marked})?}
let d3 = decode(b"\x03")
print ${json.encode({id: "lab95:lead-3", clean: d3.clean, marked: d3.marked})?}
let d4 = decode(b"\x04")
print ${json.encode({id: "lab95:lead-4", clean: d4.clean, marked: d4.marked})?}
let d5 = decode(b"\x05")
print ${json.encode({id: "lab95:lead-5", clean: d5.clean, marked: d5.marked})?}
let d6 = decode(b"\x06")
print ${json.encode({id: "lab95:lead-6", clean: d6.clean, marked: d6.marked})?}
let d7 = decode(b"\x07")
print ${json.encode({id: "lab95:lead-7", clean: d7.clean, marked: d7.marked})?}
let d8 = decode(b"\x08")
print ${json.encode({id: "lab95:lead-8", clean: d8.clean, marked: d8.marked})?}
let d9 = decode(b"\x09")
print ${json.encode({id: "lab95:lead-9", clean: d9.clean, marked: d9.marked})?}
let d10 = decode(b"\x0a")
print ${json.encode({id: "lab95:lead-10", clean: d10.clean, marked: d10.marked})?}
let d11 = decode(b"\x0b")
print ${json.encode({id: "lab95:lead-11", clean: d11.clean, marked: d11.marked})?}
let d12 = decode(b"\x0c")
print ${json.encode({id: "lab95:lead-12", clean: d12.clean, marked: d12.marked})?}
let d13 = decode(b"\x0d")
print ${json.encode({id: "lab95:lead-13", clean: d13.clean, marked: d13.marked})?}
let d14 = decode(b"\x0e")
print ${json.encode({id: "lab95:lead-14", clean: d14.clean, marked: d14.marked})?}
let d15 = decode(b"\x0f")
print ${json.encode({id: "lab95:lead-15", clean: d15.clean, marked: d15.marked})?}
let d16 = decode(b"\x10")
print ${json.encode({id: "lab95:lead-16", clean: d16.clean, marked: d16.marked})?}
let d17 = decode(b"\x11")
print ${json.encode({id: "lab95:lead-17", clean: d17.clean, marked: d17.marked})?}
let d18 = decode(b"\x12")
print ${json.encode({id: "lab95:lead-18", clean: d18.clean, marked: d18.marked})?}
let d19 = decode(b"\x13")
print ${json.encode({id: "lab95:lead-19", clean: d19.clean, marked: d19.marked})?}
let d20 = decode(b"\x14")
print ${json.encode({id: "lab95:lead-20", clean: d20.clean, marked: d20.marked})?}
let d21 = decode(b"\x15")
print ${json.encode({id: "lab95:lead-21", clean: d21.clean, marked: d21.marked})?}
let d22 = decode(b"\x16")
print ${json.encode({id: "lab95:lead-22", clean: d22.clean, marked: d22.marked})?}
let d23 = decode(b"\x17")
print ${json.encode({id: "lab95:lead-23", clean: d23.clean, marked: d23.marked})?}
let d24 = decode(b"\x18")
print ${json.encode({id: "lab95:lead-24", clean: d24.clean, marked: d24.marked})?}
let d25 = decode(b"\x19")
print ${json.encode({id: "lab95:lead-25", clean: d25.clean, marked: d25.marked})?}
let d26 = decode(b"\x1a")
print ${json.encode({id: "lab95:lead-26", clean: d26.clean, marked: d26.marked})?}
let d27 = decode(b"\x1b")
print ${json.encode({id: "lab95:lead-27", clean: d27.clean, marked: d27.marked})?}
let d28 = decode(b"\x1c")
print ${json.encode({id: "lab95:lead-28", clean: d28.clean, marked: d28.marked})?}
let d29 = decode(b"\x1d")
print ${json.encode({id: "lab95:lead-29", clean: d29.clean, marked: d29.marked})?}
let d30 = decode(b"\x1e")
print ${json.encode({id: "lab95:lead-30", clean: d30.clean, marked: d30.marked})?}
let d31 = decode(b"\x1f")
print ${json.encode({id: "lab95:lead-31", clean: d31.clean, marked: d31.marked})?}
let d32 = decode(b"\x20")
print ${json.encode({id: "lab95:lead-32", clean: d32.clean, marked: d32.marked})?}
let d33 = decode(b"\x21")
print ${json.encode({id: "lab95:lead-33", clean: d33.clean, marked: d33.marked})?}
let d34 = decode(b"\x22")
print ${json.encode({id: "lab95:lead-34", clean: d34.clean, marked: d34.marked})?}
let d35 = decode(b"\x23")
print ${json.encode({id: "lab95:lead-35", clean: d35.clean, marked: d35.marked})?}
let d36 = decode(b"\x24")
print ${json.encode({id: "lab95:lead-36", clean: d36.clean, marked: d36.marked})?}
let d37 = decode(b"\x25")
print ${json.encode({id: "lab95:lead-37", clean: d37.clean, marked: d37.marked})?}
let d38 = decode(b"\x26")
print ${json.encode({id: "lab95:lead-38", clean: d38.clean, marked: d38.marked})?}
let d39 = decode(b"\x27")
print ${json.encode({id: "lab95:lead-39", clean: d39.clean, marked: d39.marked})?}
let d40 = decode(b"\x28")
print ${json.encode({id: "lab95:lead-40", clean: d40.clean, marked: d40.marked})?}
let d41 = decode(b"\x29")
print ${json.encode({id: "lab95:lead-41", clean: d41.clean, marked: d41.marked})?}
let d42 = decode(b"\x2a")
print ${json.encode({id: "lab95:lead-42", clean: d42.clean, marked: d42.marked})?}
let d43 = decode(b"\x2b")
print ${json.encode({id: "lab95:lead-43", clean: d43.clean, marked: d43.marked})?}
let d44 = decode(b"\x2c")
print ${json.encode({id: "lab95:lead-44", clean: d44.clean, marked: d44.marked})?}
let d45 = decode(b"\x2d")
print ${json.encode({id: "lab95:lead-45", clean: d45.clean, marked: d45.marked})?}
let d46 = decode(b"\x2e")
print ${json.encode({id: "lab95:lead-46", clean: d46.clean, marked: d46.marked})?}
let d47 = decode(b"\x2f")
print ${json.encode({id: "lab95:lead-47", clean: d47.clean, marked: d47.marked})?}
let d48 = decode(b"\x30")
print ${json.encode({id: "lab95:lead-48", clean: d48.clean, marked: d48.marked})?}
let d49 = decode(b"\x31")
print ${json.encode({id: "lab95:lead-49", clean: d49.clean, marked: d49.marked})?}
