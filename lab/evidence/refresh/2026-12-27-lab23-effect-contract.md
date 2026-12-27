# LAB-23 independent effect-contract qualification: checked nested publication

## Design (registered before first run)

Companion to LAB-23 native consuming-forwarder study, not a new research
number, competing implementation or production change. Independent control,
contract and semantic review lane. Main LAB-23 registration
`339aff9f4de965c384f41523b4fbb56191a394d8` on
`research/native-consuming-forwarders`. LAB-19 [result](2026-12-27-lab19-effect-algebra.md)
provides the ordered-effect discipline, not a production proof.

### Hypothesis and disproof
A new native admission for precisely two statically named Record fields
ending in an Int `+= Int`, mutable local root, no additional type check,
can preserve evaluator ordering, checked arithmetic, semantic snapshots and
existing poll/cleanup obligations. The interpreter computes selector
expressions (when applicable), then RHS, then reads the current root,
validates the complete path, computes and checks the replacement and
publishes. Actual native lowering must preserve that sequence and exact
diagnostic span, not merely produce correct results on happy paths.
A consuming-forwarder inference is a separate later problem: single
successful transfer of an owned value along each actual control-flow path
is insufficient unless no observable old-value read, alias, handler,
cleanup or cancellation path depends on the original.

Any unexpected actual checker/semantic/output or native admission mismatch
is a blocker. Any wrong native-active fault/first-span, lost sibling or
retained snapshot, or omitted checkpoint is a reject of that exact
candidate; refusal of an unsupported shape is correct. Do not widen the
candidate to pass more controls.

### Exact inputs
- XSH source/released Crabc interpreter `4201fdd5ccafb958839a81aa25558a671ed31d9c`,
  executable SHA-256
  `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`.
- XSH indexed assignments.rs
  `16fc46bf754d04a8714adf960e2cf26856919ed609282816d4f8d9638d54c470`;
  explicit_run.rs `f2f60a547660e9a6015faf1c1308114f3217321f3713ea570f8d2b2ffe6c9e9b`;
  evaluator src/runtime/eval.rs
  `024f0df3a15ef5dfb056fd7c1664029e41f2dce970bc102b203aa9ca3abfe875`;
  lower.rs `e8723011f520fd4e5624a8bfd5ebfcaefec87bb52c72aac5138ea1e94c5e5d68`.
- Existing exact shared corrected GNU B emitter
  `f26a7dcd3a878a8ab6e90c539bca105bc9f81be816e72c25dd77d63ded7ba73d`,
  stacked B source patch digest
  `a59eccbfa142d3bfdb5dbfa6516e77f102ce131f337fd1980040aef41ffbe206`.
  Independent original LAB-23 Phase A patch reviewed
  `c5cf33b035960661325c4d04ba7e9657a139266a6d9e0f29fdcc5fb5f8492d56`.
  Source review before execution found the compact Stats representation
  hazard below. Record final amended patch, emitter, package and binary
  exact hashes in an append-only supplement before any candidate execution.
- Actual XTS `296bb3346211fa91a6b28aeca644ea636430ac5c`; scanner blob
  SHA `fab47733a0945e05dc84c56c60c101be78666e47215a17830d6ae7792b2da2ca`,
  parser blob SHA `35760066ff3a3d6cfb29f20b16782ca69d169e2ec312f2112a8387f661af9cad`.
  Known actual store is scan_word's `s.context.escaped_keywords += 1`.
  Prior exact B package/profile receipt is in LAB-18 and LAB-23; do not
  duplicate their full consumer run.

### Method and mandatory independent controls
1. One compact source fixture, runtime-derived Int arguments and typed
   nested records. Pure positive root copies input to local mutable
   record then updates `out.leaf.value += delta / divisor`. Success:
   both positive/negative/zero delta, original whole outer record,
   separately retained inner record, alternate sibling sharing same
   inner record, unchanged unrelated fields and returned leaf. Additional
   positive loop accumulates exact local nested field via fixed factor,
   preserves original and all loop boundaries. For MAX +1, MIN +(-1)
   expect integer-overflow at assignment; when RHS itself divides by
   zero expect RHS fault first even on MAX. Capture full diagnostics,
   actual source span, old snapshot retained in outer defer. Use exact
   same source for all routes.
2. Adversarial pure roots for:
   nested special Stats shape (blanks:Int, blobs:Map[Str,Int],
   code:Int, comments:Int), both runtime-constructed empty and nonempty
   blobs from the interpreter. Source review:
   `lowered_record_vec_or_stats` specializes these, and interpreter
   `lowered_record_field_value` synthesizes leaves; native ordinary
   `Shape.field` alone would yield missing-field. Accept a correct
   representation-aware helper or candidate refusal of that exact
   shape; never allow incorrect native-active missing-field.
   Three-deep nested field, indexed nested path, subtraction, nested
   UInt constraint and nested Str addition must remain refused by this
   admission. Establish actual interpreter positives/negative UInt
   check separately, so refusal tests aren't checker-invalid inputs.
   Record any preexisting unrelated admissions rather than relabeling
   them as new.
3. Actual interpreter-only adversarial effectful RHS writes the same
   root's leaf and a sibling before returning positive delta. Compound
   reads the post-RHS leaf, not a stale value; original aliases stay
   unchanged. Failure case RHS mutates sibling then checked addition
   overflows; cleanup sees original leaf and updated sibling, not lost
   effect nor Unit. Indexed nested assignment selector prints before RHS;
   invalid index + failing RHS must expose RHS error first, with both
   markers in order. Use genuine language scopes and defer. All these
   effectful/nonadmitted roots must remain excluded; do not extend
   Phase A to accommodate them.
4. Existing deadline control: a bounded `within 100ms` around a
   deliberately long but finite pure nested-add loop, with outer defer
   and retained snapshot. Require timeout caught as Timeout, no completed
   body marker, exact cleanup/after order, original snapshot intact.
   Use the same pure root, native witness required when candidate linked.
   Watchdog 10s; if host finishes the intended long loop before deadline
   or deadlines cannot be observed, report not qualified rather than
   changing oracle. Require no wall timing equality and no OS signal
   injection in this small screen. Actual full native signal/trace/
   profile qualification remains elsewhere; compare emitted loop poll
   location against original lowering, no removed poll.
5. Execute exact released interpreter normal and
   `XSH_INTERNAL_TEST_FORCE_FRAMES=1` first for all controls, compare
   status/full stdout/stderr; normalize only physical executable path
   when storing public receipts. Package-only baseline B and exact
   eventual candidate after queue clearance. For candidate, require
   exact native entry on positive and expected-fault roots, forced route
   zero dispatch; package admission alone never counts as actual native
   execution. Root/helper function names, exact fault source and
   argument values pinned with fixture and receipts. No duplicate
   compiler build or unowned linked artifact: coordinate one shared
   CI candidate link if available.
6. Separate source-only Phase B transfer contract: examine actual
   XTS expect/expect_token/expect_syntax, reject/scan/escaped_keyword,
   and name_token's retained old state plus lookahead helpers. Summarize
   each successful return path's parameter definition and guarded
   operand order; check whether forwarding other arguments consume
   or read the parameter, whether callee has conservative owner/effect
   summary, and termination/cleanup observations. Provide explicit
   positive/negative inference shape criteria. No ownership code change
   here; no claimed transfer benefit from static source. A later
   implementation requires actual native witness and matched allocation
   evidence separate from admission.

### Budget and decisions
Ten CPU minutes total, 30s per focused invocation, deadline watchdog
10s. No author calls, external retrieval other than repository artifacts,
heavy compiler/core build, product PR, shipping, new language features
or performance claim. Existing CPU slot only with shared owner consent.
Actual reference failures or source-identified gaps preserved as evidence;
repair fixture syntax transparently without changing the semantic oracle.
Refine only if interpreter routes agree and exact candidate source +
actual native linked tests pass. If candidate cannot be built/linked
within its separately owned queue, report **reference-qualified /
candidate held**, not accepted/native-active. Refuse exact invalid
shapes or unverified ownership. Keep LAB-23's decision separate.
