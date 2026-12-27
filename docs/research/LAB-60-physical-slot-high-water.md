# LAB-60: Does physical-slot high-water cause real cold-branch overhead?
Status: completed
Priority: P0
Effort: S

Actual XTS `expression` is 445 calls, 16.28% of summed exclusive site attribution
in LAB16 Tinyspy transpile and 19.56% diagnostics; a large branch-heavy function
with 178 line-leading let/var candidate declarations (lexical lower-bound
screen only, not actual compiler slots). Existing XSH lowering intentionally
assigns distinct dense logical slots, never reuses them across nested lexical
scope exit, and the runtime sizes value and ownership-scope arrays to full
function high-water. Ask whether unexecuted siblings inflate requested bytes
in matched existing-runtime controls, independently of scalar route, layout,
record clone, native compiler, stream or preparation behavior.

- Source audit exact XSH current and XTS profile/source pins, distinguishing
  disjoint lexical names from escaping captures and observable scope ownership.
- Exact wide vs compact unexecuted sibling branch controls, same record typed
  argument and recursive call shape, same arithmetic and hot source flow.
  Cold execution separate. Compare ordinary allocation requests and bytes
  at two call counts and two nesting depths. Scope/defer and overflow controls.
- Preserve real source call/lexical identity; no claim of actual physical slot
  count from source declarations. Existing pool may turn all allocation
  savings into a fixed-capacity effect, not a slope. If no material effect or
  no credible product opportunity, hold rather than invent a compiler.
- If meaningful, derive one narrow physical-slot/liveness verifier contract
  keeping logical checked IDs stable, not reusing resource/escape/debug-visible
  slots until lifetime evidence. No compiler build, no actual consumer edit,
  no timing/speed claim.

See [registration](../../lab/evidence/refresh/2026-12-27-lab60-physical-slot-high-water.md).

## Existing source mechanism

`SlotScope` lower.rs:49–56 explicitly says slots never reused; source
declarations get unique physical `reserve` slots (469–510), exit restores
names and takes max high-water (527–544), checked type facts are indexed by
slot. Reuse would change existing verifier assumptions if directly changing
logical IDs. `FullBuilder` indexed/full.rs:6522 rejects slot type-fact count
mismatch. Runtime lowered_run.rs:8818–8843 can reuse already-bound arg vector
only if enough capacity and typed args, then resize to full slot_count,
otherwise allocates and fills fresh/pool slots; 8939–8953 pool clears/resizes
Int(0). Current explicit_run.rs actual source directly inspected
`take_slot_scopes` clears/resizes parallel owner array and static-call
argument storage reserves full slot capacity. Existing pool is important:
source changes may save retained capacity, not repeated allocations, as
demonstrated by the actual fixed-difference result.

Source screen: expression 5203–6177 has at least 178 simple line-leading
declaration candidates, not a typed IR slot census. Example initial
mutually exclusive lanes: three ordinary locals `bang,written,operand`
(5210–12); five `keyword,after,mark,operand,awaited_name` in second lane
(5219–29); four `operator,after,operand,postfix` and pattern `name`
(5242–50) third lane. Shared outer `s,value,arrow_done,updated`
(5205–8) survive branch boundaries. Some results move into outer
cursor/value; do not classify all branch-local resources safe from lexical
extent alone. Recursion calls parameter snapshots; defer and hidden lifetime
may extend slot ownership. No claim of exact liveness interference graph.

## Decision

**Refine memory-only architectural hypothesis; hold compiler implementation.**
Actual [matched published results](../../lab/evidence/refresh/2026-12-27-lab60-physical-slot-high-water.md#actual-results--2026-12-27-utc)
show deep capacity/requested-byte amplification (40,992B extra depth increment,
+43,536B peak thread balance, fixed over elevenfold call-count change).
No per-call slope gain or speed claim. This is distinct from LAB39 aggregate
call allocation attribution and LAB44/49 scalar route; both controlled
typed-record calls are ordinary scalar_plan_calls=0. Real XTS expression body
attribution >16% doesn't establish what fraction is frame memory.

If work resumes, **keep logical checked binding identities and owner metadata
separate from a physical layout**. Do not renumber verified IR to reuse
source IDs or trust source text declaration names. Begin with only verified
same-type ordinary local slots in mutually-exclusive structured branches:
parameters, captures, escaping callable/resource bindings, any deferred
read, mutable alias, loop/pipeline/frame suspension or unsupported control
flow retain original layout; unknown evidence fails closed. Derive physical
interference from exact owner, structured branch and end-of-lifetime
evidence; each physical slot has at most one current logical owner. Install
a verified side plan once (logical source/type/debug identity remains),
prefer direct checked physical offset on existing immediate rows rather
than per-access map lookup. Clear/drop exactly prior logical value and
owner before reuse; respect scope-owned resources, deferred reads,
retained value snapshots, evaluation order, callbacks, interrupt/cancel
and exceptional cleanup. Do not use unsafe uninitialized storage or add
general graph-coloring machinery. Any new allocation policy must preserve
checked failure/effect ordering. Fail closed to original frame layout
on unsupported proof.

First future step is precise instrumentation of actual lowered slot_count,
allocated/reserved capacity, physical live high-water and true frame/leaf
route by function (expression, parse_as, function_statement), actual
max recursion overlap, scope/writer/defer/capture eligibility, distinct
branch activation counts and real retained memory. Existing profile trace
cannot supply that. Only if real measured product pressure justifies
a candidate (not the synthetic depth control alone): verifier rejects forged
logical owner/type/cross-branch overlap, same-spelling default/parameter/
capture, escaping callbacks, resource cleanup and deference, nested loop
reuse, stale read and out-of-range mapping; exact ordinary/forced profile/
trace/error/real signal/interrupt parity; actual XTS current full conformance
and malformed controls and matched peak process RSS/time-to-first-output/
CPU/alloc under real static Crabc/musl x86/ARM. Require materially better
real peak without new expensive per-access indirection. Until then hold.
