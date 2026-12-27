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

## Results

Exact preregistration 5fb06be0aadc92370cc74a21bf4437b4c039b58e pushed
before all checking/runtime arms. **24 checker invocations** (two exact
exposed inputs, 22 owned controls), **14 runtime arms** (seven accepted
owned non-run controls, normal plus forced frames). No author/consumer
execution, run-form execution, parser/grammar patch, model or sealed task
read, host-side action from fixtures. No fixture repair.

### Actual Luna evidence (not individual pre5 programs)

The existing pre5 report found three of 25 rejected first programs with
a first error from RHS on the following line. Those source examples are
unavailable in the committed exposed corpus used here, so we cannot
check their exact shape or infer that three share one particular grammar
production. The one older exact exposed Luna source pair is informative
but not a replacement for that cohort. Actual luna-pre4-test-merge-1
submitted check exit2; six diagnostics exactly, five already-studied
parse.not-prefix (lines 31,45,54,89 twice) and one
parse.expected-expression at line88:16, generic "expected expression",
no fix. Accepted counterpart check exit0. Its original block places
verdict initializer = at line88 then starts if not history.pass ...
on the following line; the accepted counterpart instead initializes
var verdict: Str = "" and assigns within a separate if chain, plus
negation changes. This is not a successful one-edit newline repair
witness. No original/accepted program was modified or executed.

### Incumbent grammar behavior

Eight of the 22 owned checks accept; one of those is run-same (checker
only). The remaining 14 reject as follows.

| Control | Status / observed distinction |
| --- | --- |
| bare scalar, conditional, const, typed-list and commented initializer newline | each 2, parse.expected-expression |
| ordinary assignment, assignment + postfix guard newline | each 2, same generic diagnostic |
| run initializer newline | 2, same; same-line run form check0, neither form executed |
| incomplete EOF, following declaration and following print | each 2, same |
| following effectful call after missing initializer | 2, same |
| backslash-continuation | 2, parse.line-continuation: outside a command |
| independent Int-returning effectful call statement | 2, check.ignored-result |

The generic parse.expected-expression occurred in 12 owned controls,
at the unresolved separator/newline position, without a structured fix.
It does not tell whether the next line is an intended initializer or a
different statement. The error-family newline is already valid as a
separate production. The source parser and formal rule protect which
construct is allowed to continue, not a universal token rule.

All 14 actually executed non-run control arms exit0 and agree in stdout
and stderr across default and forced frames (empty stderr). Expected
semantic outputs:

| Accepted control | Exact stdout (escaped newlines) |
| --- | --- |
| scalar-same | 4\n |
| conditional-same | yes 1\n |
| grouped | 3\n |
| operator-continuation | 3\n |
| guard-same | 1\n |
| effect-joined-expr | side effect\nafter\n |
| type-family-newline | x\n |

The checked hand-written conditional is the same semantic intent as the
invalid newline variant, with immediately following if expression and
exactly the selected branch's local side effect. Opening parentheses
on the separator line allows a multiline expression, and binary
operator continuation also works. Grouped and operator continuation
both hash 1121cfccd5913f0a63fec40a6ffd44ea64f9dc135c66634ba001d10bcf4302a2;
the conditional output hash is
a3cc2e7fd9e51df8e4963c844bd1e2c5ce7489aa2e5bffc9eb0d25f690861a80.
This establishes concrete existing formatting alternatives, not candidate
parser parity.

### Why not blindly join all initializer newlines?

The incomplete-control sources after = all fail even though the next
line may be EOF, another declaration, a print command, or an ordinary
expression. The effect-next-expr fixture (missing initializer, followed
by mark()) rejects at parse stage. The explicit same-line
let x = mark() checks and really invokes mark exactly once, producing
side effect\nafter\n (SHA
e442edc7cae55d143caf82fc4c09f62422aa2535fe2752ea3a2bc9eb8bf4b431).
The independent mark() statement on its own rejects because its Int
value is ignored. Thus blind join could hide an otherwise meaningful
result-use decision and bind a value the author may not have intended.
No candidate parser was implemented or actually shown to absorb code;
this is a source-design counterexample to an unconditional automatic
whitespace repair, not a regression claim about a prospective
language. Similarly the separate guarded assignment and run-form
production should not be conflated with binding boundaries.

The only exact Luna source example has other simultaneous errors, and
the new-guide pre5 aggregate has only three first errors in this
category. The explicit guide already describes the rule. A narrowly
contextual message when a mandatory binding separator sees NEWLINE
could identify that the initializer must currently begin on the same
line, suggesting same-line if or opening parenthesis. Such a message
must not auto-join, excuse missing expressions, or silently introduce
a new binding meaning. This generic parse failure is not a wrong
diagnostic, and with this limited source evidence we filed no issue.

## Decision

**Keep existing initializer formatting** and prefer targeted
explanation/diagnostic if future actual author data justifies it.
This is a plausible candidate to simplify one guide exception but
not an independently qualified grammar change. A real candidate
would need exact Rust/formal grammar and error-recovery parity,
including split type-close equals, comments/CRLF, missing initializer,
next declaration/expression/command, guard, operator and existing
error-family continuation; prove old valid code and effects unchanged.
Until those and stronger fresh author evidence exist, hold this
experiment at the demonstrated incumbent behavior. No global lexer
continuation change, no automatic repair of author programs, no
grammar patch, no model quality or speed claim.

## Evidence and replay

[Assets](assets/lab56-initializer-line/) hold all 22 exact owned
sources, both exposed checker status/diagnostics, every checker status
and diagnostic stdout, 14 runtime output pairs, original raw
SHA ledger (checker timing stderr hashes only). Disposable scratch
prefix only normalized; prereg manifest validates unchanged.
Final SHA256SUMS 18697c731f72c310192d1fdcbe6326d5a912ef3a5f33845a39bb3e77c78752aa
(79 entries; verified). No duplicate author files stored.

Verify the registered xsht/xsh digests and original selected source
checksums. Copy the two exact corpus files to separate private cwd
as main.xsh; execute only xsht check --format json main.xsh,
XSH_PREPARED_CACHE=off and XSH_MODULE_PATH set to private cwd,
30s bound. Then copy fixed controls and check each with same arguments.
Execute only the seven accepted non-run controls enumerated in
run-status.tsv with exact xsh default/forced frames
(XSH_INTERNAL_TEST_FORCE_FRAMES=1), cache off private cwd. Never
execute run forms, rejected fixtures or author sources. Compare status,
diagnostics and emitted bytes, not timing.
