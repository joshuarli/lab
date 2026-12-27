# LAB-24 preregistration — XSH numeric lexer subroutine
Frozen before reading or extracting numeric artifact rows (2026-12-27 UTC).

## Hypothesis/disproof
A typed XSH pure byte scanner can reproduce the existing Rust/Lean numeric
lexer's complete token boundary and lexical error behavior given the actual
numeric token start. No mismatch is permitted for covered rows. The
candidate must refuse out-of-contract non-digit starts. A deliberately
broken octal diagnostic rule and incorrectly ordered duration suffix must
be detected by the existing exposed corpus. This is deterministic behavioral
qualification of a component; not numeric value parsing, full lexer,
self-hosting, proof or performance qualification.

## Exact inputs and authority
- XSH production reference `f23d8dd335403a39f7f0ddcffd64080f2a46a124`.
  `src/syntax/lexer.rs` SHA-256
  `304f9a0c1e7202e6b9e6db76269fdbe529fbc859c318d46188f147870e4a8a75` (same as
  published 4201fdd5); `src/syntax/grammar.rs` SHA-256
  `363801fe6a7e314e2a062f1f20abf24ec426700dce58e129b32f27b7ebaad90a` (same).
  `src/syntax/token.rs` SHA-256
  `c8fd192f1dbeb0a0c1f778f8bf4ae57237a68feb264bfb71bf4378530a100f85`,
  `src/syntax/grammar/lean.rs` SHA-256
  `707d16ddfbfe1ccf865ae17044793590177eea4750654613db3fff5484af168c`.
  Oracle Lean `formal/Xsh/Syntax/Grammar/Lexer.lean` SHA-256
  `55f1b34c4b3180cfad8bb68d7a87c4e2cdda736e65932a6c86d27533a6ab5315`;
  lexerRustDigest BLAKE3 `19c39168b7b26ae6c35430b905c67d3632b0ca1b8706ca4f9752d42bec5ded6e`.
- Official GitHub Actions `lean-corpus-lexer` artifact ID 17950686698 of
  XSH Test 52045849043; exact synthetic preview
  `1b96e3aeb5db9141e9395d629dc8f6e9c94e3e6d`, tree
  `3c57a51c013bc81396b784a755eea2fa7ea68334`, ZIP 58,784,798 bytes,
  SHA-256 `d8a6dbeb1a911a6e1dcb83a87973d08936ebcf2c154e33762763ad59bd8eaebe`.
  Actual Rust/Lean lexer/grammar job completed success. #1711 unrelated
  feature-only `read.rs` patch leaves lexer, grammar, token table and Lean
  definitions unchanged. Verify archive size/checksum and use exact ZIP
  member containing corpus JSONL; stream, do not fully extract archive
  or execute any corpus entries. No private/sealed evaluation inputs.
- Existing published x86 static Crabc4201 XSH SHA-256
  `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`,
  XSHT SHA-256
  `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`;
  verify before/after, no rebuild/consumer repin. Candidate arithmetic
  uses existing safe typed XSH, not any new language/runtime feature.

## Exact selection and oracle (predeclared)
The exposed official Rust writer outputs one JSONL row containing name,
source, refused, tokens ([tag-index, keyword-index, start, end]),
diagnostics ([code, start, end]), other grammar fields. Use
`TokenTag::ALL` indices 3 Int, 4 Float, 5 Duration. Do not use text-level
regex to infer numeric token starts. Select non-refused rows only with at
least one numeric token, and source UTF-8 byte size <= 262144. All actual
edge rows named `number-edge:`, `edge:`, `literal-edge:`,
`spec-edge:`, `doc-edge:` and all representative `pair:` rows satisfying
that predicate; first 64 ordinary repository source rows whose name ends
`.xsh` in artifact order, first 64 mutated repository source rows ending
`.xsh~0` in artifact order, and explicit `core/lib/awk.xsh` if eligible
and not already selected. No adaptive replacement of failing rows. Stream
and preserve artifact order, unique row names. Report selected groups,
counts, digest, and excluded refused/oversize/noneligible rows where
observable. The full corpus is not claimed.

For each selected row project actual numeric tokens with oracle tag/start/end
and all numeric lexical diagnostic rows of codes `lex.invalid-octal`,
`lex.invalid-float` at that exact token start, preserving order and spans.
Count any numeric diagnostics at other offsets (e.g. nested fragments) as
out-of-scope rather than silently treating them as passed. The oracle
token end determines exact received lexeme from original source bytes,
and XSH independently computes candidate end + lexical bytes. Preserve
numeric source offsets as UTF-8 byte positions, not scalar indexes.
Report actual number of numeric token starts after a non-ASCII byte and
require at least one. Require positive counts for all 3 token tags, both
numeric lexical diagnostic kinds, ordinary/edge or pair groups. If not,
inconclusive; do not select extra unregistered inputs.

Implement typed pure scanner with start offset supplied, return
`{tag:Int,start:Int,end:Int,lexeme:Str,diagnostics:List[...]}?` (none for
negative/out-of-bounds/non-ASCII-digit starts). Mirror actual semantics
without copying Rust control/ownership: octal 0o valid digits and bad
ASCII name continuation, decimal fraction only if dot followed by digit,
optional signed exponent with required digits, longest-first
duration prefixes (ms,s,m,h) even before following name characters,
size suffixes KiB/MiB/GiB/KB/MB/GB only if no ASCII name continuation.
No semantic literal parsing or other tokenization. Compare actual
candidate tokens, byte spans and diagnostic code/span in exact order.
Use ordinary typed file-driven XSH source, not interpreter eval. Small
invalid-start control for negative/EOF/non-digit inside known test string.

Negative control: derive a separate test-only mutated candidate by both
removing the no-digits-after-0o diagnostic and using duration suffix order
m,ms,s,h (wrong for ms). Replay same projected inputs or exact edge/pair
subset of them; require mismatches covering invalid-octal diagnostic and
duration length. Do not change target/oracle. Report mismatch totals and
category witnesses, and original candidate remains exact.

## Budget/stops
One artifact download with checksum, one sequential selection of existing
data (<=4 min), at most 3 candidate execution attempts including one
negative arm; one exact source check on each. <=120 s per interpreter
execution and <=6 min processing aggregate excluding artifact transport.
CPU low priority, no compiler/link/model calls or other active writer.
Stop and record actual blocked prerequisite/failed invariant, not silently
alter scope. No current XSH source changes, no production or full frontend
claim. Independent result may reject.

## Decision rule
Refine toward the next bounded frontend component only when actual source/
corpus pins, coverage/control counts, entire selected-row tag/start/end,
lexeme and diagnostics exactly match, both negative mutations are detected,
and no unapproved execution/policy change. Any discrepancy -> reject or
inconclusive with exact identities. A success only establishes numeric
token subroutine behavior at oracle starts on this exposed subset. It
does not establish token boundary discovery, full lexer/parser/Lean
equivalence, native speed or replacing Rust. Production qualification
would require full frontend corpus, lexical diagnostic rendering, native
execution, type/lowering semantics and the existing roadmap owner decision.


## Execution deviations (append-only)
- Initial candidate source check before reading any corpus rows rejected detached `else` on three disjoint counting branches. Corrected only these disjoint counters to independent `if` statements; second exact source check passed. No candidate scanner semantics, selection, oracle, thresholds or execution-attempt budget changed. Record the extra pre-run source check rather than treating the first as successful.

- Official writer's representative pairs reuse descriptive names when several texts share a tag (e.g. `pair:Amp:Int` appears three times). Selector processed all 44,559 rows, selected exactly 1,696 eligible rows but names are only 464 distinct, so the predeclared unique-name assertion failed before candidate execution. Preserve **all 1,696** rows and their original order, with unique zero-based artifact row ordinal plus original name as identity. This repairs an oracle identity assumption, not the selection, scanner, expected result or thresholds. No deduplication, replacement, or candidate result seen. Record precise ordinal in comparison diagnostics.


## Results — completed

Verified official ZIP size 58,784,798 and SHA-256 exactly
`d8a6dbeb1a911a6e1dcb83a87973d08936ebcf2c154e33762763ad59bd8eaebe`;
ZIP integrity test passed, sole member `lexer-corpus.jsonl` is 330,764,438
uncompressed bytes. Artifact ID 17950686698 in
[Test52045849043](https://github.com/laputa-systems/xsh/actions/runs/52045849043)
on exact preview 1b96e3ae/tree3c57a51c; required Rust/Lean corpus comparison
job succeeded. No rebuild to obtain oracle, no corpus source executed.
Archive retained in experiment workspace; reproducibility uses exact
artifact ID/digest or regenerating from its recorded source tree with
`write_lean_lexer_corpus` (new artifact must be qualified).

### Selection and exact identities

All 44,559 corpus rows streamed once. 1,696 selected: ordinary64, mutation64,
edge37, explicit awk1, representative pair1530. Excluded 30,590 no numeric
tokens, 1 oversized, 8 refused, 12,264 outside predeclared groups/limits.
Descriptive names repeated in official pair rows as recorded in deviations;
all rows remain in original order, each uniquely keyed by zero-based
original artifact ordinal. No adaptive drop, replacement or expansion.

[Selection counts](../../singularity/lab24-numeric-lexer/selection-summary.json)
SHA-256 `69bd25c11a77a3993961a960cd3529fe9bb0b7079ef4604ac4b1893735912e0e`;
selector outputs stream SHA-256
`7073039fdf6081659dc68977e7f22b95029c3813e15681c32cb41bad1a2a131c`;
projected typed cases including original source data SHA-256
`27ac3653246b6f66ff4d7659f7ac4c982bec3024d73b651258663034c9d4c744`.
[Compact exact ordinal/name/source byte length/token-tag/span/diagnostics
manifest](../../singularity/lab24-numeric-lexer/selected-manifest.jsonl)
392,561 bytes, 1,696 rows, SHA-256
`3fdabf06d6081c292aada79646a807af5971b147c3d65a3dabbae2d6cadf0c8c`,
Git blob `5b0fc4466878a2005b7dfa6c050aba12be10b02d`. Full source strings are
not copied into this manifest; exact artifact and case digest bind them.

### Exact executable parity

[Actual typed XSH candidate](../../singularity/lab24-numeric-lexer/number-lexer.xsh)
SHA-256 `6e6410b65bb1487f38da449940ef066884e8f13d883eebbdabb23a68fc1aacdc`,
Git blob `ddd3b62d9d87337fc5b5279b3734b42219aeb240`.
Published static Crabc4201 x86 interpreter, exact before/after binaries,
XSHT source check and lint green. Five invalid-start assertions passed
(negative, first/continuation of UTF-8 non-ASCII, ASCII non-digit, EOF).

| Covered oracle numeric token/diagnostic observations | Count |
| --- | ---: |
| Rows | 1,696 |
| Numeric tokens | 4,158 |
| Int tags | 3,019 |
| Float tags | 634 |
| Duration tags | 505 |
| Invalid octal diagnostic instances | 131 |
| Invalid float diagnostic instances | 38 |
| Numeric token starts after earlier non-ASCII byte | 1,506 |
| Numeric diagnostics unpaired with covered token starts | 0 |
| Difference, refusal, tag, byte span, lexeme, diagnostic mismatch | **0 each** |

Actual process exit 0, empty stderr SHA-256
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`,
[stdout receipt](../../singularity/lab24-numeric-lexer/parity.stdout)
SHA-256 `c7565c4b7f267b451c562fc8d496c40b53bc4e8aa42597c0ee2e5903a028e052`.
Wall 0.674 s descriptive, no Rust or native comparison. Each result derives
candidate boundaries from raw input bytes; supplied *start* offsets are
independent oracle metadata, not produced by the candidate. Thus this
proves correctness of a numeric-token scanning **subroutine on selected
known starts**, not boundary-discovering tokenization.

### Negative control

Same 1,696 rows / 4,158 tokens with two exact preregistered mutations:
remove `or stop == digits_start` from invalid-octal diagnostic branch,
and order duration prefixes `m,ms,s,h` (incorrect). Separate mutated XSH
SHA-256 `31bb4dfceb6859479cdc3a7065ecdb74b05943b96f1144b97e9411e4652c29df`,
source check passed. Actual exit 1, empty stderr, 262 distinct token
mismatches: 257 byte-span and lexeme differences for `ms` prefix, 5
missing invalid-octal diagnostics. Both expected categories detected,
no refused/incorrect tag. [Raw bounded mutant stdout](../../singularity/lab24-numeric-lexer/mutant.stdout)
SHA-256 `6b198af28c1280b9408b260059b454b57883633954a1f1acecc1117c60167ba0`.
Original positive candidate, cases, selection and both pinned tool binaries
verified byte-identical after mutation run.

### Reproduction

Use exact published XSH/XSHT paths, verified ZIP and separate scratch
directory; the [jq selector](../../singularity/lab24-numeric-lexer/select.jq)
SHA-256 `aa680b8f626707782246bee267f541a3863e4e7892e2dba2b3733dd1987f8e4f`
emits one result for every oracle row to preserve original ordinals.

```sh
unzip -p "$ZIP" lexer-corpus.jsonl | jq -n -c -f select.jq > selection.ndjson
jq -s 'to_entries|map(select(.value.selected)|.value.case+{ordinal:.key})' selection.ndjson > cases.json
jq -c '.[]|{ordinal,name,group,source_bytes:(.source|utf8bytelength),numbers,unpaired}' cases.json > selected-manifest.jsonl
"$XSHT" check number-lexer.xsh
"$XSHT" lint number-lexer.xsh
XSH_PREPARED_CACHE=off "$XSH" number-lexer.xsh cases.json
sed -e 's/stop != octal_end or stop == digits_start/stop != octal_end/' -e 's/\["ms", "s", "m", "h"\]/["m", "ms", "s", "h"]/' number-lexer.xsh > number-lexer-mutant.xsh
"$XSHT" check number-lexer-mutant.xsh
XSH_PREPARED_CACHE=off "$XSH" number-lexer-mutant.xsh cases.json
# The last command must fail with both numeric control categories > zero.
```

No Rust build, native compilation, link, production source modification,
agent author run or corpus source evaluation. The official corpus is an
exposed repository lexer test artifact, not new task data; only immutable
data projection and interpretation by the tool's owned comparison script.
No hidden/full frontend coverage claim. Rust lexer remains the production
implementation; independent Lean semantics stay authoritative.

**Decision: refine.** Actual supported numeric lexical subroutine is
feasible. Next small frontend experiment should decide whether an
independently discriminated source-start/identifier/operator context
subroutine can preserve comparable exact spans/diagnostics on actual
corpus rows, eventually composing real start discovery. Full lexer
replacement and bootstrap closure remain blocked by complete syntax/
literal/nesting/diagnostic parity, current native admission/compiler
coverage, matched static native performance, grammar stabilization,
and owner decision. This result is not a reason to add a duplicate
production frontend today.
