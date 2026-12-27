# Zero-case diagnostic reproduction

Verify receipts.sha256, unpack receipts.tar.gz in a new directory, then
run sha256sum -c BUNDLE.sha256 inside. Internal and adjacent manifests
are byte-identical; archive contains 30 evidence/input/driver/review files
plus manifest. No executable binaries or private credentials included.

The experiment/ subdirectory preserves immutable exact 15-path A and B
Git/SHA/length source manifests, anchored commits, preregistration,
empty fixture, exact expected stdout, controller, all four actual raw
receipts and raw runtime-stats JSON, summary and original manifests.
The identical existing measure.xsh driver has SHA256
e139ba6f6b083ca15497117ec4ec1ce8c32bcb9b64156ad3ae26e3be70a3e3c8.
Independent reviewer report is included verbatim. Only absolute private
path strings in command receipt metadata replaced by $A_SOURCE,
$B_SOURCE, $WORKDIR or $PINNED_BIN; actual stdout/stderr/statistics,
OS counters, source/fixture manifests and summaries unchanged.
Original pre-normalization RECEIPTS.sha256 is provenance; use
BUNDLE.sha256 to check exact published bytes, not a claim that normalized
metadata retains original SHA. Original controller remains unchanged.

To independently repeat, materialize the 15 committed convergence
XSH files from each exact anchor and compare to corresponding
frozen source TSV. Use byte-identical included measurement driver
and official pinned Linux musl 4201fdd5 release, verified SHA:
xsh 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
Archived controller records exact command pattern, environment,
caps, resource guard, status/expected output, wait4 metrics and
repeatability gates. Its source locations refer to earlier private
endpoint packets; adapt only input binding locations to new
independently verified sources, documenting exact correction
and controller digest before new execution. Use fresh evidence
directory, four serial ABBA processes, cache off, 1.5GiB cap,
180s timeout, no overlapping heavy trial. No source edit, retry of
noisy timings, or threshold relaxation; do not overwrite originals.

This is an actual empty workload host preparation diagnostic,
not isolated process preparation RSS, allocator-site attribution,
retained heap or native/product benchmark.
