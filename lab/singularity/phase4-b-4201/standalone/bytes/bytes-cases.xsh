# One merged output section: input sections with equal name, flags, type and entry size.
type Group = {name: Str, kind: Int, flags: Int, entry_size: Int, align: Int, size: Int}

# One merged input section: its group, where each entry starts, and which entry each one is.
type Split = {group: Int, starts: List[Int], entries: List[Int]}
type Entries = {
  groups: List[Group],
  splits: List[Map[Int, Split]],
  data: List[Bytes],
  group_of: List[Int],
  align: List[Int],
  members: List[List[Int]],
  near: List[Bool],
}
pure earlier(found: Entries, a: Int, b: Int) -> Bool {
  let first = found.data[a]
  let second = found.data[b]
  if first.len() != second.len() { return first.len() < second.len() }
  let compared = first.compare(second)
  if compared.equal { return false }
  compared.left < compared.right
}

pure sort_run(found: Entries, items: List[Int]) -> List[Int] {
  var out = items
  if out.len() < 2 { return out }
  for index in range(1, out.len()) {
    let item = out[index]
    var at = index
    while at > 0 and earlier(found, item, out[at - 1]) {
      out[at] = out[at - 1]
      at -= 1
    }
    out[at] = item
  }
  out
}

# The entries of one shard in the donor's deterministic bucket order: the wrapped end of the circular shard first,
# then each contiguous run sorted by length and bytes.
pure shard_order(found: Entries, table: List[Int], shard: Int, shard_size: Int) -> List[Int] {
  let begin = shard * shard_size
  var end = begin + shard_size
  var head: List[Int] = []
  while end > begin and table[end - 1] >= 0 {
    end -= 1
    head += [table[end]]
  }
  var result: List[Int] = []
  var pending = head
  var at = begin
  while at < end {
    while at < end and table[at] >= 0 {
      pending += [table[at]]
      at += 1
    }
    result += sort_run(found, pending)
    pending = []
    while at < end and table[at] < 0 { at += 1 }
  }
  if !pending.is_empty() { result += sort_run(found, pending) }
  result
}

type BytesComparison = {equal: Bool, byte: Int, line: Int, left: Int, right: Int}
type BytesProbe = {length: Int, empty: Bool, octet: Int}

pure bytes_cmp(left: Bytes, right: Bytes) -> BytesComparison {
  left.compare(right)
}
pure bytes_probe(data: Bytes, index: Int) -> BytesProbe {
  BytesProbe(length: data.len(), empty: data.is_empty(), octet: data.byte_at(index) ?? -1)
}
pure bytes_literal_cmp() -> BytesComparison {
  b"\x00\xff".compare(b"\x00\x7f")
}
const bytes_prepared_constant = b"abc\nxyz"
pure bytes_prepared_cmp(right: Bytes) -> BytesComparison {
  bytes_prepared_constant.compare(right)
}
pure bytes_identity(data: Bytes) -> Bytes { data }

proc bytes_print_cmp(label: Str, c: BytesComparison) {
  print f"{label}:{c.equal}:{c.byte}:{c.line}:{c.left}:{c.right}"
}
proc bytes_print_probe(label: Str, p: BytesProbe) {
  print f"{label}:{p.length}:{p.empty}:{p.octet}"
}
proc run_bytes_controls(mode: Str) {
  let found = Entries(groups: [], splits: [], data: [b"\xff", b"\x00", b"", b"\n", b"\x80", b"a", b"a"], group_of: [], align: [], members: [], near: [])
  if mode == "bytes-fault" {
    print f"{earlier(found, 0, 99)}"
    return
  }
  bytes_print_cmp("equal", bytes_cmp(b"", b""))
  bytes_print_cmp("newline", bytes_cmp(b"abc\nxyz", b"abc\nxqz"))
  bytes_print_cmp("prefix", bytes_cmp(b"abc", b"abcd"))
  bytes_print_cmp("reverse-prefix", bytes_cmp(b"abcd", b"abc"))
  bytes_print_cmp("prepared", bytes_prepared_cmp(b"abc\nxqz"))
  bytes_print_cmp("literal", bytes_literal_cmp())
  bytes_print_probe("min", bytes_probe(b"\xff\x00", (-9223372036854775807 - 1)))
  bytes_print_probe("negative", bytes_probe(b"\xff\x00", -1))
  bytes_print_probe("index0", bytes_probe(b"\xff\x00", 0))
  bytes_print_probe("last", bytes_probe(b"\xff\x00", 1))
  bytes_print_probe("past", bytes_probe(b"\xff\x00", 2))
  bytes_print_probe("max", bytes_probe(b"\xff\x00", 9223372036854775807))
  bytes_print_probe("empty", bytes_probe(b"", 0))
  let backing = b"X\xff\x00Y"
  let view = backing.slice(1, length: 2)
  let retained = bytes_identity(view)
  bytes_print_cmp("view", bytes_cmp(view, b"\xff\x00"))
  bytes_print_probe("view-index", bytes_probe(view, 1))
  bytes_print_cmp("alias", bytes_cmp(retained, view))
  bytes_print_cmp("backing", bytes_cmp(backing, b"X\xff\x00Y"))
  print f"length-order:{earlier(found, 2, 0)}"
  print f"byte-order:{earlier(found, 1, 0)}"
  print f"stable-equal:{earlier(found, 5, 6)}"
  for i in sort_run(found, [0, 6, 5, 3, 2, 1, 4]) { print f"sort:{i}" }
  for i in shard_order(found, [-1, 3, 0, -1, 6, 5, 2, 1], 0, 8) { print f"shard:{i}" }
}

proc main(mode: Str) [io, error] {
  run_bytes_controls(mode)
}
