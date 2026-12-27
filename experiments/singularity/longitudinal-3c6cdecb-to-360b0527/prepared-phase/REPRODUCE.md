# Reproduction and provenance

This separate add-only supplement uses the same exact longitudinal compiler
epoch and three common-scope inputs as its parent report. Verify receipts.sha256,
extract receipts.tar.gz into a new directory, then run
sha256sum -c BUNDLE.sha256 there. Internal and adjacent manifests are identical.
Archive contains 202 source/evidence/review files plus bundle manifest. No
binary redistributed. Original primary and peer SHA manifests preserved.

The phase/ directory includes exact preregistration, controller, independent
expected-row generator, immutable A/B source manifests and source snapshots,
fixture bytes, archived complete Program/FuelResult selected observations,
expected batch rows, 38 command receipts and profile/plain statistics,
and summary. independent/ includes independent reviewer script/report/stdout
and manifest. Command-receipt absolute private work/bin paths only were
normalized to $PHASE and $PINNED_BIN. Actual stdout/stderr/profile JSON/stats
JSON, source/fixture/expected bytes, independent review and summaries
unchanged. The original RECEIPTS.sha256 is pre-normalization provenance,
not the manifest of sanitized command metadata. Use BUNDLE.sha256 for
published bytes; do not silently edit historical digests. The peer's exact
audit script verifies original raw manifest; for normalized bundle adapt
only receipt provenance validation explicitly using the published manifest
before running read-only audit, preserving exact original script.

For any fresh independent replay, verify exact official 4201fdd5 XSH/xsht
binaries and pinned hashes in prereg, all immutable input SHA/15 source Git
blobs of both actual anchored commits, and run the frozen controller with
the copied clean input packet under same 1.5GiB cap, one serial slot,
180s per child, cache-off and no heavy concurrent trial. Use a fresh
evidence directory and actual new counts, never overwrite prior receipts.
Expected JSON derivation uses old complete Program/FuelResult sources;
do not change old references. Preserve both old full35 scope control
and separately derived common34 endpoint, no new authority or verifier
change. No downloads, build, host mutation or release necessary if exact
binaries already available. No isolated process CPU/RSS claim.
