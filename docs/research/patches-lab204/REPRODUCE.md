# Reproduce and verify the separate LAB204 qualification

Verify BUNDLE.sha256, extract receipts.tar.gz into an isolated directory,
and verify PUBLIC-RECEIPTS.sha256. This includes original prospective
PREREG, unchanged TASK, fixtures/independent oracle, all exact source
and mutant inputs, project configs and correction manifests, the
controller, both actual process receipt sets, emitted file hash
manifests, separate aggregate receipt and peer audit. The official
compiler/runtime binaries and emitted JavaScript are not bundled.
All archived members are regular non-executable text or compressed/
encoded text. Five duplicate historical LAB200 receipt parts are omitted
from this new archive rather than export environment path metadata;
OMITTED-HISTORICAL.json records exact original remote paths and SHA-256/
Git hashes, and original INPUTS manifest retains those hashes. The three
historical generated-input archive parts are included unchanged.

The original manifest of eight first-run raw files and corrected
104-entry raw manifest retain original SHA-256 values. Only exact
private absolute workspace prefixes in command/cwd and traceback
metadata and the pinned Node executable path in controller/receipt
metadata are normalized in the publication archive. NORMALIZATION.json
records each original/normalized file hash and per-token replacement
count. Unchanged raw stdout/stderr and authored TS/oracle/source bytes
verify original manifests directly; normalized controller and metadata
verify the public manifest. The original first raw evidence remains
immutable; later generated aggregate originally at evidence/summary.json
has the exact authorized supplemental copy, separately manifested.

For a new local replay, place the official pinned compiler package/
member manifest and exact official 7.1.2 Linux x64 compiler in the
sibling locations expected by the frozen controller. Verify archive,
122 compiler members, package metadata and both binary hashes against
TS-PIN-PREREG.md and COMPILER-MEMBERS.sha256. Use the exact previously
qualified Node binary, not TS type-stripping, and isolated environment.
Inputs and frozen generated sources can be checked without running
the target. New execution requires fresh separate work/evidence roots,
adequate disk/memory and explicit serial qualification; never overwrite
the archived run or retry its first gate to change the historical result.

The first run-isolated.py preserved TS5011 and stopped; the separate
run-rootdir.py uses only four rootDir-amended config files and verifies
the original first raw manifest. Since PUBLIC normalization changes only
absolute metadata, the original controller and raw receipt manifests
are preserved for provenance; they cannot be expected to validate
normalized files. For a fresh controller bind the Node placeholder to
the locally verified pinned executable and register new local input
paths/receipt manifests; do not fabricate matching historical private
path bytes or alter the original proof. Historical omitted parts can be
recovered by exact Git blob from original LAB200 publication if required. A fresh experiment should
register its own receipt roots and manifests, treating these archives
as immutable historical reference. The later aggregate path discrepancy
is documented; no source/test or controller was changed after the run.

No external package actions, release, model use or production changes.
