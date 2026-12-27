# LAB-15: Can last-use ownership transfer eliminate copy-on-write in real native consumers?
Status: completed
Priority: P0
Effort: M

## Summary
Test Perceus/FBIP-style consumption inference on the existing native substrate, without a user-visible borrow checker, a new heap or a change to XSH's value semantics. Receiving owner: XSH native compiler. This is a distinct continuation after LAB-4's rejected Arc workaround.

## Motivation
XSH's native emitter already borrows immutable parameters and has a narrow `taken` inference for record-copy/update. In actual XLD `layout.merge.sort_run`, `var out = items` takes a list snapshot; its callers in `shard_order` consume `pending` immediately before rebinding or returning. The source-bound native admission witness now covers this chain. The exact XTS `scanner.drain`/`scan` cursor pattern is a control for existing record consumption, not an invitation to invent another representation.

## Design
- **Hypothesis:** a statically dead local and an owned callee parameter can transfer the *same* XSH `V`, allowing existing unique-storage COW to update without a redundant alias. Falsified if the current emitter already transfers each actual path, the candidate still must copy due to an alias, or a control disagrees.
- **Scope:** infer last-use transfers on direct native-to-native List copy/update; compare existing Record inference on XTS. No hidden weak-reference hacks, no raw pointers, no unconditional uniqueness prediction; runtime shared-value fallback remains mandatory. No changes to product or sealed tasks.
- **Inputs/method/controls:** [registered experiment](../../lab/evidence/refresh/2026-12-27-lab15-inferred-ownership.md). Inspect the real typed native output and exact calls; test positive/negative ownership and snapshot semantics with pinned XSH and executable native candidate where the shared link queue permits.
- **Must hold:** alias snapshots, source-span and fault order, checked index, same call and interruption polls, cleanup and escaping values. Refuse unknown calls/captures, mutable aliases, live paths and exceptional/control-flow edges without an explicit proof. Native external borrowed dispatch retains the old ownership semantics.
- **Budget and decision:** bounded CPU, zero author calls, no new shared compiler build without coordinator. Graduation only after source-bound actual native execution, no differential errors, and measured reduction distinct from representation changes. Otherwise retain a negative/inconclusive record.

## Alternatives considered
LAB-4's Arc weak-reference optimization is rejected; a bespoke ownership runtime confounds representation research (LAB-14). Reuse the current `V` representation and normal verified COW path first. A handwritten change to XLD or XTS source is a diagnostic control, never a production optimization claim.

## Open questions
Can the exact current native compiler and its shared link environment expose the transfer without a heavy second compiler build? Does the full 1217-object corpus become accessible? No claim of complete product performance from tiny existing object controls.

## Decision
**Refine.** [Actual matched result](../../lab/evidence/refresh/2026-12-27-lab15-inferred-ownership.md#outcome-refine-not-production-adopt): 42/42 semantic comparisons and three exact matched allocator pairs on the real XLD donor chain, 11,000 fewer allocator events (0.3847%) and 4,224,000 fewer class-rounded requested bytes (1.2946%). Native SIGTERM pair retained cleanup; interpreter async readiness remains unqualified. No product speed or second-consumer evidence. The source-bound consuming wrapper is a research proof-of-concept, not general ownership inference: propose further work after full consumer attribution and CFG proof, no merge authority.
