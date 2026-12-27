# LAB-90 result — reject source-level batched Context publication

**Disposition: stop the measured two-hunk source mechanism.** Actual release b293 and XTS da7241273b4f8fc5f8f86f0f6dad70dd20646851. Eligibility, legal controls, and all real program outputs pass; measured execution allocation does not meet the preregistered threshold. No native, timing, interruption, production, or general inferred-ownership qualification.

## Scope and corrected test

The original registered fixture rejected before execution (status 2) on an inline nested record type and two invalid shorthand expressions in record spread. It remains intact in `controls.xsh`, `run.py` and `control-receipts.json`. After explicit approval, the syntax-only amendment was committed at 3250f948007eb9b45e00db9f14b9f560ff3b39e6 before the corrected run: name the nested type, expand `scopes: scopes` and `function_scope: function_scope`. Neither candidate hunk, expected stdout, assertion, data, or metric changed. Corrected fixture SHA c6fda01b0f153426fac78b30473efbfd207cadb4e0e7e64c7b06b5d57e24a6f9; corrected driver SHA 1b06abfb9a1aae3b368099d4af6f38807897392089162297fe5fa01adce322f8. Original driver SHA 2e30074fa05d59cf528b791742602aa1986f051a2a641f3ad9735524e59685c1. Exact A/B source manifests, original git tree, and two-hunk source-only diff retained; original tracked checkout remained clean.

14 successful processes after the original rejection: 2 typed default/forced, 6 unmodified parser/forms/operators (A+B), 2 forced-frame real CLI (A+B), 4 default runtime-stats in fixed ABBA order. Every successful status 0 with empty stderr, all source manifest checks passed. Minimum sampled MemAvailable across success 3,196,292 KiB above 1.5GiB guard, no timeout. All six real Tinyspy7 runs compare exact stdout SHA 10159baf262b43a92d95db59dae1f72c645127301661e0a3ce4e38b295a97c58 and all seven generated JS SHA-256 values to independent prior LAB30 actual golden. These are pinned real source and output, not synthetic parser timing.

The corrected real typed Cursor/Context70 controls check shared saved outer and inner records, unrelated populated collection and metadata state, whole equality on true/false guards, preservation of a width-extra field through Any, and deliberate mid-update snapshot visibility. The checked late error is a **negative equivalence** witness. Both routes produced exactly:
```
error-cleanup 41:23
cleanup 41:23
error-cleanup 19:23
cleanup 19:23
context batch controls ok
```
The sequential first write is already published when a later RHS errors; atomic spread publication is not. Removing such a boundary in the general case changes observable deferred state and is not legal. In the two real candidate sites the RHS are already-evaluated independent locals, not those fallible computations. No assertion was made about asynchronous interruption/poll boundaries.

## Actual paired allocator counts (b293, private source twins, cache off)

| Arm | Execution events | Execution requested bytes | Execution peak requested | Construction events | Construction requested bytes | Construction peak requested |
|---|---:|---:|---:|---:|---:|---:|
| A0 | 652981 | 97281595 | 9442588 | 26513800 | 5245971453 | 692436833 |
| B1 | 653040 | 97311907 | 9442444 | 26350308 | 5204515654 | 690953640 |
| B2 | 653509 | 97323163 | 9442756 | 26350308 | 5204515654 | 690953640 |
| A3 | 652358 | 97266643 | 9442468 | 26513800 | 5245971453 | 692436833 |

Execution means A/B: events 652669.5/653274.5 (+0.0927%), requested bytes 97274119/97317535 (+0.0446%), request peak 9442528/9442600 (+72B). A/A and B/B within-arm spreads relative to arm means: events 0.0955%/0.0718%, bytes 0.0154%/0.0116%, peak 0.00127%/0.00330%. **Neither primary allocation metric improves; neither >=0.5% gate passes.** This is a null/rejection for the candidate, not proof of material runtime regression. Execution retained requested bytes at process accounting finish = 0 in all reports, not a retained-layout/copy census.

Separately, construction counts repeat exactly per arm: −163492 events (−0.6166%), −41455799 requested bytes (−0.7902%), −1483193 peak requested bytes (−0.2142%). This is a measured preparation difference after changing two source expressions, not evidence of inferred ownership, physical retained bytes, per-phase causal attribution, a runtime saving, or a reason to promote. No ordinary CPU/wall inference; the raw instrumented values are retained but not used as timing evidence. The source can change preparation through expression lowering/facts even with no other edits; this experiment did not instrument the responsible phase or local allocation.

## Why stop

Existing value semantics allow unique Record/RecordVec ancestor storage to survive in-place sequential updates, and detach on the first shared write. Four textual assignments do not imply four full context clones. Spread reconstruction may add publication work, and this measured source replacement is no win. We have a real counterexample barring general fusion and a small safe local shape that did not cross its economics gate. Do not substitute this source rewrite or ask for a follow-on optimization by stacking more hunks. A future internal mutation operation would be a different mechanism, only after actual physical COW/path attribution, check/poll/fault-order proof and clean implementation owner. See LAB22 and LAB34 holds; this result is not a clone-count measurement, nor proof that a future compiler mechanism cannot save work.

## Reproduction assets

All assets under `lab/lab90-context-batched-update/`. Read the original prereg and syntax-only amendment first; the drivers are intentionally staged, retain the first rejection, and expect the private workspace prerequisites and exact pinned actual XTS/runtime and earlier golden receipt. They cannot be rerun in a used output directory. The `control-receipts.json` and `real-receipts.json` envelopes embed exact UTF-8 raw file bytes and per-file SHA/length. Raw status gate SHA 8a6c281649290f786b6776872c1e4bddf50efcc5b7fc1c4f50bfc4517385a2a8; summary SHA 13795486e24b0846ccef55a00a94f0db88e62ca92aa2467c04a3710981fe94f2. A/B source SHA manifests 0c2e8ec49648a3842ca49d7dce2442d7faf2620e1b1c01bc0d973e0d1b2ced9a / 5fc530e5cb9b963b9d9709b7cf6e31682fa42ca89179f08ab38c99aba8731060. Diff SHA 3cd1f557a95baa4122c25fbacd84686a459d82d5ecd4819837ef65a751d97ce9. No source changes pushed to XTS or XSH, no release repin, no native compilation.
