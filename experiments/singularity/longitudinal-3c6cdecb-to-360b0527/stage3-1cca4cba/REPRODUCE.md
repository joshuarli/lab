# Reproduce the refreshed Stage 3 endpoint

This add-only checkpoint extends #214 without changing its existing files.
The exact A/B source snapshots, historical reference inputs, prospective
registration, independently verified landed identity and controller are
in `receipts.tar.gz`. All files are inert text/JSON/compressed text,
including XSH and Python source; no runtime binaries or executable modes.

Verify `BUNDLE.sha256`, extract into a new isolated directory, and verify
`PUBLIC-RECEIPTS.sha256` and the original frozen
`PREVIEW-INPUTS.sha256` and `LANDED.sha256`. The archive retains original
`RAW-RECEIPTS.sha256` for private raw provenance. Exactly 44 receipt JSON
files have only their command/cwd absolute workspace prefix normalized.
Use the separate normalization mapping to identify original SHA-256,
normalized SHA-256, replacement count and the literal replacement token.
All stdout/stderr/stats and summary bytes remain original. The original
raw manifest will naturally disagree for only those normalized receipts.

To verify historical receipts, compare the original raw hashes for all
unmodified content, use the public manifest for normalized files, and
compare each receipt's stdout/stderr/stats hash to the archived bytes.
The 15 common Git source blobs at each endpoint and six tracked harness/
fixture blobs can be checked by `git hash-object` against their recorded
manifest and public repository refs. The previous Stage 3 receipt archive
must equal the recorded exact SHA-256 and Git blob.

For a **new** replay, copy only frozen input files and the landed identity
metadata to a separate fresh sibling directory. Do not overwrite or rerun
the archived measurement. The frozen controller expects the official
pinned runtime under a sibling `xsh-release4201fdd5-shared/` directory;
verify both executable hashes as listed in PREREG.md before use. The
controller will verify every frozen hash, exact landed file identities,
registered scope and prior archive, and refuses if its evidence directory
already exists. Use a single authorized serial runtime slot, adequate disk
and memory, cache off and the registered guardrails. Run
`python -u run_endpoint.py` from the fresh directory. The two endpoints
must match exact registered semantics before any economic measurements.
A new run is a distinct observation, not an attempt to repair or replace
the frozen evidence or previously held timing gates.

Original report: LAB186 reconstruction, #214 longitudinal path.
Treatment: LAB199 Stage 3 actual merge #217
1cca4cbac9b85f1cc41cf607bbba00cf19aa78cc. Product binaries are not
included and no deployment or new source is performed by this packet.
