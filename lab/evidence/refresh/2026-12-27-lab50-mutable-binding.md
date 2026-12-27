# LAB-50 preregistration: treat immutable bindings as a semantic choice

[Task](../../../docs/research/LAB-50-mutable-binding.md).
[LAB17](../../../docs/research/LAB-17-language-subtraction.md) requires
a reduction in mechanisms rather than a shorter guide. Existing studies
have already addressed not-prefix, map iteration, and string indexing;
this experiment addresses a distinct high-frequency unstudied cluster.

## Hypothesis and disproof

Removing the let/var distinction or inferring local mutability from
assignments may shorten the guide, but must not broaden legitimate
writes to parameters, const, captures or par-map workers, change
alias/snapshot behavior, or silently weaken an explicit immutability
choice. Existing immutable callable aliases retain quantified schemes
while unannotated mutable ones are monomorphic: a blanket alias
replacement is not semantics-preserving. A narrow diagnostic correction
for an actual simple lexical declaration could instead save edits
without changing language; source-text correspondence is not a complete
binding/producer proof, and do not auto-apply any author program change.
Reject subtraction if the explicit invariant is useful, or if any
actual current valid code changes meaning under a blanket replacement.
An inferred-local-only design might preserve currently valid programs
if the checker keeps other boundaries, but would still erase intent
of deliberately invalid assignment: evaluate this tradeoff, not claim
a compiler implementation.

## Exact frozen inputs

- Lab master `f794cdc00de689d5f38477b1912b1c296a66577b`.
  Historical exposed `release-f0c70648.jsonl` SHA-256
  `3099c9bc3b936558fd0427b1c84aac7f11a173f7a55d08401dc716214ad59778`,
  cases.json `5085e00f8ba4695549cd76147ccc6f1409b1d0976e8410a0e635c509bd07e7b8`.
  All 40/409 programs with check.assign-let, 231 diagnostics, six
  programs rejected solely for this code. 39 Neutrino programs (230
  diagnostics), one Glimmer (one); not 231 independent author mistakes.
  [Selection](assets/lab50-mutable-binding/corpus-selection.tsv)
  records 80 exact original inputs and module hashes where present.
  Check input unchanged, never execute author code. No extrapolation
  to current weak authors or success rates.
- Exact published release4201
  `4201fdd5ccafb958839a81aa25558a671ed31d9c`, x86-64 Crabc
  xsh SHA `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`,
  xsht SHA `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`.
  Current XSH master `75b973873fea4edfd4eb70dc80312e488b6de7d9`;
  checker stmt.rs Git blob `3607c904deaf70884ef94c1ef72cbe6f85c6f866`,
  scheme_body.rs `7f54f80fee796fe634f135c41b93d0275e17ab1c`,
  SPEC `87451d5087f31484f99752149397312b863c1f1e`, agent-context
  `5cfe2ac67d3f588acadcc248584da38b3a21225b`,
  rank1-inference tests `7fbb9997ae9b34a0ef641b5f54ac00c89d1e146b`,
  checker-streams tests `ae037558fe7fd88cbc3e373d7744626e0c19c218`
  all exact same as release. check_assignment_arena resolves binding
  first, imposes pure-local and parallel capture rules independently,
  then reports check.assign-let if !binding.mutable, with a textual
  "declare with var" suggestion, not a machine repair. SPEC 7 declares
  let immutable, var mutable, local pure-only writes, copy semantics,
  exact compound sequencing; callable aliases and flow facts also
  depend on declaration kind.
- Current XTS main `da7241273b4f8fc5f8f86f0f6dad70dd20646851`,
  src/scanner/scanner.xsh blob `93828ee441c050c02b0ba735037a8a25d5b76a4d`.
  Actual scan_hex_digits uses var end/significant and immutable
  scalar c; hex_escape accepts state:Cursor and deliberately copies
  it into var s, retains let text, updates cursor fields in pure code.
  The synthetic Cursor control follows that local-copy shape; no
  consumer source executed or edited.

## Controls and decision criteria

1. Replay all 40 original submitted/accepted pairs, cache off,
   `xsht check --format json main.xsh`, module svc.xsh if present,
   private XSH_MODULE_PATH. Record current accept/reject and counts,
   exact diagnostic target name, source assignment span, separate
   diagnostic codes and whether a unique explicit source-text
   declaration `let <name>` is visible, matching `var <name>` exists
   in accepted source. This is a conservative text-based opportunity
   screen, not lineage/proof or a mechanically tested patch. Group
   repeated assignment diagnostics by program+name; distinguish mixed
   other checker failures and authors. No diagnostics-based repair
   application, checker replay only.
2. Hand-authored control sources in assets/controls. Preregister
   checks and positive exact outcomes:

| Control | Expected |
| --- | --- |
| local-let / local-var | reject assign-let / accept, print 1 |
| record-let / record-var | reject assign-let / accept, print 6 1 (earlier retained record unchanged) |
| pure-local-copy | accept, print 4 5 abc abc (pure local cursor copy, input and prior alias retained) |
| pure-parameter / proc-parameter | reject immutable parameter mutation; pure also independently checks purity |
| const-binding / loop-binding | reject; a blanket textual declaration-rewrite hint is not valid for all immutable binders |
| pure-captured-var | reject despite var |
| proc-captured-var / proc-captured-let | accept and print 2 2 1 / reject immutable capture |
| par-map-captured | reject even declared var (worker-copy boundary), check only |
| scoped-shadow | discriminating whether same-name inner var permitted; if so print 3 then 1 and do not infer outer mutation |
| callable-let / callable-var | immutable quantified alias accepts Int and Str (42 demo), var selects one instance so rejects conflicting uses |
| typed-callable-var | accept, print 3 then 6 (explicit concrete callable slot can change function keeping signature) |
| compound-order | accept, print 10 then 3 (RHS mutation and compound read-vs-set ordering) |

Compute actual status and diagnostics; if a control syntax itself is
invalid stop that comparison, no unregistered fix. For accepted owned
controls use exact released xsh normal and forced frames with private
working directory, cache off; no external filesystem/process operations
within fixture, no author/consumer execution. Compare status/byte
stdout/stderr and expected semantics, no performance measurement.

3. Decision: explicit immutable binding semantics stay if implicit
general mutability loses any scope/capture, alias/callable or immutability
property; consider a diagnostic improvement only for a unique eligible
local declaration and preserve intentional immutability/const/capture
constraints. A source-only conditional insertion idea is not a
qualified mechanical transformation, and no repair of author program
is executed. No broad mutability rule, guide reduction or speed/fluency
claim without evidence.

Budget: 80 exposed checker calls +18 owned checker controls, at most
20 tiny accepted-owned normal/forced runtime arms (10 ×2), 30s each,
5 CPU minutes. No author or real consumer runs, no external process
or live file actions, no build, models or sealed inputs.

## Results

Exact prereg `935c2bba88747868720e8b9bb9c50e620fa84367` pushed before
any check or run. Actual 80 exact exposed checker-only arms, 18 owned
checker controls and 16 owned runtime arms. No original or accepted
author program, real consumer, child process, live host path operation,
browser, model, compiler build or product edit. No fixture repair.

### Exposed first-edit evidence

All 40 original submitted files reject (exit2), all 40 accepted files
check (exit0). All 231 historical check.assign-let diagnostics recur on
release4201. This cluster is overwhelmingly one author stratum: 39
Neutrino cases, 230 occurrences; one Glimmer case, one occurrence.
Six sole-code cases account for 34 diagnostics, 22 target groups.
The other 34 have other rejection codes as well. A repeated diagnostic
on a single target is not an independent mistake. Dataset is exposed
historical author attempts, not a matched measure of today's models.

Across all actual diagnostics, **147 distinct program+target-name
groups**. All 231 have one diagnostic label at the erroneous assignment,
and zero structured fix suggestions. The source-derived
[binder text screen](assets/lab50-mutable-binding/receipts/binder-text-screen.tsv)
groups exact offending names and assignment start lines. It counts only
simple line-leading `let NAME`, `var NAME`, `const NAME` text,
never infers binding identity from a regex.

| Text correspondence | Groups | Diagnostics | Accepted file has a simple same-name var |
| --- | ---: | ---: | ---: |
| Unique simple let, no same-name simple var/const | 144 | 228 | 76 |
| Multiple simple lets (ambiguous) | 3 | 3 | 3 |
| No simple let | 0 | 0 | 0 |
| Total | 147 | 231 | 79 |

The three multiple-let groups are to_update, to_create, to_delete within
one neutrino-pre4-dns-sync-6 program; each name is defined twice. Actual
binding proof would disambiguate scope, not assume the closest textual
line is right. Even a unique simple lexical text match may not identify
the resolved binder (parameter, shadow, declaration order). Same-name
var in accepted source is a textual correspondence only; accepted sources
may have larger rewrites. **144/147 is not a verified repair rate.**
No submitted file was edited, fixed or executed. It does support that a
concrete declaration site, with binding-aware advice, could address a
substantial recurring navigation burden rather than reducing the
language's safety distinction.

### Owned actual controls

All expected checker outcomes in the registration hold; the
scope-shadow discriminating control accepts. Eight positive sources
execute twice: **16/16 exit0**, exact pairwise stdout/stderr with
identical expected results and empty stderr. Negative cases are checker
rejected and never executed.

| Positive | stdout (line breaks escaped) |
| --- | --- |
| local-var | `1\n` |
| record-var | `6 1\n` |
| pure-local-copy | `4 5 abc abc\n` |
| proc-captured-var | `2 2 1\n` |
| scoped-shadow | `3\n1\n` |
| callable-let | `42 demo\n` |
| typed-callable-var | `3\n6\n` |
| compound-order | `10\n3\n` |

Copy-based value semantics and prior snapshots are observable: the
local var record field update leaves retained alias value1 while
updated list entry is6. Pure cursor copy updates its own local var as
the real XTS caller does; original parameter and earlier copy remain
index4. Explicit proc mutable capture changes total but earlier scalar
snapshot stays1. Shadowed inner mutable storage leaves immutable
outer number1. Compound += reads target after RHS mutation (10),
while ordinary x=x+rhs reads earlier value (3). Subtraction cannot
blur these order and scope rules.

Most discriminating non-mutating counterexample: a generic
`let shared = identity` is a quantified immutable alias, can accept an
Int then Str. Merely changing it to `var shared = identity` rejects
that previously valid usage, check.type-mismatch (monomorphic slot).
Explicit concrete mutable callable var can change function with same
signature as intended. Thus blanket remove immutability / all mutable
is not equivalent even before assignment. An inferred-local-only
proposal might retain quantified aliases with no writes, but that was
not implemented or qualified here and changes rejection of explicit
author-independent immutable binding intentions; do not assert it is
semantically impossible, only that the actual evidence does not warrant
this weakening.

Negative controls:

| Negative | Checker code(s) |
| --- | --- |
| local-let, record-let, proc-captured-let | check.assign-let |
| const-binding, loop-binding, proc-parameter | check.assign-let |
| pure-parameter | check.pure-assignment and check.assign-let |
| pure-captured-var | check.pure-assignment, even var |
| par-map-captured | check.par-map-captured-write, even var |
| callable-var | check.type-mismatch |

The parameter and loop binder have no independent declaration keyword to
replace with var. The const is a distinct prepared binding. The actual
common message advises "declare with var to allow reassignment" even
for these distinct immutable binders. Replacing a captured/module var
would not fix purity, nor does it fix worker-copy capture prohibition.
These concrete misleading-advice controls justify narrow diagnostic
work, not language-wide implicit mutation.

### Narrow issue disposition

Four equivalent/scoped issue queries, four PR queries and the current
canonical TODO exact blob `1143f0a8154276cd8b562b2b4b9dade98e734b66`
showed no overlapping open item. Filed unclaimed
[XSH #1716](https://github.com/laputa-systems/xsh/issues/1716).
Checker already resolves lexical binding identity before emitting generic
check.assign-let: exact current and release scopecheck.rs Git blob
`d48cc40be474fb41216a60f504dc3bacc2579c9a` has ResolvedBindings
declarations and span metadata, with binding origins for targets,
function/block parameters, patterns, scope bindings and other kinds.
This gives a narrow source direction: label the actual immutable
declaration using resolved identity; distinguish ordinary eligible
lexical let from constant, parameter/loop/pattern, captured and parallel
constraints. An actionable replacement suggestion is conditional on an
actual exact eligible binder proof and author intent. Do not
automatically convert all let or const, nor apply fixes by regex.
No production code or machine repair was written or applied.

## Decision

**Reject broad let/var language subtraction.** The high-frequency actual
historical mistakes warrant better precise diagnostics, not an implicit
mutable language or wholesale replacement. Preserve static quantification,
immutable intent, capture/scope and evaluation order. Retain current
explicit rule and let typed mutable locals carry their ordinary intended
meaning. A narrow actual binder declaration location and context-specific
guidance can reduce repeat navigation cost for agents without requiring
more language surface. The 144 text candidates justify investigating
diagnostic resolution, not evidence that 144 programs or groups can
be safely auto-repaired. No new grammar, guide simplification,
author-throughput, model benchmark or shipping compiler proposal.

## Exact evidence and replay

[Assets](assets/lab50-mutable-binding/) contain exact 80 original exposed
input digests (not duplicate programs), all 18 owned sources, all
status TSVs and diagnostic stdout, 147 grouped textual rows, all
16 runtime stdout/stderr, original raw SHA ledger (checker stderr
timing not archived except its raw hash). Disposable path prefix only
normalized in diagnostic output. Prereg sources unchanged, final
SHA256SUMS digest
`d777cb924f1ee38bdeda06f2c1e8261108caf3e628f033b9f1a8106a84c6294e`
(155 entries, manifest verified).

Verify exact published checker/runtime binaries, selection hashes and
prereg source manifest. For each corpus case and arm copy original
submitted/accepted text unchanged to main.xsh, optional task module as
svc.xsh in private cwd; cache off, XSH_MODULE_PATH private cwd, run
checker-only `xsht check --format json main.xsh` with 30s bound. Never
execute corpus programs. Run checker on all owned controls using
same cache/module settings. Only eight accepted control filenames in
control-status.tsv should execute using exact xsh normal and forced
frames (XSH_INTERNAL_TEST_FORCE_FRAMES=1), same private cwd. Compare
status/bytes/diagnostics; no timing assertion.
