# LAB-63 preregistration — plain glob lexical family
Frozen 2026-12-27 UTC before new projection/candidate execution.

## Hypothesis and disproof
The actual g-prefixed single/triple GlobString lexical family can be
composed in XSH with exact separate token tag8, byte span/lexeme,
admitted lexical diagnostic and independently exposed parser pattern
text. Preserve characters exactly, including glob metacharacters,
no runtime glob semantics, filesystem expansion/access, pattern
normalization or validation. Invalid escape or invalid UTF8 refuses,
unescaped interpolation-like markers conservatively refuse because this
is a simple quote subset (not an assertion the actual g parser rejects
them). One mismatch falsifies this narrow candidate; both fixed
negative mutants expose intended defects if actual controls available.

## Exact pinned sources and corpus
Same official exposed Rust/Lean Artifact17950686698 Test52045849043
preview1b96e3ae/tree3c57a51c, archive58,784,798B SHA256
d8a6dbeb1a911a6e1dcb83a87973d08936ebcf2c154e33762763ad59bd8eaebe,
member lexer-corpus.jsonl330,764,438B. Pinned XSH
f23d8dd335403a39f7f0ddcffd64080f2a46a124 grammar.rs
SHA363801fe6a7e314e2a062f1f20abf24ec426700dce58e129b32f27b7ebaad90a
QUOTED_LITERALS:372-436: g raw=false, no rg/gr variant. Token.rs
SHAc8fd192f1dbeb0a0c1f778f8bf4ae57237a68feb264bfb71bf4378530a100f85
repr(u8) GlobString tag8, distinct PathString7 and Str6. Lexer.rs
SHA304f9a0c1e7202e6b9e6db76269fdbe529fbc859c318d46188f147870e4a8a75
dispatch:293-295, lex_string:751-862 and decode_escape:864-918
validates ordinary string escapes and UTF8, no glob syntax expansion.
Literal.rs SHA87ffdfc540d1322719c1dfafa9d8b0cfc2b8000f18384d0b37403940c6b8e9da
scan_quoted_literal:74-149, escape_end:526, decode_string_text:610-732,
command interpolation:767-770 Str only; block_string_chunks807-819
only Str/Fmt, **no ordinary margin stripping for Glob**.
Parser/literals.rs SHAa61e376f44558ee8c2f491c39de6ea0f1a9a8ed40dec94c3b3d8b91cf917f7e6
decoded_quoted_text:165-182, literal_records_with:582 emits Text for
GlobString without path interpolation guard. Parser/expr.rs Git blob
186d8e1898305a6192efaba6ce64bf568ae4e19a:1776 onward pushes
`arena.push_glob_str_expr` with decoded payload, not Path or Str.
Thus candidate verifies pattern text only, no actual compiled/evaluated
glob, filesystem expansion, brace/bracket grammar semantics. The
actual g lexer/parser **does not interpolate or reject unescaped
markers as Path does**; our subset excludes ${ or $name conservatively,
tracks actual valid-text mask controls separately (not parser errors).
Grammar/lean.rs SHA707d16ddfbfe1ccf865ae17044793590177eea4750654613db3fff5484af168c
actual LITERAL_EDGES1092-1125 contains g"*.{a,b}" g"\*", literal
text export1328-1373. Escaped star is an unsupported ordinary lexical
escape, whereas ordinary pattern star or decoded backslash+star are
valid text (no runtime pattern interpretation).

LAB59 #74 merged583165c3d2de0dcf49188327c252647d9d9bb062
path-lexer.xsh af5e316c2a7985608e95c70140c680527830e08735d4c7dae4b480434dfcbc58;
numeric.xsh1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343;
selector6650c75473c941d4d91804ade832132e6f36d44f896abb92991446d598af5ef1;
cases d07735f679df2a77267af0c7e40ba58d24778f18951b5b956423e365b7d03436.
Same published static Crabc4201 XSH
67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d
and XSHT07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9;
host Node24.24.0 SHA564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd
projection only. No source program evaluation, no runtime glob/host path
operations, fresh download/core build/production change.

## Exact independent selection and controls
Retain exact 24,918 full source/ordinal/name/group/oracle token
identities and all447 prior derived fragments unchanged (eligibility,
tokens, lexical/parser metadata and text/bytes/path values; new glob
metadata empty). Widen only full projection wrappers and separate
new glob derived groups: actual tag8 beginning g", no unescaped
marker ${ or $name (ASCII ident start) by spelling escape parity,
actual ["text",String] literal record at same start with empty parser
diag + no lexical invalid escape/UTF8/other unsupported diagnostic.
No pattern validation by projector. Allow actual glob
lex.unterminated-string at g" no-enclosing-token opener without
marker, single newline/EOF and triple EOF. Preserve separate
lexical/parser diagnostic metadata on explicit refusal (no claim
rendering parser diagnostics).
Additional actual controls from all non-refused rows<=262144B;
first8 distinct exact source fragments/group in original artifact/token
order. Valid actual tag8, no marker, independent parser text and empty
parser/lexical diagnosis. Token-only fragment plus EOF (g triple no
margin/suffix dependence). Group via actual observed text only:
glob-star (contains *), glob-globstar (**), glob-question (?),
glob-bracket (both [ and ]), glob-brace (both { and }), glob-slash (/),
glob-leading-dot (starts .), glob-unicode (nonASCII text),
glob-backslash-star (decoded backslash then star); actual spelling
escape parity groups glob-escaped-backslash, glob-escaped-dollar,
glob-literal-dollar (raw unpaired $ not marker), glob-hex-high (xHH
>=128 in valid record); glob-triple, glob-triple-layout with opening
newline and closing indent all spaces/tabs (pattern text unchanged).
No inference whether a pattern compiles or matches filesystem.
- glob-interpolation-mask: actual tag8 with unescaped marker and
  otherwise valid independent text/no parser or lexical diagnostics;
  expected explicit subset refusal, not parser rejection.
- glob-invalid-star: actual tag8 and lex.invalid-escape slash-star
  at lexical diagnostic start. glob-invalid-escape: other actual
  lex.invalid-escape within tag8. glob-invalid-utf8: actual
  lex.invalid-string spanning g" opener. Refusal, actual code/range.
- glob-newline / glob-eof / glob-triple-eof actual
  lex.unterminated-string at g" no enclosing token, without marker,
  use adjacent actual newline token if single newline, append EOF and
  rebased exact lexical diag; no value.
Record actual ordinal/source byte offset, byte digest and independent
literal value digest. Report overlap of identical source spellings
across groups, not independent observations. Missing classes explicitly
unqualified; no adaptive replacements. At minimum actual star controls
and lexical escaped-star errors required if present.

## Candidate and fixed mutants
Add g-prefix source-start dispatch before generic quote refusal,
same single/triple boundary scan/escape skip and lexical malformed
diagnostics as pinned Rust; conservatively refuse markers at actual
source escape parity, decode via existing strict nonbyte ordinary
escape/UTF8 decoder, no margin transformation for triples.
Emit tag8/span plus separate DecodedGlob pattern payload record;
compare exact path/text/bytes/glob values and fail closed no partial
records. No pattern expansion, runtime glob operations, path
conversion or parser interpolation implementation; previous paths
unchanged.
- Mutant A removes '*' from decoded glob text only, leaving tag and
  spans untouched. Actual star controls must expose value differences.
- Mutant B changes only glob's failed strict decode site: where
  strict decode fails, retry a copy of the original literal content
  with backslash-star replaced by star, then strict decode again.
  On already-valid strict value leave unchanged (including decoded
  backslash-star patterns); on other invalid errors still refuse.
  This intentionally permits invalid lexical escaped-star as pattern
  semantics, and actual glob-invalid-star controls must expose wrong
  admission. No alteration of existing shared ordinary decoder or
  any other literal family. No adaptive mutant if class absent.

## Budget and decision
One exact byte-framed official corpus projection <=4min, source
check/lint then three actual XSH runs <=120s each low priority. Zero
differences across all admitted/explicit refused cases and independent
value kinds; mutants catch intended defects. Append any pre-run
source/lint corrections only, no adaptive result. Refine narrow
component only. Full lexer/parser/contextual interpolation, runtime
glob validity, native/backend/self-host, production changes and
performance explicitly outside scope.

## Outcome (2026-12-27 UTC): refine only observed narrow subset
Actual candidate source check/lint both clean (two files each), no
correction. Both fixed mutants needed the required named Str.replace
second argument `with:` on source check **before any mutant run**;
positive candidate, frozen selection and semantics unchanged.
Three actual interpreter runs exit 0/1/1, all stderr empty,
wall15.244s/14.542s/13.750s (not performance measurements).
Exact official ZIP checksum unchanged before/after.

### Actual independent selection and limitations
Streamed all44,559 official source rows. Matched previous24,918
full ordinal/name/group/source/token identities exactly, all447
prior derived controls untouched (old eligibility and exact
text/bytes/path/diagnostic metadata). Full eligible23,212 ->23,415
(+203 with no narrowing);25,388 unique selection identities.470
derived rows (447 prior +23 new actual controls), latter18 distinct
source spellings and4 repeated digests across classes. Qualified
new actual derived controls: star4; globstar1; brace2; slash4;
triple1; invalid escaped-star1; malformed single newline8,
single EOF1 and triple EOF1. Smaller than8 groups exhaust exact
distinct candidates. **Sparse pattern diversity remains**: 215
admitted glob payload records, only **7 distinct decoded pattern
texts** (pairs repeat literals). This is not broad glob lexical
coverage. We observed9 records with star,3 globstar,3 brace,8 slash,
2 triple,334 payload bytes. Observed positives absent for question,
bracket, leading dot, Unicode, decoded backslash-star, escaped
backslash/dollar/literal dollar, high-byte hex and structural-style
triple layout; no actual glob interpolation-like marker controls
or other invalid escape/invalid UTF8 controls in this projection.
Explicitly unqualified these axes rather than synthesizing examples.
The exact pinned source admits simple g-prefix, not a raw variant.

### Actual result and negative controls
**23,799 admitted and1,589 refused with no output;61,094 token
records,279 admitted lexical diagnostics;1,545 text,279 byte arrays,
290 path and215 distinct-domain glob payload records all checked
exactly (not distinct source programs/patterns).**49 distinct tags,
44 keywords. Glob invalid-escape refusal2, interpolation mask0;
admitted newline8, EOF3 incl1 triple EOF. Zero differences in all
token count/tag/keyword/span/lexeme/diagnostic/text/bytes/path/glob
value checks, zero wrong admission, false refusal, partial refusal
or unqualified admitted value. Pattern text comparison is lexical/
parser literal record only; no matching, compilation or filesystem.

Mutant A strips all star characters from decoded glob payload only.
It exits1 exactly9 pattern-text mismatches including all4 actual
derived star controls, no changed lexical spans/diagnostics or
eligibility. Mutant B retries a failed strict glob decode using
backslash-star replaced by literal star, preserving strict valid
text and all other literal families. It exits1 exactly2 wrong
admissions including the one actual derived invalid-star control,
no other discrepancies. The same actual source occurs in full and
derived controls; do not interpret 2 as 2 distinct malformed texts.

### Reproduction and exact hashes
Use exact pinned official corpus, published Crabc4201 interpreter/
xsht and host Node24 above. Scratch replay:
```sh
unzip -p "$official_zip" | node select.mjs > selection.ndjson
jq -s '[.[]|select(.selected)|.case]' selection.ndjson > cases.json
XSH_MODULE_PATH="$PWD" "$xsht" check glob-lexer.xsh numeric.xsh
XSH_MODULE_PATH="$PWD" "$xsht" lint glob-lexer.xsh numeric.xsh
XSH_MODULE_PATH="$PWD" XSH_PREPARED_CACHE=off "$xsh" glob-lexer.xsh cases.json
sed '/value: token(source, 8,/s/decoded:, diagnostics/decoded: decoded.replace("*", with: ""), diagnostics/' glob-lexer.xsh > mutant-star.xsh
```
For second mutant replace exactly the one glob-only guard
`guard let decoded = decode_ordinary(source, content_start, at) else { return glob_refuse(start, "glob-invalid-escape-or-utf8") }`
with:
```xsh
      let decoded = if let value = decode_ordinary(source, content_start, at) { value } else {
        let permissive = source.byte_slice(content_start, at - content_start).replace("\\*", with: "*")
        guard let value = decode_ordinary(permissive, 0, permissive.byte_len()) else { return glob_refuse(start, "glob-invalid-escape-or-utf8") }
        value
      }
```
Save as mutant-escape.xsh; both mutants same cases/env must exit1.
Exact source, independent selector, 23-new-control digest manifest,
full selection summary and raw stdout in `lab/singularity/lab63-glob-literals/`. Full
projected corpus reconstructed, not duplicated. SHA256:
- glob-lexer.xsh 6758fdc69ce7eadef882b50630dc40851783ef224bab98ed90047019e63d03ca
- numeric.xsh 1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343
- select.mjs 86dda7b5dbaa36115ae4ae5c4e594857a4c97aa7e8332f0d2119b455a0bb3ff8
- cases.json 6254baabfc3cd1d4012a55a803d3b18b8bd53a1517c821dea1a82ee7585aa231
- selection.ndjson 9b4092c0ffc52f05e793dfe68a8ddf71cd092e3a40687c8f437e92f37e09d73e
- derived-manifest.jsonl 3ab6ddb232c2ed7eeed3d819f560fa20ded6498e8b1f5ec02624060c6fc34ca5
- selection-summary.json 3c7e69dc1c38d09329ee99e5cd2bca9e02b68b230221af4963728623fbd80d4b
- positive.stdout 78dcf4452ed27d0718c280210c0d2705ff445f5b334db72882942cf93ce1212c
- mutant-star.xsh 2abef0f97a74030dd51ba90191abfc1b8dfdb08b8848b2d46e7a828846ce4424
- mutant-star.stdout 37bc4eff534be4af1303070fa6303f7aae3657eaa4be1fdc7cbc7a657c3dc784
- mutant-escape.xsh b05e2811f0bad961e257b46114406f180d9057f3fb66a0ce2b7228745bb218eb
- mutant-escape.stdout bc91327f61d90ab8aebea4a59621f4348833bed1fe777fe3a59e78540dec4d52

Refine observed narrow simple prefixed component only. Sparse actual
pattern diversity and unobserved classes require additional qualified
oracle coverage before larger claims. No runtime glob validity or
filesystem expansion, no full lexer/parser/native/backend/production
or performance claim.
