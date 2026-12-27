# Convergence implementation packet: next actual product boundary

The experimental source language and VM are XSH-authored and run on the
revision-bound published XSH runtime. They are not a self-hosted XSH
compiler, native executable, complete effect system, replacement for
FullProgram verification, or representative end-to-end compiler
benchmark. Keep this one common tree and feature selection, rather than
forking another qualification engine per proof.

## Actual existing XSH substrate

Use exact immutable XSH4201fdd5ccafb958839a81aa25558a671ed31d9c
as a source anchor; refresh to current owner-authorized baseline
before product work. The host checkout may contain independent
B-admission patches: inspect the named commit, not the worktree.
Actual `experiments/native-lex/read.rs:140` Function already includes
typed params, defaults, slots, captures, calls and structured Stmt
body; reader at ~670 uses the verified callable signature and
FullProgram execution view, refuses generic/stream bodies. Actual
`translate.rs:1406` `rust_type` already emits Int→i64, Bool→bool,
Str parameter→&str, remaining param→R and return→V. Its typed local
inference and current taken analysis do useful real work. Do not claim
LAB118 scalar banks are a native scalar speedup.

The actual indexed interpreter frame
`src/runtime/eval/lowered_run/indexed_run/explicit_run.rs:3010`
holds Vec<LoweredValue>; `lowered_run.rs:8891` recycles slots.
`src/runtime/eval/indexed/full/verify_schemes/body.rs` tracks lexical
frames, initializer and propagation boundary; full verify_effects,
verify_schemes, producers, scalar_calls and
`full/hand_over.rs` already authenticate type/effect/ownership facts.
Before replacing generic interpreter storage, profile actual frame
slot kind counts, reads/writes and escaping observers. A specialized
slot descriptor might be redundant or worse when most values are
already stored efficiently. Preserve source spans, symbolic schemes,
prepared image identity, existing owner/cleanup and all guards.

## Implement in the existing production verifier/emitter, not a second VM

1. Derive a typed control-flow certificate from verified FullProgram at
   existing function owner/closure/parameter/slot IDs, not source text.
   Every normal, error, propagation, cancellation and defer edge plus
   actual parameter-default/capture initialization must be represented.
   Distinguish physical slot binding/lexical scope and previous
   lifetime; store only after successful checked expression/publication;
   join intersection, backedge greatest fixed point, explicit
   unreachable code refusal or typed semantics. Recheck actual edge
   reachability independently, never trust supplied certificate reach
   bits, admitted flag or arbitrary metadata. Bind all facts to exact
   program/schema/function identity and reject stale code or type
   mismatch. Do not load untrusted serialized proof rows.
2. For *generic interpreter* typed scalar slots only: if retained frame
   census and allocation samples justify it, map known monomorphic
   Int/Bool to typed banks, use unchanged boxed fallback for aggregates,
   dynamic types, captures or unsupported control flow. Separate
   certification cost and execution; preserve all fault, type, value,
   state and resource cleanup observations. Need actual native/product
   gate; LAB118 interpreted List banks do not prove physical packed
   storage or speed. Existing Rust native typed scalars do not require
   this slot bank.
3. For actual native aggregates apply strongest LAB66/72/79/87 result:
   direct ordered typed packed/column rows from authentic constructor,
   preserve 10-field XLD symbol provenance/schema, source alignment,
   all row/update/duplicate/version/error and width obligations. Carry
   selected native columns through actual winner/emit use; projected
   consumer escapes only demanded exact rows, preserve full-row
   materialization at unknown/Any/call/alias fallback. Exact source
   proof and actual owner contract LAB100/106/111. The mathematical
   theorem assumes all retained/deferred roots and exclusive old
   address; verify those transitive roots and update lifetime in real
   existing hand-over and native taken analysis before physical
   mutation. No partial publication or cleanup reorder on failed
   RHS/index/add/error, poll or interrupt. Keep checked copy/COW
   baseline when proof absent.
4. LAB110 fusion only on typed finite eager producer and private total
   unobservable sink, exact ordered producer events/first failure.
   Comprehension/filter/collect and result consumer must be actual
   authenticated nodes; keep lazy streams, dynamic effectful/fallible
   sink and possible aliases as refusal. Correct compiler cannot
   substitute short-circuit for eager traversal or reorder arithmetic.
   Validate actual checkpoint/poll spans and allocator/error policy
   beyond theorem; model excludes those effects.
5. Use one typed IR and independent certificate validation, then one
   native codegen path. Feature toggles for A baseline, individual
   certificate/representation/ownership/fusion and B combined.
   Qualify each independently; only combine qualified arms. A
   meaningful measured gain on shipping product is a separate
   promotion decision, not derived from theorem, model payload size or
   a synthetic microbenchmark.

## Actual larger-host acceptance (not executed here)

Single writer/owner; refresh fleet roadmap and claim. Threadripper
native Linux x86-64, actual required stock musl CI and published static
Crabc product plus independent ARM64 (and Apple artifacts if
appropriate). Use exact pinned compiler/LLD/fleet environment and
same image/source/inputs/allocator; independent frozen A and B output
manifests, no quiet-host timing while other builds active.

* Actual unmodified current XTS scanner, parser/check/emit/bundle,
  first interpreter path, then proven native dispatch. Recover
  full source-profile coverage and actual admitted function/source
  identity; full outputs, exact diagnostic/error/span/order and
  interruption/cleanup/cancel/SIGINT/SIGTERM behavior. Representative
  full real consumer; prior tiny/qualification transcript is not
  production retained table.
* Actual pinned XLD full 1217-object x86/1309-object ARM manifest when
  owner can reproduce exact immutable inputs; previous 64-object
  parser retained study and two-object ELF/CREL/emit-relink controls
  qualify only their narrower scope. Require complete exact Object/
  Resolution/Applied and selected rows, exact ordered diagnostic and
  native link/relink byte/ELF/relocation oracle. No whole-link extrapolation.
* Measure compile preparation and generated code/data size, cold/warm
  validated artifact reuse and incremental invalidation, total first
  execution, peak process memory plus allocator requests, real
  end-to-end duration and amortization. Compare control A/A noise;
  require material improvement where claimed, no regression beyond
  prereg tolerance and no correctness refusal/coverage loss. Stage
  externally owned release and only owner authorized promotion.

Existing LAB114 Result/break and LAB121 external audit extend the common
compiler's earliest next milestone. Port exact approved source into
this one tree, not alternate interpreter, preserve Err-terminal
nonlocal propagation semantics within current frame and actual
success continuation, typed nominal payload/ABI, branch/loop break;
dynamic uninitialized/unknown-dead/hidden handler/noncanonical
argument and payload attacks remain check-only. Require full existing
prior cohorts and authentic new actual source cases.

## Projection-only direct-call task (separate research disposition)

LAB151 and the common VM projection arm deliberately do not infer
ownership transfer or reusable mutable rows. A private side bundle
maps only a fresh nonescaping scalar record directly into an exact
projection-only callee. On a real compiler do not port the mini-VM's
boxed placeholder/side-list process into the shipping evaluator.
Authenticate on the same already-checked production IR and exact
source AST; use direct typed scalar arguments or an immutable private
tuple for the verified direct callee, preserving source argument
evaluation and declaration field order. Keep the normal aggregate
constructor, observer, function ABI, equality and aliases on every
ordinary or escaping route.

Require exact source identity, concrete nominal schema and computed
permutation, field types, direct call target, sole CFG predecessor for
the entire constructor-to-call suffix, no reachable cycle, every
param load used exclusively by immediate matching field projection,
no param store, aggregate return/equality/opaque call or retained/
deferred observer, all original checked errors and eval order. The
small shared VM's strict literal-only guard is the initial upper scope,
not proof of generalized effectful expressions. If metadata may be
stale, mutated, deserialized or bind a different Program/source, admit
nothing until independently authenticated. Select fallback before any
execution, never replay a partially evaluated argument or error.
Preserve original logical/checkpoint/span charge after lowering,
including failed argument/callee and budget/control interruption.
Concrete production poll/defer/alias/cleanup semantics require their
own original native/boxed differential qualification; bounded VM fuel
and ready-before-batch host signal are not that proof.

Use the independently frozen LAB151 89 site/control evidence plus
four actual owned mixed Int/Bool controls, repeated exact runtime
checked/first-fault values, source diagnostic/span oracle and
unmodified positive/negative consumers. The 32 actual XLD size pairs
exercise numerical donor Count.add on retained real inputs, not the
XLD linker or native production IR. Actual emitted IR reach counts
and matched runtime allocation economics decide candidate disposition;
do not infer general native or whole-product wins from compact
conceptual payloads. If moving into actual codegen, preserve existing
boxed normal route, use a separate mechanism-only candidate from the
same baseline, prove native dispatch and unchanged effects, measure
compiler preparation/cache/code size as well as end-to-end allocation,
CPU, RSS and product parity on real XLD/XTS. No separate generic
framework, no unchecked deboxing and no speculative public ABI.
