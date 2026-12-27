# LAB-26: Canonicalize command argument splicing
Status: completed
Priority: P0
Effort: M

## Summary
Test whether command-only `@name` can be removed in favor of the existing
`@(expression)` syntax, without changing list, yield, call, or glob splices.
First establish actual parsed command argument sites and whether migration is
mechanical. Paper/inventory only; no candidate toolchain or model invocation.

## Motivation
LAB-17 found a distinct parser/checker/lowering SpliceName branch and an
existing field-path error despite the supported `@(job.argv)` form. The
guide currently requires binding a field path first. Its lexical screen had
1,535 bare @name tokens, only 204 apparent command sites and 527 definite
non-command list/yield sites, with 804 unclassified. This is not an AST
migration inventory. No check.splice-target in exposed 450 baseline cases.

## Design
- Hypothesis: the entire command SpliceName parser and field-path diagnostic
  special case can disappear, with all valid actual target and argv splices
  mapped to `@(name)` and a shorter guide. Disproof: parser has no exact
  available inventory, any observable argv/target/ordering or empty-vector
  discrepancy, changing another splice mechanism, or introducing silent
  reinterpretation of the old syntax.
- Input pins exactly LAB17: XSH f23d8dd335403a39f7f0ddcffd64080f2a46a124;
  published incumbent 4201fdd5ccafb958839a81aa25558a671ed31d9c, xsht digest
  07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9;
  Laputa5693b592aa3eaf103e752047f32b6e991b625616, usr0b76e9fdc450376f1f9c1d41ab8eb5242b417c55,
  XLD3c24a3806746e683fd7143967e9364ff6dd4b2e8, XTS296bb3346211fa91a6b28aeca644ea636430ac5c,
  XSQLitef50f29c5291853b6676bd9bda186119c62f99087, XGitfe8826f68b356047a0a1147a552d5c02cc2f2edf.
- Method: inspect parser and existing native AST/grammar/desugar/check tools for
  exact syntax-type/span identity. Prefer compiler-exported AST or prepared
  program metadata; if unavailable, use precise source parser method with
  deterministic controls, report unresolved rather than claim exact.
  Distinguish SpliceName from SpliceExpr, list/yield/call/glob splices,
  embedded strings/comments, target vs argument and adjacency. Inventory
  exact files, spans and counts, test vs production. Do not execute any fleet
  or exposed author program.
- For verified actual sites, specify syntax-only rewrite on command AST nodes
  and check scope/name/type, target argv0, empty literal and dynamic vector,
  evaluation ordering and redirection, pipeline and spawn, glob, literal
  word adjacency, existing field-path diagnostics. Preserve strict rejection
  instead of reinterpreting `@record.field` or valid legacy token followed
  by literal suffix. No rewrite of unrelated splices. No shipping claim.
- Budget: no compile/build, no candidate implementation, no new model calls,
  no sealed tasks. Exact available published checker or AST tooling can
  inspect sources and independent checker-only controls. If exact AST requires
  a new build, report minimal inspection design and stop before build.
- Decision: refine only if exact command-only migration inventory can be
  established and one full guide restriction becomes unnecessary while all
  known valid programs retain semantics and wrong forms remain rejected.
  Otherwise defer/reject with specific blockers, not lexical extrapolation.

## Deliverables
Registered evidence, inventory/limitations, exact semantic contract, actual
before/after source examples and recommendation. No production PR.

## Decision
**Defer prototype; paper inventory complete.** [Evidence and handoff](../../lab/evidence/refresh/2026-12-27-lab26-command-splice.md) classify 217 command syntax and 1,276 noncommand sites with exact parser-backed reverse equality, 6 keyword-only sites, and 42 unresolved sites in one file. This is not direct AST or checked argv admission. Preserve the frozen read-only inspector and seven role/span controls for an exact matching larger-host build; the current shared library lacks matching full metadata and recovery SVH is wrong. Require exact AST and checked valid command migration and independently authored argv/error controls before proposing a separate prototype. No production change, new Luna run, or claimed agent/performance gain.
