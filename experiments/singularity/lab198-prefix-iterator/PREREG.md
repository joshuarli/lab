# LAB-198 — shared prefix iterator representation, frozen prior to execution

The common source and actual profile after LAB190 landed:
Lab `286e827887caceb6312b3ea5a2af7a3fd6b178f5`.
All 20 existing baseline closure/harness Git blobs locally revalidated
against that exact tree. Only the one exported ordinary byte-prefix helper
`prefix_at` in `lab/singularity/convergence/numeric.xsh` (definition bytes
1156..1335, source SHA256 1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343,
Git blob eaac883b8720e997ee0def3a8649c0b69d454cff) may change. Lexer
post190 blob d8977807843a241dea3d59c648b7d7226f1030e0, SHA256
ffd0c0cdeddbd9e81f3592b7921c8632ad13edee5868e9268074f8eff7bfa413,
is unchanged, including the new quote predicate and original fixed_at
dispatch. Pipeline, parser, schemas, native and production XSH stay
unchanged; LAB194 owns its separate modules.

Hypothesis: explicit cached-length checked indexed loop instead of the
existing `for i in range(suffix.byte_len())` reduces material actual whole
allocation traffic. It could fail if observed allocation comes from
call-boundary work rather than the range iterator. No source-only claim
of cause or saving. One candidate exact [patch](candidate.patch) SHA256
ea1150cf0ae03f341056caac068140979fa5ac10626648af59c0c444475b91dc,
candidate numeric file SHA256
03727217178faf0526527efb6ae017fa27571dc55241a96a1f8ef1058a65c26c.
Preserve same byte comparison, actual peek semantics, monotone index,
same early return on mismatch, `at+i` checked arithmetic, empty suffix
behavior, original order and UTF8 byte granularity. No specialized token
names or dispatch, no first-byte shortcuts to skip ordinary expected
semantics. No new dependency, layout, ownership, proof or runtime change.

## Prospectively selected actual evidence and denominators

Existing [LAB190 raw archive](../lab190-quote-prefix-iterator/receipts.tar.gz)
Git blob ab6dd2372e6f9fc7259d393055ad6d170b08957d,
SHA256 035167f4d270f6ae707f50fa74debb816c8fb1066293a7ce3aa1e5cee3b53f2b.
Its two exact treatment repeats B1/B2 are this trial's immutable post190
A/A arm; source/harness revalidated after integration. Same actual official
4201fdd5ccafb958839a81aa25558a671ed31d9c released Linux x86-64 Crabc pair;
xsh 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
Exact real WC10/Count32/schema35 fixtures SHA256
6e4019e73d48e480895403ceb81547e981ce719f3d1c3e747064b1fe8330c48c,
6e7aefe1af86fcaf0ef89ae0b12bae429b1dd24786fef5b5542d94c20e3331bc,
8a1d6f526ab9bc842b42f9f244f08e0895338da85ceee6938d5e0e36b821dd04,
measure.xsh e139ba6f6b083ca15497117ec4ec1ce8c32bcb9b64156ad3ae26e3be70a3e3c8.
Whole arm compile + cert execution; measured aggregate output exact,
separate raw whole Program/Fuel and all old corpus chunk outputs
in the same archive, used for semantic comparator. No prior baseline
re-run or extrapolation to complete XTS/XLD.

All six A/A profiles complete attribution, no dropped/omitted calls, zero
execution status, aggregate stdout exact matching plain tracker receipt.
Strongest callsite `fixed_at→prefix_at`, lexer call-site bytes 2743..2783,
aggregated three fixed_at caller edges, dynamic call count and inclusive
allocations identical each repeat. Across all distinct prefix_at sites
(no recursion or nested prefix calls) only two shared child peek sites
with total 672 bytes (other zero). Deduct entire shared child sum
conservatively once, yielding a nonnested lower attribution bound,
not an exact exclusive counter or saving estimate. Never add parent
fixed_at/lex_flat/compile inclusive rows to this group.

| Actual cohort | Fixed_at→prefix_at calls / request count / inclusive bytes | Direct conservative lower bytes | All nonnested prefix sites / calls / requests / inclusive bytes | Group lower (whole cap) |
|---|---:|---:|---:|---:|
| WC10 | 44390 / 837744 / 225684100 | 225683428 (47.547%) | 8 / 62910 / 1189847 / 322671828 | 322671156 (67.981%) |
| Count32 | 42912 / 808673 / 217729732 | 217729060 (61.510%) | 7 / 54624 / 1031460 / 279122932 | 279122260 (78.854%) |
| schema35 | 64949 / 1223256 / 328484540 | 328483868 (60.881%) | 9 / 83096 / 1568050 / 423186884 | 423186212 (78.434%) |

These observed inclusive site magnitudes bound a possible contribution,
not expected treatment savings. Per-site profiler overhead is not
necessarily zero even when aggregate root and separate plain tracker
denominators closely agree.

| Cohort | Plain runtime-stats whole A1/A2 | Separate profile root-site bytes A1/A2 |
|---|---:|---:|
| WC10 | 474652217 / 474652481 | 474650338 / 474651634 |
| Count32 | 353974728 / 353974968 | 353870241 / 353870385 |
| schema35 | 539546485 / 539546389 | 539849451 / 539849403 |

A/A worst change relative to lower bytes is below 0.000069% for each,
aggregate profile root difference <0.057% vs plain stats. Site accounting
is from independent profile runs, no CPU/wall latency inference.
Separately profile top-level compile and execute_mode inclusive B1 values
WC 417250052 and 57297996 (prepare_mode 28103728, run_prepared 29170512
nested); Count 337542974 and 16264100 (13628624 and 2608200 nested);
schema 516983220 and 22741492 (21133832 and 1579904 nested). The factor
targets the compile path, not private prepared/native execution reuse.
Profile root sums are *observed* roots only; plain whole stats gate actual
requested allocation, not RSS, retained heap or speed.

## Frozen trial and rejection

- Small semantic gate prior to heavy slot. Direct independent Python bytes
  oracle frozen `generate_prefix.py` SHA256
  08d8b230dec9cf8ba876dc3241e9f51004a18018cf94545204859d3e55deb698;
  `prefix-actual.json.gz` SHA256
  a66152790f70c081e71b6f0f9c57800d2cee984caaf379785885da23b0f91af9
  decoded exact input SHA256
  048d57063fd21f3234f97733887ad2306dc656379c999d530ca0597646faae05.
  4,784 cases (232 true/4,552 false), including empty, mismatch/EOF,
  multilength prefixes, NUL, Unicode valid UTF8 source/suffix at every
  byte offset (including interior), negative and out-of-range, signed
  Int min/max. Exact pinned `xsht api method:Str.byte_at` declares
  nonnegative byte offsets independent of UTF8 scalar boundaries; negative
  and out-of-range return null. A nonempty suffix byte is always valid,
  so invalid source offset mismatch at first observation; empty prefix
  vacuously true, no offset evaluation. Test actual ordinary exported
  helper through `prefix_compare.xsh` SHA256
  36d23d4be916d9682c8a2b5dba69e6d4d311d6c336aceb275c011378c418f2d4
  on both original and candidate default/forced, exact expected Boolean,
  exact paired stdout. No malformed program/IR or substituted evaluator.
- Original full Lexed 60+13 source controls each arm/route; complete exact
  raw archive stdout comparison, including spans/diagnostics/payloads and
  refusal. Four checker calls exit0, no JSON diagnostics, only normal
  timing stderr. No parser/lexer body changes.
- Serial heavy slot only after ongoing LAB194/LAB197 work releases it.
  Actual MemAvailable≥1.5 GiB before child, RLIMIT_AS 1.5 GiB, 180s per
  process, <250MB working disk, no heavy build, no concurrent measurement.
  Whole independent runtime-stats B/B two new repeats, independent full
  profiles, same output and fixed/prefix call counts; complete profiles,
  separate denominator, no inclusive double count. Conservative worst B
  bytes vs lower A ≥10% decrease in both primary cohorts, worst tracked
  peak vs lower A ≤5% increase in each, A/A≤2%, secondary schema allocation
  no >1% regression. Stop/negative archive if any gate fails, no threshold
  tuning or second factor.
- On measured pass, candidate-only full 1,567 old programs / 4,476 exact
  comparisons / 11 holds, byte-exact complete Programs and summaries vs
  already accepted post190 archived results; selected 77 real +7 refusal
  complete Program/mode result/fuel default/forced, no lost cases or new
  errors. Original frozen-inputs.tsv
  d5649e43ccb12bbb586c224513ea2f310f242d9203dba5fab4b8a49449aaf7a9.
- Repeat existing bounded actual outer interruption controls exactly,
  four unsignalled completions and four SIGTERM-to-owned-subprocess after
  private readiness, status/stdout/stderr match per route, no completion
  on signal. Bounded observation not universal interruption theorem.

Registered driver `run.py` SHA256
e0f85f060ac06262daffd50f1f962ce4d99814bdee0ecc127dcd9513090993f5.
Freeze before candidate execution. Preserve raw failure and distinguish
harness-only corrective amendment from mechanism or threshold; no silent
retry or new hypothesis. Independent reviewer source/receipt audit before
integration; no production or native change, speed, RSS or complete library
claim. If integrated common baseline changes while this lane is tested,
qualification is exact to 286e8278 and receiving composition needs separate
owner-controlled revalidation.
