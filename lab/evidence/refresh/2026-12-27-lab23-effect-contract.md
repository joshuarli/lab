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

## Reference result (2026-12-27 UTC): qualified; candidate held

The frozen reference source
[nested-store-effects.xsh](assets/lab23-effect-contract/nested-store-effects.xsh)
has SHA-256 `fa8916c6c0403b1d70679c402da675e93e52db80a67624aab01bc9b9318fe529`.
All 18 invocation arms ran on the exact released x86-64 Crabc XSH and
matched normal/forced full status, stdout and stderr. Six succeeded, twelve
were expected runtime failures. Actual independent fresh-output replay
also passed all 18. Initial fixture authoring attempt was rejected only
because a bare identifier map key had been quoted; the exact source and
parse diagnostic remain in attempts/. The syntax repair did not change
any predicate or oracle. All subsequent controls executed.

Reproduce with exact pinned inputs and two new output directories:

```sh
sh lab/evidence/refresh/assets/lab23-effect-contract/verify-reference.sh \
  /path/to/release-4201fdd5/xsh /path/to/new-reference-output
sh lab/evidence/refresh/assets/lab23-effect-contract/verify-baseline-package.sh \
  /path/to/exact-b-emitter /path/to/new-package-output
```

The committed status table records original output digests. Diagnostics
are stored after substituting only physical executable/fixture paths.
The complete compact evidence and checksums live in
[assets/lab23-effect-contract](assets/lab23-effect-contract/).

| Selector / condition | Status | Actual observation, both routes |
| --- | ---: | --- |
| ordinary, alias, loop, all valid refusal shapes | 0 | nested update for negative/zero/positive increment; old root, separately retained leaf and alternate leaf all unchanged, 3 loop increments |
| MAX + 1 | 3 | integer-overflow at 17:3–18:1; outer defer sees MAX/MAX/42 |
| MIN + (-1) | 3 | integer-overflow at 17:3–18:1; outer defer sees MIN/MIN/42 |
| MAX, RHS 1 / 0 | 3 | division-by-zero at 17:21–17:36, not assignment overflow; outer defer sees MAX/MAX/42 |
| UInt leaf 1 += -2 | 3 | constraint violation at 48:3–49:1; retained leaf 1, sibling 42 |
| RHS changes current target | 0 | rhs marker, new leaf 21 (20+1), sibling 99, old alias leaf 5/sibling42 |
| RHS changes target/sibling, then overflow | 3 | rhs marker, defer sees MAX/99 and old alias 5/42, error at 72:3–78:1 |
| invalid index, RHS division faults | 3 | selector, rhs, cleanup=5, then division-by-zero at 85:5–85:10 |
| within 100ms, billion-iteration pure nested-store loop | 0 | Timeout caught; cleanup=5,other=42, retained root intact, no completed-body marker |

No wall time comparison. The deadline control tests that the original
interpreter accepts a real cancellation/cleanup sequence; it is not
evidence that any new native loop checks the same checkpoint.

The successful mode also exercises empty and nonempty blobs using
runtime-derived `StatsLike` record values and then a narrower structural
`{code:Int}` inner type; both exact full and narrower views update code
correctly and preserve original fields/alias. Source confirms the
compact Stats/StatsBlob representation is possible on that four-field
shape; this screen does not instrument actual runtime layout shape.

### Existing native admission baseline (actual, not speculative)

The exact existing corrected GNU B emitter `f26a7dcd…` returned exit 1
and no package image or generated source for the reference fixture because
all eleven function roots refused. Independent replay produced byte-equal
inventory and exact same no-compilable-function error after path
normalization.

| Refusal | Roots |
| --- | --- |
| a checked or compound store | nested_add, nested_loop, deeper_add, indexed_add, nested_sub, nested_str, nested_stats, nested_narrow_stats |
| a UInt result | nested_uint |
| StmtDefer, StmtPrint | rhs_mutates, indexed_rhs_fault |

This is zero existing admission for these functions, not a claim about
the prior XTS coverage denominator. A future candidate must admit only
the intended ordinary typed nested_add and nested_loop (and the actual
scanner slice), preserving all other refusals. Candidate proof requires
actual linked execution witnesses on the newly admitted roots.

### Independent source review: newly caught representation gap

Original LAB-23 two-file patch
`c5cf33b035960661325c4d04ba7e9657a139266a6d9e0f29fdcc5fb5f8492d56`
correctly ordered RHS, immutable path reads, checked add then mutable
publication. However, a structurally verified Record is not necessarily
a borrowable RecordVec. In exact source:
- [eval.rs:2998](https://github.com/laputa-systems/xsh/blob/4201fdd5ccafb958839a81aa25558a671ed31d9c/src/runtime/eval.rs#L2998)
  recognizes the four-field Stats shape and produces specialized
  Stats/StatsBlob. Width-subtyped records may still be those values.
- [assignments.rs:245](https://github.com/laputa-systems/xsh/blob/4201fdd5ccafb958839a81aa25558a671ed31d9c/src/runtime/eval/lowered_run/indexed_run/assignments.rs#L245)
  explicitly reads a synthesized Stats leaf through
  lowered_record_field_value before checked arithmetic.
- Native Shape.field uses
  [lower.rs:10931](https://github.com/laputa-systems/xsh/blob/4201fdd5ccafb958839a81aa25558a671ed31d9c/src/runtime/eval/lower.rs#L10931),
  whose ordinary borrowed field lookup returns None for specialized
  Stats. Thus the original candidate may introduce erroneous
  missing-field on a valid previously interpreted call. This is a
  source-derived defect, not a measured candidate failure.
- The implementation owner revised to require a statically declared
  non-Stats key at both record levels (not merely exclude the exact
  four-field type). Reviewed guarded two-file patch SHA
  `90b8cf24bd53440962e9a5e2ecc379719a7249953e17146cdb858bed1cc8473f`;
  alternate translator-only clone-probe patch SHA
  `7c2031906d522c3078ec8efe0c8931034e868fc76f1bf4bc5cb03ae77e193ebe`.
  These are owned and preserved by LAB-23's writer on its isolated
  branch, not edits made by this independent lane. The guard addresses
  width-subtyped Stats too. Exact fixture verifies both are legal
  interpreter inputs; amended candidate refusal has not yet executed.
- Full type matching also recognizes FsEntry, but its actual synthesized
  fields are Path/Str/Bytes only, never the required nested Record or
  Int leaf, so it cannot satisfy this typed two-path shape. Module is
  not a Record value for that check.
- Interpreter dynamic assignment storage check uses a requirement pack
  only for FullCallableContract::Scheme. The native reader obtains
  verified_callable_type, which refuses every function requiring
  invocation (Scheme), so that separate instantiated constraint cannot
  be silently lost for these accepted Ground functions. The raw
  check=None and exact Int guards remain necessary; do not unwrap
  validators or admit generic/UInt forms.

For ordinary records, the amended clone-probe source first evaluates
RHS, reads both immutable field positions, computes rt.add using original
assignment span, then clones and updates inner and publishes outer. It
can establish admission cheaply if built but is deliberately **not**
an allocation improvement. The guarded helper similarly does checked
arithmetic before mutable descent, using existing COW record operations.
Neither is native-qualified from source review alone.

### Phase B: precise transfer effect contract, source inspection only

At pinned parser.xsh lines 187–207, consider path-sensitive terminal
transfer for actual functions:

| Function | Source exits and independent obligation |
| --- | --- |
| expect | diagnostic guard returns identity; text mismatch returns reject; length match returns scan; non-Word guard returns reject; otherwise escaped_keyword then scan. Each successful exit could transfer exactly once if both terminal callees are proven; the preceding checked subtraction `state.end - state.start` is not necessarily total for arbitrary typed Cursor. Leave its exact evaluation and fault span before transfer. |
| expect_token | identity on preexisting diagnostic; fail_token with formatted message on mismatch; scan on match. Preserve argument evaluation order, included formatted message, and call entry/checkpoint. |
| expect_syntax | identity or fail_token with selected conditional message, otherwise forwards to expect. Do not make branch-specific message expressions eager. |
| name_token | identity or reject, but final `reserved_use(scanner.scan(state), state)` **reads original state twice**; caller must retain old token for classification and postponed diagnostic spans. Do not infer consumption through that path. |
| reserved_expression_start / arrow_statement_word | Bool lookahead, including real later reads/repeated scanner calls; not Cursor terminal forwarding. Refuse as consuming-forwarder summaries. |

The current translator's `taken(function)` recognizes a direct
copy-update at a local declaration and only permits specifically tracked
reads; existing `used_once` counts expression source uses and excludes
some repeated-loop contexts but is not a general continuation-liveness
proof. Do not use it alone for this extension. A small summary could
identify one exact typed definition and transfer count on each reachable
successful exit (zero is allowed only as an explicit unreachable or
nontransfer disposition, identity return counts as transfer), and
require a conservative fixed point of proven direct callee summaries.
Terminal nested chains compose once only if each edge is proven.

Separate caller and callee obligations: transfer of the parameter on
every normal exit does not prove an owned caller can physically give up
its original slot. Require no other argument reads or captured alias
that need the original, and no normal/fault/cancellation continuation,
handler, defer/errdefer or resource observer that can inspect the old
slot. Check exact typed identity and whether destructuring/projections
retain backing; value-semantic independent retained aliases must still
be preserved by COW. Preserve original evaluation and entry/checkpoint
order, and delay physical transfer until required preceding argument
evaluations and the relevant checkpoint are complete. Do not equate
ordinary pure capability with totality; preserve checked failures and
source identity. Unknown or recursive summary without established
fixed-point proof defaults to retained. Preserve current borrowed or
retained dispatch for every uncertain edge, and never weaken Full.

This is a source-level legality recommendation, not a demonstrated
consuming native path. No new allocation or performance result.

### Disposition and exact resumption

**Reference-qualified / candidate held.** The shared compiler owner
confirmed the prior exact B core was built with embedded metadata
disabled and its matching standalone metadata had been removed during
an earlier rejected build. A mismatched candidate rmeta is not an
acceptable substitute. The translator-only candidate link failed before
an executable was produced. The exact existing B executable remained
available for the independently verified baseline refusal above.
No new core build, no substitute metadata, no candidate or production
artifact was executed by this lane.

Resume only when the shared owner provides a verified exact matching core
and metadata or authorizes the normal pinned rebuild. Reconstitute the
guarded/helper or the explicitly separate clone probe from the exact B
source preimage and digest above, register actual final patch/emitter/
package/binary hashes before candidate execution, and run these unchanged
independent selectors. Require exact admission/refusal inventory and
actual native-entry witnesses (including fault and interruption paths;
forced frames must have no native dispatch), full status/stdout/stderr
parity and exact original source spans. Repackage actual unmodified XTS
in the implementation lane; a new transitive refusal is a finding to
record, not license to widen scope. Only the ordinary guarded helper
could later earn measured allocation gains, not this clone probe.
No shipping product gate or production change has passed.
