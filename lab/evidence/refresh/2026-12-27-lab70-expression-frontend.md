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

## Outcome (2026-12-27 UTC): refine callable narrow parser slice
No production source change, build or actual expression evaluation.
Exact LAB63 lexer code transplanted into reusable module: remove
bottom fixture runner and unused runner types, export/document
Token/Lexed and payload types and lex_flat, change interior doc
comments to ordinary comments. Independently verified normalized
noncomment/non-export/non-runner code exactly equal to LAB63 source.
Pre-run corrections recorded append-only in pre-run.txt: byte-zero
Buffer lastIndexOf selector fix before parser queries (initial
and corrected exact selection SHA identical); check-required module
docs, result type name, tokenization whitespace, idiomatic lint-only
constructors/default and guard spellings. Source check and lint
all4 files green before candidate execution. Frozen oracle unaltered.

### Actual external query results
Byte-streamed all44,559 exposed rows, screened 7,554 eligible
nonsealed test source rows, 58,685 actual lexical RHS fragments.
72 fixed distinct expressions in 13 overlapping classes, not
invented synthetic expressions. Exact original source provenance
(index, name, byte start, source SHA) in selection-summary.json.
The selection is **standalone RHS fragment**, some malformed examples
are truncated at original line boundary in multiline contexts; do not
infer that their originating source program is malformed.
**228 actual calls to published xsht, 126 complete precedence-free
alternatives, 53 uniquely accepted structural query trees, 254 typed
source-extent nodes, 30 independently observed actual Rust CST
paren group spans.** Alternative query patterns use completely
parenthesized structures and original atom text; only one actual
Rust grep result matches the complete shape, all other alternatives
zero. We did not use candidate to produce alternatives or choose
matching structure. Group/call spans separately confirmed by actual
published xsht ast --at, node extents derive from official token
spans and Rust-selected structure; not a raw arena AST or proof of
internal Rust node span identity.
8 in-scope actual parser diagnostic refusals (all actual
parse.expected-token from wrapper ast), plus 8 explicit scope refusals
(7 parser-accepted, 1 parser-rejected). 3 explicit oracle holds, IDs32,
45,69: leading '-' pattern rejected by xsht grep CLI option parsing
(status2, exact diagnostic captured). Even ID69 has one positive
alternative but another query refused by CLI, so **not uniquely
qualified**. No adaptive repair or alternative substitution; candidate
accepts all three but these successes do not count. Direct raw AST
export remains unavailable. Preserve actual raw stdout/stderr/status
and each query in raw-oracle.jsonl.

### Callable XSH parser result
`parse_expression(source:Str)->ParseResult` imports exact callable
lexer. Bounded typed preorder AST with arities and lexical source
extent, explicit group/call delimiters, source-complete Pratt parser,
unsupported/malformed explicit empty AST. No feature evaluation.
**All53 qualified accepted exact: 254 nodes (155 atoms, 66 binary,
22 calls, 8 groups, 3 unary), 30 actual parenthesis span records;
16 explicit no-partial refusals; 3 oracle holds separate. Zero
token mismatches, shape/extent discrepancies, wrong admissions,
false refusals, partial refusals.**
Observed unique-query classes (overlap) include mixed arithmetic8,
left chain8, right fallback2, fallback mix2, groups8, call8,
multiargs8, comparison8, logical5, simple binary7, unary3 (other3
held). Operators in qualified tree: +23, -6, %3, *7, /7,
and4, or1, ==5, !=4, ??6, unary -3. Neither ordering < <= > >= nor
unary ! had positive unique coverage in this selection; explicit
unqualified axes, no invented fixtures, no broad complete grammar
claim. Actual source IDs67,68 both uniquely selected right-assoc
fallback call-chain structure, independent oracle.
Mutant A additive power 5->6: exit1, exactly3 shape/extent errors
(IDs19/35/43 all mixed-precedence controls), no other diff.
Mutant B arithmetic right-operand min=power instead of power+1:
exit1, exactly6 shape errors (IDs35/36/37/38/39/41 all left-chain
controls), no other diff. Both mutations one-site, fixed actual
oracle unchanged; no alternative based on candidate output.
Wall times0.303s/0.362s/0.309s are qualification observations only.

### Reproduction and exact hashes
Use pinned 4201 xsht/xsh, host Node and actual exposed ZIP above;
same commands on isolated scratch (only reading source fragments).
The checked-in reusable modules, selector and actual oracle runner,
compact query cases and raw receipts are under `lab/singularity/lab70-expression-frontend/`.
Replay all actual queries:
```sh
unzip -p "$official_zip" | node select.mjs > selection.json
node oracle.mjs "$PWD" "$xsht"
jq '[.[]|{id,source,groups,tokens,oracle,why,tree}]' oracle-cases.json > runner-cases.json
XSH_MODULE_PATH="$PWD" "$xsht" check lexer.xsh numeric.xsh parser.xsh runner.xsh
XSH_MODULE_PATH="$PWD" "$xsht" lint lexer.xsh numeric.xsh parser.xsh runner.xsh
XSH_MODULE_PATH="$PWD" XSH_PREPARED_CACHE=off "$xsh" runner.xsh runner-cases.json
```
For offline repeat without parser queries, `oracle-compact.json`
has identical actual query case JSON data; same jq projection produced
byte-identical runner-cases.json, separately verified. Full selection
JSON, generated wrapper files and duplicate formatted oracle output
regenerated, not checked in. Mutants: create separate directories
with exact lexer.xsh/numeric.xsh/runner.xsh, copy parser.xsh with one
of these replacements; XSH_MODULE_PATH set to each directory, same
runner-cases:
```sh
sed 's/return 5 when op in \["+", "-"\]/return 6 when op in ["+", "-"]/' parser.xsh
sed 's/let right_minimum = if t.lexeme == "??" { precedence } else { precedence + 1 }/let right_minimum = if t.lexeme in ["??", "+", "-", "*", "\/", "%"] { precedence } else { precedence + 1 }/' parser.xsh
```
Hashes:
- select.mjs bb396239a3f45a576a1f2d6773db2fc0dd57ad040386e277135a8a087bd28e9a
- selection.json ab64d01cf1b74db8a36d9dd2842fca198cb27cef5c3bc9eef419e610a2a40eea
- selection-summary.json 399a662cbed4d71ef3c448dde7cf23d641b9f81803b40ab0459fe8e4dc441f55
- oracle.mjs f8a55fd0875237a43971d33020e9bf00ed3a11ea7ac9a678eda7ccd8a60b4a3a
- oracle-cases.json e5842ff5ce0748cd392fba75a53442b8a1024cbef325dbfb05f94ec72507c07d
- oracle-compact.json 29a16980780e354f83cec187e4bbc8ce9df7c93d52549dfb3d6526d92cdd0c18
- raw-oracle.jsonl 9d035239771713ac15b6fe531737d4d35fd4c65448384227fed3190ddf424ab3
- runner-cases.json 3846bd8b4489172a7dfd39ce711e8fb2dc5556d0fbda975fd815874f44379c5e
- lexer.xsh 921ade11e774b353dbc5f324604aa7d8204d09418e5b5b910d8bf2662b3a16c0
- numeric.xsh 1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343
- parser.xsh 3958f572e64d8ae9d29ddfa6beec43914e24ba7823578046d344625b4f68b737
- runner.xsh 831e65e3ccaa88dc4667754625dfe60e815baf2263d1a7a34bc18ad12c2178e8
- positive.stdout 480338f33aec45109d37b00339764457f3a05e6fec110e85aa13e1872d4a8de2
- mutant-precedence/parser.xsh 42e4619a9173b1ace96aed8804fcb58aefed83777e3cc36280d077cc84f8fea9
- mutant-precedence.stdout cb2331141b49617657351069e7aa72ac4f6f75ea97798b1c1d0a50260387db10
- mutant-associativity/parser.xsh 45f422255c274e018ccc9e96dba3b0d488486b15bcef4694c8a77ed6227053
- mutant-associativity.stdout f9fc3915f69674ff5d49f2a7c59b51e847e8b249174cfe49a6d3c552ea26af61
- pre-run.txt 201ad95e790fb2e3a8549c13972962568ec1aa7a4b99d9c2c0ab3cf3ea812f5b

Refine independently qualified callable expression slice. The actual
query-based structural oracle works well but raw expression AST/arena
span export still missing and leading-dash query CLI transport
produced actual holds. Need stronger parser grammar/fixture coverage
(e.g. entire statement bodies, ordering, unary !, nested computed
calls, richer expressions and real AST export) before full frontend/
native/self-host conclusion. No production change or promotion.
