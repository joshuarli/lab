# Independent read-only Stage3 scalar dispatch negative review

**Disposition: registered economic negative, not a qualified source change.**
Independent inspection of frozen inputs, exact source, semantic outputs and
allocation/observer receipts; no additional execution or changes to the
candidate, original, common compiler, or raw records. No source promotion.

## Immutable reviewed packet

Relative to the experimental packet root, the following SHA-256 digests
identify the precise reviewed files:

- INPUTS.sha256: e0b9059b19b21cdee41649caac9a4140b8282d29185344dfc14dc0630e8f7e88
- PREREG.md: 8df52e76ecc6b3534471bae15d2048996b38cccf539d9529160db743dc9af1b4
- LANDED.sha256: a428e22c848364791828a644f3f6664ecbac0e2f058d602701121b43492baa3c
- CANDIDATE.sha256: ab23a465259de614504493490f2a81d90aef488f0a3f66f5b3122e60b996c8bb
- NEGATIVE-RAW.sha256: ec7f6c6d753fb5bf7ecc05e0892a01d9b514485877dd7ec1f2fff089d88770bb
- evidence/primary-summary.json: 8528426aae2d632a45b4cb19e5a81950cb7702d368fc2b4b8ef09d383dee6f18

All entries in the four input/landed/candidate/raw checksum manifests
matched, including 193 raw evidence files. A/C have the same 24 files;
only pipeline.xsh differs, and its exact byte transformation is replacement
of the two ordinary execute_function membership predicates at lines
1248 and 1274 with scalar equality OR. The earlier verifier branches
658/669, preparation, authority, serialization, and every other byte
remain unchanged. Landed baseline is 1cca4cbac9b85f1cc41cf607bbba00cf19aa78cc,
pipeline blob 351c77e69bb02d634e01b6ca845659216ffc603f.

## Actual semantic receipts

All 56 completed child receipts have status 0, stdout/stderr hashes match,
and pre-child MemAvailable meets the registered minimum. Four checker
receipts have expected checker diagnostics only. Four tag-table executions
exactly match 57 ordinary emitted tags, with two slice positives, two
record positives, and 53 neither. Twelve branch executions produce 16
admitted ordinary witness rows, byte-identical to frozen prior rows
(slice-named, slice-rest, stage3-mixed-constant-true-text, nested-read-only).
Twelve selected cohort executions match 304 complete source observations
(1,216 FuelResults) and have identical raw A/C and both-route output.
Schema common34 has 28 admitted and six refusal rows; the sole prior
scope-nested-type extension is excluded prospectively from same-work
economic measurement, not an undisclosed removal. This is finite
ordinary evidence; no claim of full semantic qualification.

## Independent allocation and observer reconstruction

Each of 12 complete matched direct profiles has zero dropped or omitted
path calls. Independently rebuilt directed site graph and incoming edges,
checked disjoint compile/prepare/run site groups, no cross-phase reach,
all phase incoming edges parent-only, and exact site/edge call counts.
Compile and prepare counts 10/32/34, run_prepared 40/128/136, direct
nonrecursive execute_function roots 40/128/112. No nested recursive
inclusive sites are added. All 12 plain runtime-stats receipts match
the same frozen cohort output, and the conventional extrema formula
100*(1-max(C1,C2)/min(A1,A2)) and A/A, C/C spreads reproduce the summary.
Every allocation event/byte repeatability test passes. Both A observations
and both C observations were individually identical for primary events
and bytes:

| Cohort | A events | C events | reduction | A bytes | C bytes | reduction |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| WC10 | 1,604,379 | 1,321,771 | 17.61479% | 136,139,384 | 126,530,712 | 7.05797% |
| Count32 | 112,102 | 98,150 | 12.44581% | 12,941,512 | 12,469,448 | 3.64767% |
| common34 | 58,732 | 51,644 | 12.06838% | 7,056,528 | 6,815,920 | 3.40972% |

The prospectively frozen primary gate requires **both** direct run_prepared
events and bytes to improve at least 10% conservatively on **each** of
WC10 and Count32. Both cohorts fail the bytes limb; passing events does
not compensate. Common34 direct bytes, compile/prepare bytes and separate
whole execution bytes meet their 1% nonregression gates. Whole bytes
reduce 3.10524%, 0.44566%, and 0.16549%, respectively. Tracked peak
changes are −0.00375%, 0%, and +0.00239% (increase positive), meeting
the bound; these are not RSS or retained-memory measures. Observer
duration noise fails for all Count32 phase groups and common34 prepare;
no generalized speed or pure CPU claim.

The registered stop occurs after economics: no full 172-command gate,
interrupt or original-baseline recovery evidence was executed or present.
The 172 frozen reference rows had been readback-qualified prospectively;
they are not new passing C observations. No alternative threshold,
factor, retry, product, native, platform, authority, or performance
claim follows. The narrow change demonstrates conditional allocation
reduction under these exact profile denominators but fails the agreed
materiality requirement. Retain incumbent source and the negative
evidence.
