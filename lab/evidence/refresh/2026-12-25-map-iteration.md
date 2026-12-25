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
