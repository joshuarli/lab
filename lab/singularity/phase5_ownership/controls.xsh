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

# Actual donor functions above are unchanged. These are exposed controls, not product benchmarks.
pure fixture() -> Entries {
  Entries(groups: [], splits: [], data: [b"\xff", b"\x00", b"", b"\n", b"\x80", b"a", b"a"], group_of: [], align: [], members: [], near: [])
}
pure ownership_repeat(found: Entries, table: List[Int], rounds: Int) -> Int {
  var total = 0
  for index in range(rounds) {
    let result = shard_order(found, table, 0, table.len())
    total += result.len()
  }
  total
}
proc show_items(prefix: Str, items: List[Int]) {
  for item in items { print f"{prefix}:{item}" }
}
proc main(mode: Str) [io, error] {
  let found = fixture()
  if mode == "alias" {
    let input = [0, 6, 5, 3, 2, 1, 4]
    let retained = input
    show_items("sorted", sort_run(found, input))
    show_items("caller", input)
    show_items("retained", retained)
    return
  }
  if mode == "shard" {
    let input = [-1, 3, 0, -1, 6, 5, 2, 1]
    let retained = input
    show_items("result", shard_order(found, input, 0, input.len()))
    show_items("table", input)
    show_items("retained", retained)
    return
  }
  if mode == "tail" {
    show_items("all", shard_order(found, [6, 5, 0, 2, 1, 4, 3], 0, 7))
    show_items("none", shard_order(found, [-1, -1, -1], 0, 3))
    show_items("empty", shard_order(found, [], 0, 0))
    show_items("one", shard_order(found, [1], 0, 1))
    return
  }
  if mode == "fault" {
    defer { print "cleanup" }
    # Fault after a legitimate pending segment is copied into sort_run, before reset.
    print "before"
    show_items("unexpected", shard_order(found, [0, 99, -1, 2], 0, 4))
    print "after"
    return
  }
  if mode == "interrupt" {
    defer { print "cleanup" }
    let input = [if index % 2 == 0 { 0 } else { 1 } for index in range(100000)]
    print "ready"
    let result = shard_order(found, input, 0, input.len())
    print f"unexpected:{result.len()}"
    return
  }
  if mode == "measure" {
    let input = [if index % 13 == 0 { -1 } else { index % 7 } for index in range(130)]
    print f"{ownership_repeat(found, input, 1000)}"
    return
  }
  if mode == "measure-zero" {
    let input = [if index % 13 == 0 { -1 } else { index % 7 } for index in range(130)]
    print f"{ownership_repeat(found, input, 0)}"
    return
  }
}
