# Add-only clerical digest erratum

Original frozen PREREG.md remains byte-identical. The generator SHA on the
prose line accidentally copied the ending of the direct-lex JSON hash,
`...a5afeb45cbe`, instead of the generator's actual ending. The authoritative
234-file INPUTS.sha256 was correct before all runs and verifies without deviation.
Exact generate_oracles.py SHA256 is
405b7b79366fe98d1b7a41f3574df321353a10a0d5b985a40a5bab8c004797ca.
The generator, frozen independent JSON oracles, controller, candidate,
manifest, thresholds, and original prereg have not changed. Independent
reviewer noticed the prose typo while final actual qualification was still
running; this is documentation only, no rerun or change to decision rule.
