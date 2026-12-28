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

let d0 = decode(b"\x96")
print ${json.encode({id: "lab95:lead-150", clean: d0.clean, marked: d0.marked})?}
let d1 = decode(b"\x97")
print ${json.encode({id: "lab95:lead-151", clean: d1.clean, marked: d1.marked})?}
let d2 = decode(b"\x98")
print ${json.encode({id: "lab95:lead-152", clean: d2.clean, marked: d2.marked})?}
let d3 = decode(b"\x99")
print ${json.encode({id: "lab95:lead-153", clean: d3.clean, marked: d3.marked})?}
let d4 = decode(b"\x9a")
print ${json.encode({id: "lab95:lead-154", clean: d4.clean, marked: d4.marked})?}
let d5 = decode(b"\x9b")
print ${json.encode({id: "lab95:lead-155", clean: d5.clean, marked: d5.marked})?}
let d6 = decode(b"\x9c")
print ${json.encode({id: "lab95:lead-156", clean: d6.clean, marked: d6.marked})?}
let d7 = decode(b"\x9d")
print ${json.encode({id: "lab95:lead-157", clean: d7.clean, marked: d7.marked})?}
let d8 = decode(b"\x9e")
print ${json.encode({id: "lab95:lead-158", clean: d8.clean, marked: d8.marked})?}
let d9 = decode(b"\x9f")
print ${json.encode({id: "lab95:lead-159", clean: d9.clean, marked: d9.marked})?}
let d10 = decode(b"\xa0")
print ${json.encode({id: "lab95:lead-160", clean: d10.clean, marked: d10.marked})?}
let d11 = decode(b"\xa1")
print ${json.encode({id: "lab95:lead-161", clean: d11.clean, marked: d11.marked})?}
let d12 = decode(b"\xa2")
print ${json.encode({id: "lab95:lead-162", clean: d12.clean, marked: d12.marked})?}
let d13 = decode(b"\xa3")
print ${json.encode({id: "lab95:lead-163", clean: d13.clean, marked: d13.marked})?}
let d14 = decode(b"\xa4")
print ${json.encode({id: "lab95:lead-164", clean: d14.clean, marked: d14.marked})?}
let d15 = decode(b"\xa5")
print ${json.encode({id: "lab95:lead-165", clean: d15.clean, marked: d15.marked})?}
let d16 = decode(b"\xa6")
print ${json.encode({id: "lab95:lead-166", clean: d16.clean, marked: d16.marked})?}
let d17 = decode(b"\xa7")
print ${json.encode({id: "lab95:lead-167", clean: d17.clean, marked: d17.marked})?}
let d18 = decode(b"\xa8")
print ${json.encode({id: "lab95:lead-168", clean: d18.clean, marked: d18.marked})?}
let d19 = decode(b"\xa9")
print ${json.encode({id: "lab95:lead-169", clean: d19.clean, marked: d19.marked})?}
let d20 = decode(b"\xaa")
print ${json.encode({id: "lab95:lead-170", clean: d20.clean, marked: d20.marked})?}
let d21 = decode(b"\xab")
print ${json.encode({id: "lab95:lead-171", clean: d21.clean, marked: d21.marked})?}
let d22 = decode(b"\xac")
print ${json.encode({id: "lab95:lead-172", clean: d22.clean, marked: d22.marked})?}
let d23 = decode(b"\xad")
print ${json.encode({id: "lab95:lead-173", clean: d23.clean, marked: d23.marked})?}
let d24 = decode(b"\xae")
print ${json.encode({id: "lab95:lead-174", clean: d24.clean, marked: d24.marked})?}
let d25 = decode(b"\xaf")
print ${json.encode({id: "lab95:lead-175", clean: d25.clean, marked: d25.marked})?}
let d26 = decode(b"\xb0")
print ${json.encode({id: "lab95:lead-176", clean: d26.clean, marked: d26.marked})?}
let d27 = decode(b"\xb1")
print ${json.encode({id: "lab95:lead-177", clean: d27.clean, marked: d27.marked})?}
let d28 = decode(b"\xb2")
print ${json.encode({id: "lab95:lead-178", clean: d28.clean, marked: d28.marked})?}
let d29 = decode(b"\xb3")
print ${json.encode({id: "lab95:lead-179", clean: d29.clean, marked: d29.marked})?}
let d30 = decode(b"\xb4")
print ${json.encode({id: "lab95:lead-180", clean: d30.clean, marked: d30.marked})?}
let d31 = decode(b"\xb5")
print ${json.encode({id: "lab95:lead-181", clean: d31.clean, marked: d31.marked})?}
let d32 = decode(b"\xb6")
print ${json.encode({id: "lab95:lead-182", clean: d32.clean, marked: d32.marked})?}
let d33 = decode(b"\xb7")
print ${json.encode({id: "lab95:lead-183", clean: d33.clean, marked: d33.marked})?}
let d34 = decode(b"\xb8")
print ${json.encode({id: "lab95:lead-184", clean: d34.clean, marked: d34.marked})?}
let d35 = decode(b"\xb9")
print ${json.encode({id: "lab95:lead-185", clean: d35.clean, marked: d35.marked})?}
let d36 = decode(b"\xba")
print ${json.encode({id: "lab95:lead-186", clean: d36.clean, marked: d36.marked})?}
let d37 = decode(b"\xbb")
print ${json.encode({id: "lab95:lead-187", clean: d37.clean, marked: d37.marked})?}
let d38 = decode(b"\xbc")
print ${json.encode({id: "lab95:lead-188", clean: d38.clean, marked: d38.marked})?}
let d39 = decode(b"\xbd")
print ${json.encode({id: "lab95:lead-189", clean: d39.clean, marked: d39.marked})?}
let d40 = decode(b"\xbe")
print ${json.encode({id: "lab95:lead-190", clean: d40.clean, marked: d40.marked})?}
let d41 = decode(b"\xbf")
print ${json.encode({id: "lab95:lead-191", clean: d41.clean, marked: d41.marked})?}
let d42 = decode(b"\xc0")
print ${json.encode({id: "lab95:lead-192", clean: d42.clean, marked: d42.marked})?}
let d43 = decode(b"\xc1")
print ${json.encode({id: "lab95:lead-193", clean: d43.clean, marked: d43.marked})?}
let d44 = decode(b"\xc2")
print ${json.encode({id: "lab95:lead-194", clean: d44.clean, marked: d44.marked})?}
let d45 = decode(b"\xc3")
print ${json.encode({id: "lab95:lead-195", clean: d45.clean, marked: d45.marked})?}
let d46 = decode(b"\xc4")
print ${json.encode({id: "lab95:lead-196", clean: d46.clean, marked: d46.marked})?}
let d47 = decode(b"\xc5")
print ${json.encode({id: "lab95:lead-197", clean: d47.clean, marked: d47.marked})?}
let d48 = decode(b"\xc6")
print ${json.encode({id: "lab95:lead-198", clean: d48.clean, marked: d48.marked})?}
let d49 = decode(b"\xc7")
print ${json.encode({id: "lab95:lead-199", clean: d49.clean, marked: d49.marked})?}
