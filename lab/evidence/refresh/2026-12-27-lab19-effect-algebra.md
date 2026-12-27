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
