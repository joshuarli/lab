use src.debug.xxh3
pure fill_table(data: List[Bytes], entries: List[Int], nbuckets: Int) -> List[Int]? {
  let shard_size = nbuckets / 64
  var slots = [0 - 1 for _ in range(nbuckets)]
  for entry in entries {
    let hash = xxh3.of(data[entry])
    let begin = hash.word_and(nbuckets - 1)
    let shard_begin = begin - (begin % shard_size)
    var placed = false
    var step = 0
    while step < 256 and !placed {
      let at = shard_begin + ((begin + step) % shard_size)
      if slots[at] < 0 {
        slots[at] = entry
        placed = true
      }
      step += 1
    }
    if !placed { return null }
  }
  slots
}

type Case = {tag: Str, data: List[List[Int]], entries: List[Int], nbuckets: Int}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  let data = [bytes.from_ints(x)? for x in case.data]
  let result = fill_table(data, case.entries, case.nbuckets)
  print (json.encode({tag: case.tag, result: result})?)
}
