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

## Result, 2026-12-24

**Outcome: adopt A, reject B and C.** The paper settled it, so no model was
called. #1367 is what to merge, once its remaining checks below are done.

### 1. Today's meaning

| Case | Today |
| --- | --- |
| Missing key | `m.get(k)` is an error |
| Stored `null` | `m.get(k)` is `Ok(null)`, so `get` tells the two apart |
| `m.get(k) ?? null` with a plain value type | Refused |
| `m.get(k) ?? null` where the value type is optional or `Any` | Accepted. A missing key and a stored `null` both give `null` |
| `T??` | Does not parse. An optional has one layer |

So `?? null` is refused only where it would be clear, and accepted where it is
ambiguous. A leaves the accepted cases as they are and allows the clear one. It
adds no ambiguity, but it does not remove the existing one either.

### 2. Fleet places

Fleet code already writes A by hand. A search found 228 matches that say "the
value, or `null` if this failed" with `if let Ok(x) = E { x } else { null }` or
the same `match`. Only 54 of them read with `.get`. The others wrap
`require`, `read_text`, `parse_int`, `fs.stat` and more. Another 12 places
write `if k in m { m.get(k)? } else { null }`.

A script rewrote the 226 places outside XSH's `tests/` to `E ?? null`. The
#1367 checker then compared each repository with its original.

| Repository | Rewritten | Lines saved | In files that check cleanly alone | Newly refused |
| --- | ---: | ---: | ---: | ---: |
| usr | 71 | 204 | 55 | 0 |
| XSH, without `tests/` | 80 | 140 | 80 | 2 |
| Stuff | 69 | 16 | 69 | 1 |
| Laputa | 5 | 11 | 4 | 0 |
| Buildlib | 1 | 3 | 1 | 0 |

One Stuff place was an `else if let` that the script broke, so it was put back.
That leaves 208 tested places, of which 205 pass. The three that are refused:

- `core/ls.xsh`, `ind_get`: the receiver has an inferred type. #1367 already
  names this limit.
- `core/smartctl.xsh`, `nvme_namespace`: the payload is `UInt` and the function
  returns `Int?`. The long form widens the value, and `UInt?` does not widen to
  `Int?`.
- Stuff `repomod/which.xsh`: the same for a plain record and a named one.

The other 17 rewritten places are in files that already have errors outside
their own build, so they prove nothing. Nothing was run, only checked.

### 3. Callers that C would break

`.get(…)?` appears 2,879 times in the five repositories, and `?` refuses an
optional value, so C breaks it. Some of those are not map lookups, but the limit
was 100. The 2,616 uses of `.get(…) ??` would keep working. C would also make
`get` lose the difference between a missing key and a stored `null`,
because an optional has one layer. That fails a "must hold" line. **Rejected.**

### 4. The 29 corpus programs

A accepts 4 more programs of the corpus as written, and a fifth after an exact
repair. That is with #1367 merged onto XSH `90ebbba3c` (`ca4d1d27b`), against
`90ebbba3c` alone. Eleven of the 29 wrote `?? null` without
being told that it exists. The rest compare a stored `Result` with `null`; they
stay refused, and the message names the repair. B would accept none of the 29 as
written, because nobody wrote its name.

B is sound, but it is a new name, it would cover 66 of the 240 places, and
authors do not reach for it. **Rejected** in favour of A.

### Limits

- The search finds two shapes. Other spellings of the same idea are not
  counted.
- A drops the reason of every failure, not only of a missing key.
  `p.read_text() ?? null` treats "permission denied" as absent. The author
  writes that `null`, and the 174 places that are not lookups do the same
  today.
- Accepting a program is not the same as the program being right, so step 5
  judges the new ones. They are only five.

### 5. Are the newly accepted programs right?

Yes, all five. Code Mode's offline judge ran each one with a Linux build of
`ca4d1d27b`, with the known-good version of the same program as a control. The
five programs and the five controls were all judged correct. The release
`f0c706485` refuses all five programs and accepts all five controls.

| Program | Uses `?? null` on |
| --- | --- |
| `ember-pre2-process-batch-1` | an exit code |
| `glimmer-pre2-csv-join-3` | a map lookup |
| `glimmer-pre2-log-split-3` | `read_text` |
| `glimmer-pre3-path-dedupe-3` | `resolve` |
| `glimmer-pre2-log-split-2`, after exact repair | `read_text` |

### Before #1367 merges

1. Pass CI with master merged in.
2. Joshua's decision, because it changes the language contract.

The conclusion is in XSH as `docs/rfc/map-lookup.md`, on the #1367 branch.

Reopen the question if optionals gain a second layer, or if programs that use
`?? null` are found hiding failures that mattered.
