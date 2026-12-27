# LAB-19: Can ordered local effects justify loop-invariant motion and reuse?
Status: completed
Priority: P0
Effort: M

## Summary
Can a compiler-local effect algebra distinguish safe speculation of total,
invariant reads from unsafe checked arithmetic, mutable reads, and ordered
observations, without changing XSH's public effect system? Evaluate two
narrow transformations: hoisting a verified immutable byte-length read
and reusing a dominated successful checked scalar computation. Deliver
a legality contract grounded in executable witnesses, not a new compiler.

## Motivation
[LAB-5](LAB-5-optimization-discovery.md) demonstrated the difference
between a mathematical identity and a production-safe optimization.
Its negative controls include checked overflow reassociation, reordered
observable evaluation and dropping a failing dead computation. At
XSH [4201fdd5](https://github.com/laputa-systems/xsh/tree/4201fdd5ccafb958839a81aa25558a671ed31d9c),
[EffectSet](https://github.com/laputa-systems/xsh/blob/4201fdd5ccafb958839a81aa25558a671ed31d9c/src/sema/effects.rs#L207)
is a capability bitset; pure invocation gets the empty set.
[Full row schema](https://github.com/laputa-systems/xsh/blob/4201fdd5ccafb958839a81aa25558a671ed31d9c/src/runtime/eval/indexed/full/schema.rs#L850)
gives both IntBinary and IntStrByteLenSlot zero effect flags, although the
[checked evaluator](https://github.com/laputa-systems/xsh/blob/4201fdd5ccafb958839a81aa25558a671ed31d9c/src/runtime/eval/lowered_ops.rs#L613)
can fail with an observable source span. Local stores also have zero flags.
The same schema separately marks loops as cancellation-bearing. An empty
capability mask is therefore not evidence that a computation is total,
independent of mutable state, or freely movable.

A concrete target exists in the pinned XTS scanner: scan_hex_digits and
re_scan_slash_token repeat text.byte_len() over the same immutable Str.
The existing next_offset already hoists precisely this operation by hand.
This is actual source-level opportunity, not measured optimization cost.

## Design
- Hypothesis: exact type/slot provenance, cached-expression identity,
  ordered failure/cleanup regions and explicit observation boundaries
  permit this bounded slice without treating pure as synonymous with total.
  Reject if an allowed rewrite changes observable outcomes, or obvious
  dangerous edits cannot be distinguished.
- Scope: only immutable Str/Bytes length and repeated identical checked Int
  computation. No generic effect-system syntax, alias analysis, ownership
  inference, polling reduction, native admission, runtime or production edits.
- Inputs and method: pinned released XSH, frozen XTS controls and Tinyspy
  corpus, explicit source rewrite, adversarial direct XSH controls and
  bounded executable local-effect model. See
  [pre-registration](../../lab/evidence/refresh/2026-12-27-lab19-effect-algebra.md).
- Must hold: checked failure kind and first source attribution, successful
  outputs, writes, handler/cleanup/host observation ordering and checkpoint
  order. Unknown calls, unknown binding provenance, unproved totality
  and modes requiring unpreserved observations fail closed.
- Budget and decision: fixed in pre-registration. Do not build a compiler
  or claim throughput from a hand-edited source fixture.

## Alternatives considered
Reusing the existing public EffectSet alone loses local write and failure
information. A full trace-equivalence checker is unnecessarily costly
for these narrow locally decidable transforms. An unordered enriched
effect set still conflates first failure and handler boundaries. Begin
with an ordered summary, and refine only if its counterexamples or real
source witness warrant it.

## Open questions
Whether existing verifier binding/provenance facts suffice for an eventual
compiler implementation; whether observation-preserving lowering is
possible without an observer-mode refusal; whether this actually reduces
emitted/runtime rows in a real compiler (not qualified by this study).

## Decision
**Refine**, not adopt. The bounded screen passed: 34/34 admitted finite
model cases matched, 840 cases were refused (565 of the attempted naive
rewrites actually diverged), and all four exact XTS scanner-oracle arms
matched byte-for-byte. Sixteen actual normal/forced controls retained
first-fault, mutation and cleanup semantics. See the
[result and reproducible sources](../../lab/evidence/refresh/2026-12-27-lab19-effect-algebra.md#result-2026-12-27-utc).
The next step is a verifier-backed narrow pass only if current lowering
does not already optimize these sites and actual emitted-row/runtime
evidence warrants it. No observer, interruption or shipping qualification;
no production change or optimization speed claim.
