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

## Second round: results

All 384 trials finished and none was run again. Cost: 0.97 dollars.

| Arm | First program correct | First program passes the checker | Solved within three | Programs written | Tokens per solved task |
| --- | --- | --- | --- | --- | --- |
| `guide` | 43 of 96 | 51 | 83 | 145 | 14,602 |
| `old` | 64 | 71 | 87 | 122 | 11,301 |
| `full` | 74 | 79 | 90 | 118 | 11,037 |
| `compact` | 65 | 77 | 84 | 121 | 11,078 |

| Comparison | First program | Within three |
| --- | --- | --- |
| `full` − `guide` | +32.3 (+20.8 to +43.8) | +7.3 (0.0 to +15.6) |
| `compact` − `guide` | +22.9 (+11.5 to +34.4) | +1.0 (−6.2 to +8.3) |
| `compact` − `full` | −9.4 (−19.8 to +1.0) | −6.2 (−13.5 to +1.0) |
| `old` − `guide` | +21.9 (+9.4 to +34.4) | +4.2 (−4.2 to +12.5) |
| `full` − `old` | +10.4 (−1.0 to +21.9) | +3.1 (−4.2 to +10.4) |

On `pre4` alone (24 tasks): `guide` 15, `old` 16, `full` 19, `compact` 17.

**`full` meets the rule.** `compact` also beats `guide` but is more than 3 points below `full`, so it
is not proposed. It used no fewer tokens either: the shorter text was offset by more failed programs.
`old` repeated its lead over `guide` exactly.

With `full`, 17 first programs were refused and 5 ran and failed or were wrong. No cause accounts for more than 3.

## Third round: design, written before its first run

`full` leaves out things that programs outside these tasks need: the limits of `FsRoot`, `run.status`,
`export proc` and documentation comments, `settle: true`, `json.schema` and the porting guides.
[`merged`](guide-rules/merged.md) puts them back and is the generated page an XSH pull request would ship.
It also corrects two statements of `full`: a field read unwraps a `Result` by itself, and a `proc` without
a value may `fail` without declaring one.

Arms `guide`, `full` and `merged`, otherwise as above: 288 trials, 2 dollars at most.

```text
83df06ac0849628ea094e4ea77492b522e93ad1cc2537084e585d18d45f8ace8  guide.md
cbc68d4357fa822abd5c12ff57b44fbd1f40e2881312c2437d5444ef14d14659  full.md
e3539b2e7662167e71f37ba92b4a57a6c49a0a199eedc3809a258c4336f3d061  merged.md
```

**Rule.** Propose `merged` if it is above `guide` with an interval above zero, solves no more than 5 points
fewer tasks within three programs than `guide`, and is at most 5 points below `full` on first programs.
Otherwise propose nothing and look at which restored part costs the most.

Nothing above this line changes after this round's first call.

## Third round: results

All 288 trials finished and none was run again. Cost: 0.77 dollars.

| Arm | First program correct | First program passes the checker | Solved within three | Programs written | Tokens per solved task |
| --- | --- | --- | --- | --- | --- |
| `guide` | 41 of 96 | 55 | 80 | 147 | 15,538 |
| `full` | 70 | 78 | 88 | 119 | 11,304 |
| `merged` | 65 | 75 | 83 | 122 | 13,238 |

| Comparison | First program | Within three |
| --- | --- | --- |
| `merged` − `guide` | +25.0 (+12.5 to +37.5) | +3.1 (−4.2 to +11.5) |
| `merged` − `full` | −5.2 (−17.7 to +7.3) | −5.2 (−13.5 to +3.1) |
| `full` − `guide` | +30.2 (+16.7 to +43.8) | +8.3 (+1.0 to +15.6) |

On `pre4` alone (24 tasks): `guide` 10, `full` 17, `merged` 18.

**By the rule `merged` is not proposed.** It meets the two conditions against today's guide and misses
the third: 5.2 points below `full`, where 5 were allowed. That is one task.

**The third condition was badly chosen.** With one sample of 96 tasks the interval is about 12 points to
each side, so a 5-point limit is decided mostly by chance. The run cannot tell whether `merged` is worse
than `full`. No first error of `merged` involves one of the restored parts, so the errors do not show
which part would cost most. The clear cost is length: 17% more tokens per solved task than `full`, and still
15% fewer than `guide`.

**What holds after three rounds.** Today's guide got 45, 43 and 41 of 96 first programs right. Every text
that states what the checker refuses, and says `and` and `or`, got 53 to 74. The corrected December text did
it twice, with 74 and 70. TypeScript got 84 in the first round.

**Open for Joshua.** Whether `merged` may be proposed for XSH although it missed that condition. The text is on the XSH
branch `docs/guide-rules`, without a pull request.

**Decided on December 26, 2026.** Joshua approved proposing `merged`. It is
[XSH #1668](https://github.com/laputa-systems/xsh/pull/1668), which also lists what the page leaves out.
