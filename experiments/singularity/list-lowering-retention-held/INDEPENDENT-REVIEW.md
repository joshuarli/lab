# Independent raw audit (coordinator transcription)

A separate reviewer, read-only and without target execution or source edits,
verified every PREREG/INCUMBENT/CANDIDATE/CONTROLLER manifest and all 25
raw evidence files. Controller manifest b8c83a24, raw ecaac0c3, summary
551ead8d; pinned tool hashes. Only A/C pipeline Git351c77e6→ce5a89aa,
one hunk, unchanged measure656B e139ba6f. Four checker rc0 empty stdout/
single summary; four diagnostic rc0 empty stderr, all five stages tracking,
diagnostic0, constructed=lowered152, resource receipts valid.

Recomputed all 31 metrics, counts/stages, steal and all 68 table records.
All 68 retained-byte capacities unchanged, same-arm counts/table exact.
Expressions 17673→17667 misses frozen17663 by4 and prior cap17664 by3;
tags35328 data/spans282624 unchanged; AST1431856. First count gate fails,
no subsequent semantic/endpoint gate or source promotion.

Semantic −20384B, lower tracked −229562B (−9.025%), after_drop
−229875B (−4.272%), after_drop peak −229987B, lower peak −4049B,
each exact repeat. Component/traffic qualifies, tiny ast_check allocation
variation below 0.001%. RSS A/A64728KiB, C64796/64984 gives +68..256KiB,
conservative +0.396%, C repeat 0.290%, no RSS gain. CPU repeat A5.146%,
C58.617%; wall A4.782%, C58.420%, HOLD despite steal ≤1.38%. Interstage
gap/extra probe/before evaluator drop diagnostic only. No ownership,
semantic parity, full workload or performance proof.

Independent disposition: PASS on evidence integrity and registered negative,
HOLD the treatment. No rerun, retune or edits.
