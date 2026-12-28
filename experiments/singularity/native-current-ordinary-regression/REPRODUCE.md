# Reproduction and metadata verification

The evidence bundle contains frozen original preregs, source/oracle
manifests, source fixtures, controllers where archived, and a normalized
`receipts.json` that retains every manifested raw response including
controller logs, actual status, both failure traces, event streams and
discovery-only responses. It does not contain executables or release
archives.

Run `python3 verify_archive.py` in this directory to check the archive
digest, each canonical regular member's size and SHA256, and absence of
unexpected entries. Extract to a new directory only after that passes;
then `python3 verify.py` inside the extracted bundle checks all source,
oracle, raw and normalized hashes and the ordinary disposition predicates.
Neither verifier runs XSH. Alias reversal needs the original private
prefixes (not distributed); original hashes and exact substitution counts
make the normalization auditable without exposing those locations.

For an independent ordinary replay in separately authorized isolated
resources, use the exact release binaries from PINNED.json and place them
in a sibling xsh-release34d13701-shared directory to each cohort.
The original run.py controllers require pristine cohort copies, no evidence/
directory; verify source manifests and follow the exact prereg arguments,
limits and route order. Original historical selector failure and
corrected assertion failure deliberately stop nonzero; do not silently
repair or rerun. Width controller requires the recorded
authorized-reference-window argument. The selector-discovery packet has
no archived controller: its exact five args/env/stdout/stderr/status
records are in receipts.json, and it performed help/list only.
The ANF source-slice extractor expects the original frozen historical
cases as its sibling native-anf-design-private/frozen/cases.xsh;
only run the extractor on a fresh disposable copy. Independently
the metadata verifier reconstructs all target bytes from source ranges,
without running the extractor or changing any file. No native comparison
or release qualification is implied by this ordinary replay.
