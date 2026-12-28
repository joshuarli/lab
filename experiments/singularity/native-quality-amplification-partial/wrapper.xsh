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
