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
