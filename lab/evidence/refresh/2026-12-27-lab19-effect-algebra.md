# LAB-19 preregistration: ordered effects, stable reads and checked reuse

Registered before any experiment execution. Source inspection only precedes
this design. [Task](../../../docs/research/LAB-19-compiler-effect-algebra.md).
This is an exposed deterministic research screen, not a sealed qualification
or permission to modify XSH.

## Hypothesis
A local transformation-specific legality predicate can admit invariant total
typed length motion and dominated successful checked-Int reuse while rejecting
unsafe lookalikes. The useful outcome is a narrow compiler design with actual
positive/negative witnesses, not speculation about a general effect calculus
or a speedup from changing source. The model must distinguish success, first
fault (kind and original operation identity), ordered observations and state.

## Disproof
Any permitted rewrite that changes status, value, writes, first fault identity
or ordered observation trace fails this screen. A planted unsafe rewrite that
the predicate admits also fails, even if a selected test does not diverge.
A zero-iteration loop with a partial expression, mutable receiver, unknown
call, handler or observer boundary is not justified by an empty capability
set. No retrospective relaxation of acceptance.

## Inputs
- XSH source/released Linux x86-64 Crabc binary:
  `4201fdd5ccafb958839a81aa25558a671ed31d9c`, executable SHA-256
  `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`.
  Use the exact released executable, both normal execution and
  `XSH_INTERNAL_TEST_FORCE_FRAMES=1`; no native candidate or new compiler.
- XSH effect source SHA-256 `f4e4bd0d36dfc09f5a8f1ae5ec71908c1242213d9ac1e275604c3f09fef8f063`
  (src/sema/effects.rs); Full schema `2b04a57faa34eabc8337c3dabf250404f35d68f3a414c7428d71458f3520c1c6`;
  verifier effects `68133b80f3e1d8eb3dee7acfa81e8407fa2b62cdc45070dad4660f342527e885`;
  lowered_ops.rs `9786ce9592c384af67cf7065e681cab95503b9854f652c58656b6e611443c672`.
- XTS `296bb3346211fa91a6b28aeca644ea636430ac5c`:
  scanner source SHA-256 `fab47733a0945e05dc84c56c60c101be78666e47215a17830d6ae7792b2da2ca`;
  dev/scanner-oracle.xsh `409f6e22b30ae2b825af8f95b198a158999f736eb0c2160aa4f494808f6fbc9a`;
  dev/scanner_oracle.xsh `20214a4aac29f1bd87c6fd151e5983b8527b1ddb8ab4e780d068493c11471529`.
  Its default driver uses the existing synthetic controls, seven Tinyspy files
  and lexical control. Seven source hashes in filename order:
  constants.ts d24320e4ac82f34c133112e31da7545a87e0d87d6a60feb33dd7702bdc8464d6;
  index.ts e9d763bea244d0470195fe0990fdd3a4af92906c5dd0123794affb6c77e8004c;
  internal.ts c92dfcd694609392be820b0a0ad065bcf51c60450adc02434551ce690085801e;
  restoreAll.ts 66545000ae7907657f282e75c00e9bc197189c138a91ed97a9fbd1a6a8f72715;
  spy.ts 5270ba24c1ed7426743d6e309926c26014cf73e30bf2b954b4b62be77dae9eb7;
  spyOn.ts 69854800be0de8d4c3049ba473644414f430b85bf3c0f238aaa792827bb42e9f;
  utils.ts 5bb79ea92c648ff8800257368a0ad51028517c5123635412acd119159e4b07f9.

## Method and must hold
1. Freeze two XTS copies of the same input. In candidate only, add
   `let limit = text.byte_len()` at the preheader of scan_hex_digits
   (before the mutable counters), and after `let text = s.source.text`
   in re_scan_slash_token. Replace respectively one and two occurrences
   of the condition's `text.byte_len()` with `limit`. Refuse unexpected
   source shape or changes outside these two functions; preserve loop
   bodies, checked math, short-circuit evaluation and checkpoint locations.
   Run exact scanner-oracle command `xsh dev/scanner-oracle.xsh` in each
   copy, then forced frames. Compare return code, stdout bytes and stderr,
   permitting only explicit physical path normalization if needed. All four
   must be successful; compare complete JSONL records, not counts only.
   Count only replaced static occurrences, not supposed runtime savings.
2. Construct a tiny deterministic executable reference model and a
   separate rewrite predicate. Effects distinguish verified local slot
   reads/writes, total operations, checked/faulting operations (fault
   operation identity), unknown/alias-affecting calls, ordered observations
   (host, cancellation, trace/profile/coverage, cleanup/handler). Composition
   preserves order, rather than union alone. LICM requires total verified
   immutable length, exact stable receiver and no write/unknown kill on
   any region path; checked CSE requires a dominating first success, same
   operands, no writes/unknown kill, same failure/cleanup region and
   unchanged observations. Never move a checkpoint or discard an
   observation; when observer attribution is not preserved, refuse.
   Enumerate at least the Cartesian product of lengths 0/1/3, loop
   counts 0/1/3, mutable-write presence, unknown-call presence and observer
   presence for motion, and checked inputs Int min/-1/0/1/max, exact
   repeat vs changed input, dominance and boundary flags for reuse (finite
   model, not a proof). Compare each allowed model transformation with an
   unoptimized independent evaluator; retain rejected cases and concrete
   naive-rule counterexamples. Any accepted mismatch is a hard failure.
3. Actual XSH controls for immutable Str empty/ASCII/multibyte, Bytes
   length/retained view if supported, zero/one/multiple iterations, stable
   checked reuse success and first-fault behavior, and deliberately unsafe
   partial hoist into a skipped loop, changed receiver, unchecked
   reassociation/reordered first fault, short-circuited checked operation,
   caught/propagated error and cleanup order. Use normal and forced routes,
   with independent expected values/error class/order from source.
   Keep first fault spans exact within identical programs; when contrasting
   changed source, report both original/emitted positions and the operation
   identity, not pretend physical spans are unchanged. Record controls
   unsupported by the actual checker or fixture as unqualified; do not
   replace them with alleged passes. Ordered cancellation and observer
   obligations are refused in the model; no claims of equivalent actual
   OS signal timing, native dispatch, or unchanged trace/profile events.
   No external services, network or mutable host resources needed.

## Budget
One CPU-only deterministic experiment, at most 5 minutes active interpreter
execution, at most 10,000 model cases, 30s per focused fixture/60s per full
oracle invocation. No author calls, new compiler rebuild, GPU, model
weights, new packages or external workloads. Stop and record timeout,
checker rejection or inaccessible resource. Keep development/setup separate
from actual experiment execution and avoid contested timing measurements.

## Decision rule
- **refine** toward a bounded compiler-local implementation only if the XTS
  complete oracle matches, every allowed finite model case matches, all
  planted illegal cases are refused, and actual mandatory core controls
  (stable length, skipped partial expression, mutation, first failure,
  dominance/short-circuit) behave as declared. Any unsupported additional
  control explicitly limits the proposal. This earns a potential exact
  lowering/verifier implementation ticket, not production adoption.
- **reject** the predicate if it admits any planted illegal transformation
  or produces any observable mismatch.
- **inconclusive/defer** if required inputs, actual core controls or oracle
  execution cannot be established within budget. No performance claim or
  production promotion even on a positive screen.

Append results, exact fixture/model source, raw compact receipts and limitations
below this design without altering it.

## Result (2026-12-27 UTC)

**Refine.** An ordered, transformation-specific legality contract survived
this bounded screen. No product compiler was modified or built. No native
execution, end-to-end acceleration, observer equivalence, or production
qualification is claimed.

All inputs in the registered manifest were checked before independent replay.
Exact source, model and control programs, original rejected attempts,
complete compact outcomes, command harness, and SHA-256 manifest are
in [assets/lab19-effect-algebra](assets/lab19-effect-algebra/).
Reproduce on Linux x86-64 with the exact released executable and pinned XTS
checkout, using a new output directory:

```sh
sh lab/evidence/refresh/assets/lab19-effect-algebra/verify.sh \
  /path/to/release-4201fdd5/xsh /path/to/xts-296bb334 /path/to/new-output
```

The launcher verifies the executable and ten input files, copies only the
relevant source/test trees, applies the two-function patch without fuzz,
and compares all expected outputs and diagnostics. The exact full run
completed successfully, then an independent fresh-directory harness run
also passed. The controller did not measure timing; no workload amplification
or extra compiler build. Original diagnostics were compared in full
between normal and forced routes. In committed compact receipts only the
physical executable path is replaced with `<PINNED-XSH>`; status table has
the original raw stdout/stderr hashes. Full scanner transcripts are
reproducible rather than committed four times (see checksums and counts).

### Real workload: XTS source-level length motion

| Arm | Exit | JSONL lines | stdout bytes | stderr bytes |
| --- | ---: | ---: | ---: | ---: |
| Exact baseline normal | 0 | 2776 | 2636813 | 0 |
| Exact two-function rewrite normal | 0 | 2776 | 2636813 | 0 |
| Exact baseline forced frames | 0 | 2776 | 2636813 | 0 |
| Exact rewrite forced frames | 0 | 2776 | 2636813 | 0 |

All four complete stdout streams are byte-identical, SHA-256
`5b7dcc2b6d9608ca7b1ffc638982a63a2703bd6d8e1447042b28c772f7929930`.
Two added immutable locals replace three static `text.byte_len()` loop
condition occurrences: one in scan_hex_digits, two in re_scan_slash_token.
The latter's early return remains before the new local. No loop body,
conditional/fault evaluation or checkpoint was removed in source.
This demonstrates a realistic legal *source rewrite* on the tested
transcripts. It neither establishes how often each path executed nor
shows that the actual interpreter/compiler generates fewer runtime rows
or executes faster. The oracle is not full XTS parse/bundle qualification.

### Bounded executable model

| Family | Enumerated | Allowed, exact matches | Refused | Refused naive rewrite differs |
| --- | ---: | ---: | ---: | ---: |
| Immutable-length motion (3 lengths x 3 counts x 3 binary flags) | 72 | 9 | 63 | 33 |
| Checked-division reuse (5 x 5 Int inputs x 5 binary flags) | 800 | 25 | 775 | 532 |
| Planted non-total / unstable-identity facts | 2 | 0 | 2 | n/a |
| Total | 874 | 34 | 840 | 565 |

Both routes emitted byte-identical summary, no stderr. The reference
and attempted transformed executors compute state/result/ordered trace
separately; they share the primitive checked division-domain function,
whose key zero/minus-one behavior was also tested using actual XSH.
The model checks ordered checkpoint markers, read/first/second observation,
writes, unknown-call mutation, handler transition, first-result use and
fault kind plus original operation identity. The predicate is separate
from either executor. It refuses every enumerated unsupported fact
combination; not all refusals have a concrete difference, deliberately.
These are finite supplied facts, not inference from an actual verified
CFG, and the artificial observations are not a model of the entire XSH
runtime. In particular, the extra two non-total/unstable cases test the
predicate only; the actual skipped-loop and mutation controls below
supply concrete counterexamples.

### Actual XSH controls (both ordinary and forced)

16 final invocations: two expected success, fourteen expected runtime
failures, no unexpected status, exact per-mode stdout/stderr parity
between the two execution routes. Reproduction repeated all 16.

- Empty, ASCII, multibyte Str and zero/one/three iterations: original
  and hoisted length agree, with the expected length-times-count result.
  Sliced Bytes length is also checked (expected 6 for repeated length 2).
  No claim about internal view storage or zero-copy representation.
- Mutable receiver `"a"` then append `"é"`: real repeated length sum
  9 versus invalid hoisted sum 3 at count 3. An empty effect contract
  cannot justify such a rewrite.
- Division in a zero-count loop yields 0; moving it before the loop gives
  exit 3, division-by-zero at the actual cached expression, 44:16–44:21.
  Runtime-derived arguments `12,0` avoid requiring constant-fault syntax.
  Short-circuited false condition with the same division also succeeds.
- Reordering independent checked computations changes the *first*
  diagnostic: original division-by-zero at 58:15–58:20; reversed order
  integer-overflow at 63:16–63:29.
- Original repeated division and reuse both return [3,3] for 12/4.
  With 12/0 both fail at their first division (50:15–50:20 versus
  54:15–54:20 in the respective source functions). With Int minimum
  and -1 both produce integer-overflow at those same respective first
  division spans. These are explicit source correspondences, not equal
  physical locations across different functions.
- Actual propagated Result failure and cleanup observes
  `enter,failure,defer,outer-defer,caught`. The model does not establish
  that arbitrary movement across error/cleanup regions is safe.

Early fixture authoring attempts were rejected by the actual checker:
model ordinary expression interpolation, then incorrect dollar-prefixed
f-string interpolation; initial controls attempted to display List[Int]
directly. The exact rejected fixture sources and diagnostic outputs are
retained in attempts/. Repairs were syntax/display only (correct f-string
form and select first result for failure-path print); no hypothesis,
inputs, expected case counts, decision threshold or source rewrite
changed. The model and controls then ran the complete frozen domain.
No actual signal/deadline timing, trace/profile/coverage attribution,
unknown closure capture or resource mutation semantics were tested here;
those remain conservative refusals, not convenient inferred proofs.

## Proposed compiler-local contract (not implemented)

Do not expand the public effect vocabulary merely to make optimizer
decisions. Keep the existing capability permissions and verification.
For the bounded optimization pass, recover facts from the already
verified IR and existing exact types:

1. A read refers to a verified definition (function/frame identity,
   binding/SSA version and type), not the spelling of a variable.
   Writes kill dependent facts; unknown calls or aliasing operations kill
   facts they may change. An immutable unescaped local binding read
   does not alias a different mutated field of an enclosing record.
2. A verified Str/Bytes length is deterministic and total for the
   verified receiver representation. This conclusion comes from the
   exact evaluator operation and type, not a capability mask of zero.
   Unknown, validated-wrapper or derived alias semantics must be
   established separately. Place only this total operation in the loop
   preheader; never speculate a checked arithmetic expression because
   the loop might not execute. Do not move the branch or arithmetic.
3. A candidate CSE uses a key for the exact checked operator, its operand
   definitions/types and relevant semantic mode. Reuse a previous result
   only when its successful definition dominates every reuse and is live;
   the original first checked expression (and its fault source) remains.
   A write/unknown kill, failure/handler/cleanup boundary, or an
   unpreserved observation invalidates reuse. Preserve all checkpoints
   regardless of whether expression evaluation itself can disappear.
4. The trace of observable exits and operations is an ordered sequence
   with control alternatives, not a commutative set. Compose a local
   summary with read/write dependencies, totality and first-fault and
   observation-region facts along each path; join conservatively.
   Unknown is a deny for a transformation requiring a fact, not false.
   A pass may use sparse per-definition liveness/dominance and region
   side tables rather than attaching a new heavyweight effect record to
   every IR row.
5. Observation modes (including source trace, profile and coverage)
   require existing exact attribution behavior or an explicit refusal.
   The real evaluator fast-path guard already handles mode-sensitive
   routing; integrate with the existing contract rather than bypassing it.
   Signal, deadline and cleanup ordering must be qualified on the actual
   native and frame routes before any product use. Elapsed signal timing
   is not promised by the finite model.

The economical next step is a tiny verifier-backed analysis and one
transformation with exact before/after emitted-row evidence plus
observer and interruption controls on the actual compiler. First check
whether the current lowering already performs either optimization:
do not implement a redundant pass. If there is no measured actual
runtime/IR gain, retain the negative research outcome and avoid a new
framework. This experiment does not establish that richer effects alone
solve native coverage, ownership, or representations, and does not
authorize any production PR/merge or release.
