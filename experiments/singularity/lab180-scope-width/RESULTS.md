# LAB180: visible scope width multiplies checker traffic at many monomorphic body owners

**Proceed with isolated source-backed measurement/instrumentation; prioritize immutable width/owner interaction, not a speculative production patch.** Frozen prereg ea5baa55, prospective source refinement f530fa53 (original fixture/controller bytes unchanged); exact manifest 3f83463ff7247948dbf4baaef30ad605c59803216b264470a44f518bf27bc925. Independent CI verified factors, oracle, source and interval algebra before execution. Same actual Linux x86-64 Crabc prerelease35e375 (not full release), no build, pinned binaries/phase validator exact.

## Actual gate

All 48 fresh processes first try:12 ordinary all green before measurement,24 runtime-phase controls (A fixed order/B reverse each cell),12 profile-independent diagnostic frontend reports. Every ordinary and instrumented run status0 exact independent expected19-byte stdout `[33,64,65,81,1064]\n`, stderr empty. Every source tree hash and guard exact before/after. Phase validator sums five disjoint allocation count/byte buckets to construction with tracking active; zero worker stages/traffic. Frontend zero diagnostics, actual 2/65 body entries and full counters retained. Minimum available4,650,364 KiB, no abort, nice+10 sequential, Tansu exclusive allocator measurement slot verified complete before execution. No wall or CPU claim even though report preserves raw timings. No host side effects except intended read-only fixture execution/owned measurement files.

All **144** phase+construction A/B traffic metric pairs (12 cells×six buckets incl. total×two metrics) exactly identical, each observed interval collapses to single value. All six I/M pairs' diagnostic logical counters exactly equal. Raw archive242 files, decoded SHA256 4d009029c1df09fde13df9fd4df70c72507df22ef9f56ff30e51a3413c64607b (lossless base64+gzip JSON individually hashes original file bytes). `summary.json` SHA256 a5e6267174d104fa1b8f75d608947f55320d4e1acfe87ece045797c26aa47c37 includes raw per-cell phase count/byte repeats, conservative interval difference arithmetic, all logical counters and source factors. No broad noise claim from two repeats.

## Actual check phase traffic

I = common immutable trigger; M = one unused mutable typed trigger; R = one repeated helper + wrapper (2 checked functions); S =64 separate helpers + wrapper (65 checked functions), same64 direct caller sites, same64 dynamic arithmetic increments/input. Width W=number of extra inert typed immutable let declarations before functions. Source shape R/S differs static helper count/body facts/signature/AST, and width itself adds source and binding facts. Never equate these factors to actual measured visible-map entries or path taken.

| W | R_I check count / bytes | R_M count / bytes | S_I count / bytes | S_M count / bytes |
|---:|---:|---:|---:|---:|
|0|2,180 / 475,299|2,184 / 477,875|10,615 / 2,096,398|10,871 / 2,200,026|
|64|3,546 / 954,403|3,562 / 966,187|11,958 / 5,365,914|12,541 / 5,749,398|
|256|7,430 / 2,430,947|7,450 / 2,468,907|15,834 / 15,277,082|16,547 / 16,511,286|

Preregistered interaction D_t(W) = [S_t(W)−S_t(0)] − [R_t(W)−R_t(0)], conditional D_M−D_I. Exact conservative intervals degenerate to values below. Positive conditional bounds at both widths satisfy preregistered discriminator; much stronger immutable interaction is key.

| Metric / interaction | W64 | W256 |
|---|---:|---:|
|Check requested bytes D_I|+2,790,412|+11,225,036|
|Check count D_I|−23|−31|
|Check bytes D_M|+3,061,060|+12,320,228|
|Check count D_M|+292|+410|
|**Conditional check bytes D_M−D_I**|**+270,648**|**+1,095,192**|
|Conditional check count|+315|+441|
|Construction bytes D_I|+2,807,345|+11,197,326|
|Construction bytes D_M|+3,085,977|+12,176,358|
|Conditional construction bytes|+278,632|+979,032|

Immutable width×owner accounts for about 10.3x the conditional *additional* check byte interaction at both widths; count interaction is near zero/small negative despite large positive byte interaction. This is consistent with larger requests in existing per-owner work, especially plausible full map COW, rather than count increasing with width×owner. It is not proof of actual map allocation/bytes or path. R_I width-to256 adds1,955,648 check bytes, S_I adds13,180,684; mutable R adds1,991,032 and S adds14,311,260. Width baseline fact cost clearly matters, hence difference-in-differences. Mutable trigger simple check-byte delta at W0/64/256 R2,576/11,784/37,960, S103,628/383,484/1,234,204. The trigger also changes absolute lower/verify allocation traffic; do not infer capture-only effects. Conditional construction differs from check (at W256, lower conditional bytes−116,160), parse/publication/other conditional zero. All phase deltas in summary. No complexity slope beyond these two nonzero widths and two owner shape counts.

## Logical diagnostics

Actual body/lowered counts exactly2 and65 at every width/mutability; actual I/M complete logical diagnostic counters equal in each pair. Fresh variables, generated constraints, unifications, successful generic call resolutions all zero, scheme instantiations 74 in every cell. Generalization and instantiation type visits4 in R,130 S, constant across W and trigger. AST stmt/expr/type counts R W0 74/220/7, W64 138/284/71, W256 330/476/263; S W0 326/472/196, W64 390/536/260, W256 582/728/452. AST increments exactly width at both shapes. Output type nodes R610→802→1378, S1492→1684→2260; evidence nodes R282→346→538, S660→724→916. Width additions add fact work, but that scalar logical work is same incremental count at two owners/65; coarse check byte interaction persists beyond additive width baseline. No direct source-site allocation attribution from logical diagnostic route.

## Interpretation and decisive next step

- Exact CheckerScope shallow Arc bindings clone (`check.rs`:1983–2009), *not* unconditional deep clone. Early body check `infer_return.rs`1876d21a:714–732 clones scopes then mutable remove of all later hidden names, even absent. Arc::make_mut can copy entire map before remove. Common later result binding in LAB180 is a plausible trigger; exact declared ordering/visibility differs from actual map occupancy, and path not instrumented. Other whole checker scope/fact work can explain measured interaction. 
- Exact `push_deferred_capture_scope` stmt.rs3607c904:5089–5112 checks any mutable visible, conditional map flatten borrowed rows then clones mutable subset. Preregistered M trigger intentionally probes this, but M−I triple interaction is not direct branch/path observation. The observed immutable byte interaction is substantially larger, so prioritize actual early hidden-name removal/COW count and traffic before conditional flatten. User source mutation is not authorized here.
- Instrument packet (Niceforge LAB181 collaborator) should record exact before-callers hidden-name total, actually present vs absent names, map Arc sharing, actual clone count/rows/capacity and allocation traffic, then capture fast/slow path and visible/copy counts separately. If absent removals dominate and direct counters confirm, isolated potential repair is check contains_key on shared map first, invoke current_scope_mut only for actually present name; preserve exact visibility/error/binding behavior, no unrelated optimization. Need larger-host matched before/after and actual real consumer attribution, all semantic and product gates; no patch, no throughput claim.
- Consumer caveat: rough previously pinned XTS/XLD unindented var scan in SOURCE-REFINEMENT finds one XTS var after top-level funcs, zero XLD, not parsed coverage or actual branch profile. Synthetic conditional signal may be irrelevant to real consumers. In contrast before-callers hidden-name COW may occur for later immutable bindings too; instrument actual donor scope occupancy/hide/clone frequency before prioritization. Follow-up controlled no-op hidden-name contrast may help disentangle (common later visible result binding versus equivalent observation without binding or hidden absent names). Require fresh prereg and matched source/output/control rather than treating this experiment as proof.

**Held**: actual allocation site attribution, native/runtime performance, scalability law, product integration. **Decision:** strongest next hypothesis is immutable scope-width interacting with owner work; direct hidden-name COW witness and actual project relevance check, conditional flatten secondary. 
