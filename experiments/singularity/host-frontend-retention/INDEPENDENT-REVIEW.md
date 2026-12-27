# Independent actual receipt readback

Independent reviewer checked exact RECEIPTS25 SHA
8112e78fca2d5777260efdaf9e9f1c57a6ccffeedc7b3a929b82a7c927429653,
summary e63a6a554b456cd6d61d290db146e3e8995219b659fe3abda0719cd9b946397e,
all manifest SHA exact; eight actual child receipts status0/stderr
empty, strict one measure656B root, diagnostic0/tracking true all five
stages, actual lowered count=constructed142/149/152 exactly,
non-estimated; independently recomputed each metric raw/repeat/
conservative and gates.

S1→S2 AST980016→1111088 +13.374%, semantic8431187→9365998 +11.088%,
lower tracked delta2127802→2240207 +5.283%, after_drop5210282→4954379
−4.911%, ast_check peak16469804→17421736 +5.780%, lower peak23915716
→26125009 +9.238%; RSS minA56800/maxB58336 +2.704%.
S2→S3 AST1111088→1431856 +28.870%, semantic9365998→9791907 +4.547%,
lower delta2240207→2543567 +13.542%, after_drop4954379→5379279
+8.576%, ast_check peak17421736→18355676 +5.361%, lower peak26125009
→27447484 +5.062%; RSS minA57664/maxB61920 +7.381%.
Retained/stage peak repeats exact0, RSS repeat≤5%, all CPU/wall held
independently despite steal≤1.55%. In the second pair ast_check traffic
event and byte counts have tiny nonzero repeat spread (<0.001% each),
still within the frozen 2% threshold and reported exactly in raw summary.

AST table observed capacity changes S1→S2 only
expr_span_source_overrides items15342→16649 bytes131072→262144.
S2→S3 expr_tags items16698→17673 bytes17664→35328;
expr_data/spans each141312→282624, sugar_operands8216→16408
items982→1052, sugar_expansions12312→24600 items491→526.
Same-arm full AST tables exact. Actual pinned source stage-disabled
gaps, saturating thread-local tracking, extra construct probe and
before-evaluator-drop balance prohibit ownership/causal attribution
or summing; process RSS is diagnostic tool child only, no production/
workload/authority claim. Independent reviewer did not rerun.

Independent readback PASS, retained diagnostic only, timing held.
