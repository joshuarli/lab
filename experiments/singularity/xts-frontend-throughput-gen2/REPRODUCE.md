# Reproduce the frozen Gen-2 correction and qualification

This directory retains the exact source of the strict harness, the descriptive collector and the historical archive verifier. See RESULTS.md for the negative performance outcome. Use separate disposable checkouts and scratch directories; never apply these patches to a production branch. The sources assume Linux and Python 3.11+, Git, exact locked XSH/XSHT/Buildlib, and the exact Bun and declaration corpus. Do not replace tools, inputs or baseline, suppress failures, or relax thresholds.

## 1. Reconstruct the exact source

Start with the public XTS repository at the exact detached base ca65e6cb88f213a00456235acb3d174c1d4e03c5, tree 72891b940c2c2c6a0a85e13d4d1d701394c52ffc. Make three clean disposable clones/worktrees, on a common parent directory `ROOT`, named `main`, `donor252`, `gen2`. Keep main unchanged. From this Lab experiment directory (`HERE`):

```sh
python3 reconstruct.py "$ROOT/donor252" --through donor252 --disposable-checkout
python3 reconstruct.py "$ROOT/gen2" --through gen2 --disposable-checkout
```

The script verifies all original patch bytes, applies them sequentially to the detached index/worktree, verifies every tree, and restores each exact raw local Git commit object from reconstruction.json. It requires clean detached base and refuses on drift; it does not fetch or alter a production branch. Do not apply patch 0008 separately after reconstruction. Ordinary git am may recreate the same tree but a different local commit identity; the actual matrix retained exact local identities and expects those identities.

Check the now-reconstructed heads/trees:

- main ca65e6cb88f213a00456235acb3d174c1d4e03c5 / 72891b940c2c2c6a0a85e13d4d1d701394c52ffc
- donor252 175be5dc48bc14a5159e4c6762a48c51d9728559 / 734ec240381899814ddf3d724475494c5d868862
- gen2 cd138aec967851bcfd0a94c217d4894b22403c86 / 8027d4a107ef0b9a26d51ebdebc35269b087f7a4

Provide sibling clean `ROOT/stuff` at cb1fbe765cdc752431bc6ddb38ac365ca6854d7b, tree 9e93174fae6ca3b28f811ad114923632547c65e4 and `ROOT/voxl` at 58215336325085092f826e8ab132e35c474731e0, tree 45da9f51477c4c19eec842dd5417e61a30e1c0e5 (verify against the exact input identity file). The historical reference inputs are the actual pinned bytes, not a newer documentation ref. The identity file independently binds all actual input bytes.

## 2. Tools and declaration corpus

Read the frozen main tools.toml for exact release asset URLs/sizes/SHA-256. Use its XSH release 72cf45b24b4dbb02ef9ff7f34cef86637dbacdd2 and Buildlib release c92aedf9ca574bcc4d25f2956d9f2fbd02b50e4f. On Linux x86_64 the actual xsh is 31,745,000 bytes SHA a0a332d49c2f89129bb878865d9ae92c9e448893d992ff4a3bb37f01cc5a5ca1, xsht 47,880,808 bytes SHA 3c94380c0c9ec8f32a25b1bce88938febc6a9f2220d483634c6dec9ed5daacee. Verify the Buildlib ZIP before safe extraction into the tools directory, with buildlib/buildlib.xsh next to xsh and xsht; actual entrypoint SHA 65b2a8b1b42695d7bc80947ad930e3c74df08329f95f098834dce8cc55f624fe. Do not substitute a different runtime or buildlib implementation.

Bun 1.5.0 x86_64 actual 159,201,928 bytes SHA 323303f7f3d43ff465f76d452a6a3a4a95c1493f76a4441b3f819f9a4e197f63; actual declaration corpus from the retained Microsoft TypeScript 7.1.2 package. Verify exact library inventory in identities-cd138-qualified.json, DOM 59 files digest e386a0cbffce5eba1f2c914635ebe65898a3f9061ca8dc01caf3cc5926019edc and WebWorker 58 files digest b3ec77a13c2f901519906339d20853f6890394c386830a74b92eb9dd54c6b605. The actual tsc executable differed from the repository's canonical tsc pin, so no tsc execution-oracle result is claimed. The provided identities file is the Linux x86_64 observation; do not relabel it ARM64.

Set absolute `TOOLS` (xsh, xsht, buildlib), `BUN` (executable), `LIB` (exact declaration corpus), `OUT` (fresh output parent) and `HERE` (experiment directory). All inputs are verified by the scripts before executing; a missing material is a blocker. Do not reuse dirty source or old canonical output directories.

## 3. Source qualification

```sh
python3 "$HERE/capture_qualification.py" \
  --checkout "$ROOT/gen2" --xsh "$TOOLS/xsh" --xsht "$TOOLS/xsht" \
  --out "$OUT/qualification" --expected-head cd138aec967851bcfd0a94c217d4894b22403c86 \
  --expected-tree 8027d4a107ef0b9a26d51ebdebc35269b087f7a4 --disposable-checkout
```

The helper runs the full recursive profile and explicit check/CommonJS, intentionally mutates one exact scanner LUT byte only in the specified disposable checkout, requires the expected negative result, restores it in finally, and validates restored bytes and clean Git identity. No production mutation or threshold change. A timeout or nonzero status other than the intended scanner mutation is failure.

The integrated rooted projection control is independently replayable by appending projection-control-tail-integrated.xsh to the exact gen2 src/checker/checker.xsh in fresh external scratch, then invoking the pinned xsh from gen2 with XSH_MODULE_PATH=., XSH_PREPARED_CACHE=off and fresh TMPDIR. Combined exact source SHA e4a0e4c75a78841e13a420ef2ad7613e44c24fd52f90ae19da64ce7d98e4c615; expect stdout `rooted declaration projection controls passed` plus LF, status 0, empty stderr. This fixture contains the original private wrapper solely for exercising the removed helper; it does not modify the candidate file. The historical negative was verified separately and not rerun in the final positive; raw digest and status are in the public projection.

## 4. Original strict performance route (new experiment, not an automatic rerun)

The exact historical strict source is gen2_matrix.py; verify_receipts.py binds full raw process, input/artifact, proof/cache and source evidence and applies the unchanged original eligibility gates. Use independent quiet resources and three to five rotated rounds. An A/A mismatch must stop the strict trial; do not repair or overwrite its receipts or manufacture a success. The following is the strict recipe if a new trial is authorized:

```sh
python3 "$HERE/gen2_matrix.py" --main "$ROOT/main" --donor252 "$ROOT/donor252" \
  --gen2 "$ROOT/gen2" --stuff "$ROOT/stuff" --voxl "$ROOT/voxl" \
  --xsh "$TOOLS/xsh" --xsht "$TOOLS/xsht" --bun "$BUN" --lib "$LIB" \
  --identities "$HERE/identities-cd138-qualified.json" \
  --canonical-driver "$ROOT/gen2/dev/perf/xsh-bun-equivalent.xsh" \
  --rounds 3 --only all --cache-v8 --out "$OUT/strict"
```

Only if the strict runner actually completes, copy the independently captured raw qualification directory (same exact gen2 checkout path) to `$OUT/strict/qualification` without rewriting raw provenance or paths; then run `python3 "$HERE/verify_receipts.py" "$OUT/strict" --seal` and a second read-only invocation without --seal. Exit 2 is not a promotion pass. Never update the baseline. If starting another run, use fresh disposable checkouts and recapture the correct source provenance.

Independent cache-only measurement uses the same frozen source/tool/inputs and same argv except `--cache-only --out "$OUT/cache"` in place of `--only all --cache-v8 --out "$OUT/strict"`. Copy the actual source qualification into that output. The unchanged verifier functions `cache(root, prov)` and `gates(root, prov)` check the independent cache lifecycle and source gates; do not call the full-matrix verifier main on a cache-only scope or label it a matrix pass. Preserve all raw and control receipts, with a separate raw inventory. Historical cache controls were independently verified and later bound by exact raw digests in the collector verifier; a new cache scope requires a new reviewed evidence binding, not editing historical constants.

## 5. Historical descriptive collector and offline verification

gen2_matrix_collect.py captures the same row geometry and strict controls but retains ineligible block data instead of hiding it. It is not a relaxed acceptance gate. verify_receipts_collect.py is the exact archived outcome verifier and binds the separately executed independent cache scope and immutable control receipt digests. For the already captured complete raw archival directory, invoke it without --seal for read-only verification. Its actual runner exit was 0, verifier and sealed read-only re-verification exited 2, and exact stdout is included in receipts/final-gen2-verifier.log. This publication deliberately excludes the large raw archive and host-specific paths; **the neutral public result is not the raw archival directory and cannot be passed as such to the verifier**. The archive hash and inventory are retained separately. A future descriptive collection (same strict input/args with the collector instead of strict runner, no cache execution) requires a separately reviewed fresh independent cache receipt binding before its own offline verification. Do not run it as a fallback promotion gate.

main-aa-5pair-diagnostic.py is the separate historical five-pair same-context diagnostic; it requires the exact failed strict witness input snapshot and manifest and does not compare the candidate. It is not a replacement for A/A controls. Retain the original input witness if replaying it; a different failure cannot be substituted.

The existing xts_scaling_and_perf.py is unchanged and exact. No native kit was used in these measurements. No production XTS source, release or default should change based on the inconclusive result.
