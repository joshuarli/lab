# LAB34 supplementary 35e375 Linux pre-release phase results

## Decision

**Research-only actual phase attribution passes.** Both pinned real consumer workloads show the checker/solve/fact-build bucket owns most allocation requests and requested bytes; justify finer **measurement**, not automatic optimization. Original full-prod LAB34 gate remains held: actual exact Linux pre-release35e375a971999a07faafd7267932d69277ee4d91, Darwin package failed trusted-hit receipt [1,1,1,0] vs expected [1,1,0,1], add Darwin assets skipped, issue #1721. No full release, re-pin, cache workaround or product/source changes. These are cold allocation accounting observations, not timings/performance improvements/peak/RSS/physical retention/site causal proof.

Original prereg9a5dcdd2131811e3d613af29e814d0a6cc8cd598, driver frozen491d36cde419dda594a4f85af0756aaf7de34bdb; source run.py SHA41fd1481d86f12b66edaca438dd0d2a89559a53ece7f4f2a5bda59c3621331bb. Actual independent archive+metadata/hash/ELF+Crabc provenance preflight retained. Guarded x86-only execution, both --version exactly xsh/xsht 0.0.1 (35e375a971999a07faafd7267932d69277ee4d91), status0 and empty stderr. Plain actual XTS --help and XLD --version and all four cold stats commands matched prior independent release4201 exact stdout bytes/hash, status0/empty stderr, both fresh A/B source manifests exact path/mode/digest before and after (572 XTS files /325 XLD). Controlled cache off, private HOME/TMPDIR, no inherited XSH controls, no repin. 8 subprocesses total (2 version,2 plain,4 stats), no retry or failure; all four strict jq validator status0/stdout true/empty stderr, observed positive four preparation bucket counts+bytes and observed times, active tracking/status0, exact construction total incl residual. Minimum actual MemAvailable4,027,252KiB above guard1,572,864KiB, no timeout or memory abort. No ordinary timing interpretation.

## Actual exact phase counts

Both A/B match **exactly every allocation count and requested byte** per bucket and total (0% variation). Shares below in % separately; requested bytes are cumulative traffic, not physical retention.

| XTS 296bb334 exact help | Requests | Bytes | Request share | Byte share |
|---|---:|---:|---:|---:|
| project parse/load |125558|30610967|0.660|0.802|
| check/solve/fact build |16000350|3333059868|84.159|87.295|
| declaration publication |44254|20591240|0.233|0.539|
| lower/verify/install |2841716|433826040|14.947|11.362|
| residual other |102|83559|0.001|0.002|
| **construction total** |19011980|3818171674|100|100|

| XLD a18d27b6 exact version | Requests | Bytes | Request share | Byte share |
|---|---:|---:|---:|---:|
| project parse/load |116515|28725574|1.866|1.624|
| check/solve/fact build |3549945|1118089275|56.839|63.220|
| declaration publication |53053|18826603|0.849|1.065|
| lower/verify/install |2526018|602849938|40.445|34.087|
| residual other |102|77828|0.002|0.004|
| **construction total** |6245633|1768569218|100|100|

Both checker shares exceed predeclared >50% count and byte gates in both successful A/A arms. XTS checker is dominant; XLD lower/verify/install is substantial too. Declaration publication standalone is small, so prioritize within checker, not an assumption that compact declaration projections dominate. Actual checker bucket includes more than one mechanism (root/owner checks and rebase/materialization and solve/effect/fact publication; selected scope may retry). Existing source audit offers two discriminating hypotheses: root clone/rebase/per-owner full merge, vs sequential summary clone/repeated probes. No observed Rust allocation site, no causal proof; determine whether actual observer supports sub-bucket or controlled scaling next. Must retain actual typed effects/streams, generic identity, exact source/diagnostic spans, Full verifier and independent oracle; no blanket clone deletion. This study not matched prior release aggregate (different product) and no extrapolation to XSQLite or actual compiler workloads beyond these fixed short real CLI commands.

## Raw

Four stats exact SHA256:
- XTS A 6a41566000d18cca0e539cbf1e2cfefbc94f1c76a4474cdfb519a67e9bfdd643, B 56fc7ca651d6f4bd58d9101e86b5d6ac949482c1d1c3e5c24f881e52f12294a2.
- XLD A bb928587ebb98e7dd0d2936e7458d7c7119a58aff36dc7271b4b38a1854ffaf9, B a8645e571bb6c513bc6dbf64367cb7eb52bc5f0673c68c07c571556d5134b039.
All process rows1468459ba13716bd881a3baea3fc0ac516ef8d3f3c925fb91d0b25f764c03b2c. [Raw verified 71-file receipt envelope](../../lab34-preparation-allocation-attribution/prerelease35e375/receipts.json.gz.b64), [manifest](../../lab34-preparation-allocation-attribution/prerelease35e375/receipts-manifest.json), gzip SHA01e105766c375ceb3344afdf6c544d6bd088aa38183d7899dbcbb80384e2a72b 19201B, decoded JSON SHA770ca9631a280eb4b702d1464739dcc6fbb3445286f796376c72de21eaf269e9, verified lossless roundtrip. Includes exact initial symlink safety refusal preflight, checksums, archive receipt, no-execution ELF readouts, direct in-scope stdout/stderr/guards/status/report/validator and driver. No binaries or private user content in envelope. Source pinned archives and independent old manifest SHA specified in prereg. Full release gate held; additional experiments must prospectively preregister separate research arms.
