# LAB87 preregistration: selective row escape at actual version/export decision

## Frozen inputs and question

Exact pristine XLD a18d27b6dd885f487a7a7d65623753e9f6183bae,
source tar 8855121130d7e90d33e2e5202b2b39554164a0f1883d3d65c819c10478ad906d,
original versioning b49ca7771d4212217d8e847db7941ab27b99c053571ad02594529b7843abda1d,
request 987f4704051acaea0300c00e1c02a70ef127ede89b972047f80733ffcfa3d151,
reader f313ae9ea154a63a94c5dac4b145e74d8417287cb46769f99833a04a5b7f9a3c,
LAB72 direct reader 1345feb041f1743f61f7def3528fa4da3557f15f457c02dd32c8aea533f4daf9,
LAB79 projected resolver 34cbd22425f5143c00b326f74870c841958c241d73040bbcacb5412309e496f5,
same exact LAB66 Columns and LAB79 Resolution shell.
No LAB42/61 source patches. Published x86 Crabc 4201fdd5ccafb958839a81aa25558a671ed31d9c,
xsh67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
Original exact GNU verification archive
a0e0870039c61cde91053276a3debf48380d7e8c3c075984f07236cb812e85de
6,880,890 bytes, 64 actual ordered ELF objects manifest
b725b7d16471a46f05b3d9f5f4674ed133bba9b359448d3f0b77a93d4338e762.
Raw unselected parsed objects, actual resolver 19,850 symbol rows and
2,830 global sites. Not full 1217/1309 linker closure, not linked64.

Actual later consumer linker/versioning.apply called unconditionally
in link.xsh after resolution/visibility, also GC/ICF. Its collect and
plain_exports enumerate original ordered globals and skip undefined/common,
then site get(symbol.name), then index/object equality. Only after that
selection do they need full fields. Hypothesis: selective demand-driven
materialization at those two exact source sites avoids eagerly reconstructing
all 19,850 rows without rewriting original downstream version assignment.
Preserve original full collected/weak values, demangler/Place arithmetic,
match/visibility, same exact fallback for versioned names, library
references, excluded archives, errors and warning order. Original
assign.assign, conflict and matcher code unchanged.

Three matched same-source arms after exact direct parser/resolver, with
same actual resolved objects and sites:
F original full plan restore, original actual versioning.apply.
E exact projected collect/plain_exports read demanded fields from columns,
same operation logic, zero reconstructed Symbol rows.
G same original guards on columns; after exact demand predicate at each
of the two sites, reconstruct complete typed Symbol using LAB66 row helper,
then original operations unchanged. This is per-demand snapshot, not global
cache/general lazy semantics. Hold complete packed owner alive, not sparse
forged full List[Symbol]; no row can be accessed outside verified ordinal
and exact shape. F/original boxed entry remains explicit fallback for
unknown/escaping shape or any consumer requiring full collection/row
identity/mutation; this study only invokes G for exact private producer
and exact typed internal resolver. Never apply partial representation to
arbitrary width-subtyped/malformed columns, use full original boxed fallback.
No native/compiler implementation or changes to production.

Primary real experiment: actual default static output request (as used in
normal final link), empty scripts/lists/libraries, invoke complete original
versioning.apply on all actual raw parsed and resolved Objects. Not cherry
picked winners: use actual original traversal/guards over all original
globals and complete result. In static mode the full collect/assign path is
required, not the plain fast path. Full independent C both modes: complete
original full Object/Resolved logical values and complete Applied Result
F/E/G for real static and shared/plain, plus shared default_symver or
script path and exact typed controls (normalized hidden/default suffix
conflict, warnings, dynamic lists, library references, locals/undefined/
common/loser exclusions, negative/extrema field values, original alias
snapshot). Compare every actual post-guard demanded row against original
full Symbol including fields not used, original ordered sites/ordinal
count. Verify exact original Result errors and ordered warnings, no
weakened predicate. Separate actual tiny full-link adapter uses existing
LAB72/79 restored original API path and G at versioning.apply, box/transpose
only at this known fixture boundary; exact original hashes/statuses
ordinary and forced, all existing tiny fixture errors. Additional existing
333 exact prior tests both routes if resource permits (includes all real
versioning tests). Any mismatch hold, no fallback to weaker oracle.

After complete C plus F/E/G default/forced exact driver outputs and tiny
adapter link: 6 fresh RSS snapshots F/E/G/G/E/F, 6 allocator-stat runs
same order; same source, pin, HOME/cache/preparation policy, no timing
claims. At private before and retained fences measure parsed
smaps_rollup RSS/PSS/private, all resolution objects, sites and Applied
result retained until query prints all object table counts and complete
Applied/ordered maps. F full escape explicitly drops redundant packed
list before fence. E/G keep exact packed owner. Record whole process
increment and absolute, tracked allocation count/bytes/peak, prep
separately. Two per arm descriptive ranges, not population inference;
no physical lane shape proof or row-specific retained bytes. Three
additional actual xsht profile executions F/E/G of same script and
request with exact output; sum actual layout.row call counts by exact
source/file identity and callsite. This counts logical full typed Symbol
constructor calls, not promises of physical boxed heap cells. Expect F
19,850 full rows; actual G count equals independent demand enumeration
on static full assign; E zero. If profile incomplete, report unavailable,
not inferred. If actual full consumer needs all rows, decisive negative.

Decision: G eligible as source selective-boundary architecture if
complete exact controls, demanded count <50% F and identical complete
Symbol rows, G incremental PSS/private >=10% lower than F beyond same
arm ranges, peak not worsened, allocation traffic <=10% higher than F.
Compare G vs E count/bytes/peak/retention separately to price selective
snapshot cost vs projection. Failure/large rebox overhead preserves
negative evidence; no speculative micro tuning. No new full link,
speed, production, automatic language laziness, or native claim.
Maintain exact original async/checkpoint/first fault/defer/cleanup
obligations for any future compiler; this source experiment cannot
qualify new polling paths. No model/sealed/xinfer or native/core build.
