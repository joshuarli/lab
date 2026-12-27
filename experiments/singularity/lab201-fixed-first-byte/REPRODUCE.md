# Reproduce LAB201

Use exact Lab master 8bb824e4b7f150e5bd83d306756d937b1ba54ee6 and the
official Linux x86-64 pinned pair in the prereg. Keep the complete
private working directory layout specified by the 109-path manifest,
with xsh-release4201fdd5-shared at the parent. Copy exact source and
drivers from the landed common convergence directory and previous
LAB186/LAB190/LAB194/LAB198 experiment folders. The probe.xsh helper is
from lab/lab194-wide-library. fuel_compare.xsh and measure.xsh from
lab186-token-reuse. Full_compare, qualify_family, qualify_additional,
fuel_controls and type_controls from lab194-wide-compiler. Lex_compare
and its input from lab190-quote-prefix-iterator. Prefix_compare and its
decompressed prefix-actual input from lab198-prefix-iterator. Remaining
inputs from convergence, LAB118 projection-data32, and LAB194 donor
fixture paths. Reconstruct 35 historical chunks per LAB194 reproduction.
The two raw LAB198 archives must be available in sibling
singularity198-private/{receipts-isolated,receipts-composition}.tar.gz.

Copy baseline exact tracked sources into both arms; apply candidate.patch
only to candidate (path prefix stripped four components). Copy identical
test-only fixed-probe-tail.xsh to the bottom of both private probe lexer
copies, and copy fixed_compare.xsh and unchanged numeric helper into
both. Generate frozen/fixed-actual.json via generate_fixed.py or
decompress supplied exact archive. Verify input-manifest.sha256 before
execution. The initial two test-only checker refusals are archived
separately; their pre-execution amendments changed only private probe
syntax/docs and no tested core, oracle, thresholds or controller.

Run serially, only on exact admitted source:

    python3 run.py semantic
    python3 run.py economics

Only on both gates PASS:

    python3 run.py full
    python3 run.py interrupts

Explicitly stop at any failure; preserve entire raw log/diagnostic
receipts. One slot, 1.5 GiB per-process guard, no host changes.
Allocation thresholds use only matched plain current A/B runtime-stats,
not nested profile or elapsed timings. All filter overhead charged.
