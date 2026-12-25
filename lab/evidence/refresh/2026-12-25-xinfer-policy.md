# xinfer policy modules by a paid author, 2026-12-25

Prepares XINF-4 and XINF-5 of [LAB-2](../../../docs/research/LAB-2-xinfer.md)
while XINF-3 is in progress elsewhere. Joshua allowed credits for this work on
2026-12-25. The amount is the 5 dollars of the earlier runs.

## Design

| Part | Content |
| --- | --- |
| Question | Can GPT-6.2 Sol write xinfer's admission and block cache policy in pure XSH, without tools, so that it agrees with the pinned donor? |
| Author | `gpt-6.2-sol`, medium effort, by the Responses API without tools. It sees the [contract](../../../xinfer/policy/CONTRACT.md), the guide and library reference of XSH `ba7e3f2c`, and the donor's source. |
| Judge | [check.py](../../../xinfer/policy/check.py), in the offline container of the fixture gate. For `blocks` the oracle is the donor's own class at the pin. For `admission` it is a model written from the donor's source, because the donor's scheduler needs MLX. |
| Feedback | The checker's errors, or the first operation that differs on 12 public traces. |
| Budget | At most 6 rounds for each module and 5 dollars in all at list prices. |
| Acceptance | All 12 public traces and 40 fresh random ones agree in every row. Then a review reads the whole module for special cases, needless state and contract gaps. |
| Limits on the claim | Acceptance credits no ledger case. XINF-4 and XINF-5 stay closed, and their own closing sets and reviews decide. |
| If it fails | Keep the best attempt out of the tree, record why, and do not raise the budget. |

Nothing above this line changes after the first call.

## Result

`admission` is accepted. `blocks` is not: it passed the public traces and
failed on fresh ones. Three calls cost 0.22 dollars at list prices.

| Module | Rounds | Tokens in / out | Dollars | Public traces | Fresh traces | Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| `admission` | 1 | 11,846 / 1,162 | 0.04 | 12 of 12 | 40 of 40, twice with different seeds | Accepted as [admission.xsh](../../../xinfer/policy/admission.xsh), unchanged |
| `blocks` | 2 | 50,913 / 10,259 | 0.18 | 12 of 12 | Failed | Kept out of the tree |

The review of `admission` read the whole module. It holds the five lists of the
contract and nothing else, has no special case for a trace, and checks errors in
the contract's order. The agent that wrote the judge and the contract did this
review, so it is not an independent one.

The first `blocks` round did not parse: it used `not` as a prefix operator. The
second passed all public traces. Fresh seed `84b49c8cacedd4cd` then differed at
operation 70, an `evictable` call: the donor returned no block, the module block 1.

The cause is one missing donor behavior. `release_for_eviction` can bring a
block's count to 0 while it stays allocated. `free_block` then lowers the count
again, to -1, and queues the block. `get_evictable_blocks` lists only counts of
exactly 0, so it skips that block until it is allocated again. The module sets
the count to 0 when it queues a block. A scratch copy that keeps the donor's count
in `free` and `evict`, and lists only queued blocks with a count of 0, agreed on
12 public and 200 fresh traces. No other difference showed.

That copy is a diagnosis, not an accepted module. It was repaired by hand from a
fresh trace, which the design does not allow as feedback. The public traces missed
the case, so 12 traces of 90 operations are too few to accept a module by
themselves. The [contract](../../../xinfer/policy/CONTRACT.md) now names the
behavior. The author saw the version at commit `e32d55f`.

Reproduce with the Linux arm64 tools of XSH `ba7e3f2c` in `DIR`:

```sh
python3 -B xinfer/policy/check.py admission --tools DIR --fresh 40
```

Each run draws new fresh traces. The seeds of passing runs were not kept.

After the calls, the author script changed what it prints and how it reserves
money for a round. The limits, prompts and judge did not change.

## Afterwards: a repaired blocks module

Joshua then approved landing a repaired module as a separate change. It is not a
result of the experiment above, whose outcome for `blocks` stays a rejection.
[blocks.xsh](../../../xinfer/policy/blocks.xsh) starts from Sol's second answer.
Changes by hand:

- `free` and `evict` keep the donor's count, and `evictable` skips a queued block
  whose count is not 0. This is the repair.
- The state no longer stores the total, allocated and free counters, because the
  pool and the queue give them. Block hashes are kept only as text, and
  `bytes.from_ints` replaces a table of all 256 bytes.
- `allocate` refuses a negative count and `publish` a negative `cached`. Sol's
  module imitated what Python does with them, which no caller needs. The contract
  names both rules as ours.

The judge now ends every `blocks` trace that has a valid configuration with those two negative calls and always
runs the failing seed `84b49c8cacedd4cd`. With the repair in `free` undone, that
seed fails and the 12 public ones pass. The module agrees on these 13 traces and
300 fresh ones. For the judge of the experiment, use commit `42364e7`.
