# LAB-202 registration — direct literal leading-byte guards

Status: running (private frozen experiment, no production promotion). Prior ID
collision check: exact remote quoted LAB-202 PR/issue searches and lab202 branch
search returned no matches at coordinator reservation; Lab AGENTS/roadmap/studies/
research format inspected at landed LAB201 commit 8e9b3d8fb7563f88ed37c268cf1ef64979851e71.
Root explicitly reserves LAB-202, distinct from GitHub PR #202. Sole lexer
writer, Stage1 explicitly released serial resource slot. No model spend or host.

## Question and measured motivation

Can the existing already-read leading source byte guard three *untouched*
ordinary b/p/g literal prefix branches with a material further reduction in
actual whole mini-compiler allocation, without changing complete output?
This extends successful LAB190/LAB201 semantics to new actual call sites;
LAB201 changed only fixed_at and did not change these three conditionals.
Read-only screen in SCREEN.md/scout.py/scout.json (SCREEN SHA b698e660c4fc7ccedfec28f64579a732bd67dcfe15a3b23bfe1560bf266a46fd).
Prior matched six treatment profiles: direct b/p/g calls 12230/9600/15735
(WC10/Count32/schema35), incl allocation 52182872/41029496/66820072 B,
22.028/32.486/33.993% of separate plain whole denominator. At most one
can match the already-read first byte per entering iteration; at least
8140/6400/10422 calls have impossible first byte (66.56/66.67/66.23%).
This lower bound does not assume distribution or equal call expense.
These are old measured inclusive site ceilings only; no predicted net saving,
no ancestor/descendant double-count and no old performance baseline reused.
Other parser classification/fixed helper/Stage1 pipeline work rejected/held
as independent mechanism; no second factor.

## Exact source and freeze

The prereg baseline is the frozen exact Stage1 private composition prepared
against landed LAB201, not a claimed already-landed Stage1 revision. All seven
source bytes and Git blobs verified against Stage1 combined-source-manifest.tsv
SHA 20884da0e9dfb7a3229eb0934cf478ccacf6226730b8288511f6a6f845d49409
and its COMPOSITION.sha256 SHA d8e779e6f63c6a8e5e759f0b943ca2cc01c1f9f86b7d55723ac68e8563d044a3.
Stage1 pipeline blob d4e3c1bef4653a7f37b0985629fc02b22e258018 SHA 8ca1c466ee53a346f57752e96545f6c32b330d835cb2201334bf7b2456f3325a,
schemas 6e93b656581531c9f3b34efbdb18ac50b4ff0bcd SHA 0ba36dd1848efa4ad5206624caff52804667e3978b9a19e91b6a8b4167a6c143.
Exact LAB201 lexer blob 65667d2c2a6e430e8820e95de9d543d70805dd7a SHA bd4ed552d91eed4b369fea0c1fc1927416461f9f58d143b3ca8620efa0a9b770.
Only treatment change is add short-circuit b==98/112/103 respectively to the
three direct b/p/g literal prefix conditions (three replaced lines, all other
bytes unchanged). Same full original prefix_at on survivors, original ordering,
raw/byte/path/glob/ordinary/error redirect/identifier and refusal precedence,
source offsets, payloads, EOF and UTF8/NUL behavior. No fixed_at or quote_at
re-edit, numeric, parser, schemas, pipeline, caller, table, new lexer, native or
runtime changes. Candidate exact Git blob 4a829353d121d262f9e1ef5dd7409f621fc5b72c
SHA 7a8fcd1eb51fd99e62183e83903c56a9c016ea3121d8e4cb5cb081075278a68d.
Patch SHA eb777dca96818f918cf48af0300f35d40708b8e99e9cea89aa63447003669c14.
Symless copies all source and official actual XSH pair pinned 4201fdd5, xsh
SHA 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
Fresh current exact remote Stage1 landing identity must match preview all seven
blobs before publication; if later changes affect relevant inputs, stop for
prospectively registered requalification. This prereg freezes 234 files in
INPUTS.sha256 SHA 38cab9b40593c2fccb1f9fa12fa90ce9c15e5f2001fb0994f857a5c2b8a2aea6,
controller SHA fab4277867ddf020c22a41c64b7a5bcbe2053ccb5da243d849262461a8bb9fc0.
Includes actual raw expected Stage1 receipts and all inputs; not relying on
future mutable writer paths. If any mismatch/refusal, keep receipt. No source
or oracle change post result, no retuning. A prospective harness-only defect
correction requires coordinator and add-only amendment before executing any
economics, preserving first failure and all expected semantic rows.

## Independent semantic experiment, first gate

Frozen source-only Python oracle (explicit literal/tag/payload/refusal examples,
byte spans via concatenated UTF8 lengths, not candidate algorithm or full lexer)
498 complete Lexed rows: 414 admitted including 42 diagnostic-only/partial cases,
84 whole-refusal cases. Exact lexeme spans, token tags/keywords, endpoint and EOF,
empty/nonempty arbitrary byte payloads, path/glob spelling, ordinary/raw forms,
UTF8+escaped unicode/NUL, adjacency and prior raw multibyte offset, truncated
prefix/unterminated, identifier/quote priority, comments, malformed ordinary and
byte/path/glob escapes or interpolation refusals. Separately 669 independent
ordinary byte-prefix rows over actual three spellings with interior byte,
out-of-range, signed-extreme offsets; 15 matches, 654 nonmatches. Oracle generator
SHA 405b7b79366fe98d1b7a41f3574df321353a10a0d5b985a40a5afeb45cbe.
Frozen direct-lex SHA 52cedd7edf64f0eff48076641d2c362cbd120e18707710b2fac30a5afeb45cbe,
direct-prefix SHA 59b4156fe140bd99dc6918be96709e4a30b25d3f865773218f49425210ad014b.
Actual both baseline/treatment, both ordinary/forced outer routes, full typed
JSON equality against independent oracle, no untrusted source executed (source
strings lexed as owned data). Old 60+13 Lexed, old 4784 prefix, old 4402 fixed_at
rows also actual exact Stage1 archived and independent existing expectations,
using prior private appended probe only in disjoint copies, all four arms.
Actual checker gates for both core and drivers before running. Every mismatch
stops, including independent expectation or byte-identical old outputs.

## Economic experiment, second gate only after semantic pass

Fresh matched ABBA on same exact Stage1-composed baseline and candidate,
three existing actual WC10 / Count32 / schema35 inputs, identical whole
measure.xsh compile+cert execution driver, fixed product/environment and
XSH_PREPARED_CACHE=off. Separate plain runtime-stats and full attribution
profile each arm, no dropped/omitted calls, complete aggregate stdout exact.
Count source-span-identified direct calls and inclusive allocations with graph
non-nesting; B direct calls <= actual A first site count bound. Report actual
site counts and whole requested bytes separately; no speed/RSS/retained-heap
claim. All guard cost included in plain whole execution alloc_bytes. Conservative
primary metric 100*(1 - max(B1,B2)/min(A1,A2)) >=10% *each* WC10 and Count32;
tracked peak worst B <=5% higher than lower A, A/A plain bytes spread <=2%.
Secondary schema35 whole bytes no worse than 1%, same peak and A/A gates.
No tuning if a gate fails; freeze negative. Plain stats denominators only, not
profile inclusive allocation or root estimates. Do not use prior LAB201 figures
as A/A. No CPU or wall latency conclusion. Scope exact mini compiler workloads.

## Full final qualification only after allocation pass

Complete 35 original historical chunks all 1567 source rows, both outer routes,
original four logical execution modes and explicit default4096 parity; exact
Stage1 accepted bytes including sole already-authorized scope-nested-type
superseding case. Preserve all remaining 1566 rows unchanged, 11 holds, no
reclassifications: 1302 success /189 runtime/2 budget/63 refusal/11 hold,
4479 mode comparisons per route, 5972 default==explicit4096 assertions.
The superseding immutable JSON changes only that original oracle refuse to
success (source bytes unchanged); exact accepted Stage1 archive verified.
Full LAB194 family 129 bounded source inputs at explicit4096 and16384 both
routes (516 observations), four fuel/type controls; all current Stage1 29 cases
at both budgets/routes, exact isolated historical scope row all four arms,
69 downstream compile-only TR gate (no execution), 20 owned check-only Program
controls and one legacy nested check-only control (never execute provided IR).
All 77 selected actual sources + seven refusals matched fresh baseline/treatment
both routes (336 full Program/fuel rows, four logical modes). Four matched
owned process ordinary completion and four private readiness SIGTERM matched
rc3, empty out/err; only just-spawned owned process, no universal cancellation
cadence claim. All exact current receipts and external oracle hashes archived.

Budget: root serial only, 1.5GiB MemAvailable minimum before each child and
RLIMIT_AS 1.5GiB; timeout180s/child; <=250MiB private disk; no host access,
network/cache mutations, model author calls, release or production. No arbitrary
retry of failed source/threshold. Gate order semantic, economics, full,
interrupts; any failure stop, preserve raw partial/negative. Independent review
and root verify eventual landed base and decide publication. Decision pending;
passing only the full suite qualifies this exact source-local Lab evidence,
not a native/full product or production performance claim.
