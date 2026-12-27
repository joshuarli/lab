# Host frontend retained-memory diagnostic — evidence only

Two fresh, independent adjacent ABBA pairs of the unchanged exact
measure.xsh entry and imported common compiler module closure.
Historical source anchors S1 360b0527be7e525e4c0c056a8f73ea79395ca4be,
S2 18c8586fe348d34a1183bdef27f04ad27cf5a70a, S3
1cca4cbac9b85f1cc41cf607bbba00cf19aa78cc. Official pinned XSH 4201fdd5
frontend-stats, not an actual Lab case compile/execution or native
benchmark. All eight actual children rc0, diagnostics zero, tracking
active at all five stages, all 142/149/152 declared functions counted
and constructed, zero lowered blocker events. All 25 raw receipt
hashes and exact source manifests retained. No source or authority
change, no new candidate, no retry.

All per-component retained/peak/traffic counter repeats passed <=2%
(including tiny nonzero ast_check allocation repeat spread in second
pair), and actual whole child maxRSS repeats passed <=5%. Both pairs
process CPU and parent wall fail noise gate despite low host steal;
timing held, no speed trend. Report direct within-pair signed
conservative maxB/minA comparison; all raw observations and all-pair
ranges in summary. Do not combine independent epochs or telescope.

| Reported component (bytes) | S1→S2 | delta | S2→S3 | delta |
| --- | ---: | ---: | ---: | ---: |
| root source tokens | 1124→1124 | 0 | 1124→1124 | 0 |
| root source CST | 7336→7336 | 0 | 7336→7336 | 0 |
| AST structural retained | 980016→1111088 | +131072 (+13.374%) | 1111088→1431856 | +320768 (+28.870%) |
| semantic structural retained | 8431187→9365998 | +934811 (+11.088%) | 9365998→9791907 | +425909 (+4.547%) |
| source map retained | 135089→146449 | +11360 | 146449→154725 | +8276 |
| lower tracked live delta | 2127802→2240207 | +112405 (+5.283%) | 2240207→2543567 | +303360 (+13.542%) |
| dynamic symbols | 13920→14361 | +441 | 14361→14888 | +527 |
| after_drop tracked live balance | 5210282→4954379 | −255903 (−4.911%) | 4954379→5379279 | +424900 (+8.576%) |

Lower-stage tracked peak grows 23915716→26125009 (+2209293, +9.238%)
and 26125009→27447484 (+1322475, +5.062%). Lower allocation traffic
grows 40548986→44187022 (+8.972%) then 44187022→52467017 (+18.739%).
Ast_check allocation traffic grows 77231994→83337281 (+7.905%);
independent second pair extrema grow +4782930 (+5.739%). Allocation
traffic and retained components do not move together: in S1→S2 the
after-drop tracked balance falls even as reported structural retained
components and tracked lower peak increase.

Actual whole-child maxRSS KiB ABBA: S1→S2 57056/57660/58336/56800,
conservative +1536KiB (+2.704%); S2→S3 57664/61920/61484/58080,
conservative +4256KiB (+7.381%). Separate instrumented frontend
process, not previous actual workload RSS, no cross-epoch subtraction.
Host steal maximum <1.55%; both CPU/wall repeats noisy.

## Exact structural AST table delta readback

Reported table bytes explain the AST structural deltas exactly within
this report's own table representation, not an allocation site on the
actual runtime workload and not an owned-heap estimate.

* S1→S2: expr_span_source_overrides 15342→16649 items,
  retained bytes 131072→262144, +131072; all other table byte
  deltas zero.
* S2→S3: expr_tags 16698→17673 items, bytes17664→35328 (+17664);
  expr_data and expr_spans 16698→17673 each, 141312→282624
  (+141312 each); sugar_operands 982→1052, 8216→16408 (+8192);
  sugar_expansions 491→526, 12312→24600 (+12288). Total +320768
  within reported AST structural accounting. These capacity-step
  observations justify a possible future owner measurement of table
  growth granularity, not a validated change or cause of process
  retention/peak.

## Interpretation boundaries

Tool frontend_stats deliberately performs extra lex/CST and compact
construct probe before preparing an evaluator. Token/CST components
are root file only, imported closure manifests and actual declared/
constructed counts held. Tracked lower delta includes extra probe.
The semantic component includes checked and compact declaration/body
measurements at distinct points; no claim simultaneous ownership.
The tracker end_stage disables tracking; allocations/frees between
stages can be omitted. Balances are saturating, thread-local, and
cross-thread frees can be missed or debited to another thread.
after_drop drops temporary probe/declarations/CST/lexed/checked state
before the evaluator is dropped; its tracked balance is not evaluator
owned heap or actual retained process heap. Stage peaks and structural
components may overlap and are not summed. No production performance,
native/platform speed, current XLD, actual Lab case compile/execute,
isolated phase CPU, allocation-site causality, source-size causal claim,
or proposed optimizer. Any lifetime or representation change requires
separate owner qualification with exact authority/semantic and traffic/
CPU gates maintained. Retain unchanged common compiler.
