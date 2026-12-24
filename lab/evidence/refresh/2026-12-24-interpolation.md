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
