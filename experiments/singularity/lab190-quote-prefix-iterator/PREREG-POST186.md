# LAB-190 post-LAB186 residual gate and isolated trial — frozen before candidate execution

Decision rule, mechanism, source scope and 60 lexical source witnesses follow
[the original preregistration](../../../docs/research/LAB-190-quote-prefix-iterator.md)
(merged standalone source-only registration #193). The actual LAB-186
token-reuse factor landed at Lab `fb65d094b9a00424f1a275cb70694b2240190518`.
No repeated pre-token-reuse attribution, no second lexer, no production or
native compiler work. Candidate only replaces the private `quote_at` body
in `lab/singularity/convergence/lexer.xsh` (patch SHA256
`920b9f1276e7835d9a57feff1c331b7720ded0971011249a136ee2f080e33d1b`;
candidate complete lexer SHA256
`ffd0c0cdeddbd9e81f3592b7921c8632ad13edee5868e9268074f8eff7bfa413`).
Its 819 byte-class model and direct helper witnesses are separate from the
actual full Lexed and Program oracles. The helper is private in production.
No token reuse, parser, scanner branch order, byte/string/raw parsing,
numeric, diagnostic, fuel or verifier rule changes.

## Exact integrated A/A identity and receipt reuse

Revalidated all 18 compiler closure / experiment-harness Git blob IDs of
the local LAB186 treatment against the integrated revision. Lexer SHA256
921ade11e774b353dbc5f324604aa7d8204d09418e5b5b910d8bf2662b3a16c0,
numeric 1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343,
pipeline 79905f84e1380e85e601a03ea8bde4aa7a51f28e8d19cdad42d32cc4ca4dbbd3,
control parser 14e75b5cf2abda8a798014310cb7314ba6e40abdd74ff216693ff0fb202268d2,
measure script e139ba6f6b083ca15497117ec4ec1ce8c32bcb9b64156ad3ae26e3be70a3e3c8.
Exact pinned runtime 4201fdd5ccafb958839a81aa25558a671ed31d9c;
Linux x86-64 Crabc xsh SHA256
67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
Real WC10/Count32/schema35 frozen inputs match all original LAB190 SHA256
pins (6e4019e73d48e480895403ceb81547e981ce719f3d1c3e747064b1fe8330c48c,
6e7aefe1af86fcaf0ef89ae0b12bae429b1dd24786fef5b5542d94c20e3331bc,
8a1d6f526ab9bc842b42f9f244f08e0895338da85ceee6938d5e0e36b821dd04).
Original full corpus frozen-inputs.tsv SHA256
d5649e43ccb12bbb586c224513ea2f310f242d9203dba5fab4b8a49449aaf7a9.

The integrated, durable [LAB186 actual receipt archive](../lab186-token-reuse/receipts.tar.gz)
Git blob 4189e8b33df5f8364e5e0c26edeb676f517accb2, SHA256
8ef0cd730760829f0b261363380ff0d324f3ab4524ea7e4d8f093a1dbb850aba matches
the existing local archive. Its two independent treatment measurements B1/B2
are the exact integrated A/A arm of this new single-factor trial. No need to
rerun a conclusively identified immutable baseline. The actual `whole` arm
is compile + cert execution. All six profiles complete, zero dropped/omitted,
status 0, sole lex_flat→quote_at edge at original definition span
2798..3036 and callsite 19999..20019, stdout byte-identical to respective
whole runtime-stats receipt, stderr empty.

| Cohort | quote_at inclusive bytes (both) / calls | independent whole runtime-stats bytes A1/A2 | share A1/A2 | A/A whole bytes change |
|---|---:|---:|---:|---:|
| WC10 | 179367012 / 4070 | 652976077 / 652976077 | 27.469155 / 27.469155% | 0% |
| Count32 | 141037572 / 3200 | 494189900 / 494191916 | 28.539145 / 28.539029% | 0.000408% |
| schema35 | 227605532 / 5167 | 765827985 / 765827841 | 29.720190 / 29.720196% | 0.0000188% |

Separate profile root-site denominator A1/A2: WC 652978014/652979502;
Count 494108509/494109157; schema 766151023/766150951. Do not sum inclusive
child allocations into either denominator. The primary residual criterion
≥15% in both real cohorts and A/A variation ≤2% passes. The measured
stdout here is aggregate counts/instructions/fuel, not complete Program JSON;
the same archive separately contains all 1,567 exact Program rows and
comparison summaries, and the selected complete Program/mode-result/fuel
records. Reuse those exact treatment bytes as A arm of semantic comparison,
verify archive and each fixture digest before use. This is a new trial, not
claim of reproducing unavailable previous coordinator raw measurements.

## Candidate run, controls and stopping rule

Execute in an isolated fresh work tree, serially, actual MemAvailable
≥1.5 GiB before each child, RLIMIT_AS 1.5 GiB, ≤180 s per process, ≤250 MB
working storage. No overlapping heavy test/performance suite, no CPU/wall,
RSS, native or production performance claim. Continue only with valid exact
pins. No thresholds retuned after results. Steps:

1. Verify checked source and finite 819 pure model. Compare the entire
   actual Lexed including every token/span/payload/diagnostic/refusal across
   both arms and both runtime routes for original 60 sources. Add 13
   independently predicted ordinary source controls (including rejected
   unsupported f/fp at start and Unicode offset, earlier admitted quote
   branches, EOF, near-miss longer identifiers, comments). Verify the stated
   independent admission/refusal and selected byte-span controls. No malformed
   source is executed. Test-only copies expose private quote_at under a
   separate doc comment, with 1,638 actual predicate witnesses (819 finite
   byte-class suffixes at offsets 0 and 2) and independent literal-prefix
   expected Boolean values, default/forced both; production stays private.
2. Exact same whole runtime-stats two treatment repeats and two complete
   independent profiles on WC10, Count32, schema35, with identical output
   and actual quote_at edge. No stats/profile denominator mixing.
   Conservative promotion: worst B bytes vs lower exact A bytes ≥10%
   reduction and worst tracked execution peak vs lower A peak ≤5% increase
   **in each primary cohort**; secondary schema allocation must not regress
   >1% (secondary existing semantics still exact). On gate failure stop and
   archive negative, no optimization or threshold adjustment.
3. Run all old 1,567 cases in candidate with original 4,476 exact four-mode
   comparisons, original 11 holds. Require byte-identical full emitted
   Program and summaries to exact archived post186 output. Run selected
   real and refusal cohorts with complete Program/Fuel/four-mode results,
   both default and forced, byte-exact archive match. Existing standalone
   parser and negative refusal behavior unchanged, no new malformed IR work.
4. Match existing `interrupt_runner.xsh` on actual owned WC10: one normal
   completion per arm/route, one per arm/route SIGTERM after a private
   readiness marker, require no completed output on interruption and
   identical status/stdout/stderr per route. This is bounded outer process
   interruption evidence, not a proof of polling cadence or arbitrary races.

The registered run driver is `run.py`, SHA256
64332be9cd2d24a367262774a9fb10e6a97a2f17ac42c4ca0e.
Frozen source/control data:
`lex_compare.xsh` 97c26ff188aafedf520473893b3d52ebb08fc416b22114c373a47dad4beb3939;
`quote_compare.xsh` 45aa47285b4b3f4564702615bab68a4d7b559781130f0db8c739a07306109aa8;
`finite-actual.json` 5e5cf65ad327d873983ff36fb50b26b39e596ce219a8fb9671995c88eecedab3;
`independent-lex.json` 36a3eb359795bcc396be50e3b2de68f68f5c1df1f97ae90040b93d023b3be6b3;
original `lexical-controls.json` 07454ab5e0f4b4bba0aa70e7f62ac0930c8d77fa35106071e37bac96c4ff2850;
original `finite_oracle.py` 05c466e03d223d8512cd622a120b4665c46a573844b6991028318ea490bc4421.
Test-only lexer copies SHA256 baseline
3a8a3a1944c50111ea885f4efbc6c0f2dadc3dc061e4891a71ed5a4f6e4a9a72,
candidate 75b66b9e227111c1d8efa339a062d9a22d905c09434e37be9b49e64c7a02fcff.

Frozen before execution. If any check fails, keep raw failure and explain
rather than silently repairing; any harness-only correction must separately
preserve its original failure and record exact scope before rerunning.
