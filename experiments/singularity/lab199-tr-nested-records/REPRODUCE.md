# Reproduce stage1 and its exact LAB201 composition

Use a fresh private directory, Linux x86-64 and the official verified XSH
4201fdd5 Crabc `xsh` / `xsht` tool pair. Existing pinned binaries are not
rebuilt. Serialize all runtime tests. The controller limits each child to
1.5 GiB virtual memory and 180 seconds; no native/production build or host
mutation. The root compiler source anchor and landed LAB201 commit are exact;
no approximation of current master.

```
python3 prepare.py /path/to/lab /new/private/work /path/to/pinned/bin \
  8e9b3d8fb7563f88ed37c268cf1ef64979851e71
cd /new/private/work
export STAGE1_PIN_DIR=/path/to/pinned/bin
export STAGE1_PRIOR_COMPOSITION="$PWD/prior"
export STAGE1_FAMILY="$PWD/family.json"
python3 run_reference.py              # prior actual baseline + positive product checks
export STAGE1_CANDIDATE="$PWD/combined"
export STAGE1_EVIDENCE="$PWD/combined-evidence"
export STAGE1_LEXER_SHA256=bd4ed552d91eed4b369fea0c1fc1927416461f9f58d143b3ca8620efa0a9b770
export STAGE1_FIXED_FIXTURE="$PWD/fixed-actual.json"
python3 run_stage.py stage
python3 run_stage.py scope
python3 run_stage.py controls
python3 run_stage.py lab201
python3 run_stage.py prior
```

Stage1's original preregistered pre-LAB201 first treatment and raw failed
historical batch are already preserved; do not reinterpret or rerun the old
failed batch as a green gate. The final controller checks its exact source
manifest and immutable prior raw stdout. The one-row superseding historical
fixture changes only the original scope-refusal oracle. `scope` separately
replays its actual pinned product and all mode/budget/route comparisons;
`prior` compares every other raw historical source row unchanged. The
remaining 69 exact TR wrappers are compile-only. All malformed owned Program
controls are check-only, never executed. Direct LAB201's test wrapper is a
separate source copy with the exact tested tail, not the common lexer.

For reproducible **raw archive verification without workload execution**,
extract both archives into a fresh directory `ARCHIVE` (the archives contain
`evidence/` and `combined-evidence/`). Use the same materialized prior accepted
`prior/evidence` from `prepare.py`, not fresh substitute reference results:

```
python3 verify_receipts.py /path/to/ARCHIVE /new/private/work/prior/evidence /path/to/stage1/artifact
```

Each archive carries `FILES.json` with size/digest. `PREREG.sha256`,
`COMPOSITION.sha256`, `OWNED-CONTROLS.sha256`, and `SUPERSEDING.sha256` freeze
inputs and archived first-treatment proof (for superseding, unpack initial
raw archive alongside artifact first). Prior independently authored source
and raw audit scripts/outputs are in `independent-review/`; verify its
provided manifest before review. The source materializer was checked against
exact pinned pre-LAB201 source objects, prior historical/family fixture hashes
and the final accepted LAB201 lexer/fixture/runner/tail identities. No heavy
stage is required to reproduce the source materialization.
