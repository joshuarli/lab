# Reproduce LAB199 Stage2 exact composition

Use a fresh private directory, official verified XSH 4201fdd5 Linux x86-64
Crabc `xsh` and `xsht`, and exact Git object
`360b0527be7e525e4c0c056a8f73ea79395ca4be` (landed LAB202 #213). No new
native/production build or host mutation. One serial workload slot; each
child bounded to 1.5 GiB address space/180s. Actual product reference inputs
and receipts are preserved in two independent donor packets (original
44+2+4 and add-only3), not regenerated substitute source. All malformed
source and owned internal Program fixtures check-only, never executed.

```
python3 prepare.py /path/to/lab /new/private/work /path/to/pinned/bin
cd /new/private/work
export STAGE2_PIN_DIR=/path/to/pinned/bin
export STAGE2_CANDIDATE="$PWD/combined"
export STAGE2_EVIDENCE="$PWD/combined-evidence"
export STAGE2_STAGE1="$PWD/stage1"
export STAGE2_OLD="$PWD/lab202"
export STAGE2_FAMILY="$PWD/lab202/frozen/tr-family.json"
export STAGE2_LAB202="$PWD/lab202"
export STAGE2_PROBE="$PWD/lab201-probe"
python3 run_stage2.py stage
python3 run_stage2_tail.py owned
python3 run_prior.py
python3 run_stage2_tail.py interrupts
```

The materializer was actually verified, including exact remote LAB202
archive hashes, previous accepted fixture/raw manifests, normal Git source
objects, and new five-file patch yielding exact seven-module Stage2 composed
source. It never reruns previous workloads. Initial host checker failures
and approved named-constructor/whitespace amendments remain separately
archived before the qualified source. The model input fixture differs from
original product reference collection in exactly one oracle field: original
`list-max-row16` stays a valid product positive and inherited non-list parser
scope hold; separate prospective maxshape shared-child ordinary positive tests
16×256 rows. All other source bytes/oracles unchanged. No assumption of
another scope extension and no full TR-family completion.

To independently verify stored raw model receipts without workload execution,
extract the two raw receipt archives into a fresh directory `ARCHIVE` (keep
`evidence/` and `combined-evidence/`) and use the already materialized exact
LAB202 artifact directory:

```
python3 verify_receipts.py /path/to/ARCHIVE /path/to/stage2/artifact /new/private/work/lab202
```

Each archive carries `FILES.json` with exact file sizes and SHA256 digests.
Donor packets carry their original `FILES.sha256` and independent source-only
reference scripts/typed oracle checks; verify exact manifest after unpacking.
The pre-code preregistrations and source/amendment manifests describe each
specific source freeze, including preserved first/second refused checker
states in `evidence/`. `CHECK-AMENDMENT.sha256` pins the historical first
corrected pre-spacing source (original pipeline preserved in second refusal
packet); final composed source identity is separately pinned in
`combined-source-manifest.tsv`/`COMPOSITION.sha256` and `SPACING-AMENDMENT.sha256`.
No economic claim, no runtime security boundary or arbitrary hostile input
qualification. Interruption test signals only its own ordinary pinned runner
process after owned readiness output, exact matched completion controls.
