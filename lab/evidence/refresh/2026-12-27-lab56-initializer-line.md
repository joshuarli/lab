# LAB-56 preregistration: mandatory initializer newline, not broad continuation

[Task](../../../docs/research/LAB-56-initializer-line.md).
[LAB17](../../../docs/research/LAB-17-language-subtraction.md) requires
actual mechanism reduction. Freeze source selection before any check
or run. No new model calls and no sealed tasks.

## Hypothesis, limits, disproof

The latest exposed Luna pre5 aggregate says 25 of 30 failed first
programs were checker rejections; first errors include three starts
after =, three return/fail without function, three type mismatches,
two closing type delimiter and two path write_bytes. No individual
cause dominates. Newline after a mandatory binding initializer
separator is interesting because existing guide says "A line goes on
after an operator or inside brackets, never after =". Could the
exception disappear in one narrowly defined production, while avoiding
accidental swallowing of subsequent statements and retaining formal/Rust
grammar parity? Current grammar also explicitly distinguishes error
family = and assignment, command and guard, so no blanket lexical skip.

The pre5 report is practice material, calibrated to a different
released toolchain; its actual 3 source files are not present in the
committed exposed mistakes corpus. We will not invent them, access raw
sealed data, regenerate them, or claim a three-program replay. In the
38 already-exposed Luna pre4 records (release-ba7e3f2c JSONL), source
sweep for a simple line ending = before newline finds one submitted
source, luna-pre4-test-merge-1. It includes the separate historical
not-prefix errors (already studied) and the binding at line88, not a
sole newline failure. The accepted program uses var verdict and then
an if statement, not just a whitespace change; do not attribute
accepted status to a whitespace repair. Existing same-line or grouped
expression may already suffice; diagnostic improvement or no change
is preferred until exact candidate qualification. If accepting the
newline can absorb an intended independent expression, a generic
automatic fix is not safe.

## Exact inputs

- Lab base `1800ccdda936d2a05057b42557cefd7faa3fae11`.
  Committed pre5 aggregate `2026-12-26-pre5.md` SHA-256
  `1754be7e71f736fcf029b3e99d6fd9c7f69bff2d65e56df9c25f3818903da9da`
  (release-acef0c0ee input, historic only).
  Exposed older release-ba7e3f2c.jsonl
  `66a696436362ff922cbdda9b76c5b1912e864445280a2b2710bbc1c970c0c8dc`
  and cases.json `5085e00f8ba4695549cd76147ccc6f1409b1d0976e8410a0e635c509bd07e7b8`.
  One selected pair `luna-pre4-test-merge-1`: submitted SHA
  `7e70804f744b766d946cdb1eb0b056a7ddcad84be3d0cfb831719966826b8f20`,
  accepted SHA `112140f5b6d8cfeb22cd60c85eaf760746145971ad425401cb33c1c04346fa8b`,
  task pre4-test-merge has no svc module. Exact original sources read only.
- Published release4201
  `4201fdd5ccafb958839a81aa25558a671ed31d9c`, x86-64 Crabc
  xsh SHA `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`,
  xsht SHA `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`.
  Current master `ff1c5833289462e40959fb4693743d6e137d8235`
  and release identical parser stmt.rs blob
  `e8e7bc091cc4edeac0bd13f35b4db92f48b0b572`, expr.rs
  `186d8e1898305a6192efaba6ce64bf568ae4e19a`,
  SPEC `87451d5087f31484f99752149397312b863c1f1e`, guide
  `5cfe2ac67d3f588acadcc248584da38b3a21225b`,
  formal grammar Productions.lean
  `dfa68249b6b837639702dd17eee3f7d937f5f563`, Lexer.lean
  `ca8cd9a900e4a9e2d3b6eb2d3b4eefe832eaa575`.
  Rust parse_binding_arena_only consumes mandatory equals (or split
  type close) then parse_expr_or_run directly; formal binding_rest
  equals then expression_or_run, no layout optional there. Assignment
  separately consumes assign_op then expression/command, guard after
  it. SPEC 2.5 defines lexer continuation by leading continuing token;
  error family grammar already permits newline after =. The direct
  binding and assignment grammars currently deliberately reject bare
  initializer newline. A change would need formal grammar, parser and
  recovery consistency, not just whitespace-strip lexer.
- Actual current XTS main `da7241273b4f8fc5f8f86f0f6dad70dd20646851`,
  src/scanner/scanner.xsh `93828ee441c050c02b0ba735037a8a25d5b76a4d`
  line297: `let kind = if expect_error { model.ExpectError } else {
  model.Ignore }` (actual within same line). This is the same
  conditional initializer form at issue: syntax permits placing if
  immediately after = and continuing block contents over lines.
  Source only, no real consumer execution.

## Checks and decision

1. Check only exact selected submitted and accepted files with
   XSH_PREPARED_CACHE=off xsht check --format json main.xsh and private
   XSH_MODULE_PATH. Record actual code span, other causes, accepted
   structure; no edited or executed author input. Expected submitted2,
   accepted0. Compare historical first-error summary but maintain
   independence of cohorts/pins.
2. Fixed 22 hand-authored controls in assets/controls:
   - scalar-same / scalar-newline expect check0 printing 4 / reject;
   - conditional-same / conditional-newline same block and side effects,
     expect check0 printing "yes 1" / reject;
   - grouped and operator-continuation expected check0, print3; existing
     standard formatting alternatives; backslash-continuation is
     discriminating lexical feature, report status and actual output;
   - comment-newline, typed-newline and const-newline discriminate
     newline token treatment after binding equals; expect reject except
     possible leading bracket lexical continuation (record actual);
   - assign-newline and guard-newline expected reject; guard-same
     check0 prints1. Do not equate binding type-rule and assignment guard.
   - incomplete-decl, incomplete-eof, incomplete-command must reject;
     preserve code+locations; these distinguish ordinary statement starts
     from required expression.
   - effect-next-expr expected reject; effect-joined-expr expected check0
     prints side effect then after; effect-independent may reject unused
     value or accept discarded call (record). Shows that joining a
     missing initializer to the next expression can change intention
     even if same current bytes would be accepted with a different
     boundary. No automatic newline absorption from ambiguous source.
   - run-newline and run-same are checker-only regardless status, for
     grammar distinction, no host child execution. Expected reject and
     accept respectively.
   - type-family-newline check0 as separately documented grammar,
     print x.
3. Execute only accepted OWN hand-authored non-run controls in private
   scratch, cache off, pinned normal and forced frames (no external
   file/process/network operations within programs). Compare exact
   status/stdout/stderr to expectations; no parser patch or reflow of
   author code. Preserve unrelated fixture refusal, no unregistered fix.
4. Decision: if accepted same-line/get-grouping forms preserve effects
   and intent, prefer existing idiom, possibly a focused diagnostic
   when mandatory initializer sees NEWLINE followed by known expression.
   Treat candidate parser extension as held until actual formal/
   recovery/production test suite, including missing, next-statement,
   command, compound and guard boundaries, and concrete fresh author
   evidence. Do not claim interpreter controls measure alternative
   parser equivalence or model quality. Do not generalize optional
   line break after all "=" or operator/guard changes.

Budget 2 checker-only exposed source invocations +22 handwritten
checker controls and at most 24 accepted non-run runtime arms (12×2),
30s each, five CPU minutes. No author program execution, sealed or raw
pre5 reconstruction, model, build, product changes or parser candidate.
