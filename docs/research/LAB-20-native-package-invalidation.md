# LAB-20: Invalidate native package artifacts only when verified inputs change
Status: completed
Priority: P1
Effort: M

## Summary
Can XSH preserve unchanged native package artifacts and expose a precise
invalidation boundary for real whole-program XTS, before investing in
fine-grained compilation? Receiving project: XSH native-program builder.
This is a package-only, non-production pilot, not a cache or compiler PR.

## Motivation
The [Phase IV archive](PHASE-4-NATIVE-CONVERGENCE.md) reported quick split
rebuilds, but its exact donor `50778f45a5622b5323f182e7e791138ae3f052d0`
`phase4_inc/bench_inc.py` only shards 277 leaf functions of 565 and its
driver links two shards through synthetic trait calls; edit probes append
synthetic functions and no-op hashes source files. The archived scenario 6
receipt says `abi_changed:false`, so interface invalidation is not qualified.
Actual XSH master `f23d8dd335403a39f7f0ddcffd64080f2a46a124` emits one
`compiled.rs`, `image` and `sources`; `main.rs:189` rewrites them
unconditionally. The emitter's global first-use tables, function/instruction
ordinals and source spans couple seemingly local edits. `start.rs` restores
the exact sources and uses the Full verified image; the native driver embeds
all three artifacts. Never match an old native code body to a new image by
name alone.

## Design
- Hypothesis/disproof: repeated checked packaging of unchanged real XTS
  yields byte-identical payloads; staged conditional publication can retain
  all existing file identities and timestamps without reusing stale bytes.
  A single real edit may invalidate much more than its function. A false
  reuse, nondeterministic translation, turned-off verifier or mismatched
  interpretation falsifies the proposed narrow mechanism.
- Scope, inputs, method and stops: frozen
  [preregistration](../../lab/evidence/refresh/2026-12-27-lab20-native-incremental.md).
  Use current already-built, exact GNU verification emitters from XSH4201,
  exact unmodified XTS296bb334 and isolated edits. No new compiler build,
  links, production paths, claims on XSH feature work, or experimental releases;
  no cost or models.
- Must hold: all payloads validated against fresh verified output and
  independent hashes, actual interpreter source oracle, no stale manifest
  admission, no product changes. Full verification and conservative
  refusal remain fixed. No compile latency or shipped binary claim.
- Deliverables: package identities, file stats, refusal and function
  inventory differences, staged publication controls, exact source restores,
  reproducible driver/commands, decision and next qualification.
- Parallel ownership: this lane owns only LAB-20's isolated package work;
  #1711/#1709 delivery remains separate and higher priority.

## Alternatives considered
Reuse Rust/Cargo or Forge's existing whole-unit cache (current baseline),
preserve only byte-identical outputs (minimal), or define stable per-unit
ABI and dependency digests plus separate static link (later research; not
safe without stable identifiers and proof of binding).

## Open questions
Will full current XTS source edits preserve any stable generated units?
Does an equivalent implementation edit shift source spans and table indexes?
Does byte-identical publication actually remove rustc work? The last question
requires a separately authorized actual compiler/link trial, not this pilot.

## Decision
**Refine.** The preregistered whole-XTS package screen completed 10/10 calls and all identity/oracle/tamper controls. Direct unchanged packaging rewrites every mtime despite identical 19.2 MB payload; a trusted fresh-stage conditional publisher retains all metadata and refuses a corrupted stage before mutation. All valid mutated/restore stages exactly match fresh bytes. Actual comment/body/default-argument perturbations alter 20/1/57 of 316 generated function blocks respectively; the signature also alters global image state and native wrappers while registration index/name/depth/fallibility remain the same. This defeats naïve name-based or per-function textual reuse. Package prep alone costs several seconds; no compiler/link or shipping speed claim. See [results and replay](../../lab/evidence/refresh/2026-12-27-lab20-native-incremental.md#results--completed). Reopen with a separate exact matched Cargo/Forge no-op/full executable study, real source/signature mutations and Full verification. Do not promote or shard until actual invalidation safety and tangible compile economics are qualified and Joshua chooses to proceed.
