# LAB-40 preregistration — ordinary escaped-string lexical component
Frozen before new corpus projection/candidate execution (2026-12-27 UTC).

## Hypothesis and disproof
Actual non-interpolating plain single-delimiter string parsing can be
expressed in ordinary typed XSH and composed with the previous source-start
lexer. Expect complete token tags/keyword indices/byte start-end/lexemes
and precise admitted lexical diagnostics, plus exact *independently
exposed* decoded literal-record values for plain valid single strings.
Invalid or unsupported escapes/decoded UTF-8, block strings and unescaped
interpolation explicitly refuse with no partial output. One mismatch or
wrong eligibility rejects the candidate. Two negative mutations must detect
wrong escaped-dollar decoded value and false admission of unknown escape.
No full lexer/parser/native/self-host/performance claim.

## Pinned inputs
Same exact official exposed Rust/Lean corpus as LAB-24/27/33: Test52045849043,
artifact17950686698 SHA-256 d8a6dbeb1a911a6e1dcb83a87973d08936ebcf2c154e33762763ad59bd8eaebe
58,784,798B ZIP, member lexer-corpus.jsonl 330,764,438B, preview1b96e3ae/tree3c57a51c.
XSH reference f23d8dd335403a39f7f0ddcffd64080f2a46a124:
lexer.rs SHA 304f9a0c1e7202e6b9e6db76269fdbe529fbc859c318d46188f147870e4a8a75,
literal.rs 87ffdfc540d1322719c1dfafa9d8b0cfc2b8000f18384d0b37403940c6b8e9da,
parser/literals.rs a61e376f44558ee8c2f491c39de6ea0f1a9a8ed40dec94c3b3d8b91cf917f7e6,
grammar.rs 363801fe6a7e314e2a062f1f20abf24ec426700dce58e129b32f27b7ebaad90a,
token.rs c8fd192f1dbeb0a0c1f778f8bf4ae57237a68feb264bfb71bf4378530a100f85,
grammar/lean.rs 707d16ddfbfe1ccf865ae17044793590177eea4750654613db3fff5484af168c;
Lean Lexer.lean 55f1b34c4b3180cfad8bb68d7a87c4e2cdda736e65932a6c86d27533a6ab5315.
LAB33 merged #45 exact quoted-lexer.xsh SHA cb2184fe3a8e14717d801bb493404423d930cc84453646c22891c54b633bfdd6,
numeric.xsh 1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343,
Buffer selector ae081ed98cfb313c0bc9631ab407639b9310901e8d9603de19fd598ec41955fd,
previous complete cases b7678c22edfda589f626653c8f32d66235241237598509a4f7c444a1fefc7064.
Reuse published static x86 Crabc4201 XSH SHA
67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d and XSHT
07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
Reuse independently checksum-pinned host Node v24.24.0 (projection only)
564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd binary.
No new download/large duplication, production Node/toolchain dependency or
executing source programs.

## Exact selection, independent oracle eligibility and decoded values
- Same exact LAB33 24,918 full rows and 64 existing derived controls,
  unchanged artifact ordinal/source/group identity and oracle token/diag
  projections. Confirm full ordinal set and prior 64 fragment source/spans
  exact against prior projected cases (old eligibility may widen).
- Independent eligibility extends only plain tag6 at actual byte start
  beginning with `"` but not `"""`, with no *unescaped* command interpolation
  marker `${` or `$name` (ASCII ident start); actual raw r/rx/e tags permitted
  unchanged. Scan escape *parity* in the token spelling for this scope mask:
  skip a backslash and following byte, so escaped dollar is literal; do not
  derive token boundaries or decoded values from JS. Other quote tags,
  block ordinary strings, dollar tokens, continuations, refused rows remain
  ineligible. Allow numeric and previously raw unterminated lexical
  diagnostic codes, additionally lex.unterminated-string at plain single
  opening quote without unescaped interpolation in actual diagnostic range.
  Lex.invalid-escape and lex.invalid-string (invalid UTF8) cause explicit
  refusal; other errors remain unsupported. For malformed unterminated
  ordinary lexical framing, prior escape bytes need not decode: Rust scans
  terminator first, emits unterminated diagnostic and no token, not a
  successful decoded literal.
- Independently exposed parser oracle `literals` rows [start,value,diags],
  value ["text",String] and empty parser diagnostics. Match actual ordinary
  single-delimited, noninterpolating supported token's start to literal
  record. Compare decoded candidate bytes/Str only where such text exists,
  report checked values and unqualified parser values separately. No JS
  decoding used to supply expected value, no comparison of raw/triple or
  other parser value types. Lexical diagnostics are separate from parser
  literal-record diagnostics; no general parser/rendering claim.
- Additional derived controls: from any non-refused official source
  <=262144 bytes, first8 distinct exact actual **plain single** token
  spellings per group in artifact/token order with parser record text
  and no lexical invalid-escape/invalid-string diagnostic or unescaped
  interpolation: escaped dollar (actual unpaired slash before dollar),
  escaped backslash, valid hex escape with byte >=128, valid Unicode escape
  \u{...}. Rebase actual token/lexeme to fragment start0 and append EOF,
  retain independently supplied decoded text.
- First8 distinct actual ordinary single token fragments each with
  unknown simple unsupported escape diagnostic (slash followed by byte
  other than 92,34,36,110,114,116,48,120,117), and actual lex.invalid-string
  diagnostic span with plain single opening quote and no interpolation:
  expected ineligible, explicit refusal/no partial (diagnostic span oracle
  recorded, not candidate rendering). First8 distinct ordinary single token
  spellings with actual unescaped interpolation marker: expected refuse even
  if lexical token exists. Do not derive new strings or infer semantic result.
- First8 distinct top-level plain single lex.unterminated-string diagnostics
  at actual start with no enclosing token and no interpolation: separately
  newline with actual adjacent Newline token, EOF with diagnostic end==source
  byte size, as LAB33's malformed controls. Project observed diagnostic
  rebased, newline if present and EOF, no decoded value. All derived groups
  keyed by original ordinal, byte start and group, exact distinct source
  fragment per group (overlap across groups reported, not independent tasks).
  No adaptive replacement/failure filtering. Require >=1 valid escaped
  dollar/backslash, high-byte hex and Unicode exposed values, ≥1 unknown
  escape and invalid UTF8 refusal and interpolation control and both
  malformed termination classes if available from official corpus; absence
  -> explicit inconclusive coverage for that axis, no invented data.

## Candidate actual source-start composition
From LAB33 only add ordinary single string:
- Before generic quote refusal, if opening direct ASCII quote but not triple
  scan from byte after it; stop at quote, single raw CR/LF or EOF; skip
  exact Rust escape_end (\u{hex...} through possible } or digit end;
  \r\n through both; otherwise two bytes or clamp EOF).
  Refuse unescaped interpolation ${...} or $name (conservative lexical
  subset independent of command context). Ordinary triple explicit refusal.
  Unterminated return exact lex.unterminated-string code/span, no token,
  resume newline/EOF without decoding escapes.
- On terminated scan decode valid \\, \", \$, \n, \r, \t, \0;
  \x exactly two ASCII hex digits into byte; \u{hex+} complete valid Unicode
  scalar <=0x10ffff excluding surrogates, encode UTF8 using existing safe
  typed XSH bytes. Accumulate literal bytes, convert entire decoded sequence
  via XSH UTF8 validation (allow valid multi-byte hex sequences; refuse invalid).
  No invalid decoded value or partial token. Emit actual tag6 and exact span,
  collect decoded text anchored by start for independent parser record check.
- Preserve LAB33 raw quote, numeric, flat/effect/refusal behavior, compare
  full tokens/byte lexemes/diagnostics and oracle-available string values.
  Explicit refusal contains empty tokens/diag/decoded, valid offset/reason.
- Negative controls separately: (a) remap valid escaped dollar decoded byte
  to '@' without changing token span, expected value mismatch on actual
  escaped-dollar controls; (b) admit unsupported unknown simple escape
  in decoder as literal escaped byte rather than refusal, expected wrong
  admission on actual unknown-escape controls. Compare same corpus and
  all controls, no eligibility mutation.

## Budget and decision
One exact byte-framed Node corpus stream using previous optimized selector,
<=4min, 3 interpreter runs original+2 mutant each<=120s, low priority,
no product/source/compiler/link/author/sealed inputs. Record any pre-run
source check/lint corrections and operational deviations append-only,
not adaptive result. Require zero eligible token/span/diag/value differences,
zero wrong admission or false refusal/partial output, previous raw/flat
control equality, actual source/decoded coverage with precise gaps, both
mutants detected in intended categories. Refine only for this narrow
component; no whole frontend/semantic decoder/native performance or product
approval inference. Next ordinary triple margin decoding/interpolation
remain separate production-held questions.


## Outcome (2026-12-27 UTC): refine, narrowly
The preregistered source checked and linted clean (two files each). Before
corpus projection, replaced the one redundant tail return with an implicit
null, preserving mutant B's one-expression replacement; cached the
oracle text lookup map once per row without changing selection. The
optional /usr/bin/time wrapper was absent (127 before XSH launch), so
Bash time was used for the same limit and invocation. No adaptive
post-result source/eligibility change. Three actual interpreter runs:
positive 0, dollar mutant 1, unknown-escape mutant 1; all stderr empty;
13.804s / 11.532s / 12.959s wall respectively (not a benchmark).

### Independent selection and real scope
Binary LF projection streamed all 44,559 official source rows, selected
the same exact prior 24,918 full row identities, source bytes, oracle
tokens/spans, old eligible diagnostics and 64 derived fragments. All
25,048 selected identities unique. Former 21,378 full rows eligible;
22,511 now eligible: +1,133 without narrowing old eligibility. 130
derived (64 prior + 66 new). Newly derived actual escaped-dollar 8,
escaped-backslash 8, high-byte hex 2 (only two distinct eligible
spellings available; no replacements), Unicode scalar 8, unknown
escape 8, invalid UTF-8 8, interpolation 8, ordinary newline 8,
ordinary EOF 8. Each group has original artifact ordinal and byte start;
no duplicate source digest across derived groups. The 106 derived
admitted rows include original 64, all 26 valid decoded and 16 new
malformed termination controls; 24 new invalid/interpolation refusals.
See exact compact manifest with source and parser-value byte lengths and
SHA256, full selection summary, source and all raw stdout in
`lab/singularity/lab40-escaped-strings/`.

### Actual candidate
25,048 rows, **22,617 admitted and 2,431 explicitly refused**.
57,755 token projections with 44 keyword IDs and 46 distinct token
tags; 225 total admitted diagnostics (historical stdout field
`numeric_diagnostics` also counts lexical unterminated diagnostics).
**1,164 ordinary string tokens and 1,164 independently exposed decoded
text values checked, all exact**, zero unqualified ordinary values in
admitted sample. 17 ordinary newline and 11 ordinary EOF diagnostics.
Zero token count/tag/keyword/span/lexeme/diagnostic/decoded value
differences; zero wrong admission, false refusal or nonempty refusal.
The composed prior raw subset remains intact: raw text197, regex196,
env199, 587 single and 5 triple, 3 raw-backslash, no raw-dollar
positive, 16 raw newline and 17 raw EOF diagnostics; existing 32 UTF8
comment fragments checked. This is a flat/source-start lexical subset,
not a parser, full lexer, self-hosted compiler, native implementation or
performance measurement. Some selected source rows intentionally refuse.

The escaped-dollar mutant changes only `36 => 36` to `36 => 64` in
ordinary_escape; exactly eight actual decoded-value differences, all
eight derived dollar controls, no changed token/diagnostic/eligibility.
Unknown-escape mutant changes only the final bare null to
`Escape(at + 2, [b])`; ten incorrect admissions, incl all eight actual
unknown-escape controls. Both exit1. These are independently sensible
negative controls: result does not pass on token-boundary-only matching
or unconditional escape acceptance.

### Reproduction and immutable input/output hashes
Reuse exact pinned published Crabc4201 xsh/xsht and Node (above),
official ZIP unchanged before/after. In a scratch directory containing
the three checked-in files, run:
```sh
unzip -p "$official_zip" | node select.mjs > selection.ndjson
jq -s '[.[]|select(.selected)|.case]' selection.ndjson > cases.json
XSH_MODULE_PATH="$PWD" "$xsht" check escaped-lexer.xsh numeric.xsh
XSH_MODULE_PATH="$PWD" "$xsht" lint escaped-lexer.xsh numeric.xsh
XSH_PREPARED_CACHE=off XSH_MODULE_PATH="$PWD" "$xsh" escaped-lexer.xsh cases.json
sed 's/^    36 => 36$/    36 => 64/' escaped-lexer.xsh > mutant-dollar.xsh
sed 's/^  null # unsupported simple escape$/  Escape(at + 2, [b]) # unsupported simple escape/' escaped-lexer.xsh > mutant-unknown.xsh
# Run both mutated files with identical env and cases; each must exit 1.
```
SHA256:
- escaped-lexer.xsh 927c403777f423ef12f73b445e33cc4cb86bb0b60d5d70b89a5fc3df5e342490
- numeric.xsh 1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343
- select.mjs 143e51961df379a1270096b18ffa55cc0b7cb5cc109d285f9541be6aac584741
- full projected cases.json 28099cf6d3e61da08e7db765595eabfa0728a7bad3d24cc5ba834a617e3e8133
- selection.ndjson 17496c75ddaf0531e02fe7156884901061f62754e812a76c1373e518e169fc26
- derived-manifest.jsonl a39f244dda04de82aa9cbbba02fd04a620ade1453c9d97799b099f800587eca3
- selection-summary.json 54cbfe83cf590b76d966c9083df0a2407261025a7f0ef98b4c8b05a6def94a32
- positive.stdout 6ecd668774706af275308ff2af10461a642bb02f847c5474946d10192d5f1050
- mutant-dollar.xsh 93b59670167587f592d4230c5e936fc58fd6d4600de45577efc453e84c63211c
- mutant-dollar.stdout 0420c0ab23a2117f453743d34591e5f283e6fa7c5f6c24e3891430e486f23a4b
- mutant-unknown.xsh 4bd869b7a5fd67079572c3396232a33fc58ade1142ac371e2676f08326fea5dc
- mutant-unknown.stdout 94c8a8453744f996cb6b8aa10a9119879bb41e633f3854ad44d63f7ab53642e7

This supports refining the composition, not production promotion. Ordinary
triple margin/layout, interpolation, byte/path/glob and mixed parser
context remain explicit independent gaps. Full boundary discovery,
source coverage and native bootstrapping remain open.
