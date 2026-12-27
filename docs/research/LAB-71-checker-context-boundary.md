# LAB-71 — actual checked-unit context boundary

Preregistered before execution. Fixture bytes fixed at f0719df410ba8a4994330b27959565c76eecef54, lab/lab71-checker-context-boundary/fixtures.json. Synthetic owned modules derived from current ModuleRecord/record constructor and script-argument tests, not product benchmark. Exact published Crabc XSH4201 xsht SHA 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9. Only private scratch files, exact same pathname/root across each context, no actual execution/native/core/cache writes. Recheck source/fixture digest and actual graph membership before each checker run. 1.5GiB memory floor before/after each process, 30s per process, no timing.

Use real `xsht module-graph --root <scratch> --entry main.xsh` or args-main.xsh and `xsht check --format json <entry>` from the same root with fixed `XSH_MODULE_PATH=.`, cache off. JSON diagnostic status/output/labels exact raw, no stderr expected except graph failure. Target common closure must remain exactly lib/common.xsh -> schema.xsh with identical source bytes and ordered edges in positives; sibling and root path changes only. Independently specified semantic contract (actual checker executes parse/check/lower validation, not game of graph equality):

| case | scratch root + peer | expected |
|---|---|---|
| A | root-a + peer-a | graph 0, checker 0 no diagnostics (typed Count, inferred fs, separate root and sibling Box[Str] constants; common local Int) |
| B | root-b + peer-a | graph same, checker 0, imported module closure unchanged; introduce root Box[Bool] specialization |
| C | root-a + peer-b | graph same, checker 0; sibling changes Box[Str]→Box[Bool], `probe` inferred fs→pure; common owner unchanged |
| D | root-a + peer-a; same witness annotation changed from [fs] to [] | graph same, check 2, actual check.effect-violation at root witness call (common inferred fs remains observable) |
| E | A with earlier lib/schema.xsh=shadow-bad-type | graph 0 resolves common import to new file not schema.xsh, check 2 with type mismatch at common (separate root/sibling still original schema) |
| F | A with earlier lib/schema.xsh=shadow-malformed | loader graph 2 no JSON, checker 2 actual parser/loader diagnostic mentioning selected malformed file; no fallback to prior winner |
| G | restore A exact | graph/check byte-identical baseline |
| H | args-root-text | graph 0 args-main -> argshared -> schema; checker 0. Imported incoming explicitly returns List[Str] from args. |
| I | args-root-bytes | graph identical to H and exact argshared/schema source bytes, checker 2 with check.type-mismatch on imported argshared line containing args, expected List[Str], actual List[Bytes]. This is a direct observable current key context counterexample, coexisting with the known ArgsDomain field. |
| J | exact restore H | graph/check byte-identical |

Validate expected diagnostics codes + source spans; allow exact checker-produced wording and extra errors only when identified, not broad pattern-based success. A/B/C positive or explicit failure with identified diagnostic; if basis fails, preserve raw and stop dependent claim. No adaptive retry/fixture modification without prospective parent correction. Absence of diagnostic changes A/B/C is only bounded positive semantic scope-isolation control, not proof all global facts irrelevant or all checker facts equal. D effect negative confirms independent typed caller, I expected actual ArgsDomain context (already in present ModuleRecordKey; no production bug claim). Distinguish blueprint source issue: whole-bundle constructor-instance table Arc is a cache, not automatically semantic dependence; RecordShorthandIndex uses source-indexed views. Must demonstrate specific observed dependence before assuming all bundle source invalidates actual unit. Source-level safety boundary: owner-local facts plus sealed context, owner remapping and Full verifier; keep checks fresh. Actual source-key context if all controls pass: ArgsDomain mandatory, resolver observations mandatory, caller-local semantic changes cannot be assumed to propagate to unrelated owner; bound/normalize nonlocal observations before reuse. Never weaken Full verifier or permit cache reuse.

This is not a throughput or performance experiment. Archive raw exact outputs and source manifests; no private data.
