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

### Frozen candidate inventory (before fleet/corpus inventory and replay)

Source inspection identifies six independent screens, not six proposed deletions:

1. Postfix guards (`when`, `unless`, contextual postfix `if`): use existing prefix `if` and `if cond {} else { ... }` expansions, preserving Status's control truth rather than negating it.
2. Record-literal puns (`{name, size}`): explicit field initializers; distinguish literal from destructuring.
3. Map-specific direct iteration/destructuring: test whether a snapshot plus ordered keys/get can cover identical semantics without a special pair record protocol; count Map callsites separately from records.
4. Argument splice bare `@name` and one-token expression restrictions: retain already documented `@(expr)` only; assess whether rules truly disappear rather than simply making code longer.
5. Formatted Path literal `fp"..."`: compare existing typed Path assembly rather than text conversion; reject loss of non-UTF-8 native path fragments.
6. `run.status` vs existing process command plans/run: compare the exact status/error/argv/stream behavior, not just successful exits.

The guide source is `docs/agent-context.md` SHA-256 `e3539b2e7662167e71f37ba92b4a57a6c49a0a199eedc3809a258c4336f3d061` at pinned XSH master. Actual checker is published release `4201fdd5ccafb958839a81aa25558a671ed31d9c` (not exact master), `xsht` digest `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`, `xsh` digest `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`, emitted guide digest `70f182d55842f1d64ee99f3ccd3e9c08aea1dac644d16d9e80f43e8999fc2826`. Exposed mistake cases digest `5085e00f8ba4695549cd76147ccc6f1409b1d0976e8410a0e635c509bd07e7b8`; sorted corpus manifest (all submitted/accepted programs and imported module text): `9a760fe84fc953a2f78a4996ec6f522faef70fecc56b3b1dd1b4f82517dd71a0`; replay script `4206b178fc8c342a3a8fbe99c29ff91c53d3cbf544072cc4dc3c44674349d6cd`; prior replay `66a696436362ff922cbdda9b76c5b1912e864445280a2b2710bbc1c970c0c8dc`. No corpus/fleet evaluation before this freeze. Candidate-review hypotheses were chosen from current XSH guide/spec, not corpus outcomes.

## Results

### Published-checker baseline

`xsh lab/mistakes/replay.xsh XSHT replay4201.jsonl --against lab/mistakes/release-ba7e3f2c.jsonl --jobs 2` completed exit 0 using exactly the published binaries/digests above. All 450 accepted controls passed checker admission; the 450 submitted-case output is byte-identical to the prior replay, SHA-256 `66a696436362ff922cbdda9b76c5b1912e864445280a2b2710bbc1c970c0c8dc`; no changed cases printed. Actual author-group counts (submitted accepted / accepted after exact repair / bare first error): Ember 26/17/7 of 122; Glimmer 19/20/8 of 112; Neutrino 11/0/87 of 175; Luna 2/8/4 of 38; Sol 0/0/2 of 3. These are checker outcomes, not judge or author-success claims. No generated code executed.

Paper inventory of six frozen candidates pending.
