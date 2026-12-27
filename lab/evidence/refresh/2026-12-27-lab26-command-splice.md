# LAB-26 command splice subtraction — frozen paper inventory

Study: [LAB-26](../../../docs/research/LAB-26-command-splice.md). Lab input `9f0a3c03b3285c01bdb6ac8c7f9a43c7b89e78c6`. This is a separate paper study, registered before new inspection/replay. Build LAB14 and candidate LAB21 are explicitly outside this lane.

Exact XSH and six fleet source pins are identical to LAB17 above, whose inventory and exposed manifest are pinned. Published 4201 x86 Crabc xsht SHA-256 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9; XSH source f23d8dd335403a39f7f0ddcffd64080f2a46a124. Main guide source SHA e3539b2e7662167e71f37ba92b4a57a6c49a0a199eedc3809a258c4336f3d061.

Hypothesis/stop: complete command-only removal of name-splice parser/checker special case with existing parenthesized expression splice and shorter guide; no behavior change in target/argv0/order/spawn/pipeline/empty inputs, no silent reinterpretation of old adjacency. Prefer actual compiler parser tree and source-span evidence; lexical screen not sufficient. First inspect available read-only AST/grammar/existing export tools, then inventory the pinned sources and checker-only independent controls if tool supports exact command argument discrimination. Do not build a parser/binary, modify production source, execute author/fleet code, make model calls, or touch sealed exams. If exact inventory requires new instrumentation/compilation, document minimal owner-approved next inspection; no prototype in this arm. No agent-gain claim.

## Results

Pending.

### Parser-only oracle refinement, before fleet inventory

The released `xsht ast` reports declarations and delimiter groups only (syntax/inspection.rs). `xsht grep` only matches expression/for heads; grammar lists rules, not parse trees; spec_trees is a cfg(test) exporter. Existing B rlib lacks its matching full rmeta (actual other lane direct link failed with "only metadata stub found for rlib dependency xsh"); no metadata substitution, rebuild, or repeated link. A tiny public ArenaProgram parser reader would be direct ground truth once the exact matching metadata is available; no new link now.

Existing compiled `xsht desugar` uses the actual parser, formatter and self-roundtrip equivalence without semantic import/type checking. This supports a stronger **parser/formatter oracle** before a direct AST ABI reader. Pinned formatter source `crates/xsht/src/format.rs:2559–2574` prints SpliceName as @name and SpliceExpr (unless glob) as @(expr); list write_expr_safe, yield delegate write_expr, and call splice formatter at 4407 print a simple identifier without parentheses. Independent source-only controls already run:
- Command markers in direct run target/args, spawn run, glued suffix all keep `@(marker)`; list/call/yield bare ident markers become `@marker`.
- A call splice of a field yields `@(marker.items)`, not a bare closed marker. List/yield field and call expressions use normal expression binding; command suffix `@argv.tail` where argv is a List checks and formats `@argv .tail`, and `@(argv).tail` checks and formats `@(argv) .tail`. `@job.argv` where job is Record is check.splice-target (rc2), `@(job.argv)` checks rc0; do not reinterpret existing invalid field spelling automatically. `run @ argv @ extra` also checks, formatting glued; earlier lexical-only screen missed spaced forms.
- Embedded unquoted `user@host` and `prefix@name` are parsed as separate word and splice; quoted strings/comments are not. Token highlight may merge `}@tail` into a variable run. Need raw source span validation, not exact variable-run matching.
- Native formatter `xsht fmt` requires semantic checker and rejected an initial unbound marker control (rc2); do not use that as syntax oracle. Use existing desugar only. None of these programs executed.

Frozen actual fleet method: use lexer highlight JSONL, assert roundtrip, mask strings/path/regex/comment/doc-comment and interpolation delimiters, locate raw ASCII identifier form `@[horizontal-space]*name` with exact source substring (never cross masked spans; glob's path is masked). For each selected source file, obtain incumbent desugar canonical D0 (parser equivalence checked). Replace candidate substrings with unique `@(marker)` (original positions retained), incumbent desugar to D1; each marker must occur exactly once. Exact formatted `@(marker)` classifies command syntax by the existing formatter's distinct branch; unparenthesized marker or nontrivial expression containing marker classifies non-command candidate, with explicit unresolved classification for any ambiguity. Reverse D1: command marker replaces whole `@(marker)` with `@name`, other marker changes identifier only. Re-desugar to D2 and require byte-identical D0==D2 before counting a file's classified original source sites. Formatting changes, nonrecoverable name contexts, parse failures or missing markers remain unresolved. This is a parser-backed source transform with tested formatting distinction, **not direct ArenaCommandArg ID inventory and not typed argv checking**. Native grammar source confirms accepted SpliceName branch only consumes At+Ident, so this horizontal-space raw scan is intended to cover command syntax; note any unsupported constructs. No fleet execution, no code build or modification. Record exact file/span/role where possible and all skipped files. Limit a single low-priority bounded pass; no repeated resource-intensive checks.

### Direct AST inspector preregistration (source only, before any link/run)

The coordinator approved a tiny read-only inspection executable **only after** exact B rlib and corresponding full metadata availability and a free serialized link slot. No compiler-core rebuild for this lane. Existing original B libxsh-b3c7476f44ef93d9.rlib SHA-256 `0ae606653a718df23f8d1666346411fe65d12925d0a0ae3a987554952370dbd0` is preserved; original native-lex invocation and pinned GNU toolchain/profile match existing builder receipt. The original B rmeta was missing; another bin-only link actually failed, no repeated link or mismatched metadata. A separately approved metadata recovery is pending; only exact SVH/target-approved receipt from build owner would lift this hold. Current master and 4201 source syntax directories compare identical; B changes are separate native backend candidate, not parser. No runtime compilation or author evaluation.

Exact [inspector source](../../../docs/research/patches-lab26/inspect.rs) SHA-256 `e96b60e2c1ecbec0bec219005d0469e95a3c1e273ffb0d69de2fc78456369490`, source Git blob 55f34dd0f2da7335373c3777e2daad9635fe0ca6. Public Parser::parse_source_arena_only with no import/evaluation; rejects any parser diagnostics. Traverse source-reachable ArenaChild graph with SugarView::Source, dedup visited nodes and run forms, collect source byte spans of distinct SpliceName / SpliceExpr / glob roles, separate run target/argument, core/proc command arguments, environment/redirection operands, list/yield/call noncommand expression splices. Assert exact source text after @ trimmed equals parsed Name for every name splice, source IDs/ranges valid, no synthetic wrong-span inflation. This is parse-only syntax, not proof of semantic validity, checked argument type or actual execution. No build or execution yet.

Frozen [controls](../../../docs/research/patches-lab26/controls/), expected direct inspector site counts and roles (source parser controls, not runtime):

| File | Expected command name/expr/glob | Other splice roles |
| --- | --- | --- |
| spaced-old.xsh | 4 name: 3 run-target, 1 run-argument; whitespace accepted; glued suffix separate | 0 |
| formatter-valid-before.xsh | 4 expr: 3 run-target, 1 run-argument | 2 list, 1 call, 1 yield |
| formatter-suffix.xsh | 2 expr and 1 glob, all run-target | 2 list, 1 call, 1 yield |
| embedded-word.xsh | 3 name, run-argument; quoted/comments excluded | 0 |
| fields-invalid.xsh | 1 name run-target despite checker rejection (syntax only) | 0 |
| fields-intended.xsh | 1 expr run-target | 0 |
| raw-roles.xsh | 6 name: core-argument, proc-command-argument, redirect-operand, env-operand, run-target, run-argument each 1 | 0 |

Require every role/byte-span control match before any fleet inspector run, plus zero duplicate false positives from source sugar. If any control fails, correct only the inspection utility with appended correction and refreeze; no core change. Compare actual AST name-span counts to parser-marker oracle; make discrepancies explicit rather than coerce. Only count source-known parser sites, disjoint from noncommand roles; do not infer checked argv from raw command core/proc/redirect/env roles. Use low-priority single inspector execution reading authorized source files as text only. No author or fleet programs execute.

### First bounded oracle outcome and one precise recovery

Original pass completed: 2,236 regular XSH files, 565 raw-prefilter/native-highlighted, 423 candidate files with 1,541 candidate spans. 398 source files (214 verified command syntax, 1,117 verified noncommand syntax) passed both desugar parser roundtrips, unique marker discrimination and exact reverse canonical byte equality. 25 files/210 spans unresolved: 6 files/19 sites marked parse failed because raw `@if` keywords in list expressions were mistakenly replaced as bare names; 19 files/191 sites reverse canonical text mismatch after longer marker formatting. Original pass script SHA-256 `623fdf9948e8aa573b8d50e812590d07c70f2b7835168c3352d0021f18937cd6`, exact inventory SHA-256 `ce2898f0c300a7e26f6016fc456415dcf7c49d8c8feffd85f0b5d7beaf01031c`. 

One targeted, cheap retry of these 25 files only is registered here before running. Exclude exact native-highlight keyword token immediately after @ from command-name candidates: parser requires Ident, so this is definite out-of-scope syntax, not a parsed command. Use shortest available ASCII identifiers not present as distinct tokens in original source to reduce formatting-induced width changes; retain exact unique markers, original byte spans, parser self-roundtrips and exact reverse canonical equality. Do not weaken comparison or mark unresolved files proved. No broad rerun, no core link unless separately authorized metadata identity present.

### Final bounded source inventory (completed)

The single registered recovery of 25 unresolved files recovered 24: three
additional command-name sites, 159 noncommand sites, six native-highlight
keyword `@if` sites (out of scope because the command parser requires Ident);
one file's 42 candidate sites remain unresolved. Recovery script SHA-256
`6afcf17107e1b303b5b48c134527f3a9d48c7eab3c792f20f28b8e75f1a03766`;
recovery JSON SHA-256
`c36021399786c28dd535c0ed6145a0ec2064fa267bbb851c1cb243d582f28a71`.
No further retry.

| Repository | Verified command syntax | Verified noncommand syntax | Command in test/dev paths |
| --- | ---: | ---: | ---: |
| Laputa | 109 | 645 | 53 |
| usr | 93 | 377 | 43 |
| XTS | 14 | 225 | 14 |
| XSQLite | 1 | 29 | 1 |
| XLD | 0 | 0 | 0 |
| XGit | 0 | 0 | 0 |
| Total | 217 | 1276 | 111 |

Out of 2,236 regular XSH files, 565 raw-prefilter files were highlighted
with exact byte roundtrip, and 423 candidate files had 1,541 candidate
spans. 422 candidate files establish reverse canonical byte equality under
the pinned parser/formatter oracle. Across all candidate sites:
217 command syntax + 1276 noncommand syntax + 6 keyword-not-name +
42 unresolved = 1541. 106 verified command spans are outside test/dev
paths; path classification is not runtime reachability. XGit has no XSH
files at the pinned revision. This is materially stronger than LAB17's lexical
estimate but is neither an exhaustive direct AST inventory nor checked argv
admission.

The one unresolved file is `usr/tools/session/tests/test.xsh`:
42 sites, original canonical D0 SHA-256
`6d105e46c3fcc7fbd59c19172dcd4a5ea7d459eefabc8db2e8957fd311f717bd`
vs restored D2 SHA-256
`5bbec967ec730cdaf9d5cf9ed07a9e8c98890306f0b171e71fe62c10c24beee4`.
Do not infer those sites' roles from marker output. No source code or parser
was changed, and all fleet and author programs were read only.

Exact [verified span receipt](2026-12-27-lab26-splice-spans.tsv) has 1499
rows (1493 classified syntax + 6 keyword-only sites) plus header, 217,033
bytes, Git blob `4c8041f79b89271c248b963c86a0b9470890853f`, SHA-256
`488cd5414f95d7f8289ea23b700eaf61fa75d0cb3a7019fe8de62dbe6aaa542c`.
Each row records repo, path, path class, line, original source byte span,
classification, exact text, canonical digest. The unresolved file is
deliberately absent. Both original and recovery parser rounds ran against
the same published binary and all pinned sources.

### Migration contract and actual examples

These are representative original source forms at the fixed pins and their
prospective mechanical source-span rewrites, not applied edits or a claim
that the consumer is already migrated:

- Laputa `seed/container_entry.xsh:36`:
  `let status = run.status @command ?` becomes
  `let status = run.status @(command) ?`.
- usr `host/alpine/prov_sys.xsh:156`:
  `run.capture --text env -u TS_AUTHKEY @argv < /dev/null` becomes
  `run.capture --text env -u TS_AUTHKEY @(argv) < /dev/null`.
  Preserve environment, redirection, ordering and the existing error paths.
- XTS `dev/oracles/stratified.xsh:34`:
  `let result = try run.capture --text --timeout=10s @argv` becomes
  `let result = try run.capture --text --timeout=10s @(argv)`.
  The same file's `compare([tools[1], @flags], expected, status)` is a
  noncommand list splice and must remain unchanged.
- XSQLite `dev/qualify/check.xsh:228`:
  `let out = run.capture --text @argv` becomes
  `let out = run.capture --text @(argv)`.

Parser `src/syntax/parser/command.rs:800–822` admits a separate
SpliceName when At is followed by Ident (trivia may intervene).
The semantic name-resolution/field-path branch
(`src/sema/check/command.rs:198–239,1164–1178,1230–1240`) is distinct
from expression checking, though both lower to LoweredRunArgKind::Splice
(`src/runtime/eval/lower/commands.rs:387–401,900–910`). Preserve
name resolution, typed List/NonEmpty handling, Path/Bytes argv behavior,
evaluation once and ordering, direct or spawned command result/status,
target first element, empty dynamic target error versus static empty
literal check, redirection/env/pipe behavior, and expression/splice roles.
The direct checker controls reject Record `@job.argv` but accept
`@(job.argv)`; a *valid* List `@argv.tail` is actually a splice followed
by literal `.tail`, not field selection. A migration of this valid form
must be `@(argv).tail` preserving that separate word; never silently
reinterpret old source or mechanically rewrite invalid record source.
Reject old command syntax with a precise `@(name)` migration diagnostic
until callers are migrated; do not remove global bare name list/yield/call
forms or glob behavior. Distinguish raw parser command argument forms from
checked valid target/argv, particularly core/proc commands, environment and
redirection operands.

The guide restriction can become one `@(expr)` rule, including
`@(job.argv)`, rather than requiring a temporary binding. LAB17's guide
measure is 64 fewer bytes / 12 fewer whitespace words for this exact edit.
No check.splice-target occurred in the exposed 450 checker controls; no
Luna/agent usefulness or performance gain has been tested.

### Direct AST qualification: blocked, not attempted

The separately authorized exact metadata-only recovery returned a full
rmeta with mismatched SVH (new `0cae0c65…`, old `8b51e5f0…`).
The original B rlib was compiled with `-Z embed-metadata=no`; LAB23's
actual direct binary link ended with missing full metadata. The build owner
rejected the mismatch. LAB26's inspector was **not linked or executed**.
No substituted candidate metadata, retry, duplicated core build or
candidate language change. The read-only inspector and its seven frozen
source role controls remain source-only artifacts; no compilation claim.

### Decision: defer prototype; refine the evidence on a suitable host

This paper study advances the evidence, not language changes. The 217 sites
and guide simplification make a direct AST inventory worthwhile, but the
study's decision gate is not passed: 42 unresolved sites, raw-vs-checked
role distinction, no direct AST result and no actual all-site checked
migration/target equivalence. On a larger authorized shared build host,
link the frozen inspector with exact matching library and full metadata
from the pinned source (not a mismatched recovery); require all seven
role/span controls and no duplicate/synthetic inflation before parsing the
same corpus as text. Compare exact original spans to the receipt and resolve
all discrepancies. Separate checked/valid command roles from raw parser
sites. Preregister any subsequent checker-only mechanical migration and
actual independently-authored argv/error oracle before running it. No
sealed tasks or new model execution. If all conditions are met, consider a
separate guardrail-removal prototype under explicit owner authorization;
do not implement or promote on this paper result alone.
