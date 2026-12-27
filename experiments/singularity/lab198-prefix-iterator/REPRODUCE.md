# LAB-198 reproduction (isolated common compiler)

Prospectively registered at `9a5928a98e757737199ea66478e48039f29539ca`
before any candidate execution. Baseline exact integrated LAB190 source
`286e827887caceb6312b3ea5a2af7a3fd6b178f5`, including the earlier
LAB186 factor and all original corpus fixtures. Use the prior
[LAB186 preparation](../lab186-token-reuse/REPRODUCE.md) and
[LAB190 reproduction](../lab190-quote-prefix-iterator/REPRODUCE.md)
to materialize exact post190 source and frozen fixtures in new private
work paths; do not reexecute their experiments.

The run driver expects siblings
`WORK/../xsh-release4201fdd5-shared/{xsh,xsht}`,
`WORK/../singularity190-private/receipts.tar.gz` and
`WORK/{baseline,candidate,frozen,evidence}`. Create those isolated
paths, never overwrite existing work. Verify official binary hashes and
exact prior LAB190 archive SHA256
`035167f4d270f6ae707f50fa74debb816c8fb1066293a7ce3aa1e5cee3b53f2b`.
Copy prior exact post190 common closure, experiment harnesses and frozen
fixtures twice into baseline/candidate. Preserve LAB186 35-chunk
`frozen-inputs.tsv` in evidence. Apply only frozen LAB198 candidate.patch
with path prefix stripped four components to numeric.xsh in candidate.
Keep lexer/fixed_at unchanged. Copy `prefix_compare.xsh` to both
compiler arms, `run.py` into WORK and decode the compressed
`prefix-actual.json.gz` into `frozen/prefix-actual.json`, verify exact
decoded hash and reproducibility with `generate_prefix.py`. The two
`lex_compare.xsh` and full 60+13 lexical source fixtures are the exact
old LAB190 inputs, linked in that experiment. No malformed execution or
new compiler/evaluator. All other source bytes must remain unchanged.

Run serially `python3 run.py semantic`, then when owner-authorized slot
is free `python3 run.py economics`, then only on a passing materiality
gate `python3 run.py full` and `python3 run.py interrupts`.
Actual MemAvailable ≥1.5 GiB, RLIMIT_AS 1.5 GiB, 180s per-process ceiling.
Stop and archive negative on failing gate; never silently adjust thresholds
or run alongside other heavy qualification. Raw profile/trackers are
actual attribution, not qualified elapsed speed or RSS.
