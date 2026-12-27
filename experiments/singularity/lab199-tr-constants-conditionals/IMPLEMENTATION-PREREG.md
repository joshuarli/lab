# Stage3 implementation freeze — exact unchanged TR closure

Exact baseline landed Stage2 #216 `18c8586fe348d34a1183bdef27f04ad27cf5a70a`,
all seven tested source blob/digests in `baseline-source-manifest.tsv` and
normal Git readback. Reviewer frozen 28 actual product source packet and
separate model disposition, 56 product observations (18 success,1 runtime,
9 checker-only each route), six valid product positives intentionally model
held; actual source/ref manifest verifies. Original 69 immutable complete
TR source/reference observations (selection LAB199) untouched. Four named
prospective scope positives previously model refused (record-constant,
typed-tail-if-else-if, actual-compare-alone, actual-subtract-alone); preserve
original raw product and prior refusal separately. No other previous
historical or Stage2 oracle change, no alias/typed-local/general range,
new representation, mutable global, host evaluator or production change.

Constant scope: after schemas, before functions, only actual schema-bearing
closed flat record literal atoms (Int, Bool, Str leaves; ordinary negative
Int literal), unique admitted schema and all named fields exact. No scalar
or nonliteral record initializer, dynamic or forward references, dependency
lookup, call/effect, or runtime global store. Parse actual preframed fresh
lexer token slice with ordinary unchanged parser bounds; reject invalid or
duplicate/colliding binding; lower static literal using existing typed
record-build code without evaluating. Source lexical local lookup precedes
constant lookup; each reference inserts same immutable typed IR. No new VM
instruction or Program fields, no const name special case. No-schema const
still refused via existing entry boundary. Stage3 only constant declarations
before pure function declarations; ordinary case body unchanged otherwise.

Conditional scope: schema-record-backed opt-in direct preframed Int RHS
`if Bool { Int } else { Int }` only; exact bounded old per-part parser,
whole source slice ≤96 tokens/≤16 opens/≤24 operators. Require both typed
Int branches, lazy control flow via existing jump-false-pop/jump, exact
Bool conditional, no general nested/value grammar, no-schema old direct
conditional refused by old parser. Chained `else if` reuse existing lexical
block parser's single-if mode (original actual tokens, no synthetic framing),
mark explicit if-chain node; lower only terminal schema-record-bearing Int
chain, inner simple terminal Int arms allowed as tail continuation. Preserve
ordinary old if/while/range/foreach/Str tail behavior and old no-schema Int
tail, unrelated simple terminal Int scope unchanged. Both branches must
terminate with typed Int or previously supported explicit control; preserve
existing typed CFG/init, lazy unchosen faults. No generic grammar cap shift.

Mandatory exact approved gate: 28 ordinary controls (12 successes,1 runtime
fault,9 malformed checker-only,6 explicit model scope holds), all 69
unchanged family wrappers actual typed expected, both 4096/16384 outer
routes and all four modes; ordinary default=explicit4096. Report any actual
default cap as distinct, no implicit scaling or arbitrary evaluator. Prior
Stage2 53+29 owned check-only raw exact and prior Stage1+superseding1+11
old holds, 35 historical chunks both routes, LAB194 516 bounded arms,
LAB202 direct/selected and ordinary interruption exact. Old LAB199 feature
and supplemental source census original raw retained, only four approved
new positive scope IDs superseded; any other change stop and report. New
actual ordinary emitted Program independent typed/CFG/init audit, owned
check-only negative transfer/branch/metadata controls never executed.
No runtime until explicit root serial grant and exact source manifest frozen.
