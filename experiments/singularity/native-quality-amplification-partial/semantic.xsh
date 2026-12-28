##! Code-quality parity kernels for the native-execution experiment: small pure functions with the
##! shapes of xld's hottest interpreted functions (a binary search over a dense Int list like
##! layout/merge.locate, Adler-32 over Bytes like codec/adler32.compute, a 64-bit xorshift word mix
##! like debug/words, an Int-list sum loop, a bounds-checked little-endian u64 field reader like
##! elf/fields.u64, and a sorted merge/compaction loop like layout/merge). They are compiled with
##! `native-lex package` and run next to the Rust implementation in parity.rs with the same
##! algorithm and inputs.
##! Usage: kernels.xsh -- <search|adler|wordmix|listsum|elfread|merge> [COUNT]

pure locate(starts: List[Int], size: Int, value: Int) -> Int {
  if value < 0 or value >= size { return -1 }
  var low = 0
  var high = starts.len()
  while high - low > 1 {
    let middle = (low + high) / 2
    if starts[middle] <= value { low = middle } else { high = middle }
  }
  low
}

pure search(starts: List[Int], count: Int) -> Int {
  var total = 0
  var n = 0
  while n < count {
    total += locate(starts, 4096, (n * 37) % 4096)
    n += 1
  }
  total
}

const MODULUS = 65521
const NMAX = 5552

pure adler(data: Bytes) -> Int {
  var low = 1
  var high = 0
  var since = 0
  for byte in data {
    low += byte
    high += low
    since += 1
    if since == NMAX {
      low = low % MODULUS
      high = high % MODULUS
      since = 0
    }
  }
  low = low % MODULUS
  high = high % MODULUS
  high * 65536 + low
}

pure adler_loop(data: Bytes, count: Int) -> Int {
  var total = 0
  var n = 0
  while n < count {
    total += adler(data)
    n += 1
  }
  total
}

pure wordmix(seed: Int, count: Int) -> Int {
  var x = seed
  var n = 0
  while n < count {
    x = x.word_xor(x.word_shl(13))
    x = x.word_xor(x.word_shr(7))
    x = x.word_xor(x.word_shl(17))
    n += 1
  }
  x
}

pure listsum(values: List[Int], count: Int) -> Int {
  var total = 0
  var n = 0
  while n < count {
    var i = 0
    while i < values.len() {
      total += values[i] * 3 - i
      i += 1
    }
    n += 1
  }
  total
}

pure u64(data: Bytes, at: Int) -> Int {
  if at < 0 or at >= data.len() or data.len() - at < 8 { -1 } else { bytes.read_le(data, 8, at) ?? 0 }
}

pure elfread(data: Bytes, count: Int) -> Int {
  var total = 0
  var n = 0
  let span = data.len() - 8
  while n < count {
    let at = (n * 37) % span
    total += u64(data, at).word_and(65535)
    n += 1
  }
  total
}

pure merge(a: List[Int], b: List[Int], count: Int) -> Int {
  var total = 0
  var n = 0
  while n < count {
    var i = 0
    var j = 0
    var last = -1
    while i < a.len() or j < b.len() {
      var value = 0
      if j >= b.len() or (i < a.len() and a[i] <= b[j]) {
        value = a[i]
        i += 1
      } else {
        value = b[j]
        j += 1
      }
      if value != last {
        total += value
        last = value
      }
    }
    n += 1
  }
  total
}

# Semantic-only wrapper, not a timing driver.
pure variant_data(j: Int) -> Bytes {
  bytes.from_ints([(31 * i + 7 + j) % 251 for i in range(65536)]) ?? b""
}

pure variant(kernel: Str, j: Int) -> Int {
  if kernel == "search" {
    let starts = [i * (12 + j % 4) + j / 4 for i in range(256)]
    return search(starts, 1024)
  }
  if kernel == "adler" { return adler_loop(variant_data(j), 1) }
  if kernel == "wordmix" { return wordmix(2685821657736338717 + j, 1024) }
  if kernel == "listsum" {
    let values = [16 * i + j for i in range(256)]
    return listsum(values, 1)
  }
  if kernel == "elfread" { return elfread(variant_data(j), 1024) }
  let a = [16 * i + j for i in range(256)]
  let b = [16 * i + j + j % 8 for i in range(256)]
  merge(a, b, 1)
}

pure fold_variants(kernel: Str, count: Int, start: Int, step: Int) -> Int {
  var index = start
  var k = 0
  var acc = 0
  while k < count {
    var residue = variant(kernel, index) % 1000003
    if residue < 0 { residue += 1000003 }
    acc = (acc * 257 + residue) % 1000003
    index = (index + step) % 64
    k += 1
  }
  acc
}

proc main() {
  let mode = args[0]
  if mode == "bounds" {
    let bytes_value = bytes.from_ints([0, 1, 2, 3, 4, 5, 6, 128]) ?? b""
    let starts = [i * 12 for i in range(256)]
    print f"u64_at_0\t{u64(bytes_value, 0)}"
    print f"u64_at_1\t{u64(bytes_value, 1)}"
    print f"xsh_u64_at_negative\t{u64(bytes_value, -1)}"
    print f"locate_negative\t{locate(starts, 4096, -1)}"
    print f"locate_upper\t{locate(starts, 4096, 4096)}"
    let duplicate = variant("merge", 0)
    print f"merge_duplicate\t{duplicate}"
    print f"wordmix_zero_count\t{wordmix(2685821657736338717, 0)}"
    print f"search_zero_count\t{search(starts, 0)}"
    print f"adler_zero_count\t{adler_loop(bytes_value, 0)}"
    print f"listsum_zero_count\t{listsum(starts, 0)}"
    print f"elfread_zero_count\t{elfread(bytes_value, 0)}"
    print f"merge_zero_count\t{merge(starts, starts, 0)}"
    return
  }
  let kernel = args[1]
  if kernel not in ["search", "adler", "wordmix", "listsum", "elfread", "merge"] {
    fail "unknown kernel"
  }
  if mode == "units" {
    for j in range(64) { print f"{j}\t{variant(kernel, j)}" }
    return
  }
  if mode == "fold" {
    let count = args[2] as Int
    let start = args[3] as Int
    let step = args[4] as Int
    if count < 1 or count > 65 or start < 0 or start >= 64 or step < 1 or step >= 64 or step % 2 != 1 {
      fail "invalid semantic schedule"
    }
    print f"{count}\t{fold_variants(kernel, count, start, step)}"
    return
  }
  fail "unknown mode"
}

main()
