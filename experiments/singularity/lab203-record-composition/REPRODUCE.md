# Reproduce and independently audit LAB203 bounded partial result

The current experiment is held at an actual typed incumbent output-observer
checker refusal. Do not resume or change that harness in this frozen study.
A later authorized independently preregistered comparator study must retain
all initial diagnostics, model/expected oracles and actual witness bytes.

## Input and raw receipt audit (no product execution)

Extract input-packet.tar.gz into a fresh private directory. Check non-product
entries of INPUTS.sha256; the precise official product archive and two exact
binary member hashes are in that manifest and frozen/product-metadata.json.
The product binaries are deliberately not in either archive. Source manifest
records actual immutable remote Git blob IDs and local SHA256 from exact
Buildlib, XSH and Lab source anchors. Original PREREG and both add-only
amendment registrations/patches/controller wrappers are included. Extract
receipts-public.tar.gz into the same private audit directory (disjoint evidence
paths): `sha256sum -c PUBLIC-RECEIPTS.sha256`. Original raw and prior receipt
manifests are preserved; sixteen path-normalized text files intentionally
differ in digest as shown in NORMALIZATION.json. See PUBLICATION.md.
No repository `.git`, credentials or unrelated files are included. Generated
owned CI/incumbent input and exact four stage directories (ZIP, lock, receipt,
SHA256SUMS) are present with raw original/first/second runs. Inspect commit
object raw and original committed module bytes, and independently verify the
actual artifact/lock against fixture source. No need to execute XSH or the
candidate to check public archive integrity and actual artifact identity. Final incumbent parse failure remains
exactly as observed. No comparator stdout generated or implied.

Archives: input-packet.tar.gz 88 files,429135 raw B,120587 compressed B,
SHA1d847677a35ec48f9512f9a6837a2ebfb24f48946fd91173a95d08245debf751;
original receipts.tar.gz (retained privately, not uploaded) 211 files
including raw manifest,111703 raw B,18710 compressed B,
SHA61d660df95790ec2014527c659eec01880ab9bb9f6dcb5d31d32706d9c0bcfd3;
public receipts-public.tar.gz 213 files SHA856c0671ca185e3a580277ee8044da5533c48ce3b9c02716ef8c999296d13c67;
PUBLIC-RECEIPTS.sha256 SHA76753dc341eb511d069418f8f853794dbb63126201813e68a4c3a76667078d35.
Publication-only path changes have a one-to-one original/normalized hash
ledger; no regenerated outcome substituted.

## Historical gate sequence (only if separately authorized to reproduce)

In clean scratch obtain the exact official locked 1e120b4f release archive
and metadata listed in frozen/product-metadata.json. Verify archive SHA
and sizes before extracting only regular xsh/xsht members to `product/`,
verify individual member digests and sizes, chmod executable. Do not use a
newer runtime as the pinned reference. INPUTS.sha256 must fully match. One
serial slot, no host/remote/deploy, private HOME/TMPDIR, 1GiB available and
RLIMIT, <=250MiB private disk. Run only owned local source fixtures.

Original execution (model rc0, actual rc1 at observer print checker):

    (ulimit -v 1048576; timeout 30s python -u oracle.py > evidence/model.json 2> evidence/model.stderr)
    python -u run_actual.py > evidence/actual.log 2>&1

The append-only amendments preserve exact prior raw receipt manifests, so
reproducing a new run may produce different timestamps, absolute paths and
checker timing diagnostics. Do not force those new failures into the historic
manifest or overwrite it. Review prior failure archives, and prospectively
record a new receipt manifest in a separate reproduction if authorization
exists. Historic first print-only wrapper (`resume_actual.py`) terminated at
the two-generic strict diagnostic cascade, then isolated-negative wrapper
(`resume_isolated.py`) qualified all remaining source/Buildlib/CI/artifact
checks but stopped at explicit incumbent checker parse refusal. No subsequent
comparison. All original source/model/oracle hashes unchanged across both
amendments. This page does not authorize rerun or change any scope/gate.
