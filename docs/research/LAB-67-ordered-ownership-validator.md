# LAB67: Can ordered effect/ownership validation admit eager fusion and FBIP?
Status: completed
Priority: P0
Effort: M

Build a restricted executable translation-validator prototype grounded in actual
XTS donor shapes and current XSH semantics. Extend LAB19's local motion and LAB31's
record operand order into fusion and storage reuse; do not repeat LAB16 economics,
LAB53 range proof, or LAB60 slot allocation. A successful rule must preserve
first checked failure, cancellation checkpoints, delayed cleanup, observable
writes/reads and ownership lifetime. An unordered public capability mask is
not a legality proof. No production compiler/consumer changes, core build,
timing or inference.

- Closed symbolic schedule algebra: ordered effects and structured loop
  barriers, exact source/callback/view/typed proof premises, private
  nonescaping nonfailing sink recurrence, unique last-use record storage.
  Validator compares symbolic over unbounded iteration, independent
  finite operational simulator challenges legal and intentionally unsafe
  plans. Model premises are not authenticated XSH proof evidence.
- Actual reference donor: XTS duplicate_members eager temporary sink (LAB16
  parked as performance priority), plus distinct parse_as collect→outer
  append→remember_values as a real negative for interleaving/alias reuse.
- Actual published XSH checks and normal/force-marker controls: eager
  materialization versus preserving every predicate, deliberately naive
  prefix, staged vs mixed effects, retained/deferred record snapshots and
  real FsRoot ownership cleanup. Signal own readiness-witness child, verify
  cancellation/defer vs skipped late step. Exact pinned XTS three real
  parser form controls are unchanged source, not native/candidate proof.
- Reject any admitted divergent model or inability to distinguish planted
  counterexamples. Fail closed on unverified facts, observer semantics,
  identities, aliasing, possible allocation failure, first-error ordering,
  scope/poll changes. Future integration only exact verifier-authenticated
  facts and real matched product benefit.

See [registration](../../lab/evidence/refresh/2026-12-27-lab67-ordered-ownership-validator.md).

## Design: ordered schedule rather than purity bits

The executable prototype uses a closed strategy/opcode grammar. Each
operation reconstructs capabilities/effects from admitted opcode semantics;
an effect-facet join is a conservative set projection. The ordered
certificate keeps sequence, loop cardinality/order, source operation
identity, handler and scope boundary, read/write/owner region, exact
checkpoint ID, publish, deferral and cleanup/release. In an actual compiler
these have exact typed source spans, logical binding/owner and value-version
identity, not strings supplied by optimizer. Unknown calls/operations,
unsupported branching, stream/async/callback escape, nonclosed lifetime,
unchecked arithmetic or unresolved capacity all refuse. V2 refuses unknown
plan fields, non-Boolean facts and unknown strategy/kind, missing proof
does not become true. It does not accept arbitrary production IR; it derives
a symbolic schedule from a closed experiment grammar and assumed facts.

Two locally composable rules:
1. **Full eager Boolean sink**: materialized selected-prefix list L_i and
   private running Booleans b_i obey b_0=false and
   b_{i+1}=b_i OR p_i (p_i already evaluated in original order, even if b_i
   true). Induction on i: b_i iff L_i nonempty. This is exact only for this
   single known sink; materialized private storage must not escape, expose
   identity or become observed and *all* erased allocation/growth/length
   arithmetic must be nonfailing under verifier-authenticated premises.
   If predicates/iteration/checkpoints fail midway, no public result;
   identical ordered semantic events, resource ownership transitions and
   cleanup remain. Never use OR's short circuit to skip predicate evaluation.
   A bare source rewrite to a for loop does not prove the actual compiler's
   checkpoint schedule or observers; preserve original call-site hooks and
   spans or refuse when required.
2. **Local FBIP owner reuse**: exact same ground record, last use, sole
   current owner, no retained aliases, delayed read, observable identity,
   mutable borrow or escape; no unproved storage allocation or partial
   public write, same logical owner/version and checked operation/field
   semantics. Private storage adaptation may then replace fresh storage
   without changing returned logical value or lifetime. Captures,
   nested resources, lent handles, transfer between outer scopes,
   deferred observers, mutable alias/suspension and unknown reachability
   fail closed for this narrow grammar. A consumed resource is not simply
   dropped: actual scope phase order stops owned activities, invokes
   defers, then closes still-owned roots/files/locks, and original primary
   error remains primary if cleanup fails. Model only has one simplified
   owner with defer/release; actual transfer/concurrency/cleanup-failure
   cases remain unproven.

Both proofs normalize only a known private data operation, never general
dead-code elimination, generic purity or callback motion. Actual
parse_as collect→statements append→remember_values is deliberately not
admitted as interleaved stage, unless independent future proof preserves
all producer-first failure/observation and retention; source alignment
cannot justify changing XTS's evaluation order. Actual duplicate_members
sink is prior LAB16 known specialized shape, not a new performance claim.

## Decision

**Refine the fail-closed ordered-effect/ownership validator architecture;
hold implementation in XSH.** Actual [LAB67 evidence](../../lab/evidence/refresh/2026-12-27-lab67-ordered-ownership-validator.md#actual-results--2026-12-27-utc):
3,027 operational-model cases, 800 admitted case matches, 12 unsafe plan
families with 1,311 divergent attempted rewrites, seven malformed premise/
encoding refusals, actual published evaluator and six corrected owned-child
external signal outcomes. Actual XTS unchanged three reference rows pass,
36 direct source witnesses and 18 traces pass; prior failed stdout signal
handshake explicitly not credited. Model counterexamples reject both
naive short-circuit and ownership-free in-place update, as well as effectful
producer-consumer fusion. These results justify a precise gate, not a
generic optimization.

Practical next implementation only with product owner permission and
material remaining hotspot: build plan from exact verified FullIR operation
identity, typed source and producer ownership, rederive every certificate
premise and stable checkpoint/observer location during validation (never
trust a serialized Boolean). Keep public EffectSet unchanged; effect join
only conservative screen. Authenticate logical per-iteration events and
matching failure paths; reject unsupported IR rather than extending
whole-program solver. Integrate exact COW/borrow/lifetime proof and
allocator-total qualification (often unavailable). Representative native
candidate must pass forged fact/schema tests, actual root/source conditions,
full trace/error source/interrupt/defer and resource transfer/stop,
cleanup-error primary precedence, forced ordinary parity, real XTS and XLD
full current conformance and matched allocation/time/size benefit on
static-musl/Crabc x86 and ARM. No compiler build or promotion here.
