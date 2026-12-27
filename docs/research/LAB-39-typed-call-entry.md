# LAB-39: Does general typed call-entry overhead explain hot tag and Cursor predicates?
Status: completed
Priority: P0
Effort: M

## Summary
Discriminate frame/entry cost from record-copy interpretation in actual XTS
fieldless tag and mixed Cursor predicate families. Evaluate existing
published ordinary execution allocation counters against controlled
call/inline source witnesses, not a new compiler. Receiving owner:
XSH scalar-call lowering / effect legality.

## Motivation
LAB35's exact historical selected yield entry was ~2746 attributed bytes
per call; actual fieldless enum-only meaning_rank, with no wide argument,
was ~2751 per call. The comparable attribution suggests a generalized
entry cost, not just Cursor copying. On that exact root the nine first
guard helper families span 2441 calls / 6.734MB attribution, and
the 236 observed pure no-scalar leaves 28,430 calls / 10.906MB. These
are historical attribution, not savings. Current scalar plan only
admits Int/Bool expression kinds and no fieldless Enum parameter layout.
The actual meaning_rank caller evaluates statement_meaning as its second
argument, so eager argument evaluation must remain even if the transition
winner is already implied.

## Design
- Hypothesis: a meaningful call-minus-inline allocation slope also exists
  for exact fieldless enum transitions with no record parameter, and can
  explain some mixed Cursor call cost independently of wide value copying.
  Measure distinct ordinary execution allocations, not profile timestamps
  or inferred exclusive bytes.
- Exact source donors: XTS da7241273b4f8fc5f8f86f0f6dad70dd20646851;
  meaning_rank (five fieldless Meaning variants, closed precedence) and
  yield_follows first guard (current Cursor11 + CursorContext70).
  Independent source fixture copies the bodies and uses actual XTS
  scanner plus typed locals. Compare all 25 tag transitions against an
  independently ordered rank oracle and actual matched stable false guard
  calls versus source-inline or projected narrow fields.
- Published XTS pin b29303014216eda9e3ec3625f37d1b89d9003c34; actual
  xsh/xsht pair and prior profile pinned in registration. Current 4201
  checker/runtime optional only for separate qualification, never mix
  counters. No compiler build or XTS product modification.
- Method: two ordinary loop sizes (multiples of 25), three matched source
  call/inline families (fieldless tags, mixed Cursor false path, narrow
  projected guard), execution.alloc_count and execution.alloc_bytes with
  prepared cache off. Require exact outputs, tracking active; compare
  slopes, not phase timings or actual product savings. Two baseline
  repeat controls for allocation stability. Preserve uncertainty if
  the runtime counters do not independently distinguish entry and copy.
- Must hold: eager operand order/once, source error and observation
  contracts, version/snapshot, stable fieldless nominal enum identity,
  no unknown widths, interruption and cleanup. Source inlining cannot
  qualify elimination of a call checkpoint. No broad "pure means
  skippable" gate.
- Frozen [experiment and decision](../../lab/evidence/refresh/2026-12-27-lab39-typed-call-entry.md).
  No parser source edit, models, sealed tasks, timing sample or production
  integer-tag change. Stop after registered controls and record limitations.

## Decision
**Refine general typed entry hypothesis; defer an implementation and isolated frame attribution.** [Actual result](../../lab/evidence/refresh/2026-12-27-lab39-typed-call-entry.md#actual-result--2026-12-27-utc): all 25 fieldless tag transitions and actual retained/current Cursor controls matched, both requested evaluator modes. Fourteen tracking-active ordinary allocation runs matched output; both repeat baseline counts/bytes were exactly identical. Call-minus-inline requested byte slopes +422.08 enum, +2240 mixed Cursor, +2648 projected Kind+Str; request-count slopes -2.8, 0, +5. This supports a no-wide-argument cost while refuting attribution of all historical profile overhead to Cursor copy; different source/evaluator paths prevent exclusive frame attribution. No timing or product improvement claim. Preserve nominal identity and eager arguments, exact failure/observer/poll/cleanup and ownership contracts. Require exact route attribution and real measured admission/economics before compiler implementation.
