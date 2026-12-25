# Should the guide list what the checker refuses?

December 25, 2026. Design, written before the first run. The first step of
[the moonshot](2026-12-25-moonshot.md).

**Why.** In the [negation study](2026-12-25-negation.md#results) 40 of Luna's 72 first programs
were not correct with the improved guide. The checker refused 37 of them, and only 3 ran and
were wrong. First errors, by cause:

| Cause | Programs | In the guide |
| --- | --- | --- |
| A `Result` from a lookup compared with `null` | 7 | Not said |
| Own names in `for {name, port} in ports` | 5 | Not said that they are fixed |
| `replace(a, b)` without `with:` | 3 | No |
| Quoted map labels | 3 | No |
| A `match` that lacks a last arm for other errors | 2 | Unclear |
| `retry` as a name; `--timeout=$x`; `unique()`; `x as Int` on an `Int` | 2 each | No |
| 12 others | 12 | |

| Part | Content |
| --- | --- |
| Hypothesis | One section that lists these refusals raises correct first programs. A guide a third shorter, with the same section, does as well for fewer tokens |
| Arms | `guide`: `xsht guide` of XSH `afbca2385`. [`rules`](guide-rules/rules.md): the same with the section. [`short`](guide-rules/short.md): rewritten, with the section. `ts`: the TypeScript aid, for the size of the gap |
| Tasks | All 96 of `pre` to `pre4`, one sample per arm: 384 trials |
| Author and harness | GPT-6 Luna, medium effort, no repair, at most three programs, release `b29303014` |
| Budget | 3 dollars at list prices |

```text
83df06ac0849628ea094e4ea77492b522e93ad1cc2537084e585d18d45f8ace8  guide.md
55d7846bb67df357c2915d3fcd2851691e285bf1eb68972a9b9e96bf5d7b9ddb  rules.md
f0dcb6b0e1a82d9b64a5009b84e4408aff3d70b1e84ca7677c6fadd8597e6767  short.md
debbecd44799ac1462290ca745413903f7a2d4ef234c3c83c40674947152bd12  ts.md
```

## Decision rule

First programs and the 95% task bootstrap of `second_model.py`.

- **Adopt `rules`** if it is above `guide` with an interval above zero, and tasks solved within
  three programs do not fall by more than 5 points.
- **Adopt `short` instead** if it also meets that rule, is at most 3 points below `rules`, and
  uses at least 10% fewer tokens per solved task.
- Otherwise adopt neither.

Either one is a pull request for XSH that Joshua decides.

**This cannot show that XSH got better for fresh tasks.** The section was written from failures on
`pre`, `pre2` and `pre3`, so those 72 tasks are practice. `pre4` gave only earlier counts and is
reported apart. The verdict comes from `pre5`.

Nothing above this line changes after the first call.

## Addition before any result was read (23:40 UTC, 68 of 384 trials finished)

The run was interrupted and resumes unchanged. A review asked for the December 13 aid as an arm.
It already states most of the refusals in the table, and today's guide does not. So a fifth arm,
`old` (SHA-256 `e606005288cb5d94…`), runs on the same 96 tasks at the same time, with
today's toolchain: 96 trials more, inside the same budget.

**Question.** The [second author comparison](2026-12-25-second-model.md) changed toolchain, guide and
repair together. If `old` is above `guide` here, with an interval above zero, the lost lines explain
at least part of the drop. This arm decides nothing about adoption: some of its statements are out of
date, such as `exit 4 if bad` not parsing.

## Results

All 480 trials finished and none was run again. Cost: 1.25 dollars.

| Arm | First program correct | First program passes the checker | Solved within three | Programs written | Tokens per solved task |
| --- | --- | --- | --- | --- | --- |
| `guide` | 45 of 96 | 52 | 84 | 152 | 15,253 |
| `rules` | 53 | 63 | 83 | 132 | 14,373 |
| `short` | 22 | 24 | 86 | 184 | 15,905 |
| `old` | 66 | 74 | 86 | 123 | 11,645 |
| `ts` | 84 | 89 | 92 | 104 | 3,972 |

Differences in correct first programs, in points, with 95% intervals:

| Comparison | Difference |
| --- | --- |
| `rules` − `guide` | +8.3 (−3.1 to +20.8) |
| `short` − `guide` | −24.0 (−35.4 to −11.5) |
| `old` − `guide` | +21.9 (+9.4 to +34.4) |
| `rules` − `old` | −13.5 (−26.0 to −1.0) |

On `pre4` alone (24 tasks): `guide` 13, `rules` 13, `short` 6, `old` 17, `ts` 20.

**By the rule neither `rules` nor `short` is adopted.** The interval of `rules` includes zero.

- **One missing line decided `short`.** It never said that XSH writes `and` and `or`. Of its 74 first
  programs that failed, 61 used `&&` or `||`. This says nothing about whether a shorter guide works.
- **The December 13 aid is the best XSH text so far**, on today's toolchain. So the guide explains at
  least part of Luna's drop from 47 to 37 of 72 in the second author comparison.
- **Correction.** The addition above speaks of "lost lines". `xsht guide` never had them. They were only
  in the harness, in `bench/codemode/contexts/luna-7.md`, and were not carried over.

**Limits.** One sample per task, on tasks that earlier work has seen. The December aid was itself
tuned on some of them, and it was picked here after its result was known.

## Second round: design, written before its first run

| Part | Content |
| --- | --- |
| Hypothesis | The December aid, corrected for today's language and completed with what programs still got wrong, beats today's guide. A guide with the same facts at about three quarters of the length does as well for fewer tokens |
| Arms | `guide` and `old` as before, sampled again. [`full`](guide-rules/full.md): [the December aid](guide-rules/december-13.md) corrected. [`compact`](guide-rules/compact.md): `short` with the missing facts |
| Tasks, author, harness | As above: 96 tasks, 384 trials, no repair, at most three programs, release `b29303014` |
| Budget | 3 dollars at list prices |

```text
83df06ac0849628ea094e4ea77492b522e93ad1cc2537084e585d18d45f8ace8  guide.md
e606005288cb5d9412b3081b9aaf25b111ab2de186e479d609f071a8c7ebbc85  old.md
cbc68d4357fa822abd5c12ff57b44fbd1f40e2881312c2437d5444ef14d14659  full.md
d1b80198715aa0c0500252255a24977b10f69de463b9c6bdf1bce4650a59765c  compact.md
```

The statements that changed were tested against that release: 19 snippets that must run, 46 that must be
refused, and both worked examples with their printed output. That found one gap in all earlier texts. None
says how to return a declared error: `return Err(FetchError.Busy("message"))`, because `fail` takes only text.

**Decision rule.** The same measures and bootstrap, on this round's samples only.

- **Propose `full`** if it is above `guide` with an interval above zero, and tasks solved within three
  programs do not fall by more than 5 points.
- **Propose `compact` instead** if it also meets that rule, is at most 3 points below `full`, and uses at
  least 10% fewer tokens per solved task.
- Otherwise propose neither.

To propose is to open a pull request for XSH that Joshua decides. It lists what today's guide says and
the new text leaves out. The first round's limits hold here too, and more strongly: both new texts were
written from failures on all 96 tasks. Only `pre5` can show a gain on fresh tasks.

Nothing above this line changes after this round's first call.
