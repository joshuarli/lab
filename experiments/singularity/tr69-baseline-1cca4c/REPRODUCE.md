# Reproduce the separate TR69 baseline

Verify `BUNDLE.sha256` and `receipts.sha256`. Extract the inert
`receipts.tar.gz` into an isolated directory. Contains text/JSON,
compressed text, XSH/Python sources (mode 0644), not runtime binaries.
Verify `PUBLIC-RECEIPTS.sha256` and the original frozen `INPUTS.sha256`.
Original raw `RECEIPTS.sha256` remains intact; exactly five checker or
measured receipt JSON files have only command/cwd absolute scratch root
prefix replaced by `<SCRATCH>/`. `NORMALIZATION.json` supplies original
SHA256, normalized SHA256, token and replacement count. Original
manifest naturally differs for only these normalized receipts; stdout,
stderr, stats, source, prior product and summary bytes unchanged.
All receipt-recorded stdout/stderr/stats hashes can be checked directly.

For any **new** replay, copy only frozen inputs (`B/`, `prior/`,
`frozen/`, `INPUTS.sha256`, `PREREG.md`, `run.py`) to a fresh
directory. Do not overwrite an evidence archive. The controller requires
official pinned XSH/xsht binary pair in sibling
`xsh-release4201fdd5-shared/`, exact executable SHA256 bound in
controller, no embedded binary. Source identities in `prior/B-LANDED.json`
and `prior/B-preview-source-blobs.tsv` match Lab Stage3 #217
1cca4cbac9b85f1cc41cf607bbba00cf19aa78cc. Verify relevant Git blobs
against that exact ref. Recheck original product and full-family logical
gates from included bytes. All 69 exact source wrappers and their prior
reference metadata preserved, no run-time source generation.

Use one authorized serial window, >=1.5GiB available RAM, cap 1.5GiB
address space, nice10, cache off, no forced frames; registered checker,
compile A1, whole A1, whole A2, compile A2. Run from the fresh directory:
`python3 run.py authorized-tr69-baseline`. The controller checks
manifests, binary/source identities, prior typed outputs and fuel and
refuses overwrite. All exact aggregate checks, raw process and host
receipts retained. No retuning/no silent reruns; any new measurement is
a separate observation. The original endpoint refused this donor;
there is no old-vs-new ratio.
