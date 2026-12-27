# LAB-47 preregistration — ordinary triple/block layout
Frozen before new corpus projection or first candidate execution,
2026-12-27 UTC.

## Hypothesis and disproof
Actual ordinary (plain prefix-free) noninterpolating triple string
scanning and parser-side structural block margin can be expressed
within typed XSH and the existing source-start flat lexer. Compare
global tokens, keyword indices, byte spans/lexemes and admitted lexical
diagnostic codes/spans; only independently exposed, valid parser
literal-record text qualifies decoded values. Invalid escape, invalid
decoded UTF8, invalid block parser margins or contextual interpolation
must refuse with no partial output, not silently reinterpret them.
A mismatch/rejection-mask discrepancy falsifies this narrow candidate;
both actual mutation controls must detect the specified error where
actual oracle observations exist. No new broader frontend/production
claim.

## Pinned inputs and actual source
Reuse exact official Rust/Lean exposed corpus artifact17950686698,
Test52045849043 source preview1b96e3ae/tree3c57a51c, lexer-corpus.jsonl
330,764,438B uncompressed, ZIP 58,784,798B SHA256
d8a6dbeb1a911a6e1dcb83a87973d08936ebcf2c154e33762763ad59bd8eaebe.
XSH reference f23d8dd335403a39f7f0ddcffd64080f2a46a124 source
syntax/literal.rs SHA87ffdfc540d1322719c1dfafa9d8b0cfc2b8000f18384d0b37403940c6b8e9da,
scan_quoted_literal:74-149, escape_end:526,
block_string_chunks:807-946, line_break_len:948-954 and source
controls:993-1069; lexer.rs SHA304f9a0c1e7202e6b9e6db76269fdbe529fbc859c318d46188f147870e4a8a75
lex_string:751-862; parser/literals.rs SHAa61e376f44558ee8c2f491c39de6ea0f1a9a8ed40dec94c3b3d8b91cf917f7e6
decoded_quoted_text:165-182, quoted_text_chunks:184-233,
literal_records_with:554-625; grammar/lean.rs SHA707d16ddfbfe1ccf865ae17044793590177eea4750654613db3fff5484af168c
hand-authored LITERAL_EDGES:1092-1125 and literal export:1328-1373.
LITERAL_EDGES exist upstream and already supply actual block examples;
do not infer coverage of every class until independent oracle projection.

LAB40 #57 merge6d9fa8031fad831d2d059e9b0de3340f338c4f09 source
escaped-lexer.xsh 927c403777f423ef12f73b445e33cc4cb86bb0b60d5d70b89a5fc3df5e342490,
numeric.xsh 1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343,
selector 143e51961df379a1270096b18ffa55cc0b7cb5cc109d285f9541be6aac584741,
complete cases.json SHA28099cf6d3e61da08e7db765595eabfa0728a7bad3d24cc5ba834a617e3e8133.
Same exact published static x86 Crabc4201 XSH
67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d and
XSHT 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9,
host Node24.24.0 SHA564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd
(projection only, no source evaluation). No download/build/production
dependency or full corpus duplicates.

## Independent projection and fixed controls
Keep identical LAB40 24,918 full ordinal/source/group/oracle token
identities and all 130 derived fixtures with identical eligibility,
expected tokens, lexical diagnostics and prior decoded values. Optional
new parser-diagnostic metadata only, no old fixture reclassification.
Full-row mask can widen only from prior plain triple refusal to
direct token tag6 beginning three ASCII quote bytes, no unescaped
${ or $name (ASCII start) in actual spelling; no relevant lexical
invalid-escape/invalid-string diagnostic; actual oracle literal record
at this token start must contain ["text",String] and no parser diagnostics.
Existing raw/rx/e, numeric, flat and valid ordinary-single selection
unchanged. Existing source-start requirement and explicit invalid
refusals retained. EOF-only plain triple lex.unterminated-string
allowed if actual diagnostic starts plain triple without unescaped
interpolation and no enclosing token. No decoder is used to synthesize
an expected value; independent projector reads actual token spans,
literal-record parser diagnostics and data exactly. Missing parser
records or invalid parser margins mean ineligible; no claim reproducing
parser diagnostics on refused input. Record their actual code/range
separately from lexical diagnostic projection.

Additional controls from all non-refused corpus rows <=262144B,
first8 **distinct actual source fragments per group** in artifact/token
order. Use noninterpolating triple tag6 valid text record and no lexical
invalid escape/UTF8. Pure structural layout classification is just
source byte metadata (opening CR/LF after three, final line closing
margin only space/tab, suffix through next physical line break only
space/tab); expected decoded values always independent literal data.
Categories:
- block-nonempty-margin: structural, nonempty closing margin, nonempty
  oracle text. block-zero-margin: structural, zero closing margin.
- block-tab-margin: structural margin contains tab; block-crlf:
  source literal content contains CRLF or lone CR (record exact counts).
- block-blank-line: structural, interior physical blank line containing
  zero or more whitespace; block-partial-blank-margin: structural body
  contains blank line with fewer matching bytes than complete margin.
  Unicode whitespace classification in Node only for selecting, not
  expected output; explicit category block-unicode-blank if such actual
  blank contains multibyte source.
- triple-inline: no opening structural newline OR closing is inline
  (non-horizontal prefix); actual valid text.
- triple-suffix: opening break and closing margin valid, suffix before
  same-line physical break has nonspace/tab. Preserve exact full suffix
  through EOL in this and all suffix-disabled inline cases, including
  original tokens/spans/diagnostics fully contained; add EOF token.
  Select only suffix whose contained tokens and diagnostics satisfy
  existing scope; no truncated token. A separately extracted token
  where suffix whitespace-only / structural disabled by opening/closing
  cannot change actual layout classification, so fragment token-only
  (suffix whitespace has no effect). Do not replace other contextual
  source bytes with invented suffix.
- triple-escaped: valid structural/nonstructural token containing an
  actual escape; no decode in projection.
- block-invalid-margin: actual triple noninterpolating token, parser
  literal diagnostic parse.block-string-margin and no lexical invalid
  diag; structural layout must apply, source token fragment retains
  observed parser diag code/range, expected refusal. Other parser diag
  codes remain unsupported (not claimed rendering).
- triple-interpolation: actual tag6 triple with unescaped ${ or $name;
  expected refusal, no reinterpretation.
- triple-invalid-escape: actual triple token and relevant lex.invalid-escape
  on its range. triple-invalid-utf8: lex.invalid-string diagnostic
  spanning plain triple opener. Refusal only; no decoded text.
- triple-eof: actual plain triple lex.unterminated-string diagnostic
  at no-enclosing-token start with end==source byte length and no
  unescaped marker. Accepted exact rebased lexical diagnostic, EOF,
  no token or decoded value, independent oracle.

Retain actual source origin ordinals/byte offsets and actual oracle
spans relative to fragments. If same source selected under different
class, report overlap, not independent distinct tasks. Positive minimum
must include actual structural margin, CRLF/tab/blank and actual inline
and suffix-disabled control if present; invalid margin and 2 mutations
where present. Any absent class is explicitly unqualified, not replaced
with a synthetic case.

## Candidate design
Extend only direct quote branch, delimiter three scanned before
ordinary one, respecting previous exact backslash skip semantics.
Triple multiline scanner ignores physical CR/LF until three quotes,
or EOF. Detect unescaped interpolation marker before accepting,
continue previous no-output failure. On complete triple, decode full
raw lexical bytes first for escape/UTF8 validity using the same LAB40
decoder; only then process parser structural layout:
- Opening boundary CRLF (2) or CR/LF (1); closing margin from byte
  after last CR/LF to delimiter, all space/tab. Suffix of full source
  after delimiter to next CR/LF/EOF all space/tab, otherwise no margin.
- Body starts immediately after opening break and ends before physical
  break immediately before closing margin (clamp empty at body start).
  For each body line, match closing margin exact byte prefix. Nonblank
  under Rust char::is_whitespace lacking complete prefix -> refuse.
  Blank uses Unicode White_Space, removes only matching prefix, never
  reflows blank content/newlines; preserve exact physical CR/LF/CRLF
  bytes. UTF8 scalar handling uses source-grounded White_Space byte
  sequences (including ASCII VT, not ASCII-only trim). Strip only
  structural prefix ranges; decode retained contiguous source chunks
  separately, in original order, as parser does. Any decode error
  refuses; don't construct text from oracle.
- Nonstructural ordinary triples decode raw literal as existing
  single-string path. Ordinary triple EOF no successful token/decoded
  value, lexical diagnostic only. All prior ordinary single and raw
  variants unchanged. No f/b/p/g/etc case expansion.
- Mutant A: at structural margin admission, return untrimmed valid
  lexical text instead of removing layout (must detect value mismatch
  on actual structural positive controls).
- Mutant B: skip nonblank missing-margin refusal leaving unmatched
  source intact (must detect wrong admission of actual block-invalid-margin
  controls). Exact only-one-site mutations; no changed eligibility.

## Budget and decision
One independently byte-framed corpus pass <=4min, three interpreter
runs original+mutants <=120s each at low priority, check/lint before
execution. Append pre-run source-check or operational deviations only.
No production edits, core compiler rebuild, model authoring or sealed
inputs. Positive zero discrepancies in all previously qualified paths
and new admitted/refused paths, complete exact independent available
values; mutants detect intended defect. Explicit class gaps as above.
Refine narrow slice only; whole frontend, contextual interpolation,
other quote types and native backend separate open gates.

## Outcome (2026-12-27 UTC): refine narrowly
Actual source check and lint clean (two files each); only pre-run
correction removed needless List[Str] annotation from inferred
`pieces`. No adaptive post-result source/eligibility changes. Full
oracle ZIP SHA unchanged before and after. Three actual interpreter
runs exited 0/1/1, all stderr empty, wall
10.937s / 13.874s / 15.170s; these are qualification observations,
not a benchmark.

### Exact independent selection
Streamed all 44,559 official full source rows; identical 24,918
previous full ordinal/name/group/source/oracle token records and same
130 previously derived fragments, previous eligible diagnostics and
decoded values preserved exactly. Full-row eligibility 22,511 ->
22,809 (+298; no narrowing). Total 25,144 unique ordinal + origin +
group identities; 226 derived rows (130 prior, 96 additional).
Additional 96 actual-derived controls comprise 85 distinct source
spellings: 10 overlaps across groups, one shared by three. These are
not independent additional programs. All original byte offsets,
source and decoded-value hashes and parser diagnostic ranges are in
the compact 96-new-controls manifest; old 130 exact controls remain
in LAB40. All actual new classes present, no fabricated controls:
- Structural nonempty margin 8, zero margin 8, blank line 8, partial
  blank margin 7, tab margin 2, CRLF 1, Unicode blank 1.
- Triple inline 8, suffix-disabled 8 (source suffix bytes/tokens
  preserved), escaped 8, malformed EOF 8.
- Invalid parser block margin 7, interpolation 8, invalid lexical
  escape 8, invalid UTF8 6.
The classes with fewer than eight exhausted exact distinct eligible
spellings (no replacement). The observed derived CRLF source has 3 CRLF
breaks and no lone CR; all admitted ordinary triple records contain 9
CRLF occurrences across 3 records (including repeated controls), no
lone CR. Thus lone-CR positive coverage is explicitly missing.
Prior raw-dollar positive coverage remains missing.

### Actual semantics and controls
**22,982 admitted; 2,162 explicit no-output refusals; 58,830 token
records; 235 admitted lexical diagnostics; 1,529 independently exposed
decoded text values, including 357 ordinary triple tokens/values.**
All 44 keyword IDs and 46 token tags; zero count/tag/keyword/span/
lexeme/diagnostic/decoded-value differences, zero false refusal/wrong
admission or partial refuse, zero unqualified decoded values.
Ordinary newline17, EOF21 diagnostics (EOF includes 8 exact new
triple fragments). Candidate explicitly refuses 9 invalid block
margin/decoder cases; actual parser diagnostic code/ranges in manifest
are evidence of ineligibility, **not** a claim that the pilot emits
full parser diagnostics. Raw text199/regex198/env201, single593/triple5,
raw-backslash3, raw-dollar0, raw newline16/EOF17, original 32 UTF8
comment controls still checked.

Mutant A changes only the suffix-boundary guard to return untrimmed
text whenever opening>0 (after prior structural opening/closing checks).
It exits1 with 50 differences: 41 ordinary-triple value diffs including
all 8 nonempty-margin derived controls, plus 9 wrong admissions
including all 7 invalid-margin controls; no token/span/lexical
diagnostic difference on the admitted comparisons. Mutant B changes
only missing-margin refusal to reset matched=0 for that deficient
nonblank line, preserving unmatched bytes but admitting invalid
layout. It exits1 with 9 wrong admissions including all 7 exact
invalid-margin controls, zero other diffs. These actual negative
checks establish that the experiment is sensitive both to block text
semantics and fail-closed parser-side margin admission.

### Replay and SHA256
Use exact pinned xsh/xsht/Node and unchanged official ZIP above.
From scratch containing candidate, numeric module, and projector:
```sh
unzip -p "$official_zip" | node select.mjs > selection.ndjson
jq -s '[.[]|select(.selected)|.case]' selection.ndjson > cases.json
XSH_MODULE_PATH="$PWD" "$xsht" check block-lexer.xsh numeric.xsh
XSH_MODULE_PATH="$PWD" "$xsht" lint block-lexer.xsh numeric.xsh
XSH_MODULE_PATH="$PWD" XSH_PREPARED_CACHE=off "$xsh" block-lexer.xsh cases.json
sed 's/return untrimmed unless horizontal(source, closing + 3, suffix_end)/return untrimmed when opening > 0 or !horizontal(source, closing + 3, suffix_end)/' block-lexer.xsh > mutant-layout.xsh
sed 's/return null when matched != margin_size and !blank_line(source, at, line_end) # missing margin/if matched != margin_size and !blank_line(source, at, line_end) { matched = 0 } # missing margin/' block-lexer.xsh > mutant-margin.xsh
# Evaluate each mutant in identical environment with exact cases; exit1.
```
All source/selection/outputs checked into `lab/singularity/lab47-block-strings/`,
full projected cases regenerated, not duplicated.
- block-lexer.xsh 5db0ea166d93fd5000bc80eb2a3c5bf0b48cf2820b4628e37dfba4c754cc3194
- numeric.xsh 1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343
- select.mjs c4a149fe8870c7b7c693056dcec3584641cac3fa75ae20d1a077b2bc95e47af8
- cases.json 60b61b2f6dbc32104de4bd22cc2cdc4ab9ce3af2a571383f646f9a8f0d50a263
- selection.ndjson 8944d8219b0b29c89e6cf92c8dbf90b570d2cfd219c388d0da1042a5865e9a87
- derived-manifest.jsonl db6a686604b7a7fd45be0470b0bd8ad114dad47964ebad6186ff4ff4e90ff375
- selection-summary.json fcff2146de17162e2cde095fa580694da7a10ae11baca372c7551c5fcca07ce9
- positive.stdout 1be1de3f1f4472daa48cdbc100376f85b57932ad7ebfe905bb47b873d37bd93d
- mutant-layout.xsh 3aad9cb75fcd8b9d201ac8a92ca7f2346867f82f6bf40e51f507882cf474f0a8
- mutant-layout.stdout 462e4e039d1b31418b07f6da0a20480a2b1cd050f22220ba371c9b95deab71d3
- mutant-margin.xsh 48dffc2452636676aae7735620e9ec00b990bac12fe9651e709e1bbd05726ff4
- mutant-margin.stdout ee58ecec06234399225e26d6d42c987985b9ff277119f10e8a0e6e57826e30fe

Refine flat source-start and ordinary valid quote composition, no
production promotion. This small component has a clean direct
oracle, but command interpolation, f/b/p/g/etc contextual string forms,
full parser diagnostic output, complete syntax coverage, native
bootstrapping and compiler economics remain open. Do not infer broad
self-hosted frontend or runtime performance.
