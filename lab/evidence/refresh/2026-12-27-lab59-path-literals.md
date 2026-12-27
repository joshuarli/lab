# LAB-59 preregistration — plain prefixed path literal family
Frozen 2026-12-27 UTC before new projection/candidate execution.

## Hypothesis and disproof
Actual p-prefixed single/triple PathString lexical family is feasible
in typed XSH flat source-start composition. Exact path token tag7,
byte offsets/lexemes, lexical diagnostics and parser record decoded
text must match independently exposed oracle; preserve path text
byte-for-byte (no path normalization, resolution, filesystem activity,
or evaluation). Invalid escapes/UTF8 and actual interpolation-like
markers explicitly refuse without partial output. Unknown context
still refuses. A mismatch or wrong eligibility falsifies narrow
candidate, both intended mutants detected if actual controls exposed.

## Sources and exact pins
Same official exposed Rust/Lean artifact17950686698 Test52045849043,
preview1b96e3ae/tree3c57a51c, ZIP58,784,798B SHA256
d8a6dbeb1a911a6e1dcb83a87973d08936ebcf2c154e33762763ad59bd8eaebe;
member 330,764,438B. XSH f23d8dd335403a39f7f0ddcffd64080f2a46a124:
grammar.rs SHA363801fe6a7e314e2a062f1f20abf24ec426700dce58e129b32f27b7ebaad90a
QUOTED_LITERALS:372-436 provides p raw=false and separate fp,
no rp/pr raw path; token.rs SHAc8fd192f1dbeb0a0c1f778f8bf4ae57237a68feb264bfb71bf4378530a100f85
repr(u8) PathString tag7; lexer.rs SHA304f9a0c1e7202e6b9e6db76269fdbe529fbc859c318d46188f147870e4a8a75
dispatch:290-292, lex_string:751-862 validates escapes and String::from_utf8,
only Str interprets ${, PathString remains its own token; literal.rs
SHA87ffdfc540d1322719c1dfafa9d8b0cfc2b8000f18384d0b37403940c6b8e9da
scan_quoted_literal:74-149, escape_end:526, decode_string_text:610-732,
command_string_interpolates:767-770, block_string_chunks:807-819
only Str/Fmt (PathString triple **no block margin normalization**).
parser/literals.rs SHAa61e376f44558ee8c2f491c39de6ea0f1a9a8ed40dec94c3b3d8b91cf917f7e6
reject_path_string_interpolation:18-41 (interpolation_chunks Expr),
decoded_quoted_text:165-182, literal_records_with:578-580 explicitly
rejects path interpolation and emits LiteralValue::Text; expr.rs Git
blob186d8e1898305a6192efaba6ce64bf568ae4e19a:1767-1775 calls
reject_path_string_interpolation, decoded_quoted_text, then distinct
push_path_str_expr, not push_str_expr. Thus oracle validates path
payload only and tag, **not actual runtime evaluated Path/normalization
or filesystem operations**. grammar/lean.rs SHA707d16ddfbfe1ccf865ae17044793590177eea4750654613db3fff5484af168c
literal edges1092-1125 includes p"${x}" p"$x" p"\\${x}" p"$" p"\$x"
p"a${" etc, export1328-1373. Scanner does not interpolate path
boundaries; parser rejects actual expression interpolation only. Our
scope conservatively refuses **any unescaped marker** ${ or $name,
including incomplete ${ that parser may accept as literal, precisely
separating lexical subset admission from parser errors (do not claim
parser rejects every conservative refusal).

Reuse LAB55 #70 merge dea4f2b763e6830c348035a9c1c884c387d42efe:
byte-lexer.xsh f257bc2bfdec60af3bb588a5e881172623c5ca02c60d0b0974420a5d142a7c18;
numeric.xsh 1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343;
selector 05844d1ecf5b80921e6bf609e0ac9a5f433f164028a8e92a482a3d49dfb40952;
cases.json baa9c9538786aa391ef5bd88c42d9241d8325c81146f6c69535adb52d7f94d77.
Published static Crabc4201 x86 XSH SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d
and XSHT SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9;
host Node24.24.0 SHA564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd
(byte projection only). No source execution, new download, core build,
production or model changes.

## Frozen independent projection
Retain exact same 24,918 full identities/source/oracle tokens and
330 prior derived fragments (all old eligibility and expected
text/bytes/diagnostic metadata equal; new path metadata empty).
Only **full** projection and new derived path selector expand mask:
actual tag7 at p" opening, direct literal with no unescaped ${ or
$name ASCII ident start, actual independently exported ["text",String]
literal record at exact start WITH empty parser diagnostics and
no lexical invalid-escape/invalid-string or other unsupported
diagnostics. Path is contextual token type; decode values as separately
typed payload records not ordinary text record. Plain literal $ not
followed marker is allowed, actual escaped dollar allowed. Raw p
variants not invented; triple path same escape/UTF8 decoding, no Str
margin stripping. Actual lex.unterminated-string diagnostic beginning
p" with no enclosing token, single stops newline/EOF or triple EOF;
only no unescaped marker (conservative scope). No parser diagnostics
rendering for refused inputs; actual lexical vs parser diag metadata
recorded.

Additional controls from any non-refused actual source<=262144B,
first8 distinct exact source fragments/group in artifact/token order.
Valid groups require actual tag7, no unescaped marker using byte parity,
actual parser text and no lexical/invalid parser diagnostic. Token-only
fragment+EOF since p triple has no suffix/margin context. Independently
classify **observed** decoded text (no decoding/normalization in
projector): path-absolute (starts /), path-relative (nonempty no / start),
path-dotdot (one /-separated component ..), path-dot (component .),
path-repeated-separator (//), path-trailing-slash (ends / including /),
path-space (contains ASCII space), path-unicode (nonASCII observed text),
and actual source escape parity: path-escaped-dollar (unpaired slash
before $), path-literal-dollar (unescaped $ not marker),
path-hex-high (actual xHH>=128 in valid text), path-escaped-backslash
(actual unpaired slash before slash).
- path-triple (actual p"""), path-triple-layout (opening CR/LF and
  closing physical indentation only horizontal space/tab; observed
  parser retains full content, no layout stripping).
- path-invalid-escape actual tag7 plus lexical invalid-escape
  within token, path-invalid-utf8 actual lex.invalid-string diagnostic
  spanning p" opener, explicit refusal. Path-interpolation-parser:
  actual tag7 with unescaped marker and parser
  parse.path-string-interpolation diagnostics. Path-interpolation-mask:
  actual tag7 with unescaped marker but independent parser supplies
  valid text/no parser diagnostics, still refuse by conservative
  subset. Retain original actual diagnostic spans when present,
  distinguish explicit subset refusal from actual parser error.
- path-newline / path-eof / path-triple-eof actual lexer
  lex.unterminated-string at p" opener with no enclosing token and
  no unescaped marker; single newline adjacent actual Newline token,
  separate EOF classes, rebased exact diag+EOF, no decoded value.
No fabricated new sources, actual ordinal/start and source digest,
record overlaps across groups. All classes with no actual observations
explicit unqualified. Negative control trailing slash and actual
interpolation-parser at minimum if observed.

## Candidate
Add p-prefix direct source dispatch before generic quote refusal,
single/triple scanning and boundary escape skip as lexer, with exact
lexical malformed diagnostic except conservative unescaped marker
refusal. Fully terminated valid source decode using existing
LAB40 nonbyte escape+UTF8 path, **no block margin normalization** for
p triples, no runtime Path normalization. Emit tag7 exact span and
separate DecodedPath payload list; Case compares exact path-specific
text oracle, refuse has no token/diag/text/bytes/path values.
Keep all preceding lexical code and classifications unchanged.
- Mutant A strips the trailing slash from decoded path payload (even
  solitary /), otherwise unchanged. Expected actual trailing-slash
  controls expose decoded-value differences despite identical lexical
  token/diag.
- Mutant B skips just the unescaped path marker rejection, leaving
  lexer delimiter/escape/UTF8 decoding unchanged. Expected wrong
  admission of actual parser-diagnostic path interpolation controls
  and possibly conservatively excluded unmatched markers. Do not
  introduce new parser behavior or mutate other literal families.
Both same frozen oracle and fixed eligibility.

## Budget and decision
One exact byte-framed corpus stream <=4min, source check/lint and
three interpreter runs each<=120s low priority. Zero differences on
admitted lexical tag/keyword/span/lexemes/diagnostics, exact all
independent text/bytes/path values; no wrong admit/refuse/partial;
negative mutants detect intended errors. Report explicit gaps.
Append pre-run source-check deviations only. Refine this scope only,
no product/native/full parser/frontend/self-host/performance or actual
evaluated filesystem Path claim.

## Outcome (2026-12-27 UTC): refine narrowly
Actual source check and lint both passing (2 files each), no
source corrections. Exact prior derived selectors unchanged, only
full projection wrappers and separate new-path selectors expanded.
ZIP SHA unchanged before/after. Three actual interpreter runs exit
0/1/1, all stderr empty. Wall11.492s/13.579s/12.727s are
qualification observations, not benchmark.

### Selection and semantics
Streamed all44,559 full official rows; exact same24,918 full
ordinal/name/group/source/oracle token identities and all330 prior
derived fixtures, exact old eligible lexical/parser-diagnostic
metadata and decoded text/byte values. Full eligible23,010 ->
23,212 (+202 without narrowing). 25,365 unique selection identities;
447 derived rows,330 prior and117 additional actual new controls
(107 distinct source spellings,8 repeated source digests across
groups, not independent extra programs). Actual new derived class
counts: 8 each absolute, relative, dot, dotdot, repeated separator,
trailing slash, space, Unicode and literal dollar; 2 escaped dollar,
5 escaped backslash,5 triple. Single malformed newline8, EOF8.
Invalid lexical escape8/UTF8 1, actual parser interpolation
diagnostic4 and separate conservative marker-mask4 (valid parser
text, no parser diagnostic). No high-byte hexadecimal path escape,
structural-style triple path layout or triple EOF positive in admitted
full or selected-derived sample, explicitly unqualified; no invented
replacements. No raw path prefix exists.
**23,574 admitted and1,791 explicit no-output refused; 60,439 token
records, 267 admitted lexical diagnostics, 1,540 independently
exposed ordinary text values, 277 byte arrays and 288 path payload
text values =1,484 exact path bytes, all exact.** Path metrics include
28 absolute,260 relative,8 dot,8 dotdot,11 repeated-separator,14
trailing-slash,23 space,8 Unicode,6 triple values. No unqualified
admitted values, all48 token tags and44 keyword IDs in composition.
Zero token count/tag/keyword/span/lexeme/diagnostic/text/bytes/path
value discrepancies; zero false refusal, wrong admission or partial
refusal. Actual path lexical diag8 newline,8 EOF,0 triple EOF.
9 path-invalid escape/UTF8 refusal and10 path interpolation refusals.
The representation keeps tag7 and a separate path-payload record;
independent oracle covers decoded spelling, not evaluated Path
normalization, filesystem semantics or full parser. Conservative
marker refusal deliberately excludes some parser-valid text.

Both actual negative controls exit1. Mutant A strips one trailing
slash only from decoded path payload, yielding exactly14 value
mismatches including all8 derived trailing-slash controls, zero
other discrepancies. Mutant B removes only unescaped path-marker
refusal, yielding9 wrong admissions including4 actual
parser-diagnostic controls and4 conservative-marker controls.
No span/lexeme/diagnostic errors on admitted comparisons. These
prove sensitivity to inappropriate path spelling normalization and
to the lexical/semantic admission boundary; we do not infer that
every conservative marker refusal is a parser error.

### Replay and exact source-bound hashes
Use exact pinned published Crabc4201 interpreter/xsht, Node and
official exposed corpus as above. In isolated scratch:
```sh
unzip -p "$official_zip" | node select.mjs > selection.ndjson
jq -s '[.[]|select(.selected)|.case]' selection.ndjson > cases.json
XSH_MODULE_PATH="$PWD" "$xsht" check path-lexer.xsh numeric.xsh
XSH_MODULE_PATH="$PWD" "$xsht" lint path-lexer.xsh numeric.xsh
XSH_MODULE_PATH="$PWD" XSH_PREPARED_CACHE=off "$xsh" path-lexer.xsh cases.json
sed '/value: token(source, 7,/s/decoded:, diagnostics/decoded: if decoded.ends_with("\/") { decoded.byte_slice(0, decoded.byte_len() - 1) } else { decoded }, diagnostics/' path-lexer.xsh > mutant-trailing.xsh
sed '/return path_refuse(start, "path-interpolation") when/d' path-lexer.xsh > mutant-interpolation.xsh
# Run each mutant in identical env/cases; both must exit1.
```
Exact sources, selector, 117-new-controls source/payload digest
manifest, full selection summary, original and mutant stdout checked
into `lab/singularity/lab59-path-literals/`. Full projected cases regenerated, not duplicated.
SHA256:
- path-lexer.xsh af5e316c2a7985608e95c70140c680527830e08735d4c7dae4b480434dfcbc58
- numeric.xsh 1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343
- select.mjs 6650c75473c941d4d91804ade832132e6f36d44f896abb92991446d598af5ef1
- cases.json d07735f679df2a77267af0c7e40ba58d24778f18951b5b956423e365b7d03436
- selection.ndjson a799a038df0bca2e9a3c90aff9a73a2a7fa80d27a62a4fc7fa35dad1485acbcb
- derived-manifest.jsonl 0a58ff63a0dc057b48905835b3b3ea3cac99973b13f6cdc873bd61a3e30f5998
- selection-summary.json 2f8cb35cb1260c9a02adf585bd4759d07b713df619c517c438f63e4b2f683a03
- positive.stdout 3d7f4659808e2eb63630107049fa500d529cb931b88e8e7d281ca8364f61e447
- mutant-trailing.xsh 33cd453ae3bc441b801ef9edee25269c4b6a39912aa5bccd8982dbcc7f450186
- mutant-trailing.stdout 17783c49e7941c6e067630ee9260772e843beb8a7d61b8400120deb653960826
- mutant-interpolation.xsh 57d197049115255f120fd28e5560665b1f1230b0ac4caf7db5782a16faf0a053
- mutant-interpolation.stdout de965c0153e54f33ab432b8a0dce48a1d85a2bb3ef35687d93e176ff184278a7

Refine narrowly, no production promotion. Actual high-byte hex and
structural triple path gaps, full interpolation/command semantics,
formatted paths/globs, Path evaluation, parser diagnostics, complete
frontend and native backend remain separate open gates. No general
self-hosting or performance claim.
