# Adjacent-stage diagnostic reproduction

Verify receipts.sha256, unpack receipts.tar.gz in a new directory,
then run sha256sum -c BUNDLE.sha256 there. Internal and adjacent
manifests are byte-identical. Archive contains 96 source/evidence/
peer files plus manifest. No executable binaries redistributed.

The experiment/ packet contains all three exact committed source
snapshots (15 convergence XSH file paths each), remote source
Git identity and size receipts, exact byte manifests, unchanged
measure.xsh (same SHA e139ba6f6b083ca15497117ec4ec1ce8c32bcb9b64156ad3ae26e3be70a3e3c8),
identical empty fixture and expected output, prereg/controller,
eight actual command receipts and wait4/host/runtime-stats JSON,
summary and original manifests. Independent review included verbatim.
Only command-receipt absolute workspace/bin paths were normalized
to $WORKDIR/$PINNED_BIN; original raw receipt manifest is
pre-normalization provenance. Actual source/fixture/outputs/errors/
stats/summary/peer bytes unchanged. Use BUNDLE.sha256 to verify
published exact normalized bytes; do not claim that normalized command
metadata retains original pre-normalization hash.

To reproduce independently, verify exact three source Git blobs/byte
hashes at anchors and exact official 4201fdd5 Linux musl pinned runtime:
xsh SHA256 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht SHA256 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
Use a fresh copy of frozen source, fixture and controller, actual
single serial slot; exact 1.5GiB cap, cache off,180s timeout, default
route and expected stdout. Do not overwrite original evidence.
Controller has explicit grant flag and refuses existing evidence;
run only on fresh independent packet under same prospective controls.
Two independent adjacent ABBA pairs, no pooling shared-stage
observations between them. No source change, native build, extra
retry, or threshold relaxation. No isolated preparation RSS or
causal allocation-site inference.
