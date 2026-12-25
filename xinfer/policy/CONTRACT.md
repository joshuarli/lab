# xinfer policy modules

Contracts for two pure XSH modules that decide and never act:
[admission.xsh](admission.xsh) and [blocks.xsh](blocks.xsh). They hold no tensors,
clocks, files or tasks. [How they were made](../../lab/evidence/refresh/2026-12-25-xinfer-policy.md). The donor is oMLX `5a4b22628d5b209bab020c29ee951bf2add16c44`.

They prepare XINF-4 and XINF-5. They are not part of the [case ledger](../cases.txt)
and earn no credit there until those milestones open and review them.

## admission

Source: `omlx/scheduler.py`, `add_request`, `abort_request`,
`_do_abort_request`, the head of `_schedule_waiting`, and `fail_all_requests`.

```text
export type State = {slots: Int, waiting: List[Str], prefilling: List[Str], running: List[Str], aborting: List[Str]}
export type Step = {state: State, aborted: List[Str], admitted: List[Str]}
export type Failure = {state: State, failed: List[Str]}
export pure start(slots: Int) -> Result[State, Error]
export pure submit(state: State, id: Str, prompt_tokens: Int) -> Result[State, Error]
export pure abort(state: State, id: Str) -> State
export pure step(state: State, paused: Bool, over_limit: Bool) -> Step
export pure prefilled(state: State, id: Str) -> Result[State, Error]
export pure finish(state: State, id: Str) -> Result[State, Error]
export pure fail_all(state: State) -> Failure
```

- Errors are `error.failure(CODE)` with exactly the codes named here.
- `start`: `slots` below 1 is `slots`. The donor does not check this; the rule is ours.
- `submit` checks in this order. An id that waits, prefills or runs is
  `exists`. A waiting queue that already holds `max(4 * slots, 32)` requests is
  `queue-full`. A prompt below 1 token is `empty-prompt`. Otherwise the id joins
  the end of the waiting queue. Free slots do not matter: only `step` admits.
- `abort` only records the id. It takes effect in the next `step`, also when the
  id is submitted after the abort. An id recorded twice counts once.
- `step` first applies the recorded aborts in the order they were recorded and
  forgets them all. An id that is not waiting, prefilling or running is ignored.
  `aborted` lists the ones that were removed. Then it admits from the head of the
  waiting queue while prefilling plus running is below `slots`. Before each
  admission, if anything is already prefilling or running, including a request
  admitted in this step, and `paused` or `over_limit` holds, it stops. So one
  request always gets in when nothing else is active. An admitted id joins the
  end of `prefilling`. The queue is strictly first come, first served.
- `prefilled` moves an id from `prefilling` to the end of `running`, or fails
  with `not-prefilling`. `finish` removes an id from `running`, or fails with
  `not-running`.
- `fail_all` empties running, prefilling and waiting, and lists the ids in that
  order. Recorded aborts stay recorded.

The donor's store, adapter, vision, speculative and shared-prefix gates are not
modelled. The donor removes aborted ids in no fixed order. This contract fixes one.

## blocks

Source: `omlx/cache/paged_cache.py`, `PagedCacheManager` without SSD, tail
blocks, extra keys or copy on write. The donor's own class is the oracle, so its
behavior decides wherever this text is silent.

```text
export type Stats = {hits: Int, misses: Int, evictions: Int, total: Int, allocated: Int, free: Int}
export type Lookup = {state: State, blocks: List[Int], hashes: List[Str], tokens: Int}
export type Allocation = {state: State, blocks: List[Int]?}
export type Change = {state: State, changed: Bool}
export type Release = {state: State, released: Int}
export pure start(block_size: Int, max_blocks: Int, initial_blocks: Int, model: Str) -> Result[State, Error]
export pure lookup(state: State, tokens: List[Int]) -> Result[Lookup, Error]
export pure allocate(state: State, count: Int) -> Allocation
export pure publish(state: State, blocks: List[Int], tokens: List[Int], cached: Int, full: Int) -> Result[State, Error]
export pure acquire(state: State, block: Int, hash: Str) -> Change
export pure free(state: State, block: Int) -> Change
export pure release(state: State, blocks: List[Int]) -> Release
export pure evict(state: State, block: Int) -> Change
export pure evictable(state: State, count: Int) -> List[Int]
export pure stats(state: State) -> Stats
```

- `State` is an exported record type of the module's own design.
- `start` fails with `config` when `block_size` is below 2 or `max_blocks` or
  `initial_blocks` is below 1. The donor does not check these; the rule is ours. Block 0 is the donor's null block.
- `lookup` is `get_computed_blocks`. Hashes are lowercase hex SHA-256 and equal
  `compute_block_hash`: the model name if it is not empty, then the 32 raw bytes
  of the parent hash or the text `omlx-root`, then Python's `str` of the tuple
  of tokens, such as `(1, 2, 3, 4)`.
- `allocate` is `get_new_blocks`. When it raises, `blocks` is null and the
  state still keeps the growth that came first. A negative `count` gives a null
  `blocks` and an unchanged state. This rule is ours.
- `publish` is `cache_full_blocks`. A block id that does not exist, or lists
  too short for `full`, fail with `range`. So does a negative `cached`, which is
  our rule.
- `acquire`, `free`, `release`, `evict` and `evictable` are
  `acquire_cached_block`, `free_block`, `release_for_eviction`,
  `evict_block_permanently` and `get_evictable_blocks`. A negative id never exists.
- Freeing a block whose count `release` already brought to 0 leaves the count at
  -1 in the free queue. `evictable` lists only counts of exactly 0, so it skips
  that block until `allocate` sets the count to 1.
- The donor's `last_access` becomes a counter in the state that grows at every
  touch.
- `stats` equals the donor's counters after every operation.
