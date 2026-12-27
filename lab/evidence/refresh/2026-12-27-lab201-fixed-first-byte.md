# 2026-12-27: LAB201 ordered fixed-token first-byte filter

The [prospective one-factor trial](../../../experiments/singularity/lab201-fixed-first-byte/PREREG.md)
qualified the existing ordered fixed_at helper. It caches the source
byte and skips only definitely impossible nonempty spellings, retaining
the original declarative lists, precedence, ordinary empty-prefix and
byte/offset semantics, and unchanged numeric.prefix_at. All added
lookup/filter overhead is included.

[Actual result](../../../experiments/singularity/lab201-fixed-first-byte/RESULTS.md):
fresh exact current ABBA whole allocation bytes fall WC10 43.42579%,
Count32 58.27686%, Schema35 57.33847%, tracked peak +0.021865%,
+0.068925%, +0.073256%, A/A ≤0.001032%. No extrapolated CPU/wall/RSS,
retained memory, native or consumer qualification.

Independent 4,402 direct cases both arms/routes, original 60+13
Lexed and 4,784 numeric cases, all 35/1,567/4,476/11 historical,
20/516 current donor arms and four type/fuel controls, 336 matched
selected complete/fuel rows, four ordinary plus four matched owned
interruptions pass. No additional donor-language admission.
Both initial private test-wrapper checker refusals preserved; only
prospective wrapper syntax/docs corrections, no measured candidate
or oracle change. Exact raw final archive and reproduction retained.
