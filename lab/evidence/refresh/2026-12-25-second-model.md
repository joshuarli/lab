# Do the XSH gains reach authors other than Ember?

December 25, 2026. Design, written before any model call on these tasks.
Results go below it. This is item E6 of [agent-first XSH](../../../docs/roadmap.md#agent-first-xsh):
repeat accepted gains on one other model, then compare XSH with another language.

## Question

GPT-6 Luna last wrote Code Mode programs on December 13. Its first XSH programs
were then 37.5 points behind its TypeScript ones on `pre3`. Since then XSH got
better messages, exact repair, `m.get(k) ?? null` and a new guide, and all of it was
judged on Ember. Two questions:

1. **Transfer.** Does Luna write more correct first programs with today's XSH than
   with the XSH of December 13, on the same tasks?
2. **Gap.** How far are Luna and GPT-6.2 Sol in XSH from the same model in TypeScript?

## Tasks

The 24 `pre4` tasks. Neither model has seen them. They are exposed to the lab, and
Ember's and Neutrino's programs on them were read, so a small part of the work since
December 24 may know them. The held-out split stays sealed.

## Arms

| Arm | Toolchain | Aid | Exact repair | Authors |
| --- | --- | --- | --- | --- |
| `old` | `e5f24f65` | `luna-7.md`, the aid registered with that toolchain | no, it has none | Luna |
| `xsh` | release `ba7e3f2c` | its own `xsht guide` | yes | Luna, Sol |
| `ts` | TypeScript 7.0.2 | `typescript-sx.md` | none exists | Luna, Sol |

Three samples of every task in every arm: 216 Luna and 144 Sol trials. An author is
stateless, has no tools and writes at most three programs. Medium effort, 8,192 output
tokens and 180 seconds for each call. `xsh` and `ts` share a run that alternates
their order. `old` runs beside Luna's.

The harness is XSH `ba7e3f2c` with [this patch](patches/2026-12-25-second-model.patch),
which sends `guide-trials` to Luna, reads `ts.md` as a TypeScript arm and pins the
release. For Sol, `LUNA_MODEL` in `config.xsh` is `gpt-6.2-sol` and nothing else
changes. Programs are judged only in the harness's offline containers, on a
case-sensitive disk.

| Input | SHA-256 |
| --- | --- |
| `guides-new/ts.md` | `debbecd44799ac1462290ca745413903f7a2d4ef234c3c83c40674947152bd12` |
| `guides-new/xsh.md` | `98eeae8a06d3a1715dd81cc7606b41e5f213155238ca3d925b4ac20b0ee0894b` |
| `guides-old/old.md` | `e606005288cb5d9412b3081b9aaf25b111ab2de186e479d609f071a8c7ebbc85` |
| `new/xsh` | `9f55272c4278c83e35e980d66aa85973f3dc16eb019abd3678f0ab5806360b3e` |
| `new/xsht` | `e7b17672218d6034cd97ead7d480fcbb58334fc70faf0865e53b629c626b0f10` |
| `toolchain-e5f24f65/xsh` | `abdbea6d67500b451a30463daf7d56353e1b3b161d05fc696989ba4edbe729b7` |
| `toolchain-e5f24f65/xsht` | `ad6a8f947126495b0c45f35e4f6c30d9e57c4a512a33b08f9c922a79471160ea` |

Before the first call, the 24 XSH references passed on both toolchains and the 24
TypeScript references passed. One trial of the exposed task `pre-symlink-audit` in
`xsh` and in `ts` proved the route: both were attested as `openai/gpt-6-luna`.

## Budget

At most 10 dollars at list prices. Luna runs first. The Sol run stops when all calls
together reach 9.50. Tasks and samples that lack an arm then leave the Sol comparison.

## Reading the result

First program correct, over matched task and sample pairs, with a 95% bootstrap
interval over tasks.

- **Transfer (Luna, `xsh` minus `old`):** holds if the interval is above zero. It
  tests toolchain, guide and repair together, not one of them.
- **Gap (`xsh` minus `ts`), for each author:** *closed* if the interval is above
  −10 points, *open* if it is below zero, otherwise *undecided*. The margin is that
  of the December runs.
- **Also reported:** correct within three, programs, tokens, dollars and median
  time for each accepted task, first programs that pass the checker, and each task.
- A trial lost to the provider or the runner is run once more, then left out of every
  arm of that author.

**What follows.** Every first `xsh` program that was not correct is sorted by its first
error, for each author. A cause goes to the [study queue](../../../docs/studies.md#queue)
if it stops at least 5 first programs on at least 3 tasks and no finished study
answers it. Nothing in XSH or its guide changes from this run alone. The failed
programs join the [mistake corpus](../../mistakes/README.md) as separate authors.

Nothing above this line changes after the first call.
