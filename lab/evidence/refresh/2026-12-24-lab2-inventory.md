# Which semantic areas does XSH's existing test machinery already cover, and where are the gaps?

December 24, 2026 UTC. Design for LAB-2 step 1, written before the first run.
Results go below it, appended. Read-only: no model calls, no builds beyond what
the commands below need, no production changes.

## Hypothesis and disproof

Every scope item in [LAB-2](../../docs/research/LAB-2-transformation-validation-harness.md)
maps to at least one existing generator, test, Lean vector or route. Disproved
for an item if no artifact at the pinned revision exercises it with an oracle
that does not come from the code under test. Gaps, not failures, are the result.

## Inputs

- xsh `93f6b993363e156332401516cb284a055220232c` (re-pin to the qualified
  revision if one is recorded before the run; record which was used).
- lab `b91164e` or its successor on `research/singularity-v2`.
- Starting files: `dev/route_differential.xsh`, `dev/fuzz.xsh`,
  `dev/fuzz_paths.xsh`, `dev/verify/binary/fuzz/`, `tests/xsh/full-inference-*.xsh`,
  `tests/runtime/prepared_cache.rs`, `tests/sema_bundle_view.rs`,
  `formal/coverage.json`, `formal/corpora/*Cases.txt`, `formal/Xsh/Conformance`,
  `experiments/millipede-arith`.

## Method

For each of the 15 scope items in LAB-2 (checked arithmetic, overflow/failure,
records/maps/lists, Optional/Result, callable kinds, generics/rows,
closures/captures, recursive components, aliases/snapshots, stream pulls and
early termination, cleanup/cancellation, module initialization, dynamic
boundaries, malformed evidence, forged evidence) record:
(a) covering artifacts by path; (b) the oracle's source and whether it is
independent of the implementation (Lean model, hand reference, recorded
fixture, or self-agreement); (c) whether it generates inputs or is fixed;
(d) whether a wrong-code mutation would be caught, judged by reading, not
claimed; (e) gap class: none, oracle-weak, generator-missing, not-covered.
Output: one table appended to this page. Reading plus `rg`; no suite is run.

## Must hold

The table cites a path and line for every "covered" claim. A cell that cannot
be cited is a gap. No judgement that a mutation "would be caught" without naming
the assertion that fails.

## Budget

One agent session, scout tier acceptable for the search, a reviewer-tier agent
checks the table against the files. No compute beyond reading.

## Decision rule

Zero or few gaps: LAB-2 step 2 shrinks to the reducer and mutation suite. Many
oracle-weak cells: the first work is independent oracles (Lean vectors) before
generators. Any not-covered item in the cleanup, cancellation or forged-evidence
areas is scheduled first, since the native campaign depends on them.

## Results

Pending.
