# Read-only reproduction of archived evidence

Verify outer BUNDLE.sha256 with sha256sum -c, inspect and extract the
regular files in receipts.tar.gz into a fresh private directory.
Within the extracted root verify MANIFEST.sha256 and run
python3 verify.py (metadata only; no subprocess, toolchain, checker,
compiler or native execution). It checks original prereg/source
identities, fixtures, old checker refusal and prior + successor raw
receipts against the frozen ordinary wire oracle and fault spans.
The archive includes both prospective controllers and unchanged
original old/new manifests. Do not run controllers without separately
authorized exact product, source and resource checks; neither is a
native qualification controller.

NORMALIZATION.json records three raw JSONL files with path-only
redaction of private workspace root to <WORKSPACE>, counts and both
original and normalized SHA256. No user source/token, actual output,
status, error text, location or relative filename modified; original
unredacted hashes independently verified before this packaging.
Original manifests intentionally retain original hashes. Portable
verifier accepts normalized receipt digest only where exact recorded
original hash matches the original manifest and separately checks all
normalization mapping counts. Independent review transcription and
untested draft integration diff included.
