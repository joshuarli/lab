# Could one `$` interpolation replace `f` and `fp`?

Design, written on 2026-12-24 before any count except the one in the first
table row. Results go below it.

XSH writes inserted values two ways: `${expr}` and `$name` in command words,
and `{expr}` in `f"..."` and `fp"..."`. Plain strings insert nothing.
[Blood](https://github.com/anomalyco/blood) uses `"$name"` and `"${expr}"` in
every ordinary string and `r"..."` for raw text. The question is whether XSH
should do the same, with `p"..."` for paths, and drop both prefixes.

| Part | Content |
| --- | --- |
| Known first | A text search of Stuff, Buildlib, Laputa and usr finds about 23,800 `f"` and 17,000 `fp"`. |
| Hypothesis | One form is easier to learn and read, and the change can be made by a tool with no string changing meaning unseen. |
| Disproof | Existing strings would change meaning without an error, or the one form still means different things in different places. |
| Inputs | Every `.xsh` file in the four repositories at their default branches on 2026-12-24, the 409 programs of the [mistake corpus](../../mistakes/README.md), and the XSH specification. |
| Method | Read every string with a small lexer. Count what the change would touch, and what would change silently. Rewrite real strings by hand. |
| Must hold | A literal has one type that the reader can see. Path bytes survive. Checked relative paths stay checked. Command words keep one word per value. |
| Budget | Paper only. No author calls, no prototype. |

The change is judged on four things, in this order: strings that would change
silently, whether the rule is the same everywhere, what authors get wrong
today, and the cost to migrate and to simplify the compiler. Shorter code alone
does not count.

Decision rule: propose a prototype to Joshua if no string changes silently after
the migration tool runs, the rule is the same everywhere, and it removes a
mistake authors make today. If only the last fails, defer. Otherwise reject.

## Result

Outcome: **reject**. The rule could not be the same everywhere. Measured on
2026-12-24 at Stuff `556c7e38bbc4`, Buildlib `54f678f42385`, Laputa
`5088ddef5335` and usr `9ef85b617aee`: 2,056 files.

| Question | Answer |
| --- | --- |
| Would strings change silently? | Not after a tool runs. 323 plain strings and 34 `f` strings contain `$name` or `${`, and a tool can escape each one. |
| Is the rule the same everywhere? | **No**, see below. |
| What do authors get wrong today? | Little. Of 409 failed programs, 4 wrote `$name` where it is not allowed, 4 inserted into a `p"..."`, and 4 wrote `${` inside an `f` string. |
| What would it cost? | 23,265 `f` and 16,705 `fp` strings rewritten, with 53,513 inserted values. |

### Why the rule differs

- **Paths.** A path inserted into a command word keeps its exact bytes. The same
  path inserted into ordinary text becomes display text, which can lose bytes.
  Both would be written `$path`.
- **Plain text used as a path.** `"etc/hosts"` may be used where a path is
  expected, because every byte is one the author wrote. That stops being true
  once a string can insert a value. Adding `$name` to a string would then
  change what it may be used for, with no mark at its start.
- **Other literals.** `r`, `rx`, `b`, `g` and `e` strings would still insert
  nothing. 828 of 1,676 `rx` strings contain `$` as "end of line".

### Real strings by hand

| Today | With `$` | |
| --- | --- | --- |
| `fp"{dir}/empty"` | `p"$dir/empty"` | One character shorter |
| `f"groups={{{object}}}"` | `"groups={$object}"` | Clearly better |
| `f"release-{index:02}"` | `"release-${index:02}"` | No shorter |
| `"apk info -e $p \|\| echo absent-$p"` | `r"apk info -e $p \|\| echo absent-$p"` | Shell text now needs a prefix, or it inserts XSH values |

Text with many braces reads better with `$`, and 268 `f` strings escape a brace.
Embedded shell reads worse. Most of the 357 strings with `$name` are shell,
Dockerfiles or GraphQL, and up to 243 of them name something that is also bound
in the same file. A new string of that kind, written without the prefix, could
insert the wrong value with no error.

Not measured: how well an author writes either form. That needs a live
comparison, and the rule above already fails without it.

Reopen this if failed programs often confuse the two forms, or for the smaller
question of dropping `fp` alone, by letting an `f"..."` become a path where a
path is expected. That idea is untested and must first show that path bytes
survive.
