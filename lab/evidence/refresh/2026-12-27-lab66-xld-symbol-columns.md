# LAB66 preregistration: actual ELF symbol structure of arrays

## Question and frozen boundary

Original XLD a18d27b6dd885f487a7a7d65623753e9f6183bae, archive
8855121130d7e90d33e2e5202b2b39554164a0f1883d3d65c819c10478ad906d;
unchanged parser SHA f313ae9ea154a63a94c5dac4b145e74d8417287cb46769f99833a04a5b7f9a3c;
object contract eac647b105958637488af91b7389dd3037ab66690caf26bc7a643d9f914074b1;
selection source 21e41cb5e2e866d11731b2bbeb3131229c3523a0bededa93f4d60a70f4a0c207.
Published x86 static Crabc 4201fdd5ccafb958839a81aa25558a671ed31d9c,
xsh SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
Full original all64 ordered archive-object manifest
b725b7d16471a46f05b3d9f5f4674ed133bba9b359448d3f0b77a93d4338e762;
original exact GNU verification libxsh_net archive
a0e0870039c61cde91053276a3debf48380d7e8c3c075984f07236cb812e85de,
6,880,890 bytes. Not the 1217-member linker closure. No LAB42/52/61 stacking.

Hypothesis: for a symbol table whose region owns one homogeneous exact
Symbol shape, five Int fields can use independent typed dense lists (value,
size, bind, kind, visibility); use typed name/suffix Str columns, Bool,
full Place variants and Int? discarded_from. Preserve every value, null,
symbol order/index, first_global, and all non-symbol Object fields.
Columns may have capacity/header overhead and transposition may erase
benefits. No narrowing or interning assumptions. Not LAB14 relocation AoS.

A: unmodified parser to retained List[Object]; actual copied private
selection rank/defined_names helpers (original source unchanged, exported
wrappers only). B: same parser and load/order, immediately transpose the
actual Symbol list, retain complete Object shell with symbols cleared and
the exact ten columns. No duplicate original row retention beyond conversion
scope. Traverse the projected name/rank columns directly, not reconstruction.
Both arms have same executable source and preparation, use distinct fresh
processes and fresh home/cache, preparation cache off. No parser changes.

C: actual full 64 exact typed Object equality after roundtrip; actual rank
and ordered defined_names comparison on every object; exact controls for
all declared Place variants (including arbitrary named internal chunks,
both InObject indices), signed extrema, null and nonnull optional, true/false,
different name/suffix strings including marker-like Unicode, duplicate names,
zero-length and mixed order, local/global boundary, retained snapshot
after updating a copied column. Compare actual original parser failures for
truncated ELF and malformed name/section data before any packing; no
weakened parser error. Run ordinary and forced routes. No actual full link or
async/interruption equivalence claim: packing adds checkpoints, uses a
snapshot not a mutating view, must not be applied across effects without
verified transactional publication/CFG+lifetime proof.

First establish complete C equality and A/B identical output/status/stderr
for all64. Then eight sequential A/B/B/A pair executions (4 ordinary RSS
samples and 4 runtime-stats samples, two per arm/measurement method).
Each fresh ordinary process emits a before-parse and retained marker to
stderr and flushes; parent reads /proc child smaps_rollup at these fences,
then releases with private stdin line. Query runs after the retained
fence, proving observed data remains live. RSS/PSS/Private_Clean+Private_Dirty
are process snapshots, include allocator backing pages and all retained
fields/preparation, not exact logical column bytes or row-specific
allocation. Runtime-stats execution alloc_count/bytes/peak_bytes measures
whole parse+conversion+traversal; record construction separately.
Same-variant spread is descriptive only (two repeats); no timing or
noninferiority claim. Also report actual retained symbol rows, table count,
logical scalar payload 8*5*N under full-width exact Int columns (not
actual capacity). No synthetic scaling.

Advance only as representation-study candidate if complete exact controls,
retained incremental private/PSS decreases >=10% beyond both same-arm
ranges, execution count/bytes no >10% greater beyond ranges. Any semantic
mismatch reject this source implementation; loss/neutral memory or large
conversion cost refine/reject this transpose approach. Preregistered
thresholds are not shipping gates. If retained snapshots unavailable, report
only actual allocation counters and unavailable retention, no inferred
bytes as measured RSS. No native claims, speed claims, model/sealed/xinfer
or core build. Isolated Lab only; no product edit or merge.

## Prospective doc-only correction
First C checker invocation refused the missing module/export documentation
(required by this exact XSH pin), no semantic execution. Retain the full
original receipt. Add module/export doc comments only; no oracle or
representation change. Rerun unchanged full C and A/B acceptance.

Initial corrected C passed complete exact controls and all64 default; its
summary accidentally printed a literal total placeholder. The first A
driver was refused for a detached else (no semantic execution). Preserve
both receipts and change only the summary interpolation and else newline;
rerun the same full C/A/B controls, no change to candidate or gates.

## Outcome: positive material retention on an actual source-level symbol snapshot

All six exact ordinary/forced acceptance executions passed. Independent C
roundtrips the *complete typed Object*, not just counts/hashes, on all64 in
both routes, preserving the original's non-symbol fields, all 19,850 symbol
rows and every field (including original real names and variants).
For every row compare the actual original private rank helper (both live
and member modes); compare exact ordered original private defined_names for
every object. C also covers empty table, all seventeen Place variants,
signed Int min/max, optional null vs present, nonempty suffix, Bool, repeated
names, local/global boundary, retained alias after copied column update, three
truncated ELF inputs and genuine malformed string-table fixture before
conversion. C both routes stdout SHA
381396b79b31fa4fec71677b8fb480cbcf81e1df9886c3734a40df3af94b2b6b.
Actual A/B four default/forced arms all exact byte-identical ordered
defined_names output: 2,893 names across all64 objects, 19,850 symbol rows.
Output SHA c0c906384a54e091f6620b2219693c4b6d0d826f252556c525d4596b5538ea1e.
No candidate modifies the XLD parser or selection source; actual baseline
private helper body is copied verbatim and made callable via appended
export wrappers. The full retained table snapshot is converted one object
at a time. A and B then read the actual name/bind/place rank predicate and
name result after the retained fence, with no B row reconstruction.
The complete roundtrip/alias controls are separate and not counted in the
allocation samples.

Four new ordinary child processes A/B/B/A all passed exact output and
status, exact stderr two fences. The following are actual parsed
smaps_rollup counters in KiB while the child blocked awaiting private stdin
at each fence (RSS/PSS/private include all process/allocator state):

| Arm | Before PSS | Retained PSS | PSS increase | Private increase |
|---|---:|---:|---:|---:|
| A0 | 48,276 | 75,668 | 27,392 | 27,392 |
| B1 | 48,400 | 69,976 | 21,576 | 21,576 |
| B2 | 48,340 | 69,996 | 21,656 | 21,656 |
| A3 | 47,240 | 75,528 | 28,288 | 28,288 |

Median incremental PSS/private lower 6,224 KiB (-22.36%), whole-process
retained PSS lower 5,612 KiB (-7.42%) and both ranges separated. RSS increase
identical to PSS/private increase for all four runs. This does not attribute
all savings specifically to symbol row overhead; allocator retained pages,
transposition churn, and all other fields remain in observed process state.
All columns are present in the retained value; measured query projects only
three fields. C verifies complete value roundtrip independently.

Four additional runtime-stats fresh A/B/B/A arms reached exact output/status
and same two fences (preseed private stdin). All allocator tracking active.
Counts: execution allocation events / requested bytes / tracked peak bytes.

| Arm | Events | Requested bytes | Tracked peak |
|---|---:|---:|---:|
| A0 | 1,657,154 | 271,740,098 | 46,220,610 |
| B1 | 1,704,092 | 279,239,856 | 41,897,226 |
| B2 | 1,704,102 | 279,240,096 | 41,897,226 |
| A3 | 1,657,105 | 271,738,922 | 46,220,538 |

Median execution tracked peak -9.35%; events +2.83%, total requested bytes
+2.76%, not free transposition. Construction identical in all four arms
(530,700 events, 132,543,865 requested bytes, 19,362,780 peak), indicating
the shared program/preparation matched. Both within preregistered <=10%
increased-traffic threshold and retention above stated >=10% incremental
gate. Actual four measurement runs per method, two per arm; not statistical
inference or proof of steady-state physical live-byte distribution. No wall
or CPU conclusion. All 19,850 rows, 64 tables; theoretical full-width
scalar payload 19,850 * five * 8 = 794,000 bytes, **not** measured allocated
column capacity or retained row bytes. The runtime typed list physical
layout is not instrumented here; no claim that every scalar List is
physically dense. The process and tracked memory observations above, not
that payload arithmetic, establish the source-arm result.

## Compiler/cost model and next boundary

A potential generic SoA storage plan must be chosen for an exact verified
homogeneous row shape over a bounded immutable region, not by recognizing
Symbol or this consumer. Group per-field scalar lanes with equal length and
stable row ordinals, keep reference/variant/nullable fields as separate
owned lanes (initially full V where necessary), and keep logical row count
independent of any lane's capacity. In this parser, list of Symbols first
materializes exact private rows, then leaves parser in Object; explicit
column transposition includes one pass per field and costs observed
additional execution traffic. A compiler representation would need to
lower the producer directly to columns, not assume away that conversion.

For N rows and K exact fields, baseline row slots/header + N List slots
vs column collection header + K vector headers/capacities + N cells per
lane. At minimum, exact Int lanes hold 8*N logical bytes each; a cost model
must include actual capacity growth, allocator/header overhead, optional
tag/Place payloads, field sharing, row-alias snapshots and partial-column
updates, and conversion/reboxing at generic or escaping boundaries. Charge
one materialized row at each dynamic full-row boundary, one lane's copy on
any retained alias update (or reject mutation), and all boundary checks;
reject if small N or escaping/mixed width/null dynamic rows erase savings.
Store at construction only after checked RHS/complete row validation
and all effects in source order. Never expose partially appended columns:
reserve all required capacity, keep row count as transactional publication;
preserve original failure spans, cleanup/cancellation and observable
checkpoint relations. This source experiment does not qualify those
native/interruption guarantees. Read projections may be specialized only
at exact typed field paths; preserve logical index/slice/negative index and
row order. New rows and aliases require owned snapshot, not borrowed view.
No implicit width-stripping or alias mutation; unknown/Any/non-exact
shape may conservatively fall back to boxed representation. Preserve
tag identity and full variants; never substitute name strings for Place.

Current XLD selection is a useful direct column-read island; the later
actual wrap/COMDAT, symbol-resolution and symbol-emission functions update
or pass full rows and need a shared representation through all boundaries
for a genuine product result. Check actual full-row symbol_key/version
and ordered duplicate-resolution behavior, alias snapshots, --emit-relocs
provenance, actual output/error/cleanup, not just this query. Next larger
host gate: identical unmodified XLD source and exact runtime release,
single-writer native substrate, actual complete 1217/1309 closure when
available; prove sustained column storage/physical layout, dynamic
escape/reboxing counts, tracked+RSS+CPU, compile amortization, complete
link bytes and diagnostics. Do not extrapolate this 64-object parse plus
selection projection to link-time performance or whole-product memory.
XTS Cursor is a different shape (single frequently updated mixed record,
shared Context, alias/effect paths), so substantial table-column gain here
does not imply XTS benefits; choose SoA for verified homogeneous retained
tables, not arbitrary record value. XTS still needs real collection-level
lifetime evidence before choosing a lane layout.

**Decision:** retain the generic typed-column candidate for a common
native-substrate investigation on a larger host. Preregistered source
representation gates passed with meaningful observed retention, no speed,
native compilation, production qualification, or shipping merge. Keep
this standalone; do not combine other XLD experiments yet.

Raw archived originals, exact counters/command summaries and failed harness
receipts: [receipt index](../../singularity/phase5_symbol_columns/evidence/receipt-index.json).
Replay with the exact source tar, original archive, verified release bin
directory, separately verified ordered extracted objects, and a new isolated
scratch root: replay.py ROOT SOURCE_TAR ARCHIVE BINARY_DIRECTORY OBJECTS
setup; then the same arguments control; then measure. No newer pin
substitution. The receipt index records SHA-256 of every decompressed file.
