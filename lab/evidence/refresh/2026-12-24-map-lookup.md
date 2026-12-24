# Map lookup study, 2026-12-24

The first study in the [queue](../../../docs/studies.md#queue). The question:
should a missing map key be an absent value and not a failed operation?

## Known before the design

Of the 234 rejected programs in the mistake corpus, 29 read a `Result` as an
optional value: about 16 store a lookup and compare it with `null` later, 11
write `?? null`, and 4 compare inline. In the `pre4` run one more program wrote
`read_text() ?? null`. Fleet code reads maps mostly with `.get(k)?` and
`.get(k) ?? value`: about 1,700 and 2,300 uses in Laputa, Buildlib, Stuff and
XSH.

## Candidates

| Name | Meaning |
| --- | --- |
| Today | `m.get(k)` is `Result[V, Error]`. A missing key is an error, and a stored `null` is `Ok(null)`. |
| A. Null fallback | `m.get(k) ?? null` is `V?` ([xsh #1367](https://github.com/laputa-systems/xsh/pull/1367)). It works on every `Result`, not only on maps. |
| B. Second method | A new method returns `V?` directly. `get` stays. |
| C. Changed `get` | `m.get(k)` returns `V?`. |

## Design

| Part | Content |
| --- | --- |
| Hypothesis | Agents and fleet authors want "the value, or nothing" from a lookup. A direct spelling removes the 29 mistakes or makes their repair one step, and shortens real fleet code. |
| Disproof | The spelling confuses a missing key with a stored `null`, or fleet code has fewer than 10 places in two repositories that would use it. |
| Inputs | XSH `90ebbba3ca09397557457bf603906f62dbda971f` for today; #1367 at `65c2717fd` for A; B and C on paper only. The 234-program corpus. Fleet sources at stuff `de8ff6b74`, buildlib `9d03e6797`, laputa `b7311cbed`, usr `e2b521af7`, xsh `90ebbba3c`. |
| Must hold | A missing key and a stored `null` stay distinguishable, or the ambiguous form is refused. No accepted program changes meaning. No error disappears without the author writing it. |
| Budget | No model calls. One evening of machine time. |

### Steps

1. Run each case on today's release: missing key, stored `null`, a value type
   that is already optional, and an `Any` value.
2. Count the fleet places that today turn a failed lookup into `null` or an
   empty case by hand, and rewrite a sample under A and B.
3. Count the callers that C would break.
4. Compare how A and B treat the 29 corpus programs.

### Decision rule

- **Reject C** if it breaks more than 100 callers or confuses a stored `null`.
- **Adopt A or B** if it meets every "must hold" line and at least 10 fleet
  places in two repositories get shorter. If both do, take the one that adds
  less to the language: no new name beats a new name.
- **Defer** if the meaning is sound but fewer than 10 places would use it.
- **Reject** if a "must hold" line fails and no refusal repairs it.
- If the paper settles it, make no model calls.

"Adopt" is a recommendation. Joshua decides what merges.
