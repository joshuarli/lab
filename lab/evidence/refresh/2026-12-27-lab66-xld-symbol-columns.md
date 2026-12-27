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
