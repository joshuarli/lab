# Structured diagnostics: text or JSON for repairs

**Outcome: reject.** Agents keep reading the checker's text. JSON stays for
tools that apply edits. The study stopped at step 1, on saved runs, with no
model calls.

## Question

Would an agent repair a rejected program more often, or with fewer tokens, if
it read `xsht check --format json` in place of the text?

A different format can only help where the text was read and did not lead to a
fix. So the first step counted those cases in the 144 trials of the
[fresh-task comparison](2026-12-23-ember-fresh.md), where Muse Ember wrote the
programs and saw the text.

## Count

| | Repairs |
| --- | --- |
| Rejected program followed by another attempt | 45 |
| Next program correct | 34 |
| Next program accepted by the checker, but wrong or failed at run time | 3 |
| Next program rejected for new reasons only | 6 |
| Next program rejected with a code it had just been shown | 2 |

One of the two repeats is `compact.indexed-build`, a compiler bug whose
message no author could act on
([XSH #1477](https://github.com/laputa-systems/xsh/pull/1477) fixes it). In the
other, `pre4-runner-drain`, the missing import that caused most of the first
errors was fixed, and the matches still lacked an `Err` arm.

So a better format could directly fix at most 1 of 45 repairs. A live
comparison could not detect that.

Tokens cannot decide it either. The median diagnostic text is 724 characters
in a repair prompt of 26,413, about 3%. JSON is 1.6 times that size, or 0.9
times without the labels, which often carry the explanation.

## What helps

- The checker's own edits, applied before the author sees anything
  (`xsht lint --fix --only exact`). That is the use of structured output that
  already pays, and it needs no reader.
- A message that says what to write next. Of the six new rejections, two are
  that same compiler bug and four are the next mistake in the program, not a
  misread message.

## Limits

These are whole programs of one file, from one capable author. The count uses
diagnostic codes, so a repeat of a different mistake under the same code still
counts as a repeat. It says nothing about long files edited in place, where
exact positions matter more.

**Reopen if** an author we would use often fails twice on the same finding, or
if agents start to edit large XSH files from diagnostics alone.

## Reproduce

For each `trial.json` of the comparison, take every attempt with status
`rejected` that has a next attempt. Compare `evaluation.diagnostic_codes` of
the two, and count the next `status`.
