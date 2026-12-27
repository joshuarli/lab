# Reproduce LAB199 source-boundary census
Pinned XSH and xsht Linux x86-64 Crabc release 4201fdd5ccafb958839a81aa25558a671ed31d9c. Verify exact SHA256s in evidence/product-sha256.txt (paths relative to original scratch layout; use correct local paths). No installation or remote change required. In an isolated directory, reconstruct the expected layout: official binaries under sibling xsh-release4201fdd5-shared; this packet in singularity199-private; seven convergence module files under baseline/ exactly matching evidence/baseline-sha256.txt and evidence/baseline-blobs.tsv, plus owned baseline/census.xsh. The baseline is the privately reviewed LAB194 final combined tree, whose seven module Git blobs were subsequently verified against merge f840fb3a365832fa7fa7ee90a02b44f02199291b. Read the exact immutable merge, not moving main. It is Lab research, not production. Preserve pinned qualified source.

Record environment budgets and ensure serial allocation. Use Python 3 and the pinned runtime:
```sh
(cd frozen && sha256sum -c INPUTS.sha256 && sha256sum -c SUPPLEMENTAL.sha256)
(cd baseline && sha256sum -c ../evidence/baseline-sha256.txt)
mkdir -p cases evidence
python run_product.py > evidence/product-progress.log
python run_supplemental.py > evidence/supplemental-progress.log
XSH_PREPARED_CACHE=off ../xsh-release4201fdd5-shared/xsht check baseline/census.xsh
for group in family features supplemental; do
  for route in default forced; do
    if [ "$route" = forced ]; then export XSH_INTERNAL_TEST_FORCE_FRAMES=1; else unset XSH_INTERNAL_TEST_FORCE_FRAMES; fi
    (ulimit -v 1048576; XSH_PREPARED_CACHE=off timeout 150 ../xsh-release4201fdd5-shared/xsh baseline/census.xsh -- "frozen/$group.json") > "evidence/$group-model-$route.jsonl" 2> "evidence/$group-model-$route.stderr"
  done
done
python verify_receipts.py
```
Use the exact frozen case manifests; if regenerating, first copy generators and exact donor sources to a separate disposable directory and compare produced bytes before running. Product reference collects independent checker outcomes before executing only well-typed ordinary success/runtime cases. Explicit checker-only controls never execute, even if accepted. Model records empty-program refusal or statically verified successful admission, then executes only independently production-valid expected-success source using ordinary default 4096 and explicit equivalent 4096. This source census is not four-mode qualification. Raw local checker diagnostics contain transient durations and private scratch paths; any published normalization must retain original raw hashes and document the exact path-only transformation. Model route bytes exact, no timing claim.

Keep existing untouched LAB194/190/186 corpora and working source; consult root writer before any extension. No native/production changes, no performance claim, no full compiler result.

The archived reference JSONL is normalized only by replacing the local scratch-root prefix (including trailing slash) with `<scratch>/`. Original and archived raw SHA256 and exact replacement counts are in evidence/raw-normalization.tsv. Original raw remains locally retained. Reconstructed case files must match evidence/case-files.sha256; the source manifest contains all their bytes. Run `python verify_receipts.py` and `python independent-review/independent-audit.py .` without runtime execution to validate the archived receipts. `independent-review/independent-supplement.py` is preserved exactly as run by the independent reviewer against original raw receipts, actual case files and local pinned baseline modules; its raw-hash assertions are intentionally not expected to pass against normalized archival diagnostics. Its verified disposition and original hashes are retained in the separate SUPPLEMENTAL-REVIEW.md. Use the archived verifier for normalized evidence; original raw status is separately attested.
