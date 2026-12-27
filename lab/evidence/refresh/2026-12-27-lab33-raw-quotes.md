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
