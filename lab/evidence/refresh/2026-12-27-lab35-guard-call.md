# LAB-35 — one positive yield call guard

[Task](../../../docs/research/LAB-35-guard-call.md), frozen Lab input
`d3e2e98160569c77b62d8710fdb886188c950c7e`. Distinct from LAB30
operator_text reuse, LAB19 invariant reuse, LAB23 ownership and LAB34
generic preparation. Low-cost correctness only; coordinate with LAB30
quiet timing and do not claim timings.

## Registered evidence and hypothesis before execution

Exact clean XTS `da7241273b4f8fc5f8f86f0f6dad70dd20646851`,
parser.xsh SHA-256 `7ccf24f70feaee5a87478e6767d8e55df1762d0c6da5fe343064919cbf7156bd`,
scanner.xsh SHA-256 `ad0f0f7b231a3daed269429e6ccf865c51d1c6a35b7cbf72206be2490c9ad509`.
Current tools.toml pins published XSH `b29303014216eda9e3ec3625f37d1b89d9003c34`;
x86 static xsh SHA-256
`4c98d578490d755316c8922bc7d582004b96dd26af490d204b3b36361b0b016f`,
xsht `8083ce60ddf32bf51e7036a4b2a30a996f99e1eebede9d4e1d82bdfced582fa7`.
Use that exact pair for XTS controls, same published release as profile.
Additionally use current published 4201fdd5ccafb958839a81aa25558a671ed31d9c
xsh and xsht for small independent legality controls only,
SHA-256 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d
and 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.

Frozen prior independent LAB16 attribution baseline
`lab/singularity/phase5_zero_cost/full_xts/evidence/profile-transpile-0-A.json.gz`
(uncompressed SHA-256
`02f588e1b0d831608d509c967df85029c1d8e7475bc0ace4ab8ef8b8653a0c02`,
668,582 bytes). Native xsht-profile/1 complete true, status0,
dropped0, omitted0, no opaque regions. Exact previous command
`xsht profile --json <profile> --quiet src/xts.xsh transpile tests/external/tinyspy scratch-output src/constants.ts src/index.ts src/internal.ts src/restoreAll.ts src/spy.ts src/spyOn.ts src/utils.ts`.
Clean current parser bytes equal actual baseline A source. Definition span
155127..155497 and callsite byte spans match exact source:
- site318 positive `yield_follows(s)` at 251720..251736, line5629:
  332 calls, 2,577 alloc requests, 911,768 attributed allocation bytes,
  1,537,186 exclusive and inclusive ns, scalar_plan_calls0.
- site316 preceding negative call 251464..251480, line5624:
  245 calls, 1,960 requests, 674,240 bytes, 1,235,758ns. **Out of scope.**
- unique parent transpile 96,114,989 attributed allocation bytes,
  793,692,644 inclusive ns. Selected site represents 0.9486% of this parent
  allocation attribution and 0.1937% of its inclusive time.
  No branch-outcome counts; no evidence all calls return false.
  Site time and allocation attribution are historical context, not
  matched optimization gains or a hard upper bound on new call cost.

Exact selected helper begins with
`return false unless state.kind == .Word and state.text == "yield"`,
then reads context and may call scanner.peek.
The actual callsite evaluates only `minimum == 0 and yield_follows(s)`
after all earlier branches. The candidate one-line source analogy in
[yield-guard.patch](../../../docs/research/patches-lab35/yield-guard.patch)
(blob 875eeb4b32dc3e26a8b1434d36300756ade2ecc6) inserts
`s.kind == .Word and s.text == "yield"` after minimum guard and before
the exact unchanged call; do not move or alter earlier branches.
If false, skip call and return false equivalent; if true, call same
snapshot, duplicate total guard only. Actual Cursor is a concrete checked
record, kind enum and text Str fields. A bare slot evaluated once at this
specific location has no intervening mutation, no other call operands or
selector side effects. This is not permission to duplicate full
expressions, change version, move across argument evaluation, or claim
field projection total on erased records/Any/unknown or malformed values.
Skipping a call can alter checkpoint/observer/trace even if a false
branch returns the same Bool; no native or poll claim from source analogues.

## Frozen controls and method

1. Two independent local copies of exact XTS src only with one parser patch
   applied on B, all other files byte-identical. Source-only run, no source
   product write or checkout owner interference.
   [parser-controls.xsh](../../../docs/research/patches-lab35/parser-controls.xsh)
   blob 137258f9e1c5a65b212249825b44b340708a1df5: 14 tiny actual TS texts
   passed as parser text, not executed. The last four use existing pinned
   parser regression cases, explicitly inherited; ten selected fresh texts
   cover normal word, quoted yield (kind not Word), arrow identifier,
   generator/yield*/newline/empty/escaped and non-generator cases. Two
   inherited exact negative diagnostic assertions (TS1005/TS1109 spans and
   messages), six required no diagnostic cases. Compare exit, stdout
   JSON rows and stderr byte-for-byte for original and one-site candidate.
   Projection includes diagnostics code/category/message/span, statement
   count, emit success/code/source mappings, flags and selected side
   table counts; **not** full internal AST or emission-error provenance.
   Run checker and fixture in both copies using b293 pinned pair, ordinary
   and forced-frame requested. Expected 14 rows per run, status0, empty
   stderr, all assertions; exact B/A and cross-mode parity. No performance
   run, no Tinyspy execution or whole consumer suite.
2. [legality-controls.xsh](../../../docs/research/patches-lab35/legality-controls.xsh)
   blob a781619b92b3c004d239d70db797a6411887a92e: independent typed tiny
   Cursor analogue with actual empty/retained/mutated list field and
   failure controls. Run current 4201 checker, then 11 modes in ordinary
   and forced-frame requested, fresh cwd, hard timeout10s. No network,
   external fixture commands or owner file mutation. Explicit negative
   oracle below. The actual input is independently authored, not agent
   outputs or sealed tasks.
3. Use exact commands/checker first; if a source spelling fails, append
   bounded checker-directed correction before runtime, never weaken
   assertions/oracle. One bounded correction per fixture; otherwise stop.
   Record the actual mode if no marker is emitted as requested only.
   Coordination: no CPU timings or concurrent work during another lane's
   measured window; pause rather than expand.

| Independent mode | Expected outcome |
| --- | --- |
| total | rc0, exact `7 paired values; retained 7; updated 8` |
| bad-original, bad-specialized | rc3, index-out-of-range at state.history[0], no stdout |
| arg-original-off | false, then arg,second |
| arg-naive-off | false, then arg |
| arg-original-on | true, then arg,second |
| arg-naive-on | true, then arg,arg,arg,second |
| checked-original | failure trace arg,failure,defer then error |
| checked-naive | trace arg then success |
| fatal-original 0 | rc3 division-by-zero at later argument, no stdout |
| fatal-naive 0 | rc0 false |

All nonfatal rows status0, empty stderr; each stdout entry line-terminated.
The original argument calls happen before the callee guard, including
later argument failure even when the guard would false-return.
A mere caller precondition is not a general license to evaluate an
argument zero or multiple times.

Decision: **refine legality only** if the full fixed controls pass and
actual one-line candidate matches the projected parser/emit outputs.
Reject generalized duplicate/skip motion. Existing historical site share
is small with unknown branch frequency, so do not prioritize a
specialized standalone compiler patch. Reopen only integrated guard-entry
optimization with compiler-verified typed slot/dominance and
noncompletion/observer/poll/failure/ownership admission, actual false
frequency and matched end-to-end economics. Do not infer no poll or
allocation overhead from source parity. No native product changes.

## Result

Pending.

### One bounded fixture spelling correction (before runtime)

Both b293 parser-control checkers rejected four identical
parse.inferred-variant-arm diagnostics at line25: `.Syntax`, `.Semantic`,
`.Unsupported` and `.Internal` cannot head a match arm. The exact
checker prescribes a qualified variant. Change those four heads only to
`model.Syntax`, `model.Semantic`, `model.Unsupported` and
`model.Internal`; labels, cases, comparisons and source patch unchanged.
Original fixture SHA-256
`470c4d2d01fb066bc67f375c968fb64da424f90872afa9c5ca6d05ff0dc23d48`.
The independent legality fixture already passed exact 4201 checker.
No runtime arms have executed. One corrected parser check per arm;
stop if an additional discrepancy is exposed.

The exact private source copies are identical except the one registered
line in parser.xsh (A SHA as above, B SHA
`40bc2e6b805329d36081be1dc5804d3c1e5d8235d8005a391439b47bfdf4395b`).
Patch SHA
`adfe4d86ce59107a7effb813830a03ec799b74605e3a0b2b64b0eb18dc1f1a9b`.
Independent legality fixture SHA
`fcccef646ba03052cacd54dd485fdf6189a22e05ee70be7a30f2a6bddd0f8ee2`.

### Actual result — 2026-12-27 UTC

Corrected exact parser-control blob
`d1d79f15a4c80a4ee34a4dda746a8880b12f793b`,
SHA-256 `c80f87cc63e3fe539a709dff0acf3013711a8a28db63b5293badc12a990461d7`.
Both corrected b293 checker arms exited 0. Exact A/B source comparison
showed only the registered one-line change; no edits to current XTS
checkout, no product branch or consumer repin. Four actual b293 runs
(A/B ordinary and forced-frame requested) exited0, stderr empty; all 14
projected parser/emit rows exactly byte-identical across all four
(56 observations, one common 14-row output). No forced/native route
witness emitted, no timing claim. The
[actual common output](2026-12-27-lab35-parser-controls.jsonl) is 4,207
bytes, Git blob `89b9036dcb6a7c801e00fb35db210407d6af8fd0`, SHA-256
`ce9756fa9a96c18dfddab0c745f2d670c738222d9c78743ece778061315642b5`;
all four empty stderr SHA-256
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
The actual projection included 10 no-diagnostic/emitted cases and four
diagnostic/no-emission cases:
- escaped yield TS1260 syntax span16..26;
- non-generator word TS1163 semantic span15..20;
- inherited arrow TS1005 syntax span22..23;
- inherited unary TS1109 syntax span29..34.

All independent required positive and two exact inherited failure
assertions held, including diagnostic messages. The oracle projects
statement count, exact emitted code and source mappings, diagnostic
category/code/message/span, selected flags and side-table counts, not
entire AST identity or every internal emission failure detail. The prior
profile was not rerun; no new observed actual false-guard frequency.

The independent current 4201 legality checker exited0 as originally
registered. Actual isolated ordinary and forced-frame requested executions
passed **22/22** literal oracle rows, **11/11** cross-mode status/stdout/
stderr parity. Six expected fatal rows, no signal or watchdog.
Two `total` controls each assert seven paired values and retained vs
updated history 7 vs 8. When the candidate true path reads an invalid
history index, source original and specialized both exit3 with the
identical diagnostic and exact source span at legality-controls.xsh:8:3.
The deceptive generalized transformations:
- false guard: original evaluates arg,second before guard; naive caller
  predicate loses second;
- true guard: original arg,second once; naive repeated receiver reads
  call the arg producer three times;
- later checked arg before false guard: original arg,failure,defer and
  error; naive arg and returned success;
- later checked arithmetic failure: original division-by-zero exit3
  at its argument expression (line81:33), naive successful false.
Every mode exactly matches the preregistered outcomes. These eight
negative divergences across modes are deliberate, not product defects.

[Path-normalized actual independent receipt](2026-12-27-lab35-legality-controls.jsonl)
22 rows, 4,595 bytes, Git blob `2182e1311a7d5063dfe7e3ee3d53d0dbbc78c8bb`,
SHA-256 `0a4a602f9b1802cc974717338c12b686adf990e5695610920c5104e470bcdffd`.
Raw local receipt SHA
`9b8ee0523c7f70d1a039ca93e7bbd0bc82a6028b312e7c405a38f7175d8b1b3c`.
Only scratch prefix and executable location are normalized. To reproduce,
run each recorded `args` in its own empty cwd with pinned current
interpreter and normal/forced env, 10s watchdog; no model/author/fleet
program execution beyond the independently authored parser invocation.

### Local admission rule and decision

Only a direct known call whose first dominating branch false-returns may
be considered, with independently authenticated unchanged concrete input
slot, exact typed field selectors and total guard expressions. The exact
callsite's preceding control path and minimum condition stay first.
Actual Cursor.kind is checked enum, text Str, with no unknown projection;
the retained historical snapshot must remain available if needed. Read
the same version; do not move guard across mutation, reordering, checked
error, cleanup or earlier evaluation. If false after the existing
argument evaluation obligations, candidate may avoid the expensive
materialization/entry only if exact verifier, failure span, observer and
poll contract admits that route. If true, unchanged callee body, same
arguments, exact one-evaluation and snapshot behavior. All nontrivial
argument expressions, later args, unknown width/erased type, externally
owned resources, captures or effectful guards require independent proof
or refusal. A callee's initial return predicate tells nothing about
effects incurred while entering it.

No optimization is authorized or demonstrated: source guard analogy on
14 cases plus actual negative source controls establishes bounded
semantic evidence, not execution checkpoint parity or native cost.
Selected one prior profile site represents only 0.9486% of parent
allocation attribution and 0.1937% of its inclusive time, both before
any unknown fraction of false guards or duplicate true-guard cost.
This does not warrant a bespoke standalone patch. **Refine** the
admission constraint, reject general skipped/duplicated call operands, and
defer implementation to a broader verified entry-specialization
opportunity if an actual material end-to-end benefit, false frequency,
typed dominance/version/observation and cancellation qualification are
shown. No compiler build, product patch, new model or sealed task run.
