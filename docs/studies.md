# Language and API studies

How the lab decides whether XSH should gain, change or refuse something. The
[charter](roadmap.md#charter) sets the scope. A study answers a question. It
does not have to end in a change, and a well-supported "no" is a good result.

## Limits

- A prototype branch never merges without Joshua's decision. XSH's feature
  freeze limits what ships, not what is studied.
- Every study ends with a recorded result, including a rejection.

## Order of work

Stop at the first step that settles the question.

1. **On paper.** Write the exact meaning, then rewrite real fleet programs with
   it. Compare them with the best XSH available today, not with old code.
2. **Replay.** Run the [mistake corpus](../lab/mistakes/README.md) and the
   focused XSH tests. This finds regressions and does not prove a gain.
3. **Small live screen.** Use tasks that are already exposed. A screen can drop
   a weak idea or show a large effect. It cannot confirm a small one: 17
   against 24 correct first programs of 48 gave p = 0.17.
4. **Comparison on fresh tasks.** Only for a change someone would ship. Fresh
   tasks can be used once, so register the design first.

## The page

Write one page before the first run, in `lab/evidence/refresh/`. The
[`pre4` design](../lab/evidence/refresh/2026-12-23-ember-fresh.md) is an
example.

| Part | Content |
| --- | --- |
| Hypothesis | What should improve, for whom, and by how much |
| Disproof | The result that would show it is wrong |
| Inputs | Exact revisions and digests of the toolchains, guides, tasks and harness |
| Must hold | Meaning, checks and callers that may not get worse |
| Budget | The most author calls, machine time and attempts |
| Decision rule | What each possible result leads to, fixed before the run |

Add the result below the design, and never edit the design after the first
run. End with one outcome: **adopt**, **refine**, **defer**, **reject** or
**inconclusive**. Give the reasons and what would reopen the question.

A conclusion about the language or the standard library goes in XSH's
`docs/rfc/`, with its status, so that the next person who has the idea finds
it there. The lab keeps the page and the measurements, and links to it.

## Queue

A new study needs a question that a mistake count, a fleet program, a review or a
[breakthrough research](roadmap.md#breakthrough-research) lane raised. The two below start on paper, and both wait until the new guide is settled:
a missing line there can look like a difficult language.

1. **Naming a caught error.** Six of Luna's seven programs stopped by
   `check.match-value-exhaustive` list all eight variants of the service's error
   and lack the `else` that an `Error` of any family needs
   ([count](../lab/evidence/refresh/2026-12-25-second-model.md#first-errors-that-remain)).
   Six Ember programs confuse the same two things. Should the type say which
   family a call can fail with, or should the message show the `else` to write? As a
   statement such a `match` passes the checker without a last arm, and the script stops
   when another error arrives.
2. **Should `not x` be accepted?** Five authors write it. It has one possible
   meaning, which the [language policy](roadmap.md#language-policy) allows as a
   second spelling. The guide line below removes most of the need.

## Finished

| Study | Outcome |
| --- | --- |
| [The new guide on fresh tasks](../lab/evidence/refresh/2026-12-26-pre5.md) | Keep the guide. On the 24 `pre5` tasks Luna's first programs were correct in 42 of 72, against 28 with the previous guide and 61 in TypeScript. The first two milestones of the moonshot are not reached. |
| [What the guide should say](../lab/evidence/refresh/2026-12-25-guide-rules.md) | Refine. Luna's first programs on 96 exposed tasks: 41 to 45 correct with today's guide, 74 and 70 with the corrected aid of December 13. The page made for XSH got 65 and missed one of its three conditions by one task. Joshua approved it: [XSH #1668](https://github.com/laputa-systems/xsh/pull/1668), merged. A guide cut by a third without `and` and `or` got 22. |
| [How to negate](../lab/evidence/refresh/2026-12-25-negation.md) | Adopt two guide lines ([XSH #1658](https://github.com/laputa-systems/xsh/pull/1658), merged). `not x` fell from 39 to 0 of Luna's 72 first programs and from 13 to 0 of Sol's 24; correct first programs rose from 15 to 32 and from 8 to 18. |
| [Map iteration](../lab/evidence/refresh/2026-12-25-map-iteration.md) | Reject. All 13 programs put their own names in `for {key, value} in m`, and the message already gives the right form. A machine repair for it is an open question. |
| [Map lookup](../lab/evidence/refresh/2026-12-24-map-lookup.md) | Adopt `m.get(k) ?? null` ([XSH #1367](https://github.com/laputa-systems/xsh/pull/1367)). Reject a second lookup method and a changed `get`. |
| [Structured diagnostics](../lab/evidence/refresh/2026-12-24-structured-diagnostics.md) | Reject. Text already led to a correct program in 34 of 45 repairs, and a new format could fix at most one more. |
| [Durable workflows](../lab/evidence/refresh/2026-12-24-durable-workflows.md) | Reject a journal library. Keys made from inputs, fresh observation and saved trials already resume, and say more than step names. Found a lost restart in xsh-infra (Laputa LAP-171). |
| [Strings](../lab/evidence/refresh/2026-12-24-strings.md) | Defer `text[i]`. The meaning is clear and no fresh program needed it. Seeking by position is slow, so fix that in XSH first. |
| [Block libraries](../lab/evidence/refresh/2026-12-24-block-libraries.md) | Reject. Against the best library XSH allows today, blocks remove 4 to 6% of two real descriptions. Defaults in Buildlib's `task_runner` remove 26%. |
| [One `$` interpolation](../lab/evidence/refresh/2026-12-24-interpolation.md) | Reject. Embedded shell could insert values unnoticed, and a plain string could no longer serve as an exact path. Its [first reasoning](../lab/evidence/refresh/2026-12-24-interpolation.md#correction-2026-12-24) was corrected. |

Build a shared driver once two studies have needed the same manual steps. Build
a store of candidate toolchains once building them is what slows a study down.
