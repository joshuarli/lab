# LAB-70 preregistration — callable bounded expression parser
Frozen 2026-12-27 UTC before new oracle projection, queries or candidate
execution.

## Hypothesis and refutation
A genuine callable XSH expression parser over LAB63 lexical module
can build a structured, fully consumed source-span tree for simple
expressions: lower-case identifiers, decimal Int, true/false/null,
explicit parentheses, glued bare identifier calls (positional args,
optional trailing comma, nested args), unary ! and -, binary arithmetic
+, -, *, /, %, fallback ??, equality == !=, ordering < <= > >=,
logical and/or, for single-line bounded expression fragments. No
statements, semantics, types, effects, pipelines, fields/indices,
generics, command interpolation, multiline continuation, conversion,
pattern-test, other operators or runtime execution. Conservative
scope: at most one comparison token in full expression, no mixed
and/or without explicit grouping (may hold if actual policy differs;
use actual parser oracle); non-glued or computed callee refused.
Malformed inputs and scope-unsupported input must have explicit
no-tree/no-partial refusal. Correct precedence/associativity and
nesting chosen by actual published Rust structural query; candidate
node boundaries are lexical extents, not raw internal ArenaExpr spans.
Reject/inconclusive on mismatch or ambiguous/unobservable oracle,
report all such cases; no broad parser self-host claims.

## Independent oracle and pins
The official Rust/Lean lexer export at f23d8dd335403a39f7f0ddcffd64080f2a46a124
grammar/lean.rs:1275-1373 gives lexical spans, grammar tokens, literal
records, diagnostics; not an expression AST. GrammarCorpus.lean uses
Rust accepted/verdict + lookahead; not AST. Published exact static
Crabc4201 (revision4201fdd5ccafb958839a81aa25558a671ed31d9c) xsht
SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9,
xsh SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d.
Actual source from existing exact 4201 checkout:
- crates/xsht/src/cli/grep.rs SHA b20a357355645aadada6e21c14b591eb756287dcc483e5c2f783cc4728e0b9a1:
  parses pattern, actual Rust parser, matches non-synthetic arena exprs,
  reports per-file count (not raw tree).
- crates/xsht/src/grep.rs SHA6c64cdfc53b824c5585a6c8c707b149972d74fe8e213b80c5e9e808f81f2f724:
  match_expr_structural actual discriminant, exact operator, ordered
  left/right/unary/callee/arguments; find_matches_in_program:578
  visits actual arena; parse_pattern_expr:917 wraps let _x=pattern.
- crates/xsht/src/cli/syntax_tree.rs SHA04589e43429093a6932db9db067ef33bda0a083c9de6767a26e144b70d876665
  and src/syntax/inspection.rs SHAabced8baa609e6e74fe9b86b539720367d0afbfc42541af81c8b0acfcff28164:
  `xsht ast --format json` parser status/diagnostics, `--at BYTE`
  source CST group ranges, not expression AST nodes.
- src/syntax/grammar/operators.rs SHA415ddb1244ece11f737107797b9978cd8ffcd353c8b3b34494375d619a668c0a
  and parser/expr.rs SHA6c14516b2ddb74d1629e506b7f7d8c5986ea4342379e1839ea07f127fc2887ab
  candidate rules: fallback precedence1 right, or1 left, and2 left,
  equality3, ordering4, additive5, multiplicative6 left,
  prefix operand9, grouping records CST span around transparent
  arena expression; calls postfix. Candidate reads grammar rules;
  independent oracle alternative enumeration does **not** use
  this table or candidate output.
LAB63 result #78 merged into current lab; glob-lexer.xsh checksum
6758fdc69ce7eadef882b50630dc40851783ef224bab98ed90047019e63d03ca,
numeric.xsh1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343.
Create callable module from exact lexical source prefix before bottom
runner, export Token/Lexed/lex_flat only; no lexer logic change.
Official exposed exact artifact17950686698 Test52045849043,
preview1b96e3ae/tree3c57a51c ZIP SHA d8a6dbeb1a911a6e1dcb83a87973d08936ebcf2c154e33762763ad59bd8eaebe,
58,784,798B compressed, lexer-corpus.jsonl330,764,438B. Host Node24.24.0
SHA564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd
only selecting actual source bytes and querying actual parser, not
authoring/candidate precedence. No sealed or author model inputs.

## Fixed independent source selection
Read byte-framed JSONL once, only source rows named core/tests/ or
tests/ under official artifact, .xsh source or its ~N mutations,
exclude name containing held/sealed/codemode/bench (case-insensitive).
Use actual non-refused rows <=262144B. Locate lexical tag2 spelling
let/var/const at physical line start except spaces/tabs, followed by
simple tag0 identifier and actual '=' token tag34. Select exact source
RHS bytes from that '=' to newline/EOF or trailing actual comment,
excluding leading/trailing ASCII space/tab (source offsets recorded).
No extraction from strings, no evaluated code. Use actual token spans
within fragment, no re-lex in selector. Reject truncated partial tokens
or lexical diagnostic overlapping expression; keep empty/malformed
fragments if these came from actual rows. This is a standalone
**derived expression fragment**, not a claim parent multiline/source
program acceptance. Fixed wrapper `let _lab70 = ` + expression + LF
used only to ask published parser (not evaluation).
Bound <=160 bytes, <=22 nontrivia tokens, no newline inside expression,
<=5 binary operator tokens overall, <=5 explicit '(' opens.
Atom text restricted lower-case ASCII identifier [a-z_][a-z0-9_]*,
decimal Int [0-9]+, actual true/false/null. Allowed operator spellings
as above, parentheses and comma. Scope-unsupported separate class if
actual fragment contains expressly unsupported tag25/20/21/48 (dot,
bracket/pipeline) and other tokens may be outside grammar; <=22 tokens
and same bound. No source execution and no semantic context supplied.
Fixed first8 distinct exact fragments per group in artifact/token order,
dedup by source across group selections while recording membership:
- mixed-arithmetic: both additive and multiplicative token;
- left-chain: repeated/equal-tier arithmetic operators;
- right-fallback: at least two ??;
- fallback-mix: ?? plus other binary op;
- unary: minus/bang at beginning or after operator/paren/comma;
- groups: '(' at expression start or not preceded by bare ident;
- call: bare identifier glued to '(';
- multi-args: call and comma;
- comparison: any equality/ordering, at most one in allowed scope;
- logical: and/or, all same or grouped (scope refuses unparenthesized
  mixed logical by conservative rule if needed);
- simple-binary: exactly one binary operator;
- malformed: empty RHS, unmatched paren balance, trailing binary/
  unary operator/comma/open, or adjacent atoms (lexical heuristic only,
  actual parser decides);
- scope-unsupported: explicit unsupported token types above.
Selection independent of candidate and actual query results. More than
one comparison, non-glued/computed callee, unparenthesized mixing and/or,
unsupported identifiers/tokens explicitly out of slice; keep separately
with scope refusal where applicable. No adaptive replacements for scarce
classes. Record class counts, exact origins/source hashes; overlap
not independent cases.

## Actual structural-query oracle (precedence-free)
For each selected bounded fragment ask `xsht ast --format json` on
the fixed wrapper. Capture actual status + full JSON diagnostics and
stderr, record parser reject/refusal separately, do not fabricate
diagnostic code or assume lexer acceptance is parser acceptance.
For actual parser-accepted in-scope rows only, independently enumerate
all complete token interval trees using **no operator precedence**:
- single allowed atom -> leaf [source lexeme, exact token start/end].
- enclosing matched pair of parentheses -> explicit group over each
  alternative for full inner interval (transparent Rust AST pattern).
- for every depth-zero binary operator index (not part of group or
  call arguments), all left/right interval trees as alternatives,
  independent of operator rank or associativity.
- if first token unary !/-, all complete alternatives over remainder.
- direct glued bare ident calls: exact identifier followed by
  parenthesized argument intervals split at actual top-level commas,
  optional trailing comma, zero or multiple args, cartesian product.
  Nested calls appear through group/argument children. No computed/
  non-glued callee. Every alternative consumes every input token.
Use bounded memoization, <=128 possible alternatives per expression,
if limit exceeded explicit oracle hold, not adaptive. Each node stores
kind,text/operator,arity, lexical source start/end (from actual
official lexer span endpoints), for calls/group also delimiter spans.
Render each alternative into fully parenthesized structural query
pattern from actual atom spellings with operator grouping explicit;
normal Rust arena has transparent parentheses. Group nodes kept in
our source tree/lexical extent but rendering may normalize; if
multiple trees share same structural pattern and group ranges, hold
rather than resolve with candidate. Ask actual published
`xsht grep PATTERN <fixed wrapper path>` per alternative (batch same
pattern across files if safe). Require exact per-file one match of a
unique complete-shape alternative, and all other alternatives zero;
stderr/exit code strictly checked, pattern parse error means oracle
unqualified, not a negative match. No evaluating actual source; no
candidate-derived pattern or expected operator structure.
Actual root shape match covers all leaf tokens/ops (same leaf/operation
count; no strict subtree can match full size). This is full
**shape** matcher evidence for bounded subset, not direct raw AST
serialization. Exact lexical spans in selected tree from independent
official token offsets; verify prior lexer candidate tokens/spans
on source. Independently ask `xsht ast --at BYTE --format json`
for each actual '(' opening (prefix byte offset included); require
actual paren finding start/end matches selected delimiters (query
filters enclosing, choose exact opener). Candidate explicitly records
group/call delimiter extent and their projection. No claim raw
Rust arena expr spans equal because groups transparent. For actual
parser-accepted but no unique structural query or group evidence,
hold with exact reasons and counts, do not treat candidate output as
correctness evidence. For actual parser-rejected in-scope fragment
candidate must refuse without AST; for explicit unsupported candidate
must refuse even if actual parser admits. No query classification
derived from candidate output.

## Candidate and controls
Callable `parse_expression(source:Str)->Parsed` in separate pure XSH
module imports exact LAB63 callable lexer. Pratt parser with fixed
actual operator powers above, complete source consumption, postfix
bare glued positional calls, explicit groups, unary !/-, typed
prefix/preorder nodes {kind,text,start,end,arity} and explicit
refusal reason/empty nodes. Record group/call parentheses start/end;
atom/operator shapes and lexical span extent identical to independently
selected query tree. Scope caps same lexical predicate and max depth/
token/bytes to prevent recursion; unsupported and malformed refuse.
Runner compares exact lexer token projections and exact candidate
tree and delimiter span records on unique oracle accepted rows,
explicit no partial AST on rejected/unsupported, holds logged not
counted as qualified. No actual AST execution.
Mutant A collapses additive precedence to multiplicative (5->6)
without changing operand shape rules, tests actual mixed-precedence
query cases. Mutant B changes all arithmetic left-associative
right-operand binding to same power (right-associative); actual
left-chain query cases should detect shape mismatch independent of
candidate. Preserve fixed oracle, exact spans/fixtures; detect at
least1 intended group if available, else explicitly unqualified.
No other mutations, no fabricated source.

## Budget/decision
One official selection <=4min; <=8min actual structural-query oracle
batch one worker low priority, fixed timeout per subprocess <=15s,
no source evaluation or big compiler build. Three XSH runner
runs (candidate+mutants) <=120s, check/lint. Record exact source/
selector/query/manifest hashes, commands and all raw query receipts,
selection/missing/ambiguous counts and scoped successful comparisons.
Need meaningful actual mixed precedence, left assoc, grouped,
nested/call shape query controls and malformed/unsupported refusals
where exposed; absent classes explicit hold. Correctness of narrow
component only, zero differences on qualified cases; no full parser,
actual raw AST export, language semantics, compiled/native frontend,
performance or production promotion.
