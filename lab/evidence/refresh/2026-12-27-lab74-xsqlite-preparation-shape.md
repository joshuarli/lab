# LAB-74 result — preparation pressure in actual XSQLite dependency shapes

Disposition: substantial generic XSH preparation observation; still **hold optimization and phase attribution**. Not XSQLite tuning or C6 qualification. No database was opened or SQL executed, no consumer/production edits.

Original prereg9359ce4e (digest transcription-only correction b8f9ff8a before first process) verified the untouched source archive, published tools, all 76 XSH file bytes/source paths. Exact required aefac4c66738423eabc7269fb7cf824be13aa592 binary cannot provide module-graph: actual first token graph query rc2, stderr `xsht: unknown command 'module-graph'\n`. Original stop preserved, no retry or stats in original arm. Parent approved separate supplemental graph-only bridge prereg d5653ae4 before any supplemental runs. No substitution of the original pin: newer exact published static Crabc4201 used only for graph topology, original aef published binary used for all requested allocation counters.

## Actual topology with independent static edge validation

Actual 4201 loader graph on exact source, all five fixed roots. Independent source-bound old aef candidate rule from loader.rs blob aabc694432838e25cd049250c8a93b911f5e3784 :1903–1939,2105–2141: importer directory first, XSH_MODULE_PATH, project roots, remove self/dedup; first readable file. On this explicitly fixed regular-source root, each exact declared ordered `use` is crosschecked against newer graph named edges, every src.* candidate path/absence/winner and source SHA verified; all match and no aliases/symlinks. This is a static user-edge observation on newer actual loader, not qualification of old resolver in other contexts. Implicit embedded standard-library attachment/artifact/registry identity not inferred.

| Actual entry | Unique user units | Unique source bytes | Direct user edges | Excess distinct-parent references | Sum per-unit unique transitive closure (incl self) |
|---|---:|---:|---:|---:|---:|
| token | 1 | 16,126 | 0 | 0 | 1 |
| parser | 7 | 154,876 | 12 | 6 | 19 |
| rel expr | 10 | 123,432 | 22 | 13 | 34 |
| storage table | 9 | 74,627 | 18 | 10 | 32 |
| full CLI graph only | 73 | 2,719,379 | 544 | 472 | 1,190 |

Full CLI: 68,384 lines across 73 of 76 source files. Heavy parent counts: failure57, value50, transaction31, AST29, page26, relation19, tree/types16 (full exact indegrees in shape). It is a dense transitive dependency graph. All 4 bounded library entries admitted by predeclared size limit. Their 21 unique union sources independently reviewed: top-level starts only declarations/closing punctuation/constant data; no proc main / cli main / exported variables or dynamic effectful top-level statement. Constants are literal keyword list, numeric array tables and precedence/page-size constants. Exact raw top-level review retained. No test selection or artificially generated large program.

## Real pinned XSH construction allocation requests

All eight separately cold ordinary runtime-stats arms actually ran original XSQLite pinned aef exact binary, isolated private cwd/home/tmp/cache, cache off and no forced frames, stdin /dev/null; status0, tracking active, zero stdout/stderr, no application files written, source digests unchanged. Both independent allocations/peak arms **exactly identical** (strong reproducible requested allocation census, not wall performance). No engine workload executed. All 14 total processes (1 original rejected graph, 5 bridge graphs, 8 stats) bounded with memory guard untriggered; minimum available 4,555,680 KiB, floor 1,572,864.

| Library (each A1/A2 identical) | Construction requests | Construction requested bytes | Construction requested peak | Requested bytes per unique source byte |
|---|---:|---:|---:|---:|
| token | 50,735 | 10,483,689 | 3,402,222 | 650.1 |
| parser | 440,163 | 102,800,050 | 19,495,461 | 663.8 |
| rel expr | 356,543 | 75,425,900 | 14,507,729 | 611.1 |
| storage table | 148,820 | 34,229,528 | 6,651,961 | 458.7 |
| **historical LAB29 full CLI, not rerun** | 31,719,518 | 6,243,512,933 | 782,361,371 | 2,295.9 |

Historical full CLI same pinned source/product and different real request workload, exact prior stats A1/A2 SHA55e5c266629cedd3702aff1931a22227ff41663067a3a7ee37049f0ca57abb27/db162349a2a402ee9e3fc62e5ccb8739deae18cce874bb762ad8fde1de62a6e4. No new full CLI preparation or execution; graph only. Full requested traffic per source byte is descriptively 3.5–5.0× library ranges, not proof of scaling law or counter attribution. These are allocation request totals over construction, requested live peak not physical RSS, retained memory or allocator size. Actual library executions just prepare/finish declarations: 31/546/654/319 allocation requests, 5,969/196,637/227,921/84,993 bytes respectively, no SQL operation asked. Neither time nor execution benchmark inferred.

Important negative: graph incidence **alone does not explain observed requests**. Parser has fewer units/closure incidences than rel expr but larger source volume & larger request traffic; storage table has 32 closure incidences vs parser19 and much smaller traffic. High sharing/closure growth is real, but semantic/type/body complexity and phase mix differ. No causal allocation attribution from graph topology. The full CLI's 1,190 summed closure units (1,117 excluding self), large recursive shared AST/contract graph and 544 edges make fact aggregation a credible specific candidate for instrumentation.

## Actual pinned source mechanism / next observer

At aef `src/sema/check/module_record.rs` exact blob1c56f9c2938e9e14d1c4e280690909f94b019127 (same pertinent structures as 4201):
- :131+ prepares each owner's ModuleRecord. :353–369 walks transitive resolved dependency keys with per-owner dedup. :287–312 enumerates all prepared transitive owners, prepares a new dependency fact aggregate per owner, then :676–707 clones binding Arcs and merges assignment facts, local inference, constructor visibility/prepared constants, regex and wire diagnostics, return-inference index rows from each owner. :685–693 materializes visible binding merge when dependency list nonempty. These can repeat owner-fact aggregation across dependent records, but dedup within one owner and do not imply repeated checker body evaluation. Distinguish root construction separately.
- XSQLite src/contracts/ast.xsh has recursively linked Expr, Select, Source, WindowRef, statements and nested records; connection/transaction/page/schema/relation/value types traverse many paths. Source architecture meaningful complexity; do not rewrite these consumers or assume equivalent semantics after flattening. Need actual generic allocation attribution.
- LAB34 phase gate remains prerequisite: check-solve-facts must show substantial measured share vs lower/verify. If so, prereg narrow same-thread observer of disjoint dependency key collection, owner fact aggregation and visible binding materialization, with exact owner/dependency identity and row counts (sum of actual owner contributions and unique owner IDs, no nested double count). Separate genuine body-check count/cache hit and checker solve work. Phase observer must capture requested bytes/counts and residual versus outer check phase; none here. Run normal exact pinned source scope and independent matching output/diagnostic controls (LAB71 ArgsDomain and changed probes, admitted constructor/effects and resource cleanup, fresh owner IDs/Full verification unchanged). Use actual small library pairs plus actual independent product workload when authorized, no C6 engine tuning. Do not infer that changing graph or merging shared facts will produce a win until attributed and matched.

## Reproduction and evidence

Private source rebuilt byte-identically from original archive; scripts `graph.py` SHA1a1b55e0445885793397d716195d21a8f2b50949a5fdf886323617a1ffc8945c, supplemental.py 57e8fa6a616a93426a7969618335dbbba9a99445ad2bde9b4fc50e8a41486416, stats.py e401606cf13fe2a8d5223f54d37711272e6e3804ae7bed4810566a6416ea82fc. Source manifest b1f60248fadf1c29851a5982697c2942ceafb7ba89421d54db4af56de19f7aec, graph shape1e1482183102adee17a23a5d97dc047acd2c427c6e4b339bf485c3d361ade2c3, stats summary74c1ad362e97c9031f4a0a99fd68741e5b3adb59cbd46d0a1a5e0845b05a0d40. All 59 raw files in six byte-identical readback envelopes: original 992f7647fd406e72dad90dbd287b14040ca589fa(4), small-graphs254d57c786d16024c0c8bbfcb1879a4e6670c1e9(16), full-graph63e147163f6cf52ddbe971d713d74b6843a1af18(3), full-edges11b133a414acc35da9b1e404c064acac49f5a7df(1), stats79e717471b47bc88c9b74a74c84aef2084224580(32), summary bf5d5e0380c7859c7770967be29a620a1eb58ead(3). Raw stats contain incidental clock fields from product; no wall time or speed claims.
