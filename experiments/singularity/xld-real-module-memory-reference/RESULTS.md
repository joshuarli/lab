# Current XLD real-module frontend and preparation memory

Two existing standalone production modules from XLD 06891508569ae694f8945ef79b8352e48408ee25, checked and prepared unchanged by the official XSH/xsht 34d13701b43f9850420efc98e68b0f87bec74565 release. Two cold repetitions per input per instrument, eight actual children, status 0, no runtime stdout/stderr. No linker or demangler executed; only module declarations/constants. All recorded structural, allocation, tracked memory and maxRSS repeat values identical. This is a real-source baseline, not a treatment comparison.

## Frontend diagnostic (extra lex/CST and construction probe)

| module | source bytes | functions constructed/total | AST structural bytes | semantic structural bytes | lower tracked delta bytes | after-drop tracked bytes | process maxRSS KiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| cli/table.xsh | 10,427 | 12/12 | 48,180 | 270,315 | 78,934 | 1,431,696 | 31,580 |
| demangle/cpp.xsh | 36,577 | 62/62 | 238,969 | 5,912,744 | 599,774 | 2,751,052 | 43,312 |

| module | ast_check requested bytes | requests | tracked peak bytes | lower requested bytes | requests | tracked peak bytes |
|---|---:|---:|---:|---:|---:|---:|
| table | 6,649,875 | 30,979 | 2,607,182 | 2,685,197 | 9,296 | 2,583,491 |
| cpp | 30,009,469 | 133,477 | 10,888,573 | 14,937,200 | 81,191 | 10,480,265 |

Zero frontend diagnostics and construction blockers. Both reported zero fresh variables, successful generic call resolutions and generalization binding clones; function body check entries 12/62. These distinct source shapes do not isolate any one mechanism.

## Ordinary no-main module preparation (separate instrument)

| module | construction requested bytes | requests | construction live bytes | construction peak bytes | checker requested bytes | requests | process maxRSS KiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| table | 8,714,342 | 37,915 | 1,358,043 | 2,408,518 | 4,810,003 | 14,637 | 32,104 |
| cpp | 41,166,040 | 194,889 | 1,949,211 | 10,054,431 | 27,227,754 | 113,260 | 42,092 |

Checker (check/solve/fact-build combined) is 55.2% and 66.1% of construction requested bytes. Lower/verify/install requested 1,992,523 B/7,106 and 10,806,211 B/62,125. All five preparation allocation buckets sum exactly to construction requests/bytes independently in every sample. Controller requests 4/2,656 B for both; execution 28/2,450 B and 60/8,866 B; no user workload. Execution ending thread-local live 0 in both, peak 2,322 B and 5,770 B. Do not interpret peaks as deltas or sum them.

## Scope and limitations

Frontend diagnostics are not normal preparation: instrument adds separate lex/CST and construction probe and interstage tracking gaps. Semantic structural bytes combine checked and compacted structures and may overlap, not simultaneous ownership. Lower retained is saturating live delta, after-drop balance precedes evaluator destruction. Runtime allocation traffic counts requests, not retained bytes; tracked live/peak are thread-local, can miss or misattribute cross-thread frees, not process heap or RSS. Actual wait4 maxRSS is separate per-process observation. Do not sum component totals, compare instrument scopes as treatment, extrapolate across modules or to full XLD, infer LAB-181/LAB-189 scope-copy causality, or claim timing/performance improvement. Those detached source hypotheses were not built or measured here. No native artifact, actual linker/demangling/quality kernel run, compiler source edit or publication/dispatch claim. All diagnostic timings retained but no CPU/wall qualification. Public source/official tool identities and exact raw counts in evidence.
