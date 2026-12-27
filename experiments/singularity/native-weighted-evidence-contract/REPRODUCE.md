# Verify and reproduce the metadata-only contract

This evidence adds an independent standalone metadata contract; it does
not edit any native translator, profile tool or production source.

Verify BUNDLE.sha256, extract receipts.tar.gz into a fresh directory,
and verify PUBLIC-RECEIPTS.sha256 plus original PREREG-INPUTS.sha256,
CLARIFICATION.sha256, SYNTHETIC-INPUTS.sha256, CANDIDATE.sha256
and RAW-RECEIPTS.sha256. All archive files are regular non-executable
text with preserved exact source, data and raw bytes; no runtime
binaries, private host paths or external service access.

The historical coverage TSV is exact public XLD
d06f3bf32e12448e43a848ae01ca5e14cac66a51,
evaluation/native/coverage.tsv Git675ee87dd9f421146a4c6d8ff69fce56c4789f95,
SHA2569f69cb76d7020032f788228c321485edcee86bd019cb6e7aa78df6a38b14cd15.
This archived old top30/denominator is not the actual post609 complete
profile/requirements matrix. The synthetic fixture is explicitly
marked synthetic and rejects another marker; all hypothetical
simultaneous set and closure numbers apply only to that fixture.

For an independent new metadata-only replay, use standard-library
Python with the external bound and do not overwrite historical receipts:

    (ulimit -v 131072; timeout 10s env PYTHONDONTWRITEBYTECODE=1 python -u run.py) > replay.stdout 2> replay.stderr

Preserve exit code; expect rc0, empty stderr and 76 pass rows plus terminal
PASS, exact byte-equivalent output SHA256
647a73978174aef46a783564f26bbe855d0a5dd2ccb2c63f149668a1e7380ffe.
No target XLD/native/source compilation or actual profile read. The
independent oracle uses per-root reachability/structural definition
equality, separate from candidate SCC condensation. Mutual cycle
only tested; self-loop code not separately exercised. The original
source-data contract explains exactly what actual owner receipts remain
missing for a real simultaneous objective.
