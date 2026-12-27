# LAB-17: mechanism subtraction — first paper screen

Registered 2026-12-27 UTC **before** source inventory or corpus replay. Study: [LAB-17](../../../docs/research/LAB-17-language-subtraction.md).

| Role | Exact source revision |
| --- | --- |
| Lab, including exposed mistakes and published studies | `6287950d6b94ee05ef481804befccd6989f0022d` |
| XSH current master | `f23d8dd335403a39f7f0ddcffd64080f2a46a124` |
| Laputa | `5693b592aa3eaf103e752047f32b6e991b625616` |
| usr | `0b76e9fdc450376f1f9c1d41ab8eb5242b417c55` |
| XLD | `3c24a3806746e683fd7143967e9364ff6dd4b2e8` |
| XTS | `296bb3346211fa91a6b28aeca644ea636430ac5c` |
| XSQLite | `f50f29c5291853b6676bd9bda186119c62f99087` |
| XGit | `fe8826f68b356047a0a1147a552d5c02cc2f2edf` |

**Hypothesis:** at least one independently removable language mechanism has a complete equivalent in existing XSH and removes a guide instruction without making known mistakes easier to write. **Disproof:** no complete removal, redundant guide wording only, change in legitimate observable semantics, new undetected wrong outputs, or unbounded migration.

**Method, frozen:** inspect current guide and spec, enumerate candidates in order (syntax duplication, special binding/destructuring, implicit type conversion, API protocol redundancy, runtime special cases). First screen no more than six independent candidates, excluding LAB-13 failure sets and ownership/representation mechanisms. For each record exact definition, equivalent existing construct, grammar/checker/runtime scope, guide instruction and byte/word count that disappears, all verified uses in pinned six fleet repos (include test/executable path distinction), and rejected migration cases. Prefer deterministic spelling/AST inventory over prose estimates; manually validate false-positive hits. Read only the exposed 450 mistake corpus in `lab/mistakes`. Compare submitted vs accepted paired programs by author and exact feature/diagnostic. Freeze candidate set and exact guide/corpus content digests in an appended pre-run inventory before replay. Use existing `lab/mistakes/replay.xsh` for checker-only replay with the exact available released toolchain, not an unbuilt master masquerading as executable. Record exact binary digest and any source/release difference. No generated-code execution on host and no offline judge claim absent approved container. Record all unavailable data.

**Budget:** zero model calls, zero paid routes, no sealed exam, no xinfer, no production edits. 60 minutes initial local paper and checker work; if bottleneck, record progress and stop at first decisive disproof, not invented results.

**Rule:** refine towards prototype only for a complete removed mechanism with a mechanically specified migration preserving results, evaluation order, effects, errors and cleanup for all observed valid callers, at least one removed guide instruction, and no known silent wrong output. Otherwise reject/defer with evidence or inconclusive if missing pins/toolchain/coverage. No statement that agents improve until Luna evaluation.

The task permits prototypes in a separate subsequent study, not in this paper screen. Every candidate measured alone, no production consumer.

## Results

Pending.
