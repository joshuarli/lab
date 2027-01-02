# Xinfer large-batch prefill path: profile, head trim, per-parent hot tails, matched pair

January 2, 2027 (UTC). Request 04533d38 (Xinfer captain; XINF-7, follows LABS-20). Host: m1-max
(Apple M1 Max, 64 GB), the only inference host; sentry for builds/CPU gates only. Build chain:
`7e62fcaa` (LABS-20) + head trim + per-parent hot tails (commits listed below) with the sentry
`xsh`/`xsht` kit; the checkpoint is the read-only `xinfer-7/.work/tmp/x6/model` with metadata
`x6/hf`. One GPU arm at a time, all serialized through `/tmp/chain_*` scripts; start/end UTC and
1-min load per step in the `chain.log`/`queue.log` files under `…-runs/`.

## 1. Chunk-forward split (xinfer, real oQ4e weights, load 2.9–5.1)

`2027-01-02-xinfer-prefill-probe.xsh` (logs in `…-runs/probes/`): for each (context offset, M
rows) it times the real `generation.forward_cached` and a probe-local copy of the layer loop split
into graph build vs device eval, trunk without attention, attention only (and per layer kind), plus
the qmm-only and elementwise families (`…-prefill-elem-probe.xsh`). All times ms, best of 2–3.

| case (ctx, rows) | real total | build | eval | no-attention | attention only | attention net |
|---|---|---|---|---|---|---|
| 1024, 32 | 478 | 15 | 458 | 444 | 34 | 14 |
| 1024, 64 | 885 | 15 | 866 | 843 | 42 | 23 |
| 1024, 128 | 1722 | 16 | 1693 | 1643 | 58 | 50 |
| 1024, 256 | 3409 | 16 | 3317 | 3236 | 85 | 81 |
| 1024, 512 | 6649 | 15 | 6601 | 6420 | 153 | 181 |
| 4096, 64 | 908 | 16 | 889 | 843 | 111 | 46 |
| 4096, 128 | 1769 | 15 | 1724 | 1644 | 123 | 80 |
| 4096, 256 | 3440 | 16 | 3400 | 3252 | 176 | 148 |
| 8192, 64 | 929 | 16 | 905 | 843 | 153 | 62 |
| 8192, 128 | 1796 | 16 | 1756 | 1644 | 183 | 112 |
| 8192, 256 | 3489 | 16 | 3474 | 3260 | 248 | 214 |

Attention per layer kind at 64 rows: full layers 9 / 39 / 54 ms and sliding layers 29 / 58 / 58 ms
at ctx 1024 / 4096 / 8192 (75% of the attention is the sliding-window layers; it is flat in
context). **XSH graph build is 15–16 ms (1.7% at 64 rows, 0.5% at 256).**

qmm and elementwise floors (`…-prefill-elem-probe.xsh`; all eight quantized linears per layer
plus lm_head, and each elementwise family chained over all 52 layers):

| family (52 layers) | 64 rows | 256 rows |
|---|---|---|
| qmm, all 8 linears + lm_head | 838 | 3241 |
| qmm subset q/o/mlp-gate/down + lm_head (pruned graph) | 569 | 2188 (512: 4334) |
| centered norm (input_layernorm) | 3 | 20 |
| q/k RMSNorm + qk_scale | 4 | 9 |
| attention gate sigmoid+mul | 1 | 3 |
| swiglu | 4 | 17 |
| prepare_mlp_input (compiled) | 8 | 80 |
| finish_mlp (compiled) | 5 | 10 |
| final norm + softcap over `[rows, vocab]` | 4 | 60 |
| final norm + lm_head (`head`) | 42 (rows 64), 4 (row 1) | 165 (rows 256), 4 (row 1) |

So at 64 rows / 1K context the chunk forward is **qmm 95%** (838 of 885), attention 2.6% net,
elementwise ~3%, graph build 1.7%; at 8K context attention rises to 6.7% net (qmm 90%). The
`lm_head` + softcap on all chunk rows was 42 + ~4 ms at 64 rows and 165 + 60 ms at 256 rows (5–6%
of the forward, plus a `[rows, 202048]` transient).

## 2. Row-count scaling: tile cost, no economy of scale

qmm_all (all 8 linears + lm_head) per row: 512 rows 12.53, 1024 rows 12.46, **2048 rows 12.45
ms/row** (6.42 / 12.76 / 25.50 s). Linear in 32-row tiles, no fixed per-call overhead (32 rows
295 ms … 512 rows 4334 ms for the pruned subset: 8.5–8.9 ms/row, 2× per doubling). Real chunk
forward: 13.2 ms/row at 64 rows → 12.7 at 256 → 12.5 at 512 → 12.46 at 2048 (offset 1024).

Decode ticks are bandwidth-bound instead: 1 lane 77–94 ms, 4 lanes 174 ms per forward (19 GB of
packed weights per pass: ~250 GB/s at 1 lane, ~110 GB/s at 4).

## 3. Stock MLX BF16 and oMLX 0.8.8 prompt-eval reference (same window)

`2027-01-02-xinfer-prefill-stock.py` (vendored mlx_vlm model, same checkpoint and shapes; clean
single run, load 3.0–5.1):

| case (ctx, rows) | stock MLX ms (ms/row) | xinfer pre-trim ms (ratio) |
|---|---|---|
| 1024, 32 | 452.6 (14.14) | 478 (1.06) |
| 1024, 64 | 870.3 (13.60) | 885 (1.02) |
| 1024, 128 | 1706.9 (13.34) | 1722 (1.01) |
| 1024, 256 | 3368.3 (13.16) | 3409 (1.01) |
| 1024, 512 | 6675.0 (13.04) | 6649 (1.00) |
| 4096, 64 / 128 / 256 | 886.4 / 1744.0 / 3449.0 | 908 / 1769 / 3440 (1.02 / 1.01 / 1.00) |
| 8192, 64 / 128 / 256 | 901.8 / 1771.6 / 3505.5 | 929 / 1796 / 3489 (1.03 / 1.01 / 1.00) |
| 1024, 1024 / 2048 | 13328 (13.02) / 26483 (12.93) | qmm floor 12.46 / 12.45 |
| stock prefill at chunk 512, offset 1024 / 4096 / 8192 | 77.3 / 76.2 / 75.5 tok/s | — |
| stock head (norm + lm_head) 1 / 64 / 256 rows | 3.7 / 41.7 / 164.9 ms | 4 / 42 / 165 ms |

oMLX 0.8.8 (`2027-01-02-xinfer-omlx-prompt-probe.sh`, `…-runs/omlx-prompt/`): one cold 1278-token
prompt → `prompt_eval_duration` 15.43 s = **82.85 tok/s (12.07 ms/row)**, TTFT 15.6 s, cached 0.
Three *unique* concurrent cold 1278-token prompts → prompt eval 25.0 / 40.75 / 47.34 s = 51.1 /
31.4 / 27.0 tok/s each (aggregate ~34 tok/s, 29 ms/row) — concurrent cold prefill in oMLX is
**slower per row than xinfer's mixed ticks** (13 ms/row aggregate).

## 4. Changes

- **Head trim** (`generation.xsh`): every caller samples only the last position of a chunk, so
  `forward_core` slices the last hidden row before the final norm and lm_head, and `forward_lanes`
  gathers each lane's last row with `tensor.take` before them; the `[N, vocab]` logits, scale,
  tanh softcap and their transient buffers no longer exist for the other N−nb rows. At 256 rows
  this removes the 165 ms lm_head and 60 ms softcap plus ~100 MB per `[N, vocab]` tensor; the
  4-lane instrumented tick dropped from 3374 ms (LABS-20) to 3257–3292 ms.
- **Per-parent hot tails** (`prefix_cache.xsh`): the hot layer kept one global partial-block tail
  record, so with four concurrent sessions the latest commit clobbered the others and continuation
  submits re-prefilled up to ~500 tail rows (probe: a 1334-token continuation matched 1145 instead
  of ~1210; a 2213-token one matched 1131 instead of ~1240). Tails are now a list (cap 8, LRU by
  recency within the budget), looked up by (device, parent chain) and content: `tail_match`
  scans all resident tails and returns the best `(common, tail)`; `restore` takes the chosen tail.
  Stage5 gains `5/synthetic/hot-tail` (`hotcache-tails`) and `5/metal/hot-tail` checks: two live
  slots commit different tails (t1: 2 blocks + 4 rows; q3: 3 blocks + 3 rows), both stay resident
  (`tails == 2`) and each repeat matches to one token before its prompt end.

## 5. Instrumented 4-slot probe (`2027-01-02-xinfer-wlprobe.sh`, wall 150 s, N=4, 28 GiB guard)

`…-runs/wlprobe/` (head trim only, `7e62fcaa` + `b58903b6`, wall 170.8 s incl. aborts) and
`…-runs/wlprobe2/` (head trim + per-parent tails, 173 s incl. aborts):

| metric | wlprobe (head trim) | wlprobe2 (+ tails) |
|---|---|---|
| ticks / tick time of wall | 382 / 161.7 s (94.7%) | 382 / 161.5 s (93.6%) |
| rows (prefill / decode) | 9118 (8041 / 1077), 53.4 rows/s | 8975 (7915 / 1060), 52.0 rows/s |
| tiles, mean ms/tile | 565, 285 | 563, 284 |
| decode-only ticks (<=4 rows) | 306 × 161 ms = 49.3 s (29%) | 308 × 165 ms = 50.7 s (29%) |
| 1 prefill lane + 3 decode | 56 × 929 ms = 55.2 s (32%) | 54 × 934 ms = 53.6 s (31%) |
| 4 prefill lanes (256 rows) | 17 × 3261 ms = 57.2 s (33%) | 17 × 3266 ms = 57.3 s (33%) |
| submits, matched / prompt | 9, 121 ms mean; 6843 / 16318 (42%) | 9, 134 ms mean; 6841 / 16312 (42%) |
| accept per tick | 8 ms mean | 9 ms mean |
| hub steps (tick + framing) | 406 ms mean vs tick ~398 ms | 378 ms mean vs tick ~355 ms |

The server is essentially never idle (93–95% of wall in ticks); decode-only ticks are the
bandwidth-bound floor (1 tile, 161–165 ms for 3 lanes); 4-lane prefill ticks are 12.75 ms/row
(8 tiles). **The per-parent tail fix changed no matched counts in this window** (6841 vs 6843 of
~16.3K prompt tokens; the same request-level values: matched 1145 of 1334, 1131 of 1296, 1131 of
2211, 1161 of 2311, 2273 of 4683): each session's continuation follows its own commit closely, so
the single global tail was usually intact; the change is a robustness fix (concurrent commits
between a turn end and its next submit could clobber it) backed by the stage5 gate.
First-turn TTFT 59.8 s for four concurrent ~1.1K prompts (each lane 18 ticks × 3.27 s).

## 6. Matched pair `conc6` (28 GiB guard, N=4, 10 tasks, 1200 s budget)

m1-max 16:04:24–16:44:18Z, serialized xinfer arm then oMLX 0.8.8 arm, 1-min load 4.8–8.1 (quiet),
hot 4096 block 512 4 slots for xinfer; `XINFER_GUARD_MB=28672`; build `7e62fcaa` + head trim +
per-parent tails (pre-rebase kit, measured before the XSH release-088cdca9 rebase; the same
sources re-gated on release-088cdca9 after the rebase, see Gates). Raw outputs in
`…-runs/pair/` (`pair-xinfer`, `pair-omlx`, `queue.log`) and the summary in the JSON.

| metric | xinfer | oMLX 0.8.8 | ratio |
|---|---|---|---|
| accepted / hour (`grade.json`) | **5/10 = 15.02** | **8/10 = 24.41** | 61.5% |
| accepted ids | heads-write, layout-repair, visible-repair, layers-write, heads-repair | + unpack-write, unpack-repair, visible-write, layers-repair | |
| elapsed s | 1198.4 | 1179.6 | |
| requests (completed / failed) | 63 (62 / 1) | 84 (84 / 0) | |
| prompt / completion tokens | 216941 / 8649 | 326873 (cached 283091 = 86.6%) / 12364 | |
| aggregate decode tok/s | **7.54** (per-turn median 2.47) | **11.69** (per-turn median 4.46) | 64.5% |
| effective / wall tok/s | 7.22 | 10.48 | 68.9% |
| TTFT median s (first / continuation) | 23.9 (19.9 / 24.5) | 17.6 (13.8 / 19.4) | |
| peak RSS | **29696 MB (29.0 GiB) — over the 28 GiB guard; rss guard aborted the server on the last request** | 27648 MB (27.0 GiB) | |
| reliability events | max_turns_reached 1, missing_done_marker 3, request_error 1 | max_turns_reached 3 | |

Against LABS-20 `conc3` (pre-trim build, 32 GiB guard, same window-of-day load 4.1–7.3):
accepted/hour 14.73 → **15.02** (+2%), decode 7.09 → **7.54** (+6%), tokens 8196 → 8649 (+5.5%),
per-turn decode median 2.06 → **2.47** (+20%), TTFT median 24.5 → 23.9 s. Against `conc5`
(28 GiB, pre-trim): 11.94 → 15.02. oMLX in the same window: 24.41/h (conc3 26.02, conc5 21.27).
The 28 GiB cap did not hold this run: the peak was 29.0 GiB (as in conc3 on the 32 GiB guard) and
the guard aborted the server at the last request (1195.9 s), turning layout-write's last turn into
a connection error. The peak moves between 28.0 and 29.0 GiB with the longest context reached
(5.2K-token prompt this run); hot 4096 + weights 19.1 GiB leaves ~4 GiB for 4 slots at that
depth, so 28 GiB is marginal and 32 GiB is the safe cap for hot 4096.

## 7. What still separates xinfer from oMLX (and what does not)

- Per-row prefill and decode throughput are now at parity: xinfer's qmm floor is 12.45 ms/row,
  its full chunk forward after the head trim is ~12.5–12.9 ms/row (stock MLX 12.93–13.03, oMLX
  single-stream 12.07). Attention is ≤7% at 8K; elementwise ≤3%; graph build ≤2%. Larger batches,
  cross-lane SDPA batching, compile fusion or a different qmm mode cannot move these: cost is
  linear in 32-row tiles with no per-call overhead, and stock MLX uses the same qmm kernel at the
  same rate.
- oMLX's first-turn TTFT advantage in the workload (19–26 s vs 59.8 s for four ~1.1K cold prompts)
  is **prefix sharing across the four concurrent sessions**, not a faster kernel: with three
  *unique* cold prompts oMLX takes 25–47 s (31–51 tok/s each). The workload's first-turn prompts
  share ~196 (system + template) + ~730 (tool schema) ≈ 930 of ~1110 tokens
  (`2027-01-02-xinfer-prefix-common.py` with the HF chat template on the tasks file: 196–204
  shared of 338–372 tokens without the tool schema); oMLX commits
  prefix blocks during prompt eval and its later sessions hit them, while xinfer's lockstep
  prefill computes each lane's copy of the shared prefix. That is ~2790 rows ≈ 35 s of GPU once
  per run (≈3%) plus a ~40 s later start for sessions 2–4; recorded as LABS-21 (prefix-aware
  admission / mid-prefill block commit), not implemented here.
- Gates: sentry CPU on the rebuilt release-088cdca9 kit after the rebase — check.sh (manifest,
  2 boundary cases), stage1/2/3/4/5 (+ stage2 sealed), http_transport (23 scenarios, 23 exact
  checks), glimmer-bf16 (0 failures), template (42), tensor-sdpa (536 values, 0 failures),
  memory-guard, ceiling (21) all pass; m1-max Metal stage3/4/5 (`gpu`) pass on the new-pin kit
  (`…-runs/` logs under `.work/tmp/workload/np-stage*.log` and the session record). The matched
  pair and probes ran on the pre-rebase kit (`7e62fcaa` + the two commits); after rebasing onto
  `f589dfd3` the kit was rebuilt against release-088cdca9 and the sentry CPU gates plus m1-max
  Metal gates re-run green (the XSH release carries no change to the measured kernels).
- Outcome: the prefill chunk path is at the MLX qmm kernel floor and at parity with stock MLX
  (12.5 vs 12.9–13.0 ms/row) and with oMLX single-stream prompt eval (12.07 ms/row; +4%); the
  head trim recovers ~4–5% of a chunk forward and the per-parent tails are a robustness fix with
  no measured throughput change. The concurrent-workload gap that remains (15.02 vs 24.41
  accepted/hour, 7.54 vs 11.69 decode tok/s) is **not** the large-batch prefill kernel: it is
  oMLX's cold-start shared-prefix reuse (LABS-21, ~35 s per run), its higher cache hit rate per
  turn (86.6% cached vs xinfer's consistent ~85–90% of the reusable prefix with tails, ~42% in a
  cold 150 s window) and the 28 GiB cap aborting xinfer at the end. A custom Metal qmm kernel or
  cross-lane SDPA batching would target ≤7% of the forward time; larger chunks (128/256 rows per
  lane) do not improve ms/row (linear in tiles to 2048 rows) and only lengthen decode-tick
  stalls. Nothing further is pursued here.
