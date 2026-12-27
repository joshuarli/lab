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
