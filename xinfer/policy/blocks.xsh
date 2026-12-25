##! Pure metadata policy for a paged KV cache.

## The hit, miss and eviction counts, and the size of the pool's parts.
export type Stats = {hits: Int, misses: Int, evictions: Int, total: Int, allocated: Int, free: Int}

type Idle = {id: Int, touched: Int}

type Block = {refs: Int, live: Bool, hash: Str?, touched: Int}

## The block pool, the free queue, the block ids of each hash, the touch counter and the event counts.
export type State = {block_size: Int, max_blocks: Int, model: Str, pool: Map[Int, Block], queue: List[Int], cached: Map[List[Int]], clock: Int, hits: Int, misses: Int, evictions: Int}

## A matching prefix and the state after recording its hits and miss.
export type Lookup = {state: State, blocks: List[Int], hashes: List[Str], tokens: Int}

## A batch of allocated ids, or null if the batch could not be allocated.
export type Allocation = {state: State, blocks: List[Int]?}

## The next state and the operation's success flag.
export type Change = {state: State, changed: Bool}

## The next state and the number of references released.
export type Release = {state: State, released: Int}

const hex_rows = [
  b"\x00\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0a\x0b\x0c\x0d\x0e\x0f",
  b"\x10\x11\x12\x13\x14\x15\x16\x17\x18\x19\x1a\x1b\x1c\x1d\x1e\x1f",
  b"\x20\x21\x22\x23\x24\x25\x26\x27\x28\x29\x2a\x2b\x2c\x2d\x2e\x2f",
  b"\x30\x31\x32\x33\x34\x35\x36\x37\x38\x39\x3a\x3b\x3c\x3d\x3e\x3f",
  b"\x40\x41\x42\x43\x44\x45\x46\x47\x48\x49\x4a\x4b\x4c\x4d\x4e\x4f",
  b"\x50\x51\x52\x53\x54\x55\x56\x57\x58\x59\x5a\x5b\x5c\x5d\x5e\x5f",
  b"\x60\x61\x62\x63\x64\x65\x66\x67\x68\x69\x6a\x6b\x6c\x6d\x6e\x6f",
  b"\x70\x71\x72\x73\x74\x75\x76\x77\x78\x79\x7a\x7b\x7c\x7d\x7e\x7f",
  b"\x80\x81\x82\x83\x84\x85\x86\x87\x88\x89\x8a\x8b\x8c\x8d\x8e\x8f",
  b"\x90\x91\x92\x93\x94\x95\x96\x97\x98\x99\x9a\x9b\x9c\x9d\x9e\x9f",
  b"\xa0\xa1\xa2\xa3\xa4\xa5\xa6\xa7\xa8\xa9\xaa\xab\xac\xad\xae\xaf",
  b"\xb0\xb1\xb2\xb3\xb4\xb5\xb6\xb7\xb8\xb9\xba\xbb\xbc\xbd\xbe\xbf",
  b"\xc0\xc1\xc2\xc3\xc4\xc5\xc6\xc7\xc8\xc9\xca\xcb\xcc\xcd\xce\xcf",
  b"\xd0\xd1\xd2\xd3\xd4\xd5\xd6\xd7\xd8\xd9\xda\xdb\xdc\xdd\xde\xdf",
  b"\xe0\xe1\xe2\xe3\xe4\xe5\xe6\xe7\xe8\xe9\xea\xeb\xec\xed\xee\xef",
  b"\xf0\xf1\xf2\xf3\xf4\xf5\xf6\xf7\xf8\xf9\xfa\xfb\xfc\xfd\xfe\xff"
]

pure raw_hash(hex: Str) -> Bytes {
  let digits = b"0123456789abcdef"
  let text = bytes.from_text(hex)
  var parts: List[Bytes] = []
  for i in range(32) {
    let high = digits.find(text.slice(i * 2, length: 1)) ?? 0
    let low = digits.find(text.slice(i * 2 + 1, length: 1)) ?? 0
    parts += [hex_rows[high].slice(low, length: 1)]
  }
  bytes.concat(parts)
}

pure chain_hash(model: Str, parent: Str?, tokens: List[Int]) -> Str {
  let start = if parent == null { b"omlx-root" } else { raw_hash(parent) }
  let fields = [f"{token}" for token in tokens]
  bytes.concat([bytes.from_text(model), start, bytes.from_text("(" + fields.join(", ") + ")")]).sha256().hex()
}

pure smaller(a: Int, b: Int) -> Int {
  if a < b { a } else { b }
}

pure without_hash(cached: Map[List[Int]], hash: Str?, block: Int) -> Map[List[Int]] {
  if hash == null {
    return cached
  }
  let remaining = [id for id in cached.get(hash) ?? [] if id != block]
  if remaining.is_empty() { cached.remove(hash) } else { cached.set(hash, remaining) }
}

pure grow(state: State, extra: Int) -> State {
  var pool = state.pool
  var queue = state.queue
  let total = pool.len()
  for i in range(extra) {
    pool = pool.set(total + i, Block(refs: 0, live: false, hash: null, touched: 0))
    queue += [total + i]
  }
  {...state, pool, queue}
}

## Create the initial pool, reserving block zero.
export pure start(block_size: Int, max_blocks: Int, initial_blocks: Int, model: Str) -> Result[State, Error] {
  return Err(error.failure("config")) if block_size < 2 or max_blocks < 1 or initial_blocks < 1
  let pool: Map[Int, Block] = {}
  let cached: Map[List[Int]] = {}
  let reserved = pool.set(0, Block(refs: 1, live: true, hash: null, touched: 0))
  let state = State(block_size:, max_blocks:, model:, pool: reserved, queue: [], cached:, clock: 0, hits: 0, misses: 0, evictions: 0)
  Ok(grow(state, smaller(max_blocks, initial_blocks) - 1))
}

## Find consecutive full-block hits without taking references or touching blocks.
export pure lookup(state: State, tokens: List[Int]) -> Result[Lookup, Error] {
  var blocks: List[Int] = []
  var hashes: List[Str] = []
  var parent: Str? = null
  var offset = 0
  var misses = state.misses
  while state.block_size <= tokens.len() - offset {
    let end = offset + state.block_size
    let hash = chain_hash(state.model, parent, tokens[offset..end])
    let ids = state.cached.get(hash) ?? []
    if ids.is_empty() {
      misses += 1
      break
    }
    blocks += [ids[0]]
    hashes += [hash]
    parent = hash
    offset = end
  }
  Ok(Lookup(state: {...state, hits: state.hits + blocks.len(), misses}, blocks:, hashes:, tokens: offset))
}

## Grow if needed, then allocate from the head of the free queue.
export pure allocate(state: State, count: Int) -> Allocation {
  return Allocation(state:, blocks: null) if count < 0
  let need = count - state.queue.len()
  let room = state.max_blocks - state.pool.len()
  let grown = if need > 0 { grow(state, smaller(smaller(need, room) + 128, room)) } else { state }
  return Allocation(state: grown, blocks: null) if count > grown.queue.len()
  let blocks = grown.queue[..count]
  var pool = grown.pool
  var cached = grown.cached
  var clock = grown.clock
  var evictions = grown.evictions
  for id in blocks {
    let hash = pool.get(id)?.hash
    if hash != null {
      cached = without_hash(cached, hash, id)
      evictions += 1
    }
    clock += 1
    pool = pool.set(id, Block(refs: 1, live: true, hash: null, touched: clock))
  }
  Allocation(state: {...grown, pool, queue: grown.queue[count..], cached, clock, evictions}, blocks:)
}

## Hash the full blocks after the cached ones and make them findable.
export pure publish(state: State, blocks: List[Int], tokens: List[Int], cached: Int, full: Int) -> Result[State, Error] {
  return Err(error.failure("range")) if cached < 0 or full > blocks.len() or full > tokens.len() / state.block_size
  for id in blocks {
    return Err(error.failure("range")) if id < 0 or id >= state.pool.len()
  }
  return Ok(state) if cached >= full
  var pool = state.pool
  var hashes = state.cached
  var parent: Str? = if cached > 0 { pool.get(blocks[cached - 1])?.hash } else { null }
  for i in range(cached, full) {
    let id = blocks[i]
    let block = pool.get(id)?
    if block.hash != null {
      parent = block.hash
      continue
    }
    let hash = chain_hash(state.model, parent, tokens[i * state.block_size..(i + 1) * state.block_size])
    pool = pool.set(id, {...block, hash})
    hashes = hashes.push(hash, id)
    parent = hash
  }
  Ok({...state, pool, cached: hashes})
}

## Take a reference and touch an allocated non-null block if its hash matches.
export pure acquire(state: State, block: Int, hash: Str) -> Change {
  guard let row = state.pool.get(block) else { return Change(state, changed: false) }
  return Change(state:, changed: false) if block == 0 or !row.live or row.hash != hash
  let clock = state.clock + 1
  let pool = state.pool.set(block, {...row, refs: row.refs + 1, touched: clock})
  Change(state: {...state, pool, clock}, changed: true)
}

pure recycle(state: State, block: Int, row: Block, refs: Int) -> State {
  {
    ...state,
    pool: state.pool.set(block, {...row, refs, live: false, hash: null}),
    queue: if row.live { state.queue.push(block) } else { state.queue },
    cached: without_hash(state.cached, row.hash, block)
  }
}

## Drop a reference, reporting true only when the block returns to the free queue.
export pure free(state: State, block: Int) -> Change {
  guard let row = state.pool.get(block) else { return Change(state, changed: false) }
  return Change(state:, changed: false) if block == 0 or !row.live
  let refs = row.refs - 1
  if refs > 0 {
    return Change(state: {...state, pool: state.pool.set(block, {...row, refs})}, changed: false)
  }
  Change(state: recycle(state, block, row, refs), changed: true)
}

## Drop up to one reference per listed occurrence while leaving blocks allocated.
export pure release(state: State, blocks: List[Int]) -> Release {
  var pool = state.pool
  var released = 0
  for id in blocks {
    guard let row = pool.get(id) else { continue }
    if id != 0 and row.live and row.refs > 0 {
      pool = pool.set(id, {...row, refs: row.refs - 1})
      released += 1
    }
  }
  Release(state: {...state, pool}, released:)
}

## Clear an unreferenced non-null block and count a permanent eviction.
export pure evict(state: State, block: Int) -> Change {
  guard let row = state.pool.get(block) else { return Change(state, changed: false) }
  return Change(state:, changed: false) if block == 0 or row.refs > 0
  Change(state: {...recycle(state, block, row, row.refs), evictions: state.evictions + 1}, changed: true)
}

## List free-queue candidates first, then unreferenced allocations in touch order.
export pure evictable(state: State, count: Int) -> List[Int] {
  var found: List[Int] = []
  for id in state.queue {
    return found if found.len() >= count
    if state.pool.get(id)?.refs == 0 { found += [id] }
  }
  var idle: List[Idle] = []
  for id in state.pool.keys() {
    let row = state.pool.get(id)?
    if row.live and row.refs == 0 { idle += [{id, touched: row.touched}] }
  }
  for row in idle |> sort-by .touched {
    return found if found.len() >= count
    found += [row.id]
  }
  found
}

## Return the event counts with the sizes of the pool, its allocated part and its free queue.
export pure stats(state: State) -> Stats {
  let total = state.pool.len()
  let free = state.queue.len()
  Stats(hits: state.hits, misses: state.misses, evictions: state.evictions, total:, allocated: total - free, free:)
}
