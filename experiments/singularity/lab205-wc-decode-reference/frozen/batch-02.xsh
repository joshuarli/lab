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

let d0 = decode(b"\x64")
print ${json.encode({id: "lab95:lead-100", clean: d0.clean, marked: d0.marked})?}
let d1 = decode(b"\x65")
print ${json.encode({id: "lab95:lead-101", clean: d1.clean, marked: d1.marked})?}
let d2 = decode(b"\x66")
print ${json.encode({id: "lab95:lead-102", clean: d2.clean, marked: d2.marked})?}
let d3 = decode(b"\x67")
print ${json.encode({id: "lab95:lead-103", clean: d3.clean, marked: d3.marked})?}
let d4 = decode(b"\x68")
print ${json.encode({id: "lab95:lead-104", clean: d4.clean, marked: d4.marked})?}
let d5 = decode(b"\x69")
print ${json.encode({id: "lab95:lead-105", clean: d5.clean, marked: d5.marked})?}
let d6 = decode(b"\x6a")
print ${json.encode({id: "lab95:lead-106", clean: d6.clean, marked: d6.marked})?}
let d7 = decode(b"\x6b")
print ${json.encode({id: "lab95:lead-107", clean: d7.clean, marked: d7.marked})?}
let d8 = decode(b"\x6c")
print ${json.encode({id: "lab95:lead-108", clean: d8.clean, marked: d8.marked})?}
let d9 = decode(b"\x6d")
print ${json.encode({id: "lab95:lead-109", clean: d9.clean, marked: d9.marked})?}
let d10 = decode(b"\x6e")
print ${json.encode({id: "lab95:lead-110", clean: d10.clean, marked: d10.marked})?}
let d11 = decode(b"\x6f")
print ${json.encode({id: "lab95:lead-111", clean: d11.clean, marked: d11.marked})?}
let d12 = decode(b"\x70")
print ${json.encode({id: "lab95:lead-112", clean: d12.clean, marked: d12.marked})?}
let d13 = decode(b"\x71")
print ${json.encode({id: "lab95:lead-113", clean: d13.clean, marked: d13.marked})?}
let d14 = decode(b"\x72")
print ${json.encode({id: "lab95:lead-114", clean: d14.clean, marked: d14.marked})?}
let d15 = decode(b"\x73")
print ${json.encode({id: "lab95:lead-115", clean: d15.clean, marked: d15.marked})?}
let d16 = decode(b"\x74")
print ${json.encode({id: "lab95:lead-116", clean: d16.clean, marked: d16.marked})?}
let d17 = decode(b"\x75")
print ${json.encode({id: "lab95:lead-117", clean: d17.clean, marked: d17.marked})?}
let d18 = decode(b"\x76")
print ${json.encode({id: "lab95:lead-118", clean: d18.clean, marked: d18.marked})?}
let d19 = decode(b"\x77")
print ${json.encode({id: "lab95:lead-119", clean: d19.clean, marked: d19.marked})?}
let d20 = decode(b"\x78")
print ${json.encode({id: "lab95:lead-120", clean: d20.clean, marked: d20.marked})?}
let d21 = decode(b"\x79")
print ${json.encode({id: "lab95:lead-121", clean: d21.clean, marked: d21.marked})?}
let d22 = decode(b"\x7a")
print ${json.encode({id: "lab95:lead-122", clean: d22.clean, marked: d22.marked})?}
let d23 = decode(b"\x7b")
print ${json.encode({id: "lab95:lead-123", clean: d23.clean, marked: d23.marked})?}
let d24 = decode(b"\x7c")
print ${json.encode({id: "lab95:lead-124", clean: d24.clean, marked: d24.marked})?}
let d25 = decode(b"\x7d")
print ${json.encode({id: "lab95:lead-125", clean: d25.clean, marked: d25.marked})?}
let d26 = decode(b"\x7e")
print ${json.encode({id: "lab95:lead-126", clean: d26.clean, marked: d26.marked})?}
let d27 = decode(b"\x7f")
print ${json.encode({id: "lab95:lead-127", clean: d27.clean, marked: d27.marked})?}
let d28 = decode(b"\x80")
print ${json.encode({id: "lab95:lead-128", clean: d28.clean, marked: d28.marked})?}
let d29 = decode(b"\x81")
print ${json.encode({id: "lab95:lead-129", clean: d29.clean, marked: d29.marked})?}
let d30 = decode(b"\x82")
print ${json.encode({id: "lab95:lead-130", clean: d30.clean, marked: d30.marked})?}
let d31 = decode(b"\x83")
print ${json.encode({id: "lab95:lead-131", clean: d31.clean, marked: d31.marked})?}
let d32 = decode(b"\x84")
print ${json.encode({id: "lab95:lead-132", clean: d32.clean, marked: d32.marked})?}
let d33 = decode(b"\x85")
print ${json.encode({id: "lab95:lead-133", clean: d33.clean, marked: d33.marked})?}
let d34 = decode(b"\x86")
print ${json.encode({id: "lab95:lead-134", clean: d34.clean, marked: d34.marked})?}
let d35 = decode(b"\x87")
print ${json.encode({id: "lab95:lead-135", clean: d35.clean, marked: d35.marked})?}
let d36 = decode(b"\x88")
print ${json.encode({id: "lab95:lead-136", clean: d36.clean, marked: d36.marked})?}
let d37 = decode(b"\x89")
print ${json.encode({id: "lab95:lead-137", clean: d37.clean, marked: d37.marked})?}
let d38 = decode(b"\x8a")
print ${json.encode({id: "lab95:lead-138", clean: d38.clean, marked: d38.marked})?}
let d39 = decode(b"\x8b")
print ${json.encode({id: "lab95:lead-139", clean: d39.clean, marked: d39.marked})?}
let d40 = decode(b"\x8c")
print ${json.encode({id: "lab95:lead-140", clean: d40.clean, marked: d40.marked})?}
let d41 = decode(b"\x8d")
print ${json.encode({id: "lab95:lead-141", clean: d41.clean, marked: d41.marked})?}
let d42 = decode(b"\x8e")
print ${json.encode({id: "lab95:lead-142", clean: d42.clean, marked: d42.marked})?}
let d43 = decode(b"\x8f")
print ${json.encode({id: "lab95:lead-143", clean: d43.clean, marked: d43.marked})?}
let d44 = decode(b"\x90")
print ${json.encode({id: "lab95:lead-144", clean: d44.clean, marked: d44.marked})?}
let d45 = decode(b"\x91")
print ${json.encode({id: "lab95:lead-145", clean: d45.clean, marked: d45.marked})?}
let d46 = decode(b"\x92")
print ${json.encode({id: "lab95:lead-146", clean: d46.clean, marked: d46.marked})?}
let d47 = decode(b"\x93")
print ${json.encode({id: "lab95:lead-147", clean: d47.clean, marked: d47.marked})?}
let d48 = decode(b"\x94")
print ${json.encode({id: "lab95:lead-148", clean: d48.clean, marked: d48.marked})?}
let d49 = decode(b"\x95")
print ${json.encode({id: "lab95:lead-149", clean: d49.clean, marked: d49.marked})?}
