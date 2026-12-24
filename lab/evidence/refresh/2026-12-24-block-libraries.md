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
