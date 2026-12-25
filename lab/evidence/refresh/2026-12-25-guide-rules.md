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
