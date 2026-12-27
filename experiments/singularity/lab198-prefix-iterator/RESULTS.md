# LAB-198 — shared prefix iterator single-factor result

Frozen before candidate execution at branch checkpoint
`9a5928a98e757737199ea66478e48039f29539ca`, exact integrated LAB190
baseline `286e827887caceb6312b3ea5a2af7a3fd6b178f5`.
Prospective [registration](PREREG.md), exact pinned 4201 Linux x86-64
Crabc product pair, prior actual LAB190 raw archive
035167f4d270f6ae707f50fa74debb816c8fb1066293a7ce3aa1e5cee3b53f2b
reused as exact A/A and separate whole Program/fuel oracle. All 20
existing source/harness blobs exact. The sole source delta is cached
length and explicit checked indexed loop in public ordinary
`numeric.prefix_at`; candidate file SHA256
03727217178faf0526527efb6ae017fa27571dc55241a96a1f8ef1058a65c26c.
Every byte outside that helper unchanged, no lexer/fixed_at or
other common compiler edit.

## Direct and lexical semantics

First frozen `python3 run.py semantic` exit 0, four targeted checker
calls rc0/no JSON diagnostics/normal timing stderr. 4,784 direct
independent byte-prefix oracle cases (232 true, 4,552 false), per arm
and both default/forced, actual paired stdout SHA256
75842443f2760629d32214db8eb3c32a9fb88ab8e3ecb6bfa72681fff32ecce4.
Exact valid UTF8, interior byte offsets, empty, NUL, signed Int min/max,
negative/out-of-range, EOF and mismatch behavior. All 60 original +
13 independent complete Lexed sources per arm and route exact previous
archive bytes, including payload, span and refusal. Independent reviewer
verified all 16 raw check/source observations, exact source scope/remote
blobs, independent typed byte-prefix expected result for all 4,784 cases,
and both prior full Lexed archives. No malformed program execution.

## Actual allocation economics

First frozen `python3 run.py economics` exit 0. Every new whole
compile+cert-execute aggregate counts/instruction/fuel matches exact
archive output. Six independent runtime-stats and six complete separate
profiles; no dropped/omitted calls, exact same prefix and fixed-to-prefix
call counts, no observed recursive/nested prefix sites, same shared peek
children 672 attributed bytes. Conservative gate uses worst measured B
vs lower A, not medians or inferred savings.

| Cohort | A1/A2 whole requested bytes | B1/B2 whole requested bytes | Conservative reduction | Conservative tracked peak change |
|---|---:|---:|---:|---:|
| WC10 | 474652217 / 474652481 | 413615929 / 413615929 | 12.85916% | -0.00421% |
| Count32 | 353974728 / 353974968 | 301053818 / 301054682 | 14.95023% | +0.00717% |
| schema35 | 539546485 / 539546389 | 459021923 / 459021923 | 14.92448% | -0.00300% |

A/A noise and >=10%/<=5% primary gates pass, secondary bytes improve.
Actual requested events A1/A2 vs B1/B2 WC10 2549075/2549086 →
1730387/1730387, Count32 1614256/1614266 → 903780/903816,
schema35 2400826/2400822 → 1319968/1319968. Tracked peak bytes
WC10 951004/950804 → 950764/950764, Count32 558156/558196 →
558156/558196, schema35 798732/798692 → 798668/798668.

Separate profile attribution all matching dynamic counts:
fixed-to-prefix calls 44,390 / 42,912 / 64,949, all prefix group
62,910 / 54,624 / 83,096. Fixed-site inclusive bytes both repeats
A→B WC 225684100→182713928, Count 217729732→176190264,
schema 328484540→265613256. All disjoint prefix sites A→B WC
322671828→261774296, Count 279122932→226246248,
schema 423186884→342749304. Shared peek attribution 672 bytes
deducted only once for conservative lower bound; no nested
compile/lex_flat/fixed_at counts added. New separate profile root
allocation sums WC 413619306/413619306, Count 300950843/300950843,
schema 459324793/459324793, not substituted for plain tracker numbers.
The single loop factor contributed material savings, but most of original
inclusive prefix site attribution remains. No claim the entire original
bucket was range cost. Independent reviewer verified all 12 actual
new stats/profile outputs and denominators, exact current archive, call
counts, edges and conservative gate arithmetic.

No measured CPU/wall speed, process RSS, retained-heap, native or complete
XTS/XLD claim. This is the common Lab mini compiler only, on the original
exact registered source closure, not yet a combined LAB194 result.

## Isolated historic, selected and bounded interruption gates

Original frozen `python3 run.py full` and `python3 run.py interrupts`
both exit 0. All 35 old chunks complete Programs and comparison summaries
byte-identical to accepted post190 archive, 1,567 original cases,
4,476 exact comparisons, 1,301 successes, 189 runtime failures, two
budget failures, 64 refusals, all 11 original holds, zero errors.
Selected 77+7 actual whole Programs and four-mode result/fuel rows both
routes, 168 observations/eight invocations, all exact prior archive bytes.
Four ordinary outer completion tests exact rc0 `completed\n`, four
SIGTERM-to-owned-process after private readiness matched rc3 and empty
stdout/stderr, no completion. Bounded observed process interruption,
not cancellation-cadence theorem. Independent reviewer rechecked every
raw compressed output pair and hashes, complete counts/selected rows,
all eight outer receipts and sole numeric source delta; scoped pass.

This qualifies the isolated numeric-only mechanism. Composition with
the separately changed LAB194 parser/schema/VM must pass its exact
latest source and historical/default/elevated donor gates before any
merge. Isolated allocator results are not a combined LAB194 measurement.
