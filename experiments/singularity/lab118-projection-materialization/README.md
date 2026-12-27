# LAB118 projection materialization: qualified semantics, negative economics

Disposition: **park**. This is an isolated, reproducible experiment, not
the forward compiler source and not a proposed production optimization.
The canonical common compiler remains exact #171 pipeline
`d13f6b3f0cefa01f7f9d2a7ca974764413d3e4858dbb056cbbb5b46a1c060a35`.
The complete experimental change `pipeline.patch` (SHA-256
`e1cac84b8fc9fe405add1eb0063eb56b5e4e3de4bd68a528793d932496ef6e4a`)
applies to qualified Lab commit
`96418daca34212503bde9a1e7aaae0f1b8afb958`; verified scratch application
produces exactly the measured source `13d2b910e35c26e89b423f28742e019990b4f66ecf075528924b01ffac38b4c3`
(candidate commit `a8b3911e940e89ffeda4831e2c86aa0f4bc58156`).
No alternate standalone VM or enabled private projection code remains
in the shared baseline.

## Reproduce in a disposable checkout

At that exact qualified commit, apply the archived patch from the
current Lab checkout with `git apply --check` then `git apply`.
Copy this experiment's top-level projection*.xsh, projection*.json,
projection-data32-input.tsv, projection_interrupt.py, run_projection*.py
and analyze_projection.py into the copied
`lab/singularity/convergence/` directory. Existing canonical guard,
checker/legacy compare, freeze_batches and certificate export scripts
remain in the baseline. Verify both pipeline and published exact
Crabc static XSH/XSHT identities from guard.py; use no other version
or floating download. Read absolute original fixture/corpus locations
from archived commands; the actual prior 1,285 inputs are recoverable
with the existing freeze_batches.py against the archived previous lab
sources, and later result139/schema manifests are exact checked-in
files. Commands below assume that prior scratch corpus restored at
`/tmp/lab118-batches`. Run from convergence in isolation.

```sh
# R is a private new root, BIN is the exact pinned XSH/XSHT directory.
python run_projection.py "$R" "$BIN" projection
python run_projection.py "$R" "$BIN" prior
python run_projection.py "$R" "$BIN" economics
python run_projection_bool.py "$R" "$BIN"
python projection_interrupt.py "$BIN" "$R"
python analyze_projection.py "$R"
```

For each frozen original projection-cases-*.json, the standalone
plan-report gate ran `python guard.py "$R" "$BIN" "finalplan-${f%.json}" default xsh projection_plan_report.xsh -- "$f"`.
The full budget driver defaults to an initial 25-case label first-budget
as in raw receipts. Each subsequent case, original source data and
supplement are guarded serially (1.5GiB free memory floor/180s per
process). Owned SIGTERM driver uses independent ready-before-batch
markers and separate bounded process groups. Keep economics exclusive
from other runtime work. No timings inferred.

The evidence tree contains gzip copies of **all 493** raw recorded
files, 8,029,273 uncompressed bytes; exact raw SHA/size/path in
evidence/manifest.tsv. Includes failed initial checker invocations,
final lint warnings, both route outcomes, direct references, plan
metadata, actual logical-budget rows, original full prior gate and
six allocator processes. Decode `evidence/projection-result.json.gz`
for computed aggregate result. Initial checker attempts were before
frozen final source; precise raw receipts retained, no result promotion.
