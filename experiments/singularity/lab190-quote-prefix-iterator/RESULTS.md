# LAB-190 — post-LAB186 quote-prefix iterator trial

Frozen before candidate execution: [prospective amendment](PREREG-POST186.md),
branch checkpoint `c7a2eac0210d79e6635b188b8fb01cf4caed0987`.
Exact integrated common source `fb65d094b9a00424f1a275cb70694b2240190518`,
registration based on disjoint descendant `042c8ce3afb89cedec7da50b45feece928339bed`.
All 18 source/harness blobs match the integrated LAB186 treatment. Old
receipt archive SHA256
8ef0cd730760829f0b261363380ff0d324f3ab4524ea7e4d8f093a1dbb850aba
was independently reused as exact integrated A/A and Program/Fuel comparator;
pre-token reuse baseline was not rerun. Actual official pinned 4201 Linux
x86-64 Crabc pair as registered.

Candidate sole private lexer predicate body ([patch](candidate.patch)):
frozen candidate lexer SHA256
ffd0c0cdeddbd9e81f3592b7921c8632ad13edee5868e9268074f8eff7bfa413.
Byte comparison verified every byte outside `quote_at` unchanged. No
second lexer, no production/runtime/other common compiler file edits.

## Actual small semantics and attribution

`python3 run.py semantic` exit 0. Finite pure model 819/819, direct actual
predicate 1,638/1,638 expected outputs and exact both arms each route
(offset 0 and 2, all finite classes and EOF lengths). Actual test-only
exported helper receipts default and forced SHA256
183c23316bcd19b19bfa9883f978970dedc32284bf49301908fe56a17bce9d08.
60 original + 13 independent ordinary lexical sources, complete exact
Lexed rows on both arms each route, SHA256 respectively
9a236dbbe2b1c6556bada5354729b785a917607d477be2145f5093748289d0cd and
e5bfe3defbf0b20116bae285e33a3b23e58f565868ddc66496410cc38cd02624.
Independent refusal offsets and selected UTF-8 source byte spans verified.
Four checker calls rc0, no JSON diagnostic, timing-only stderr. The
independent reviewer separately verified the finite direct membership,
every token's exact source byte slice and expected refusal offsets. No
malformed source execution, no new public helper.

`python3 run.py economics` exit 0, six actual runtime-stats and six separate
complete attribution profiles (two new repeats per cohort), no dropped or
omitted calls, all aggregate counts/instruction/fuel stdout matches exact
old integrated A/A. Whole runtime-stats denominators and profile inclusive
quote bytes are measured separately; no summed inclusive child allocation.

| Actual whole compile+cert-execute cohort | A1/A2 whole requested bytes | Treatment B1/B2 requested bytes | Conservative reduction | Conservative tracked peak increase |
|---|---:|---:|---:|---:|
| WC10 | 652976077 / 652976077 | 474652217 / 474652481 | 27.30936% | 0.02440% |
| Count32 | 494189900 / 494191916 | 353974728 / 353974968 | 28.37268% | 0.01720% |
| schema35 | 765827985 / 765827841 | 539546485 / 539546389 | 29.54729% | 0.01803% |

The original integrated residual gate passed: A/A byte variation 0,
0.000408%, 0.0000188%, primary residual quote allocation 27.469% and
28.539%. Both real treatment whole-execution byte reduction gates ≥10% and
tracked peak limits ≤5% pass, secondary allocation improves. Exact
allocation events A1/A2 vs B1/B2 respectively WC10 3304731/3304731
vs 2549075/2549086; Count32 2208250/2208334 vs 1614256/1614266;
schema35 3359999/3359993 vs 2400826/2400822. Measured tracked execution
peak bytes A1/A2 vs B1/B2: WC10 950772/950772 vs 951004/950804;
Count32 558100/558204 vs 558156/558196; schema35
798588/798652 vs 798732/798692. These are allocator-accounted peak
balance and request counts, not RSS or retained text/token heap.

Actual quote_at calls unchanged in both new complete profile repeats:
WC10 4070, Count32 3200, schema35 5167. Inclusive requested bytes per callsite
A1/A2 (both) → B1/B2 (both): WC10 179367012→1043172, Count32
141037572→825140, schema35 227605532→1328692. Separate new profile root-site
requested byte denominators WC10 474650338/474651634, Count32
353870241/353870385, schema35 539849451/539849403. All profile observations
are complete, actual direct lex_flat→quote_at site, matching separate
runtime-stats receipt stdout. No claim of CPU/wall time, process memory
or native/production XSH performance. These are real selected donor/data
runs through the common XSH-authored mini compiler, not full XTS/XLD products.

## Exact full comparison and bounded interruption

`python3 run.py full` exit 0. All **35/35** archived chunk comparisons
byte-identical against the exact integrated post186 emitted Program output
and original summaries: **1,567** cases, **4,476** exact four-mode comparisons,
1,301 success, 189 runtime failures, two budget failures, 64 explicit
refusals, 11 original holds, zero errors. No old hold removed. Actual
selected complete Program and four-mode result/fuel receipts also match
the exact archive: 77 real source cases + seven ordinary refusal controls,
both default and forced routes (168 rows, eight invocations), all exact.
Full comparison JSONL SHA256
a00e542a9b402cc0389b8bd922e16d366827c076eb7d55802bfa064a93a56087;
selected JSONL ba8c5dac8193c2475366f2b66d26b1cad4fc8a3924940b53f2ede29e11978e2c.

`python3 run.py interrupts` exit 0. Four unsignalled ordinary runs
(original and treatment, default and forced) all status 0, exact
`completed\n`, empty stderr, private readiness marker. Four actual SIGTERM
tests to the just-spawned owned process, after private ready marker and 20 ms,
all status 3, empty stdout/stderr, no completion. Interruption receipt
SHA256 ab1a0539d02b7d26887805d9775e9e2019915425af092694744b51c13b4e71ce.
This is matched bounded outer process behavior, not a universal timing/
cancellation-cadence theorem. No unrelated host process was targeted.

The registered semantics and allocation gates passed. Preserve the source
factor for independent integration review, not a production/native speed
claim. No new full-library or language coverage claim. Exact source and
raw receipts are independently reviewable; see [reproduction](REPRODUCE.md).

Independent final read-only gate: reviewer verified the raw log statuses/
stdout hashes, 35 exact prior archive chunk pairs and aggregate counts,
all 168 selected complete mode/fuel rows (including explicit refusal and
runtime controls), lexical/source-span receipts, profile edge/denominator
calculations, all four completion and four SIGTERM observations with ready
markers, and sole private body diff against frozen source. No new replay,
universal cancellation theorem or native/latency claim. The independent
review is a scoped pass for this Lab-only factor.
