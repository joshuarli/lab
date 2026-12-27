# Retained-memory screen: common literal loop consolidation — HOLD

The sole preregistered treatment changed only Lab's common `pipeline.xsh`
ordinary list/wide-list literal branch, consolidating the repeated typed-item
loop while preserving its intended contextual type and branch-specific bounds,
refusal reasons and lowering instructions. Static review does not establish
semantic parity. The exact incumbent is the Stage3 compiler merged at
[1cca4cba](https://github.com/joshuarli/lab/commit/1cca4cbac9b85f1cc41cf607bbba00cf19aa78cc);
the measured cliff was previously documented in [#232](https://github.com/joshuarli/lab/pull/232).
The checked current Lab parent at candidate freeze was
714c1c5d89a040ab0f7c7dc7e7005558d1340f8f, with those source identities unchanged.
The treatment is retained as experimental evidence only; not adopted.

## Actual result

Pinned XSH release 4201fdd5ccafb958839a81aa25558a671ed31d9c. The four
actual checker invocations (A/C pipeline and measure) exited 0, empty
stdout. Four actual pinned `frontend-stats --json measure.xsh` invocations
in A1/C1/C2/A2 order also exited 0, with one root/file each, zero diagnostics,
152 checked/constructed/lowered functions and no lowering blocker. These
are host-frontend diagnostics, **not execution of the research programs**.
The controller's first material assertion failed on line 111:
`counts['ast_expr_count']['B1']==counts['ast_expr_count']['B2']<=17663`.
Controller exit 1. Both treatment receipts use B1/B2 labels for C.
No Gate3 semantic corpus or Gate4 whole/runtime economics were run.

| Metric | A1/A2 | C1/C2 | Observed difference |
|---|---:|---:|---:|
| AST expression count | 17673 | 17667 | −6; target ≤17663 missed by 4 |
| AST expr-tag capacity bytes | 35328 | 35328 | 0 |
| AST expr-data capacity bytes | 282624 | 282624 | 0 |
| AST expr-span capacity bytes | 282624 | 282624 | 0 |
| AST retained bytes | 1431856 | 1431856 | 0 |
| Semantic retained bytes | 9791907 | 9771523 | −20384 |
| Lowered retained bytes | 2543594 | 2314032 | −229562 (9.03%) |
| After-drop retained bytes | 5381063 | 5151188 | −229875 (4.27%) |
| After-drop peak tracked bytes | 11747780 | 11517793 | −229987 |
| Lower-stage peak tracked bytes | 27449318 | 27445269 | −4049 |

All 68 reported AST table retained-byte capacities are unchanged across
all four runs. The candidate remained 3 expressions above the prior
17,664-entry cliff. The lowered and after-drop differences are repeatable
descriptive secondary observations, not the preregistered gate and not an
ownership, allocation-site cause, or product improvement claim. These
quantities overlap and must not be summed. Diagnostic tracking gaps and
extra probe before evaluator remain as in #232.

Process max RSS KiB A1/C1/C2/A2: 64728/64796/64984/64728, slight increase,
no reduction. CPU seconds .186607/.318068/.200526/.177474 and wall ns
188296304/319421328/201629713/179703080; timing repeatability HOLD (not
qualified). Host steal remained below 5%. No end-to-end timing, semantic
equivalence, native, production RSS or performance claim. Retain incumbent,
no retuning or threshold relaxation.

## Evidence

`source.tar.gz` contains both frozen 16-file source trees (only
pipeline differs), original public source identities, candidate patch,
tool identity and exact prereg/controller and manifests. No runtime binary
included. `receipts.tar.gz` contains 25 raw files plus their original hash
manifest. Eight JSON path receipts alone are normalized as documented in
`NORMALIZATION.json`; all stdout/stderr, full diagnostic summary and hash
manifest bytes are unchanged. The original controller assertion and exit
are recorded above from its terminal result. Use `python3 verify.py` for
portable metadata-only verification. It does not run XSH or the controller.
