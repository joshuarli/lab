# LAB-39 — separate typed call entry from record-copy attribution

[Task](../../../docs/research/LAB-39-typed-call-entry.md).
Frozen Lab input `02a40dd5811eeda1f75c10422769e2ca11a4031c`.
No timing, compiler build, native admission or product source edits.

## Design and frozen prior evidence

Actual source XTS `da7241273b4f8fc5f8f86f0f6dad70dd20646851`, scanner
SHA-256 ad0f0f7b231a3daed269429e6ccf865c51d1c6a35b7cbf72206be2490c9ad509,
parser 7ccf24f70feaee5a87478e6767d8e55df1762d0c6da5fe343064919cbf7156bd.
Actual current Cursor has 11 top-level fields and nested CursorContext
70 fields (the previous 57-field pin is stale). This is a concrete
mixed immutable argument, not synthetic homogeneous scalar slots.
Existing XTS pinned published b29303014216eda9e3ec3625f37d1b89d9003c34
x86 static xsh SHA-256
4c98d578490d755316c8922bc7d582004b96dd26af490d204b3b36361b0b016f,
xsht 8083ce60ddf32bf51e7036a4b2a30a996f99e1eebede9d4e1d82bdfced582fa7.
Use same pair for checks and counters. Prior profile exact uncompressed
SHA-256 02f588e1b0d831608d509c967df85029c1d8e7475bc0ace4ab8ef8b8653a0c02
(see LAB35; seven-source Tinyspy transpile, complete, zero lost hooks).
Separate ordinary execution counters from this instrumented attribution.

| Observed site | Calls | Attributed requested bytes | Exclusive ns | Bytes/call |
| --- | ---: | ---: | ---: | ---: |
| 318 yield_follows positive | 332 | 911768 | 1537186 | 2746.29 |
| 1020 meaning_rank (2 fieldless enums) | 369 | 1015256 | 784720 | 2751.37 |
| 1018 statement_meaning (actual second argument) | 369 | 2551084 | 8754664 | not used |
| Nine guarded helper families | 2441 | 6734120 | 14849383 | not aggregated as per-call |
| All pure leaf/no scalar-plan sites | 28430 | 10905952 | 68621545 | not aggregated as per-call |

The six families and nullable-return helpers are separate sites, and leaf
inclusive/exclusive equality is a profiling observation, not proof of
guard-false or pure totality. The nine names are await_follows,
yield_follows, async_function_follows, async_arrow_follows, using_follows,
abstract_class_follows, property_modifier_ahead, module_element_modifier,
async_declaration_modifier (17 sites in this receipt). Parent transpile
allocation attribution 96,114,989 bytes; 793,692,644 inclusive ns.
Current actual `project/exports.xsh:641` calls
`meaning_rank(found, statement_meaning(project, file, stmt, name, depth))`.
Exact first two tag identities and precedence are closed and total over
5 variants, but the second argument already performs work before callee
entry; do not short circuit/substitute it. Current XSH master
3aa4dcb9692136f1fd0b3797653a0c4a6fd69639 inspected scalar_calls.rs
Git blob bf72266eb97f06726d0c01a15774a39277f7f69e:
ScalarParamLayout Int/Bool/Str/Record/PureCallable, ExprKind Int/Bool,
no general fieldless enum plan; not evidence of actual native coverage.
Preserve nominal enum type and variant identity, parameter/default
evaluation, checked projections and every observer/poll boundary.

Hypothesis: there is an ordinary per-invocation allocation difference
between exact fieldless enum meaning_rank call and directly inlined
transition, despite no wide argument. Compare with actual mixed Cursor
constant false guard call and projected two-argument guard proxy after
pre-binding fields. Equal or nearby call/inline differences suggest common
entry/lowering cost, not direct proof of exclusive frame allocation.
A zero enum delta or substantially different ordinary counter pattern
would disprove extrapolation of the 2.7KB profiler site value. In all
outcomes, do not infer allocation cause from instrumented profile alone.

## Frozen source control and executable oracle

[call-entry.xsh](../../../docs/research/patches-lab39/call-entry.xsh),
Git blob e950e89fc8d649cc00cf003ca74e9c306e953033. Private tracked XTS
src copy only, exact unchanged scanner and helper source; fixture newly
authored, copies original Meaning enum/meaning_rank and yield_follows
body into one module, no donor production changes. The independent
rank oracle orders Absent < Type < Inlined < Value < Unknown; max over
all 25 pairs. Cursor actual scanner.first probes punctuation, quoted
yield, regular identifiers, same-line and newline yield, and changed
nested context with retained original. Projected guard is a diagnostic
false-path proxy, **not** an eligible replacement for the general
callee; on the two fixed measured Word/non-yield cursors its first
predicate is always false. Both kind and text evaluated on each one.

1. Check exact fixture with b293 xsht. Run verify mode ordinary and
   requested forced frames, n=250 (n unused by verify); exact stdout
   `25 enum transitions; false/true/retained cursor controls\n`, status0,
   stderr empty. This is not forced-mode witness if no marker. Forced
   mode is correctness only, never use forced counters as optimized path.
   If initial checker diagnoses fixture spelling, one bounded explicit
   nonsemantic correction registered before runtime; otherwise stop.
2. Ordinary published b293 `XSH_PREPARED_CACHE=off` with forced-frame
   marker absent, `xsht runtime-stats --json <report> call-entry.xsh -- <mode> <n>`.
   Six modes enum-call, enum-inline, cursor-call, cursor-inline,
   projected-call, projected-inline; n=250 and 2500; all exact stdout
   and status. Enum outputs 90 and 900 (nine max-Unknown of 25);
   both guard families output 0, stderr empty. Repeat enum-call and
   cursor-call n=2500 once as allocation stability controls; 14 measured
   invocations. No baseline timing or performance comparison.
   Watchdog45s per run, low CPU priority, no simultaneous core build
   or competing timing, pause if resource limits approached.
3. Extract exact report tracking_active and execution.alloc_count /
   execution.alloc_bytes, both sizes. Slopes `(n2500-n250) / 2250`.
   Call-minus-inline slopes per family. Report absolute allocations and
   counts, separately from preparation/strategy and without time figures.
   A/A repeats must agree within max(16 bytes, 0.5% of execution bytes)
   and max(1 alloc,0.5% count), else flag instability and no quantitative
   conclusion. Output/receipt completeness hard gate. Report exact
   counter SHA, no reuse of profiling counts as ordinary allocations.
   The call and inline source shapes can affect evaluator route and
   temporary values; this is not an allocator interposition proving
   exclusive frame/copy bytes. No blanket frame-elision pass.
4. Decision: refine a common typed entry/representation hypothesis if
   ordinary enum call-minus-inline slope exceeds 128 bytes or 1 request
   per iteration with stable controls, regardless of wide argument;
   otherwise defer attribution and state contrary evidence. Compare
   projected/mixed slopes descriptively; any residual difference is not
   isolated copy cost absent a verified equal route/ownership allocation
   attribution. If no measured material route, don't build a generic
   compiler intervention. Any actual implementation must use verifier
   authenticated total/ownership/effect contracts and preserve argument
   order, checked/fatal span, cleanup and interruption/observer behavior;
   prior LAB35 actual negative controls establish why. No source
   inlining proof alone can qualify removed checkpoints. Require matched
   end-to-end real consumer and quiet timing on appropriate host before
   any performance claim. No product edit, sealed/model run or core build.

## Result

Pending.
