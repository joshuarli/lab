# Would libraries designed around blocks be better?

Design, written on 2026-12-24 before any rewrite. Results go below it.

XSH [rejected trailing blocks](https://github.com/laputa-systems/xsh/blob/master/docs/rfc/trailing-blocks.md)
for cleanup, transactions and polling. It left open libraries whose public API
is a description made of nested blocks, as in Kotlin and
[Blood](https://github.com/anomalyco/blood). This study asks about those.

| Part | Content |
| --- | --- |
| Hypothesis | A block API lets the caller of a description library say the same thing with fewer names and less repetition, and prevents mistakes a list of records allows. |
| Disproof | The best API in today's XSH says it as shortly and catches the same mistakes. |
| Inputs | Two description libraries with real callers. Buildlib `task_runner`, called by Stuff's `fleet/tasks.xsh`. Laputa `xinfra`, called by `examples/alpine-web/deploy.xsh`. Both at their default branches on 2026-12-24. |
| Method | Write each caller three ways: as it is, with the best library API today's XSH allows, and with blocks. The first two must pass the checker of release `4d1ff90c`. Count the description only. |
| Must hold | Descriptions stay data that can be listed, compared and tested without running. Results stay explicit. Effects stay tracked. |
| Budget | Paper only. No author calls, no prototype. |

Decision rule: propose a prototype to Joshua only if blocks remove at least a
quarter of the tokens of **both** descriptions against the best of today, or
prevent a mistake that today's best form cannot. Otherwise reject blocks for
description libraries and say which library changes give the gain instead.

## Result

Outcome: **reject** blocks for description libraries. Measured on 2026-12-24
at Stuff `556c7e38bbc4`, Buildlib `54f678f42385` and Laputa `5088ddef5335`.

| Description | Today | Best of today | With blocks | Blocks against the best |
| --- | --- | --- | --- | --- |
| Stuff's lint tasks: 5 steps, 4 tasks | 334 | 247 | 231 | -6% |
| Laputa's Alpine web host: 8 resources | 254 | 223 | 215 | -4% |

The numbers are tokens: a string, a name, a number or one punctuation mark.
Both fall far short of a quarter. The first two columns were checked and run
with release `4d1ff90c` in an offline container, where each pair built equal
values. The block forms cannot run, so they are only written.

A better library gives most of the gain, with no new syntax:

```text
today   task_runner.Step(name: "ts-lint-run", needs: ["ts-install"], resources: ["worker-dependencies"], effects: [.Write], action: .Argv(["pnpm", …]))
best    task_runner.command("ts-lint-run", ["pnpm", …], needs: ["ts-install"], resources: ["worker-dependencies"])
block   c.command("ts-lint-run", ["pnpm", …], needs: ["ts-install"], resources: ["worker-dependencies"])
```

- **Buildlib:** a `command` constructor whose `needs`, `resources` and
  `network` have defaults takes 26% off Stuff's description.
- **xinfra:** a `declare.all([...])` that checks the whole list once, so that
  each line loses its `?`, and an identifier passed by position take off 12%.
  Two text arguments passed by position can be swapped unnoticed. XSH forbids
  that in record constructors, so keep the names where that could happen.

### Mistakes

Nesting does prevent one mistake: a file declared inside a directory cannot
forget that it needs the directory. The library can catch the same mistake
today, because the paths are plain data that `graph.order` already receives.
It does not do so yet.

Nesting cannot say the rest. In Stuff, the `clippy` step belongs to two tasks.
In xinfra, the configuration file needs both a package and a directory. Both
still need names, so a reader would have to know two ways to say "needs".

### What blocks would cost

- A block that adds to its parent needs a value that changes behind the
  caller's back. XSH values do not change, and `collect { yield … }` already
  builds a list with conditions and loops.
- `return` and `?` inside the block could leave the block or the function
  around it. The reader cannot tell which from the call.
- XSH once had a builder block, `process.command { ... }`, and removed it.

Blood gains most from blocks in user interface trees, where children have no
names and belong to one parent. The four repositories have no such library.

Reopen this if the fleet gets a description library whose items form a real
tree without names, or if two libraries need `collect` in most calls.
