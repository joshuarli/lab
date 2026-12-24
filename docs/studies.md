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

| Study | Question and first step |
| --- | --- |
| Map lookup | Should a missing key be an absent value and not a failed operation? Compare today's `get`, a lookup that returns an optional value, and an explicit fallback. Before any model call, settle missing keys, stored `null`, nested optionals and existing callers. |
| Structured diagnostics | Do agents repair faster from the checker's JSON than from its text? The JSON is 1.6 times the size of the text over 195 rejected corpus programs, and 0.9 times without the labels, which often hold the explanation. Screen on exposed tasks. |
| Durable workflows | Does an explicit journal of finished steps, written as an ordinary XSH library with no language change, remove real machinery from workflows that get interrupted? Start on paper: rewrite two or three workflows that really are interrupted, and compare them with today's receipts and safe reruns. Cover crashes as well as clean restarts, outside actions whose outcome is unknown, and a program that changed before it resumed. Reject it if it removes no real machinery, as effect handlers failed to in XSH-530. |
| Strings and bytes | Can taking one character or one part of a text be natural without an unclear Unicode meaning? Indexing a string is 10 of the mistakes in the 234-program corpus. Start on paper with those ten and the fleet's own string code. |

Build a shared driver once two studies have needed the same manual steps. Build
a store of candidate toolchains once building them is what slows a study down.
