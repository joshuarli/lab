# LAB-27 preregistration — actual flat lexical boundary discovery
Frozen before selecting new whole-source oracle rows (2026-12-27 UTC).

## Hypothesis and disproof
Compose LAB-24 numeric scanner with actual identifier/keyword, longest
fixed operators, punctuation, comment and newline rules, starting from
byte zero. For admitted rows, every token tag, keyword index, start/end
byte span, lexeme/provenance and numeric diagnostic must match independent
Rust/Lean oracle. For excluded lexical complexity, candidate must return
explicit refusal with in-range byte offset/reason, no partial token result.
Any mismatch, overacceptance, false refusal or incorrect progress rejects
the subset. Mutant keyword and operator precedence probes must be detected.

## Inputs
Use exact official LAB-24 artifact already independently verified:
XSH Test52045849043 artifact17950686698 `lean-corpus-lexer`, 58,784,798-byte
ZIP SHA-256 `d8a6dbeb1a911a6e1dcb83a87973d08936ebcf2c154e33762763ad59bd8eaebe`,
member `lexer-corpus.jsonl` 330,764,438 bytes, exact preview1b96e3ae/tree3c57a51c.
No new download or full extract. Source XSH master
`f23d8dd335403a39f7f0ddcffd64080f2a46a124`, exact Rust lexer SHA-256
`304f9a0c1e7202e6b9e6db76269fdbe529fbc859c318d46188f147870e4a8a75`,
grammar.rs `363801fe6a7e314e2a062f1f20abf24ec426700dce58e129b32f27b7ebaad90a`,
token.rs `c8fd192f1dbeb0a0c1f778f8bf4ae57237a68feb264bfb71bf4378530a100f85`,
Lean Lexer.lean `55f1b34c4b3180cfad8bb68d7a87c4e2cdda736e65932a6c86d27533a6ab5315`.
Actual source lexer still same in published4201. Reuse exact LAB-24 numeric
implementation SHA-256 `6e6410b65bb1487f38da449940ef066884e8f13d883eebbdabb23a68fc1aacdc`,
Git blob ddd3b62d9d87337fc5b5279b3734b42219aeb240 from merged Lab #34;
extract only numeric pure functions and types into a local module, export
as needed, no changes to numeric scan logic. Existing published static x86
Crabc4201 XSH SHA-256 `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`,
XSHT `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`.
Verify exact digests, no rebuild, no other environment or model.

## Selection and independent eligibility, fixed before reading new rows
Stream all official JSONL rows. Select every row whose UTF-8 source length
<=262144 and name prefix `pair:`, `edge:`, `literal-edge:`,
`number-edge:`, `spec-edge:`, `doc-edge:`, `nested-fmt:`,
`nested-command:`. Also first64 ordinary repository rows ending
`.xsh`, first64 mutated rows ending `.xsh~0`, and
`core/lib/awk.xsh` if eligible by size and not already selected. **No**
filter based on numeric tokens, success or refusal. Keep actual original
zero-based ordinal as primary row identity (pair names intentionally
repeat), no deduplication, adaptation or replacing failing rows. This
includes negative/refused/nested cases previously excluded by LAB-24.

Determine expected eligibility independently from official oracle:
`refused == false`, no token tag 6–13 (quoted/string/fmt/path/env/bytes/regex),
no tag 29–31 (dollar/interpolation forms), empty continuations, every
diagnostic code in {lex.invalid-octal,lex.invalid-float}. If any condition
fails expect explicit refusal. Supported ordinary parentheses/braces/brackets
are flat lexical punctuation only; no parser nesting or interpolation
is claimed. Non-ASCII text is allowed in comments (byte-accurate comment
span) but not as standalone identifier/unknown character. Lone CR/backslash
outside comments/strings is not silently skipped. Only numeric diagnostic
semantics supported; no synthesized diagnostics for refused rows.

Candidate:
- from offset0, skip ' ' and tab only, emit LF and CRLF newline (tag15),
  # whole-line comment up to CR or LF (tag14); preserve bytes.
- Before identifier check quoted literal prefix + quote (rx,fp,b,p,g,e,f,r,
  empty) and special E>>/E> in exact order. Refuse quoted forms, single
  quote, all dollar forms, line continuation, unexpected byte/code point.
- ASCII identifier start, then ASCII letters/digits/_ and '-' (hyphenated
  proc identifier unless exact keyword). Exact ordered 44 keywords from
  existing TokenTag/Keyword tables. No sema name intern or AST.
- Admitted numeric ASCII digit invokes exact LAB-24 scanner at *discovered*
  start. Preserve tag3,4,5 and diagnostics exactly. Match fixed tokens in
  actual longest precedence (including ->, =>, ==, !=, <=, >=, >>, ??, |>).
  Fixed ASCII punctuation tags16–28,32–52 as applicable; no dollar tags.
- Emit EOF tag53 at input bytes; never get stuck; all advances monotonic.
  On unsupported route emit structured refusal (reason,byte offset) and
  empty tokens/diagnostics, no partially compiled input. Compare entire
  admitted token sequence including keyword index (-1 otherwise), all
  byte spans and exact slice text, numeric diagnostic order and
  continuation emptiness. Candidate gets only original source bytes,
  no oracle metadata or starts in scanning function.
- Require at least one ordinary/mutation row admitted, actual tags 0–5,
  comment/newline, EOF, representative multi-byte operators, all 44
  keyword indexes, numeric diagnostics and oracle-refused rows. Report
  actual specific refusal reasons and coverage; if missing, inconclusive
  without expanding source selection.

## Controls and budget
Positive exact source checks and lint; independent expected eligibility and
complete tokens. Two negative production-rule perturbations in a separate
mutated candidate: replace exact keyword spelling `and` with `ander` in
ordered list (not modifying oracle), and order E> before E>>. Same selected
corpus, require positive keyword-tag/index and E>> span mismatch counts;
do not weaken admission. Negative program exit nonzero. Source checks
before candidate run, record any pre-run syntax correction separately.
At most one corpus stream <=4 min, 3 interpreter invocations including
negative arm <=120 s each, aggregate processing <=8 min, low priority.
No full compiler build, native execution, production changes, tool calls
on corpus source, author models or hidden exams.

## Decision rule
Refine toward independently qualified quoted-literal/interpolation front
end only on exact equality across every eligible selected source and
zero wrong admission/refusal, complete required coverage and both
mutants detected. Any semantic mismatch or eligibility gap -> reject or
inconclusive with exact diagnostics. The primary criterion is actual
whole-source flat lexical subset discovery from input start, not
subroutine parity alone. Success is not full lexer, parser, self-hosting,
native execution, performance parity or production merge permission.


## Execution deviation (append-only)
- Pre-run source check required replacing a detached disjoint counter `else`, adding mandatory module/export documentation to the extracted numeric module, using `"-" in word` (removed `.contains`), and emitting covered tags as integer lines (lists cannot print directly). Exact source checker and lint then passed after applying the existing `lint.prefer-collect` fix to token accumulation, preserving early structured refusal and numeric diagnostic accumulation. All corrections were before new corpus extraction or candidate execution, no oracle/acceptance/selection change. Record the additional source checks honestly. Extracted numeric bodies unchanged apart from export/doc boundary.
