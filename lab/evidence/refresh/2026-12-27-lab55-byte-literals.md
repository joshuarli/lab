# LAB-55 preregistration — prefixed bytes literal family
Frozen 2026-12-27 UTC before new projection or candidate execution.

## Hypothesis and disproof
Actual b-prefixed bytes literals can be a narrow typed XSH lexical
component capable of arbitrary decoded bytes (not UTF8 strings), with
exact tag12/span/lexemes, lexical diagnostic/refusal behavior and
independently exported parser byte values. Preserve all prior admitted
and refused source boundaries. Both negative controls must detect the
specified error where actual controls exist. One mismatch or wrong
eligibility rejects the candidate; absent categories unqualified, no
invented evidence.

## Exact sources and pins
Same official exposed Rust/Lean corpus artifact17950686698,
Test52045849043, preview1b96e3ae/tree3c57a51c, ZIP58,784,798B SHA256
d8a6dbeb1a911a6e1dcb83a87973d08936ebcf2c154e33762763ad59bd8eaebe,
lexer-corpus.jsonl 330,764,438B. Pinned f23d8dd335403a39f7f0ddcffd64080f2a46a124:
grammar.rs SHA363801fe6a7e314e2a062f1f20abf24ec426700dce58e129b32f27b7ebaad90a
QUOTED_LITERALS:372-436 offers exactly prefix b (raw=false), no rb/br
variant; token.rs SHAc8fd192f1dbeb0a0c1f778f8bf4ae57237a68feb264bfb71bf4378530a100f85
repr(u8) TokenTag::Bytes=12; lexer.rs SHA304f9a0c1e7202e6b9e6db76269fdbe529fbc859c318d46188f147870e4a8a75
dispatch:284-286, lex_string:751-862 (bytes never String::from_utf8),
decode_escape:864-918 (escaped dollar permitted only nonbytes,
Unicode forbidden in bytes; diagnostic lex.invalid-bytes-escape);
literal.rs SHA87ffdfc540d1322719c1dfafa9d8b0cfc2b8000f18384d0b37403940c6b8e9da
scan_quoted_literal:74-149, escape_end:526, decode_string_text:610-732
(parser decoder always accepts escaped dollar but not unicode when
allow_unicode false), command interpolation:767-770, block_string_chunks
807-819 applies only Str/Fmt, not Bytes; parser/literals.rs
SHAa61e376f44558ee8c2f491c39de6ea0f1a9a8ed40dec94c3b3d8b91cf917f7e6
decode_bytes_literal_for:335-346, literal_records_with:602-622,
grammar/lean.rs SHA707d16ddfbfe1ccf865ae17044793590177eea4750654613db3fff5484af168c
actual LITERAL_EDGES:1092-1125 includes invalid unicode, dollar, high
byte and triple byte layout cases; export:1347-1349 byte arrays.
Lexer and parser both sources are independent oracle, **lexical invalid
escaped dollar never admitted solely because parser decoded bytes**.

LAB47 #63 merge082ccc16ae631ce3f44ef16eb0bfa98b51016f36:
block-lexer.xsh 5db0ea166d93fd5000bc80eb2a3c5bf0b48cf2820b4628e37dfba4c754cc3194,
numeric.xsh 1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343,
selector c4a149fe8870c7b7c693056dcec3584641cac3fa75ae20d1a077b2bc95e47af8,
complete cases 60b61b2f6dbc32104de4bd22cc2cdc4ab9ce3af2a571383f646f9a8f0d50a263.
Same static x86 Crabc4201 xsh SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d
and xsht SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9,
host Node24.24.0 SHA564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd
projection only. Same no downloads, source execution, model, core-build
or production edits.

## Frozen independent projection
Keep same 24,918 full row source/identity/oracle tokens and all prior
226 derived fragments unchanged (same prior lexical and parser
diagnostic metadata, eligibility and expected text values). New byte
value/oracle metadata empty on old derived. Full eligibility can widen
only for actual tag12 byte token beginning b" and actual independent
parser record at exact start ["bytes",List[Int] with each in 0..255]
with empty parser diagnostics AND no lexical diagnostic invalid escape
or invalid-bytes-escape or other unsupported errors. Valid arbitrary
non-UTF8 decoded value admitted. No string interpolation eligibility
check for bytes: unescaped dollar, ${ and $name are literal bytes.
Previous raw/ordinary/flat/unsupported contextual families untouched.
Allow actual lex.unterminated-bytes at b" opening with no enclosing
token as supported lexical diagnostic; single stops at raw CR/LF or
EOF and triple only EOF. Do not decode malformed unterminated input.
No parser error code/span rendering claim for refused cases; record
actual parser diagnostics separately.

Additional controls from any non-refused source <=262144 bytes,
first8 distinct exact source fragments per group, artifact/token order.
Actual tag12 beginning b", independently valid byte parser record and
no relevant invalid lexical diagnosis. Derive token-only through
delimiter and EOF (bytes triple is not suffix/margin-contextual).
Rebase actual tag span, exact lexeme, bytes; record original ordinal/
source byte offset. Groups (not independent if source overlaps):
- bytes-nonutf8: actual observed parser byte array fails Node
  node:buffer isUtf8 (classification only; expected array unchanged).
  bytes-nul: actual observed value contains 0; bytes-high: at least
  one observed byte >=128; bytes-ff: observed byte 255.
- bytes-source-unicode: source token spelling contains nonASCII
  byte; bytes-hex: actual unpaired slash before x (escape parity);
  bytes-simple: actual unpaired slash before \\, ", n/r/t/0;
  bytes-dollar: unescaped actual dollar marker before { or ASCII
  identifier start (raw dollar literal; candidate must not interpolate).
- bytes-triple: actual b""" spelling; bytes-triple-layout: actual
  multiline triple with physical CR/LF immediately after opener
  and closing line all space/tab (actual bytes preserved; no margin).
- bytes-invalid-dollar: actual lex.invalid-escape span starting
  slash followed dollar inside actual b" token (even if independent
  parser byte record present); bytes-invalid-unicode:
  lex.invalid-bytes-escape on slash-u; bytes-invalid-other:
  actual lex.invalid-escape at another byte offset. Preserve diagnostic
  code/range and parser diagnostic metadata, expect explicit refusal.
  No expected decoded value even if parser independently supplies one.
- bytes-newline / bytes-eof / bytes-triple-eof: actual lexer
  lex.unterminated-bytes at no-enclosing-token byte opener,
  rebase exact diagnostic and adjacent actual Newline token if single
  newline, plus EOF; single EOF and triple EOF separate, no value.
  Only actual class matches, no invented synthetic input or adaptive
  replacement. Empty groups explicit unqualified. Require actual
  nonUTF8 and byte escape controls, direct Unicode/dollar and triple
  where observed, invalid dollar/Unicode and both mutants if observed.

## Candidate
Add actual b-prefix direct dispatch before generic quote refusal.
One/triple quote delimiter using exact Rust scan_quoted_literal rules,
existing escape_boundary, no **byte** interpolation. Single newline
and EOF (triple only EOF) exact lex.unterminated-bytes, no token/value.
Once terminated, copy ordinary UTF8 source bytes directly, apply byte
escape rules only \\, \", n,r,t,0 and xHH; explicitly refuse escaped
dollar or u (strict lexer, not parser-only), unknown or malformed
hex/escape. Reuse existing ordinary_escape helper where accepted,
but collect decoded List[Int] directly; no UTF8 conversion/validation,
no triple margin normalization. Emit tag12 and exact span and
independently audited byte arrays. Extend case value comparison and
refusal invariant to typed bytes values, keep prior text and parser
diagnostic handling. No context expansion or generic rewrite.

Mutant A adds a postdecode UTF8 validation requirement to byte value
(where bytes.from_ints conversion succeeds, reject invalid utf8). Must
falsely refuse actual nonUTF8 controls, showing arbitrary bytes are
not just UTF8 Str. Mutant B removes only dollar rejection in byte
escape admission, so parser-like escaped dollar incorrectly admitted;
must expose actual invalid-dollar controls. Each is one targeted
negative and fixed eligibility. No alternate mutation if class absent.

## Budget/decision
One byte-framed official corpus pass <=4min, three low-priority
interpreter runs <=120s each, source check/lint. Zero differences on
all eligible spans/tags/text and byte values, zero wrong admission/
false refusal/partial refusals, negative controls detect intended
defects. Append pre-run source-check or operational deviations only.
Refine narrowly; no native/product/full parser/frontend/selfhost/
performance claims.

## Outcome (2026-12-27 UTC): refine narrowly
Source check and lint both passing (two files each) without correction.
No adaptive post-result source/selection changes; ZIP SHA unchanged.
The independent full-row projector extended only its eligibility
wrappers; prior derived selectors intentionally use exact LAB47 scope,
preserving all previous fragment choices. Three actual interpreter
runs exited 0,1,1; all stderr empty. Wall times14.220s,12.011s,11.646s
are qualification observations, not a benchmark.

### Exact selection and semantics
All44,559 oracle rows streamed; same24,918 full identities/source bytes/
token projections and exact same226 prior derived controls, including
previous admitted diagnostics, parser diagnostic metadata and decoded
text records. Full eligible22,809 ->23,010 (+201 without narrowing).
25,248 unique ordinal+origin+group identities; 330 derived rows, 226
prior and 104 new, the latter 85 distinct source spellings (14 source
digests repeated across groups, not independent tasks).
New actual positive groups: nonUTF8, NUL, high byte, 255, direct Unicode
source, hex, simple escape, unescaped dollar interpolation-like marker,
triple — eight per group; triple structural-style layout one; single
malformed newline and EOF eight each. Refusal controls: invalid
escaped dollar2, invalid Unicode5, other invalid escape8. Triple
unterminated EOF positive absent both selected full and derived (0),
explicitly unqualified; no invented fixtures. No raw byte quote
prefix exists in the pinned grammar.

**23,272 admitted, 1,976 explicit no-output refused, 59,599 tokens,
251 admitted lexical diagnostics, 1,534 independently exposed decoded
text values and 275 independent byte arrays matched exactly**.
Byte values comprise 1,340 observed bytes, 28 nonUTF8 arrays, 21
containing NUL, 36 high-byte, 14 containing 255; 11 triple byte values.
47 distinct token tags, 44 keyword IDs. Byte diagnostics: single newline8,
EOF8, triple EOF0. Byte-invalid refusal18. Zero token count/tag/keyword/
span/lexeme/diagnostic/text/byte-value discrepancies; zero wrong
admissions, false refusals, partial refusals, unqualified value
records. Previous admitted text paths remain checked including359
ordinary triple values. Raw-dollar positive remains absent.
No parser diagnostic rendering claim: recorded actual lexical and
parser diagnostic metadata on refused inputs is evidence of
ineligibility only.

Mutant A adds a postdecode bytes-to-UTF8 validator, leaving lexical
span identity unchanged. It exits1 exactly 28 false refusals, including
all 8 actual distinct nonUTF8 derived fragments, no other difference.
Mutant B accepts escaped dollar in byte escape guard, modeling the
permissive parser-only decode despite lexer's stricter rule. It exits1
with 3 wrong admissions including both actual invalid-dollar derived
controls; no other diff. These controls prove this comparison detects
misusing Str semantics for bytes or treating parser-only literal
values as unconditional lexical admission.

### Replay and source-bound hashes
Use exact pinned xsh/xsht/Node and unchanged official ZIP from above.
The source and independent selector, 104-new-controls digest manifest,
full selection summary, original and two mutant stdout are under
`lab/singularity/lab55-byte-literals/`. Replay:
```sh
unzip -p "$official_zip" | node select.mjs > selection.ndjson
jq -s '[.[]|select(.selected)|.case]' selection.ndjson > cases.json
XSH_MODULE_PATH="$PWD" "$xsht" check byte-lexer.xsh numeric.xsh
XSH_MODULE_PATH="$PWD" "$xsht" lint byte-lexer.xsh numeric.xsh
XSH_MODULE_PATH="$PWD" XSH_PREPARED_CACHE=off "$xsh" byte-lexer.xsh cases.json
sed '/# Arbitrary byte values: no UTF8 validation and no triple margin decode./a\
      if let Ok(raw) = bytes.from_ints(decoded) {\
        if let Err(_) = raw.utf8() { return byte_refuse(start) }\
      }' byte-lexer.xsh > mutant-utf8.xsh
sed 's/numeric.peek(source, at + 1) in \[36, 117\] # strict lexer byte escapes/numeric.peek(source, at + 1) == 117 # strict lexer byte escapes/' byte-lexer.xsh > mutant-dollar.xsh
# Run each mutant in identical environment with exact projected cases;
# both must exit 1.
```
SHA256:
- byte-lexer.xsh f257bc2bfdec60af3bb588a5e881172623c5ca02c60d0b0974420a5d142a7c18
- numeric.xsh 1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343
- select.mjs 05844d1ecf5b80921e6bf609e0ac9a5f433f164028a8e92a482a3d49dfb40952
- cases.json baa9c9538786aa391ef5bd88c42d9241d8325c81146f6c69535adb52d7f94d77
- selection.ndjson 7f5a5e563a67b83c1480ba6c545d9c477dc1be7bdfd0060cb7f825213c375617
- derived-manifest.jsonl e98dd09317dc668a597c4e70bd7c84ad279f919b1796fdcdcd333a8b992f2e9b
- selection-summary.json 1dcb2956d10452b951014aa29984b292392811f76f1d19c05502b6e1c3d25582
- positive.stdout 085b6ab11f66b2e5b6c1b8b7aaa625749f8e0d1da92770c4a3f89263a5119a55
- mutant-utf8.xsh 24487d317f9e94f4c596645ffdbecc78abbec4bbd8bb36a6676adc4992a130e3
- mutant-utf8.stdout d4234bbd60e0c300379f6a906f92c2ffa9e52ee21fc5be895993a09f162b7bd7
- mutant-dollar.xsh 2fe03da59898eeca69424d6ed7cefe19b33dbf35656928cd58be49d44757201d
- mutant-dollar.stdout 28ac7ca00ccac09bc462dc3c6f7fc699e72a5207820140b80d70bb5fcc60f328

Refine this narrow actual bytes literal component, no production
promotion. Triple unterminated positive, command interpolation and
remaining contextual f/p/g/other quote types, full parser diagnostic
output, complete frontend and native backend qualification remain
independent open gates. No self-hosted compiler or performance claim.
