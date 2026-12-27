# LAB-33 preregistration — raw quoted lexical family + composed scanner
Frozen before selecting new oracle rows or executing candidate (2026-12-27 UTC).

## Hypothesis/disproof
Actual raw text, regex and environment quoted lexing can be composed into
LAB-27's source-start subset exactly, including single/triple quote framing,
literal backslash/dollar, UTF-8 raw payload and newline/EOF unterminated raw
diagnostic code/span. Every independently eligible selected full-source or
derived oracle fragment must reproduce full token tag/keyword/start/end/
lexeme and lexical diagnostics; all ineligible still structured refusal
with no partial tokens. False admission/refusal or any mismatch rejects.
Detect separately mutated triple delimiter and ignored single-newline stop.
No parser decoded values, escaped/nonraw/fmt/interpolation, native speed,
production merge or full frontend claim.

## Exact pins
Reuse verified official LAB-24/27 artifact ID17950686698, Test52045849043
[run](https://github.com/laputa-systems/xsh/actions/runs/52045849043),
exact preview1b96e3ae/tree3c57a51c, ZIP 58,784,798B SHA-256
`d8a6dbeb1a911a6e1dcb83a87973d08936ebcf2c154e33762763ad59bd8eaebe`, sole
member lexer-corpus.jsonl 330,764,438B. XSH reference f23d8dd335403a39f7f0ddcffd64080f2a46a124:
lexer.rs `304f9a0c1e7202e6b9e6db76269fdbe529fbc859c318d46188f147870e4a8a75`,
literal.rs `87ffdfc540d1322719c1dfafa9d8b0cfc2b8000f18384d0b37403940c6b8e9da`,
grammar.rs `363801fe6a7e314e2a062f1f20abf24ec426700dce58e129b32f27b7ebaad90a`,
token.rs `c8fd192f1dbeb0a0c1f778f8bf4ae57237a68feb264bfb71bf4378530a100f85`,
Lean Lexer.lean `55f1b34c4b3180cfad8bb68d7a87c4e2cdda736e65932a6c86d27533a6ab5315`.
Rust literal/lexer/grammar identical to published4201. Actual raw prefixes
in grammar.rs are rx, e, r (regex tag13, env tag9, raw text tag6). Actual
raw scanner chooses 3-byte delimiter when opening has triple, otherwise
1. Stop on matching delimiter; single delimiter stops before CR or LF,
or EOF, produces no token and `lex.unterminated-string` diagnostic from
prefix start to stop. Triple spans newlines. No escapes/interpolation
when raw. Valid UTF-8 inputs preserve decoded bytes but this test observes
lexical spelling/spans only, not parser decoding/semantics.
Reuse LAB-27 merged #39 flat-lexer.xsh SHA
`92f69ba764d17bd1b953b49560382dc20d86a38b6b17b0b9e4c67fe46900bce5`
and numeric.xsh SHA
`1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343`.
Published exact static x86 Crabc4201 XSH SHA
`67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`,
XSHT `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`.
Verify exact checksums before/after, no new compiler builds/model calls.

## Frozen selection, independent byte oracle and composition
1. Same 24,918 full-source selections as LAB-27, exact same artifact
   order and original ordinal: size<=262144; all pair/edge/literal-edge/
   number-edge/spec-edge/doc-edge/nested-fmt/nested-command, first64
   ordinary .xsh, first64 mutation .xsh~0, explicit core/lib/awk.xsh.
   No filtering based on expected pass. No replacing failing rows.
2. Independently allow previous flat token tags and three actual raw
   quoted tags (6 only if raw r" at oracle byte start, 9 raw e", 13 raw
   rx"). Determine prefix using independently projected actual source byte
   positions, not candidate scanner (jq ASCII direct slicing or codepoint
   cumulative UTF-8 width for non-ASCII). Exclude other quote tags,
   dollar29–31, continuations, refused rows. Allow only numeric diagnostic
   codes or lex.unterminated-string whose diagnostic starts at exact raw
   prefix. All others explicit refusal. This is *reference* classification,
   not instructions to the candidate, which receives only source bytes.
3. Add **derived** positive controls from actual exposed oracle records,
   not newly synthesized source:
   - first32 distinct non-ASCII comment token slices (tag14) from any
     existing non-refused <=262144-byte row in artifact/within-token order.
     Include directly adjacent observed newline token if present. Rebase
     actual observed tag14 and optional tag15 spans from original byte
     start, append EOF at fragment end, no other diagnostics. Preserve
     original ordinal + start offset and name, unique full control text;
     distinguish derived control counts from full unmodified sources.
   - first16 distinct raw single-newline-termination and first16 distinct
     raw EOF-termination diagnostic fragments from any non-refused row
     <=262144 bytes, actual lex.unterminated-string diagnostic at raw
     prefix with no enclosing token span. For newline include directly
     adjacent actual oracle Newline token at diagnostic end; for EOF
     diagnostic must end at actual source byte size. Project same
     diagnostic code and rebase span to [0,end-start], newline if present
     and EOF; no lexical token for unterminated quote. Require single
     delimiter for newline controls, allow single/triple for EOF; preserve
     source provenance and exact distinct fragment, no invented input.
   - If fewer available report actual, require >=1 UTF8 comment, >=1
     raw newline termination and >=1 raw EOF termination (among full or
     derived). Otherwise inconclusive without adding uncontrolled sources.
4. Compose actual new raw scanner into LAB-27 before quote refusal. At
   actual source-start dispatch match rx"/e"/r" with correct priority,
   one/triple delimiter rule, scan bytes monotonically, raw no decoding
   escapes/interpolation. On close emit exact tag6/9/13 and span including
   prefix+delimiter. On newline/EOF emit exact diagnostic and no token,
   resume at newline or EOF then normal dispatch. Other LAB27 refusal
   paths unchanged. Preserve source text only as data, never execute it.
5. Positive: compare full eligible token sequence + keyword indices,
   byte spans, slices and diagnostic code/span order, unsupported rows
   explicit valid refusal/no partial, derived control equality.
   Require actual all three raw token tags, raw triple and single, numeric
   and flat coverage, >=1 complete admitted ordinary/mutation source and
   all three derived control classes when available per prior rule.
   Report full vs derived, actual raw token/unterminated/control counts,
   UTF-8 and CRLF observations. No claiming full oracle coverage.

## Negative controls, budget, decision
Two separate mutant arms against same all-selected oracle cases:
(a) force raw delimiter length1 instead of checking opening triple;
(b) disable single-delimiter CR/LF stop; expected nonzero mismatches in
raw-triple rows and raw-newline-termination diagnostic/lexical rows,
respectively. Refusal remains explicit; do not change oracle or eligible mask.
Record exact notes if checker/lint fixes required before first run.
One streamed selection <=4min, three interpreter executions (original and
two mutants) <=120s each, low priority; processing aggregate <=8min.
No core builds/link, model calls, prod paths, external artifact duplication,
or executing corpus code. Exact input and tool digests, actual receipts,
replay and selected provenance digest retained. Any incorrect admission,
token/diagnostic mismatch, positive control gap or failed detection ->
reject/inconclusive. Refine only if all exact comparisons/coverage and both
negative controls pass. Success is narrow raw lexical family integrated
within LAB27, not full lexer/parser, decoded literal values, native
execution/performance or producer replacement. Keep existing roadmap holds.


## Execution notes (append-only)
- Exact candidate check passed, initial lint recommended positional construction for RawStep. Applied only this idiomatic constructor spelling before new oracle execution; subsequent source check and lint both passed. No rule, selection, acceptance or mutation change.

- Initial streaming byte projection produced 1,213 complete full-row records (64 selected ordinary, no derived controls; exact complete-prefix SHA-256 `af4b123279cf95803ff5f052df2ca71335a4f71fce60ce5031eafe75b38ee651`), then stalled on a large non-ASCII source because it rescanned complete source bytes for each comment/diagnostic slice. Stopped this local selector before its time limit; incomplete final output line is discarded, complete records retained. Resume at original artifact ordinal 1213 (prior ordinal 1212, ordinary counter64, all other selection counters zero), use independent precomputed codepoint-offset maps per source and short-circuit projections to avoid quadratic scans; same exact inclusion/eligibility/derived rules, input order and counters. No candidate result was seen. Record actual total selected and verify ordinal uniqueness. This is a projection implementation/resource correction, not widening or changing the preregistered sample.

- The resumed jq per-source offset map also spent too much time projecting large early source rows. Stopped after 792 more complete full rows and 3 derived UTF-8 fragments (795 complete records, prefix SHA-256 `1e0b7adf4bccb6a6f4a14922978359f3786b8a182cbe7dcefdc77174f0ea95dd`), still before any candidate execution. Use the existing host Node v24.24.0 binary SHA-256 `564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd` only as independent data projector; direct Buffer byte slices preserve exact source bytes rather than repeatedly scanning Unicode codepoints. No production Node dependency or candidate language change. Restart deterministic selection from source row0 (same exact mask/counters/controls); require semantic equality of the complete 2,008 previously projected records to matching prefix of new output, then proceed. This replaces a slow projection implementation under existing time/resource limit, not changing the registered sample or reading candidate outcomes.

- The first Buffer selector launch used Node readline, whose logical line framing split a corpus row containing Unicode line separators, producing a JSON parse failure before candidate execution. Replace only input framing with streaming binary LF-byte splitting (the Rust corpus writer uses one literal LF per JSON row and escapes in-string ASCII control LF). Preserve U+2028/U+2029 inside valid JSON/source data, no row normalization. Candidate and admission criteria unchanged; require prior complete prefix semantic equivalence and full row count. No source programs executed.


## Results — completed

Exact verified existing corpus reused, no re-download or large artifact
duplication. The final binary-LF framed Buffer selector streamed all
44,559 official JSONL rows. All **2,008** complete earlier independently
jq-projected records compare semantically byte-identical as canonical
JSON to the final prefix; all 24,918 full-source original ordinals
independently compared byte-identical to LAB-27 selected full ordinals.
All new case identities unique by (ordinal, origin_start, group).
This validates the projection resource/framing corrections without
changing the selected sample or looking at candidate output.

[Actual selector](../../singularity/lab33-raw-quotes/select.mjs)
SHA-256 `ae081ed98cfb313c0bc9631ab407639b9310901e8d9603de19fd598ec41955fd`;
complete selected stream SHA-256
`ed45a78b8a81be7f9763712881d97db17ea88ae5b511ac2622ef52d9feb3ef66`;
actual typed cases SHA-256
`b7678c22edfda589f626653c8f32d66235241237598509a4f7c444a1fefc7064`;
[selection summary](../../singularity/lab33-raw-quotes/selection-summary.json)
SHA-256 `0533bc5f13408ff4e792786f8a1e09b8d711efb3a5da116783c969b1c6a74393`.

| Group | Selected | Eligible and actually admitted | Ineligible and actually refused |
| --- | ---: | ---: | ---: |
| Ordinary repository source | 64 | 9 | 55 |
| Existing mutated source | 64 | 12 | 52 |
| Existing edge cases | 122 | 41 | 81 |
| Representative token pairs | 24,649 | 21,316 | 3,333 |
| Nested quote/interpolation cases | 18 | 0 | 18 |
| Explicit awk source | 1 | 0 | 1 |
| **Full-source subtotal** | **24,918** | **21,378** | **3,540** |
| UTF-8 comment fragments (derived) | 32 | 32 | 0 |
| Raw newline-terminated diagnostic fragments (derived) | 16 | 16 | 0 |
| Raw EOF diagnostic fragments (derived) | 16 | 16 | 0 |
| **Total** | **24,982** | **21,442** | **3,540** |

Derived controls are exact literal slices of existing official oracle
comments or top-level raw unterminated diagnostics, with actual adjacent
newline where present, rebased spans and EOF; not full repository
programs nor newly generated corpus programs. UTF-8 comments came from
16 distinct source row names; each malformed-raw class came from 16
distinct source names. Exact source ordinal/start, fragment source bytes
and SHA-256, expected token/spans and diagnostics in
[derived provenance manifest](../../singularity/lab33-raw-quotes/derived-manifest.jsonl)
22,894B, 64 rows, SHA-256
`06e297314bf5ae4eb621b54bed433d2af097f3e9ee80d4a6f21f8193f4552076`.
Complete source projections remain reproducible from exact archived
official artifact; no full-corpus/raw source duplication.

### Actual composed source-start XSH result

[quoted-lexer.xsh](../../singularity/lab33-raw-quotes/quoted-lexer.xsh)
SHA-256 `cb2184fe3a8e14717d801bb493404423d930cc84453646c22891c54b633bfdd6`;
[numeric.xsh](../../singularity/lab33-raw-quotes/numeric.xsh) exact prior
LAB-27 SHA `1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343`.
Actual pinned Crabc4201 XSH/XSHT exact binaries verified before/after;
source checks and lint pass. Candidate discovers every supported token
start from byte0, extends only raw-family quote dispatch, keeps explicit
refusal for unsupported input and exact prior numeric/flat behavior.

- All **53,763** expected whole-input token rows exactly matched tag,
  keyword, UTF-8 byte start/end, spelling and EOF, plus **185** lexical
  diagnostic instances in order (152 numeric, 33 unterminated raw).
  Zero token-count/tag/keyword/span/lexeme/diagnostic differences, false
  admissions, false refusals or malformed refusal rows.
- All 44 keywords and all 46 supported tags observed. Raw text195,
  raw regex194, raw environment197 =586 raw tokens; 581 single delimiters,
  5 triple. 3 actual raw token lexemes contain backslash; no positive raw
  token lexeme contains dollar, so actual raw-dollar-literal coverage is
  absent (not claimed). All 16 newline diagnostics and 17 EOF diagnostics
  incl 32 actual derived controls matched exact code/span.
- 32 actual derived multibyte comment fragments matched complete source
  lexical spans/newline/EOF. This fills the narrow LAB-27 UTF-8 comment
  control gap; does not establish full unmodified UTF-8 program coverage.
- Refusal reasons: 2,611 quote, 913 interpolation/dollar, 11 continuation,
  5 unexpected-byte, zero numeric contract failure, all 18 known nested
  quote/interpolation rows refuse. Every refused result had in-range
  byte offset/nonempty reason and no partial tokens/diagnostics.
- +571 independently eligible full-source rows vs LAB-27 (mostly pairs;
  actual ordinary/mutated full sources accepted =21, not 21,378 realistic
  complete programs). This is lexical behavior only, not parser decoded
  raw values, regex execution or semantic environment name validity.

Actual process exit0, empty stderr, elapsed9.858s (descriptive only).
[Positive stdout](../../singularity/lab33-raw-quotes/parity.stdout)
SHA-256 `a856348b395d01e081da4531267062122beb8c45b9e44e7593c8e6f67a537a83`.

### Independent negative controls

Both separately mutated source candidates type-checked, ran on exactly
the same unchanged source cases, returned exit1 and empty stderr;
original source/selector/cases/pinned binaries unchanged.

- Force delimiter length1 instead of checking opening triple, SHA
  `5fa244abf1f68e98d563be0eb7addb2ed7d59c8cd9aa2681b897ed4cca9c9263`:
  8 false refusals (5 actual complete raw triple-token rows and 3
  derived EOF diagnostic controls), triple_control=5. No false admission.
  [Triple mutant stdout](../../singularity/lab33-raw-quotes/triple-mutant.stdout)
  SHA `7ca5a5e4931a0512e8af317b20b4c075d4ab22dd63989b2d43b38bc6aa50f036`.
- Remove single CR/LF termination branch, SHA
  `4ab872df2ba5331d7cc27d12599d741b6aaf7e8b484061cba5639ca0285943c7`:
  16 differing rows, all 16 observed raw-newline controls detected,
  each wrong token count/tag/byte span/lexeme and diagnostic, newline_control=16.
  [Newline mutant stdout](../../singularity/lab33-raw-quotes/newline-mutant.stdout)
  SHA `47cf71743c3f9d9537d6506e002b50b44fa6770a65a1c43312a602102538351b`.
- All stderr SHA-256 empty string
  `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
  Positive + two negative actual interpreter executions ~31.1s sum wall,
  preceded by bounded projection correction attempts with no candidate
  output and one final streaming selector. No compiler/link or source
  program evaluation.

### Replay

Use exact checked corpus ZIP, existing host Node v24.24.0 in this research
environment (binary pin above; independent data projector only), pinned
published XSH/XSHT, in fresh scratch. Copy the three stored source files
and selector. The candidate is XSH; the read-only independent oracle
projection is JS Buffer to preserve byte indices without quadratic
Unicode rescans. Node is not a product dependency.

```sh
unzip -p "$ZIP" lexer-corpus.jsonl | node select.mjs > selection-complete.ndjson
jq -s '[.[]|select(.selected)|.case]' selection-complete.ndjson > cases.json
export XSH_MODULE_PATH="$PWD" XSH_PREPARED_CACHE=off
"$XSHT" check quoted-lexer.xsh numeric.xsh
"$XSHT" lint quoted-lexer.xsh numeric.xsh
"$XSH" quoted-lexer.xsh cases.json
sed 's/^  let delimiter = if numeric.prefix_at(source, quote, .*) { 3 } else { 1 }$/  let delimiter = 1/' quoted-lexer.xsh > quoted-lexer-triple-mutant.xsh
sed '/^    return raw_unterminated(start, at) when delimiter == 1 and b in \[10, 13\]$/d' quoted-lexer.xsh > quoted-lexer-newline-mutant.xsh
"$XSHT" check quoted-lexer-triple-mutant.xsh
"$XSHT" check quoted-lexer-newline-mutant.xsh
"$XSH" quoted-lexer-triple-mutant.xsh cases.json  # expected exit1
"$XSH" quoted-lexer-newline-mutant.xsh cases.json # expected exit1
```

**Decision: refine.** Real source-start raw quote family plus comment
provenance feasibility demonstrated for the stated subset, malformed raw
termination code/spans and conservative unsupported-input refusal. Next
separate quoted escape/string subroutine research must tackle actual
escaped bytes, UTF-8 validation, decoded values and exact error rendering,
before interpolation and nested literal semantics compose. No duplicate
production lexer or full frontend/native speed/bootstrap claims; owner
holds and independent Rust/Lean production oracles remain.
