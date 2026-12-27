# LAB-21 isolated patch stack — source preparation only

No production XSH commit, release, or new model call. Exact seed
f23d8dd335403a39f7f0ddcffd64080f2a46a124. Common and candidate patches both
passed `git apply --check` against the pristine pinned source. The candidate
has not compiled, run, or passed formal grammar regeneration. Neither patch
is approved to apply to master.

## Same-source arms

Use the authorized shared compiler queue after LAB14, no duplicate compiler
install or heavyweight build. Start two isolated clean source trees of the
pinned seed. Apply `common-stdlib.patch` to both (all eight stdlib files with
when/unless token occurrences, expanded with incumbent `xsht desugar`; all
other sugar/format changes are intentionally identical between arms).
A retains existing parser and guide; B also applies `candidate-guard.patch`.
Use uniquely identifiable local candidate source/revision and patch receipts,
the same locked compiler, target, optimization/profile and dependencies;
disable the prepared cache (XSH_PREPARED_CACHE=off) and use separate scratch.
No consumer repins. An ordinary LLVM GNU build is supplemental only, not a
static musl/Crabc shipping qualification.

The candidate contracts accepted grammar and removes two parser expansion
functions and the guarded-discard checker special case. Reject-only
recognition consumes old guard condition, emits explicit migration diagnostic,
removes the guarded payload from the registered statement list and substitutes
benign recovery only; do not execute if diagnostics are present. The two
historic AST/formal sugar representations remain dormant; no claim complete
production grammar/schema deletion. The Lean grammar productions source and
Rust generated representation are manually mirrored for this experimental
arm because no Lean exporter was available; **regenerate with the pinned
actual exporter and review parity before any promotion**. Legacy whole
formal/syntax suite expects old guard grammar and exposure; it has not been
ported or passed. Do not claim it has. Main `xsht guide` is matching evidence;
auxiliary porting guides are not included in a future candidate author prompt
without independent reconciliation.

## Frozen controls (no fixture executed during preparation)

- 8 independently authored files in controls/old accepted by the incumbent
  checker, and their 8 incumbent-desugared equivalents in controls/migrated
  also accepted. Candidate must reject old files (specific
  parse.postfix-guard-removed diagnostic at the removed form) and admit
  migrated files. Existing malformed bare-break-if is separate: rejected
  parse.expected-token under incumbent; candidate must not accept it.
- controls/invariant/argv-and-prefix.xsh is unchanged between arms, accepted
  by incumbent. Preserve plain command literal argv words when/unless,
  quoted print, return-if expression, prefix guard, match guard,
  comprehension filter.
- First use A check old, A check migrated and B check migrated; assert A/B
  migrated exact diagnostic/return parity for all valid fixtures. Only then
  execute independently authored noninterrupt controls under A old, A
  migrated, B migrated with isolated directories and exact stdout/stderr/rc
  comparison. Expected normal rc0 except fail-exit rc4. Assert actual control
  intent separately: return-break-continue prints 1,2,3,4,3; bare-control
  prints 3,2; status-and-order prints condition/payload/payload (Status
  false branch); yield-expression prints keep then 3 and print keep, eprint
  keep separately; error-cleanup prints condition fails, ordinary defer and
  fixture failure, error defer on stderr and never payload; grouped-run
  prints true twice; fail-exit prints refused, exits4. No hidden effect or
  unknown command execution. Invariant emits argv text and both quoted words,
  guard success, filter length2 and guard result1.
- Interrupt fixture: only after A/B check. Start one actual child in each arm
  in isolation with stdout/stderr pipes, wait for exact READY line (bounded
  2s startup control), send SIGINT or SIGTERM to that actual child only;
  compare complete status/signal/stdout/stderr with independent A old/A
  migrated/B migrated. Bounded 5s cleanup watchdog (forced cleanup is failure,
  not pass); require exactly cleanup message, no UNEXPECTED. Re-run both
  signals. No other process signaled.
- Replay **all 450 exposed accepted fixtures** with their original module
  inputs checked on A, candidate B from incumbent parse-roundtripped migrations
  for every guard-bearing accepted source, and if an imported module uses
  guards migrate it symmetrically as an explicit recorded input. Do not run
  any exposed submitted or accepted author program on host. For invalid
  submitted screens apply only exact syntax-only transforms from admitted AST
  or return migration diagnostic; don't count a rejected source becoming
  accepted as improvement without independent judge; keep original exact
  baseline replay and relevant diagnostics. No fresh exams, no model calls.

## Receipts
SHA256SUMS freezes patch and control bytes. Source proof and registration
in LAB-21 evidence; source tree was not changed. First attempted independent
control had a malformed bare break-if (kept as invalid); the Status fixture
initially omitted its required error effect, corrected before freezing.
