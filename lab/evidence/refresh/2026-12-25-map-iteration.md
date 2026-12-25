# Map iteration study, 2026-12-25

The first study in the [queue](../../../docs/studies.md#queue). The question:
why do authors get loops over a map wrong, and should XSH, a diagnostic or the
guide change?

## Known before the design

[E3](../../../docs/roadmap.md#agent-first-xsh) counts map iteration as the
cause of 13 of Ember's 122 corpus programs and does not name them. The guide in
`xsht` `5490e600` teaches `for {key, value} in m`, in key order, in one line
near the end of a paragraph on pipelines. No program had been read or checked
for this study when this design was committed.

## Design

| Part | Content |
| --- | --- |
| Hypothesis | Most of the programs write another language's form, such as `for k, v in m`, `m.items()` or `for k in m`. Today's checker names the XSH form at the error, so no language change is needed. |
| Disproof | At least 4 of the programs have an error on the loop whose message does not name a working form, or a program loops over a map in a form that is accepted and gives the wrong result. |
| Inputs | The corpus at lab `e3a8990b`: Ember's submitted programs with their modules. The installed checker `5490e600` and release `ba7e3f2c`. |
| Must hold | An item keeps one meaning: no form may silently give keys where the author expected pairs. No accepted program changes meaning. |
| Budget | No model calls. Two hours of machine time. Programs are checked, never run. |

### Steps

1. Check every submitted Ember program with both checkers. Keep the messages.
2. Find every program whose source loops over a map or reads its keys, values
   or pairs. Mark one as a map iteration failure when a reported error is on
   that loop or on a name the loop binds. Read each one by hand.
3. Group the failures by the form written.
4. For each, record whether the message or its help names a form that works.
5. Replace only the loop with the named form and check again.
6. Look up whether the author's guide had the `{key, value}` line.

### Decision rule

- **Change nothing** if fewer than 4 programs have a loop error whose message
  does not name a working form.
- **Change the diagnostic** if at least 4 do and they share a form with one
  possible meaning. Prefer this to guide text.
- **Change the guide** only if the message is already right, at least 4
  programs still fail on the loop, and their guide lacked the line.
- **Study new syntax** only if one form has a single meaning, at least 6
  programs wrote it, and it cannot be confused with a loop over keys.
- If the count is far from 13, publish the difference and use the new count.

## Result, 2026-12-25

**Outcome: reject a change to the language, the message and the guide.** The
hypothesis was wrong about the form. Nobody wrote `for k, v in m` or
`m.items()`. The authors wrote XSH's braces and put their own names in them.

### The programs

Both checkers gave the same errors on all 122 programs: 26 accepted, 96
refused. 13 programs have an error on a map loop, which confirms E3's count.
Every one is `check.destructure-field`.

| Written | Programs |
| --- | --- |
| Two names of their own, `for {name, account} in m` | `pre-dir-mirror-1`, `pre-feature-flags-1`, `pre-feature-flags-2`, `pre-user-sync-1`, `pre-user-sync-2`, `pre2-hosts-merge-1`, `pre2-tag-sync-1`, `pre3-email-bounce-1`, `pre3-ticket-dedupe-3`, `pre3-tsv-pivot-1`, `pre3-tsv-pivot-2` |
| `key` and one name of their own, `for {key, items} in m` | `pre-template-render-7`, `pre3-ticket-dedupe-1`, and one loop of `pre3-tsv-pivot-1` |

Two more, `pre-feature-flags-3` and `pre-template-render-6`, wrote the same
loops, but a parse error hides them. The cause is one fact: an item is a record
whose fields are always `key` and `value`, and braces select fields by name.
Other loops in the corpus use `{key, value}` or `{key: k, value: v}` correctly.

### The message

All 13 messages name the form to write, for example
`key: name, value: account`, and note that the fields are `key` and `value`.
XSH `511404199` added that on 2026-12-22. Writing exactly that form removed
every loop error. Six programs then pass the checker, and the other seven
still have errors elsewhere. None was run, so passing is not a claim that they
are right.

### The rule

| Option | Decision |
| --- | --- |
| Diagnostic | No change. 0 of 13 messages lack a working form, and the limit was 4. |
| Guide | No change. The guide already had `for {key, value} in m` in `57ee69f9` and has it now. It does not say that the names are fixed. |
| Syntax | No study. At least 6 programs wrote one form, but it does not have a single meaning. In `{a, b}` braces select fields by name, so reading them by position for maps alone would give braces two meanings. |

### Found, and not decided here

The message carries no machine repair, so `xsht lint --fix --only exact` leaves
all 13 as they are. A repair would let the author loop fix them without a
second call. The design did not register that option, so this study does not
recommend it. It needs its own check first: the repair assumes that the first
name is the key, and the exact list leaves out repairs that choose for the
author. A swapped pair of the same type would pass the checker.

### Limits

- One author, and its first programs only.
- The corpus shows what the author wrote, not whether today's message leads it
  to a correct second program.

### Reopen when

Authors who saw today's message still get the loop wrong, or the repair is
proposed for the exact list.
