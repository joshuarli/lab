# LAB81 — bounded source/profile screen (2026-12-27 UTC)

No new execution or candidate. Actual existing qualified XLD small two-object
positive/emit-relocs and CREL -r controls; historical source
a18d27b6dd885f487a7a7d65623753e9f6183bae, profile executable
4201fdd5ccafb958839a81aa25558a671ed31d9c (prior pinned release).
Actual profile receipts are complete=true, dropped0, omitted0, status0.
Current source checked at cedf172d16907d7a3ccfd9ac12bd1453bb128a1e; five writer/relocation blobs
match exact previous isolated source byte-for-byte:
- emit/image.xsh blob25ae121fa0e75395cf1dc011aa2d11aa93856184
- emit/symbols.xsh blob8473547c217122ed92308c86a59e9bf70447912a
- emit/pack.xsh blob80fcd6b5ab6d7f8b0304037f6411e4eb2191c6f0
- emit/relocatable.xsh blobadcb6b1f30f60e70e677a56f90180285e57da2a7
- reloc/apply.xsh blobe7d3664f5754d6b91875f8f30c489e444254f6fa

Existing exact small objects main.o SHA960efe52f2af5c51d2d258c6f7bf1fabdb9a8e1514aeb061c391ef22fefe8040,
answer.o SHA917a73e45365bab257e91f2a9cbd4c04bd1e8c24864c77d8acde4e976e5fe59c;
prior positive ELF SHA015ff48c8c9d1ea98c58aaf35c93ee5a6f6a44ea54a5fe16ead99795f59c01a6,
emit-relocs SHA b469410a97544e6fcc8740e8b4706bdd75bd59b9793172922ba73a3430fc6635,
both previously executed exit43. CREL input SHA
0ea153e879e5e121dddbc882b3efa1dc1ed5f7a127bd658222039758b20ece3c,
prior -r output SHAfe207accfb4de15014cdc66298527356c2ad617c512700bbc7985a60fbf030c5.
No new binary execution. Profile JSON SHA256:
positive7fc02488c7c8df7a698d20d117001e5d12bc01a3f515894fad53bd50608b61f0,
emit89b76a5958623fb0491c6117a334cae4c7ef357d9e3452bf6ac86e13d34fb6ec,
CREL e63a9fa5ea384d36db59530fd28c15d0b09f1d4665fa660973ba96eb153c366d.

### Actual XLD emission screen

| Historical workload | main inclusive allocation bytes | serialize inclusive | all emit/ direct observed bytes.concat calls / alloc bytes | final concat alloc bytes |
|---|---:|---:|---|---:|
|positive|12,383,957|1,583,495|47 / 19,686|4,048|
|emit-relocs|13,047,012|403,117|51 / 20,943|4,320|
|CREL -r|6,263,274|relocatable.write247,941|9 / 4,560|2,864|

Profile `alloc_bytes` inclusive. For specific source-defined function
families sum site inclusive allocations and subtract only directly linked
callee sites for which ALL incoming edges are from the family and summed
matching call counts equal actual site.calls. No other callers split guessed.
This is a conservative residual upper bound on local allocation attribution,
not exact per-op byte-copy cost (includes frames, other local operations).
Site IDs in existing profiles edge caller/callee index actual site array.
All children in following rows had complete matching source-family attribution
(no mixed caller counts), including recursive site edges only if uniquely
attributed. Resident bytes/RSS and product costs not established.

| Workload/function | inclusive bytes | complete direct-child sum | residual local upper bound |
|---|---:|---:|---:|
|positive serialize|1,583,495|1,536,525|46,970|
|positive pack_image|167,364|116,700|50,664|
|positive encode_table|536,410|521,050|15,360|
|emit serialize|403,117|355,919|47,198|
|emit pack_image|172,220|111,440|60,780|
|emit encode_table|486,263|470,735|15,528|
|CREL relocatable.write|247,941|216,273|31,668|

Source rationale:
- image.xsh:52–65 joined_pieces already uses parts of Bytes with
  pack.padding for gap, one final bytes.concat.
- pack_image:183+ already creates output runs from literal/relocated chunks,
  preserves layout/compression/header order and checks output overlaps.
  Some gaps require thunk_layout.fill_gap, not necessarily zero; do not
  collapse without exact proven fill.
- serialize:248–272 sorts run offsets, refuses overlap if offset<cursor,
  handles zero gap before each run, native final bytes.concat. This is
  essentially the LAB75 desired source-level region/chunk model already.
- emit/symbols.xsh encode:151–157 fixed-width fields per row, 27 positive
  row concats allocate only 4320B directly; 28 emit-relocs 4480B;
  encode_table:315–324 final concat1824-ish (exact positive1808 and
  emit1872) bytes. Flattening row parts could change failure ordering
  and retained small-fragment allocation, no material observed payoff.
  Similar CREL relocatable.write:533–538 header output direct chunks.
- pack.padding:23–28 native bytes.zero returns typed output_bytes limit
  error, not boxed zero-by-byte. Reloc/apply:258–398 sorts source offsets,
  checks overlap and actual section bounds before `out =
  bytes.with_bytes(out, patch_start, field) ?? out`. Existing current XSH
  hand_over.rs:66+ checks receiver hand-over and optional fallback, and
  lowered_run.rs owns/COW patches, so cannot infer repeated whole-section
  copying from source spelling. Prior positive relocated5 calls, 160621
  inclusive (not isolated patch cost). No new relocation/parse/resolution
  changes. These tiny profiles do not qualify actual active handover/copy
  route or complete full-link closure.

### Actual XTS emitter screen

Pinned current/previous source da7241273b4f8fc5f8f86f0f6dad70dd20646851, printer.xsh blob
3502b4d9675f6ec297030decb352594c4e75ea1f, SHA
e9bac11ead8e434aeb0c1a2f3be572e403e2c5c78a6a33ee02fa2645b0934d5d,
exact LAB16 Tinyspy7 prior transpile profile
02f588e1b0d831608d509c967df85029c1d8e7475bc0ace4ab8ef8b8653a0c02
complete zero dropped/omitted status0, pinned published b29303014216eda9e3ec3625f37d1b89d9003c34.
Actual transpile named root96,114,989 inclusive alloc bytes.
emit7 calls8,872,333 inclusive; emit_lines7 calls8,802,677 inclusive
(contains names/typed expression/subtree work). Actual final .join lines
calls7 direct6,416 bytes and source map segments.calls7 direct752 bytes.

Genuine alternative source shape: statements_code:959–1061
`var code=""`, ordered `code += ...` in each statement arm, multiple
appends in Try, nested function/block and checked expression results;
no accumulator observation except final Ok(code). Current XSH source
35e375a971999a07faafd7267932d69277ee4d91 lowered_ops.rs exact blob
4ecb349f1dded3708c4d989fbc1a6c0601b1b56e:189–205 binary string
addition via arc_str_concat allocates exact fresh Arc slice, concatenates
whole left and right; repeated prefix copying is plausible. Existing
hand_over.rs e3201938ff99905b80be255c95e114aad73f73f2 same current
for byte COW, not proof of string growth. Other candidate source loops
in class/decorator emission not observed in Tinyspy7; procedure_body
only two calls/4888 inclusive, parameter_code10/32240.

Actual statements_code 44 calls 6,253,656B inclusive. Fifteen child sites
all uniquely called by exact same source-family site with matched total
call counts; these account for 5,778,388B, leaving **475,268B local residual
upper bound** (includes nonappend evaluation/frame), <0.495% whole root /
5.36% emit inclusive. Cannot attribute that entire residual to immutable
prefix copies. No large representative source with long statement body
was profiled here; no source rewrite or speed claim from this bounded
workload. Potential private text fragment accumulation would defer only
final join, preserve all existing checked RHS calls and exact sequence,
no public partial output, UTF8 bytes, source-map semantics,
failure/allocator/owner/checkpoint schedule under LAB67. But meaningful
copy traffic not established on observed tiny product.

**Decision:** existing XLD ordered region/chunk assembly already generalizes
LAB75 design; do not optimize small row/header concat just because there is
an allocation. XTS possible sequential text builder is bounded low-value
on available Tinyspy7; no experiment warranted. Reopen on genuinely large
real emission corpus and complete actual copy/owner/alloc attribution, then
exact typed generic builder proof, malformed overlap/ordering including
nonzero thunk fills, source/error/observer and actual interrupt cleanup
at original checkpoints, product economics. No new runtime or compiler
execution or production changes in this screen; no claim of full-link64/1217
nor any broad performance result.
