# XINF-7: xinfer optimization campaign — authorization, lanes, criteria (registered)

2027-01-01. The principal resumed xinfer work and authorized XINF-7, making xinfer the primary
engineering investment rather than restoring the old oMLX installation. This record restates the
campaign and registers the lane plan, criteria and targets before the first XINF-7 measurement;
later numbers append below it. XINF-0 through XINF-6 are closed
([XINF-6 record](2026-12-28-xinfer-windowed-guard.md)); the handoff is in
[LAB-2 / xinfer](../../../docs/research/LAB-2-xinfer.md#xinfer-handoff-2026-12-28).

## Where the campaign starts

- Hardware: sentry (M5 Max 40-core GPU, 48 GB, shared host) and m1-max (M1 Max, 64 GB). XINF-7 uses
  both: larger-memory models and 128K-context qualification on m1-max; builds, unit and
  differential tests, 16K MLX-reference comparisons, decode profiling and Marrow adaptation on
  sentry. Never two heavy GPU benchmarks at once on one host; check load and disk first.
- Delivered: xinfer owns model graph, tokenizer, chat template, generation, scheduler, cache
  policy, HTTP/1.1 and OpenAI-compatible streaming in XSH; MLX/MLX-C is only the native tensor
  substrate (not Python). Exact sliding-window logits against same-host MLX BF16 at 2K/8K/16K; a
  real FX turn succeeded in the release build; 16K real context qualified (16361 tokens).
- Open correctness gaps: real 128K context not qualified; the three Metal multi-turn/cache
  equivalence ledger obligations (`4/metal/multi-turn`, `5/metal/hot-equivalence`,
  `5/metal/ssd-equivalence`); throughput not qualified by repeated controlled comparisons; the
  native substrate still depends on MLX and a patched XSH build.
- Performance gap (2026-12-28, M1 Max, 16K, single run, shared host): prefill 63.6 against plain
  MLX BF16 75.2 tok/s (~15% under); decode 2.0 against 14.6 tok/s (7.3x slower). Decode is the
  main problem. Plain MLX BF16 reads ~329 GB/s at 19.7 decode tok/s over 16.71 GB of weights, so
  custom Metal kernels are lower priority initially; the XSH graph and its calls are the likely
  cause.

## Lanes (trimmed by owner steering, 2027-01-01 22:00Z)

The principal cut auxiliary local-inference breadth: focus on what works. Priority order:

1. **B — XINF-7 on the primary stack (xinfer + MLX): the core work, first and fully.** Hard
   gates: real 128K-context qualification on m1-max (ceiling enforced since `84de57fe`), and close
   `4/metal/multi-turn`, `5/metal/hot-equivalence`, `5/metal/ssd-equivalence`. Refresh the XSH pin
   (`xinfer/native/build.sh` pinned `ba7e3f2c`, 2026-12-25; refreshed to release
   `release-252324ac82cf`, 2027-01-01, which carries the native-compilation work: captured
   top-level vars, module handles, plain-return errors, recursive frames, duplex poll ~400x
   faster, BTreeMap) with `xsh.patch` re-applied. Profile and fix the decode bottleneck (2.0 vs
   plain MLX BF16 14.6 tok/s at 16K) — the XINF-7 named hypotheses stay (see [the
   proposal](2026-12-26-xinfer-xinf7-proposal.md)): per-op stream wrapper, XSH dispatch per tensor
   op, tensor handle allocation, explicit mask construction, graph fusion/compilation,
   unnecessary sync.
2. **A — minimal restore.** Restore the pinned Muse Glimmer 1.5 30B oQ4e baseline and oMLX 0.8.8
   (`5a4b2262`) on m1-max as the working local setup, rollback and control
   (`mlx-community/Muse-Glimmer-1.5-30B-oQ4e` @ `a1db109ecb5c61a0d95db69aa093311d5c7a0165`, 13
   files, 20,587,242,527 bytes, digest-verified by `xinfer/native/glimmer_pin_verify.py`). Only a
   quick look at whether upstream oMLX 0.8.10rc1 (`2ca3748d6fe5`) is a drop-in upgrade; no
   upstream archaeology.
3. **C — Marrow, bounded high-value substrate bet.** `SyedMuzamilM/marrow` @
   `a2be33a9ba9c6f0e6a55b8e0d5c65948646c4543` (MIT, Blood 0.0.30): `marrow_core` (typed tensor
   substrate), `marrow_quant` (F16/Q4/Q8), `marrow_graph` (operator fusion, liveness, static arena
   planning), `marrow_nn` (attention, normalization), `marrow_gpu` (Metal/AMX/CUDA/portable SIMD),
   `marrow_io` (checkpoint serialization). Adapt it through Transfusion (`laputa-systems/transfusion`
   main `89d07813`; blood corpus maps `MarrowMC/marrow` → `xvmm`, and `SyedMuzamilM/marrow` is the
   GPU/ML package) into a Marrow-derived tensor backend competing with MLX inside xinfer, behind
   the generic tensor/execution interface below xinfer. Bounded: start with the generic tensor
   interface plus one op path (matmul or attention), measure before committing to a full port.
   Do not build a second server around it; apply the Transfusion donor policy (GPL/unconfirmed
   study-only).
4. **D — PARKED (principal steering 2027-01-02 03:30Z): Glimmer 1.5 30B oQ4e only; no model
   experiments while the focus is xinfer reaching oMLX parity.** The earlier trimmed challenger
   Loyal Puli 1.5 30B (LoyalAI, ternary, 6.9 GB, derived from Glimmer, ~90% of parent average on
   7 evals, specialized kernels, nonstandard license) is parked with the rest of the model
   tournament; only Glimmer oQ4e weights stay staged on m1-max.
5. **E — trimmed to the controls needed to judge xinfer.** Plain MLX and refreshed oMLX as
   references, with xinfer + MLX as the candidate; matched workloads only.

**Parked as noted options (owner steering, 2027-01-01; not work):** Nemotron-Labs Cascade-3
30B-A3B (model breadth cut), Mistral 5 Nano (needs 64 GB at aggressive quant; breadth cut),
Sage-NCP-Preview-9B-Agent (scout; breadth cut), Glimmer INT4 QAT retest (incumbent oQ4e covers
the default; revisit only if oQ4e is challenged), llama.cpp / WarpGrid 1.0 / Oxil (runtime
breadth cut; controls are plain MLX and refreshed oMLX).

The end state named by the principal: Glimmer default; Puli as the bounded memory challenger;
engine eventually xinfer; substrate Marrow-derived; harness XFX (dogfood XFX for the local
provider once demonstrated instead of continuing the old FX integration); evaluation in lab.
(Cascade-3 as a coding challenger is parked with the trimmed model tournament.)

## Benchmark criteria (registered)

- **Intelligence:** independently accepted XSH tasks per hour — accepted work per machine-hour is
  the primary optimization target, not tokens/s.
- **Efficiency:** accepted tasks per kWh.
- **Decode tok/s** at 2K/8K/16K/32K/64K/128K context.
- **Prefill:** cold throughput and warm time-to-first-token.
- **Concurrency** 1/2/4.
- **Memory:** total physical footprint, wired GPU memory, swapouts.
- **Reliability:** multi-turn tools, cancellation, cache restore.
- **Numerical correctness:** logits, greedy trajectories, cache equivalence.
- **Engineering:** binary closure, dependencies, native LOC, build time.

Protocol: matched workloads and prompts, same host and host load recorded, at least two runs per
arm where time allows (single runs are labelled as such); no live provider calls; correctness
gates held before throughput claims.

## Performance targets

Primary milestone (principal steering 2027-01-01 23:25Z): **match the pinned oMLX 0.8.8 on every
measured front** on the admitted Glimmer 1.5 30B oQ4e profile. oMLX 0.8.8 is the external control
stack (pinned fork `5a4b2262`, rebuilt on sentry, later native Metal kernels); the oMLX reference
is measured same-host on sentry with the same harness workloads (short runs; full runs only for
the gate).

| Front | Measurement | xinfer (chunk 64/512) | plain MLX BF16 | oMLX 0.8.8 (reference) | Target |
|---|---|---|---|---|---|
| Prefill cold | tok/s at 2K/8K/16K/32K/64K/128K | M1 Max (lever 3, same-window load 3.0-4.6): 2K 62.7/76.3 (c64/c512), 16K 68.4 (c64), 32K 65.5 (c64), 128K 60.1 (c512; 2150 s, peak RSS 21.5 GB) | M1 Max same window: 2K 73.4/81.8, 16K 75.2, 32K 72.3 | M1 Max same window: 16K 76.4 suffix-prefill (14313 after 2048 cached) | >= oMLX |
| TTFT warm (prefix cache hit) | seconds to first streamed token | M1 Max **hot cache + block-512 default** HTTP, 2027-01-02 10:58-11:17Z, load 1.5-5.2 ([server-path evidence](2027-01-02-xinfer-server-path-m1max.md), build `ef34b3fc`): default (block 512, hot 4096) **2K 0.679 s** (warm2 0.689, cold 32.92), **16K 1.176 s** (warm2 1.033, cold 242.83); block 64 still selectable: 2K 1.038 (warm2 0.729), 16K 3.324 (warm2 3.313); hot off b64 1.303 / 2.525. 16K b64 submit breakdown: tokenize 342 ms, lookup 21, restore 217 (255 blocks), submit_restored 22 = 602 ms; block 512 trims 255→31 blocks. Pipelined device-step server tick (`26ef4a5f`, reverted `e8276ff2`): faster in-tick (2K 83→67 ms) but worse HTTP warm end-to-end (971→1426 ms) | — | M1 Max same window (11:17Z): **2K 0.399 s, 16K 0.552 s** client first-delta (server TTFT 0.21 / 0.32; 2259/2261, 16359/16361 cached); earlier window 0.751/0.896 and 0.421/0.643 | within 2x: 2K 1.70x; 16K 2.13x (1.15-1.47x vs earlier oMLX window) |
| Decode | tok/s at 2K/8K/16K/32K/64K/128K | M1 Max lever 3: pipelined probe 2K 66.8 ms / 16K 71.6 ms = 15.0 / 14.0 tok/s; harness `generation.resume` after real prefill 2K 67.5 ms = 14.82 tok/s (16K see threeway evidence); serial `real_speed` 12.58/11.57 (2K c64/c512), 11.88 (16K), 11.56 (32K), 8.23 (128K) | M1 Max same window: serial `real_speed` 15.25/14.04 (2K), 14.42 (16K), 13.43 (32K); pipelined probe 60.4-61.4 (2K) / 64.6-65.3 (16K) | M1 Max same window `generation_duration`: 2K 62.7 ms (15.96 tok/s), 16K 66.0 ms (15.15 tok/s); earlier 61.3/61.9 | >= oMLX (~94% 2K / ~92% 16K now) |
| Concurrency | decode/prefill at 1/2/4 slots | M1 Max **matched HTTP** (10:58-11:17Z, load 2.7-4.0, 2K prompt, 8 tokens/request): default 512 hot 4096 streaming first-delta TTFT 737 ms n=1, 897/1662 n=2, 1343-3606 n=4; non-streaming wall 1039/2012/3920 ms = **7.70/7.95/8.16 agg tok/s**; block 64 hot 7.47/7.75/7.73; 512 hot off 1.85/1.84/1.83 (re-prefills 511-token suffix). **66-67% of oMLX** (was 55-63%) | single stream | M1 Max same window HTTP (load 2.7-3.6): streaming first-delta 402 ms, 776/885, 1373-1817; non-streaming wall 692/1417/2625 ms = **11.57/11.29/12.19 agg tok/s** | matched | LABS-19: 4-lane greedy batched decode 181 ms/tick (batch-logits 195, 4 serial 314, 1 lane 77 at offset 1024); hot-cache commit on tool_calls gives matched 1131-1161 tokens on continuation submits (restore+submit ~20 ms). LABS-20: one forward_lanes per tick mixes prefill chunk rows + decode tokens (32-row qmm tiles; mixed tick 1 prefill+3 decode 944 ms vs 1063 serial; 4 prefills 3374 vs 3560); closed-slot KV caches released; block payloads disk-only (~2.3 GiB saved); 28 GiB cap holds, 24 GiB does not.
| Workload (LABS-17) | sustained N=4 multi-agent coding sessions, 10 tasks, 1200 s budget | M1 Max 2027-01-02 11:35-12:05Z, load 2.8-4.4, hot 4096 block 512 4 slots ([evidence](2027-01-02-xinfer-workload-m1max.md)): **1/10 accepted = 2.95 accepted/hour**; 24 turns, 3080 tokens, aggregate decode **2.65 tok/s**, TTFT median 97.9 s (first turn 64.9 s), peak 24.0 GiB (cap 24 GiB); run1 exposed a UTF-8 suffix-scan crash (fixed `bc690ab0`/`f36181d4`, stage3/4 fixtures) | — | M1 Max same window (run3 11:55-12:05Z, load 2.8-4.4): **3/10 accepted = 18.33/hour** (run1 19.08); 40 turns, 4739 tokens, aggregate decode **11.23 tok/s**, TTFT median 35.0 s, cached 79.7K tokens, peak 25.0 GiB (rss guard killed the server at the end; last 3 tasks fail) | gap = server concurrent path (per-lane chunked prefill, 4-lane decode_batch); next LABS-15 lever | **LABS-19 concurrent-path fixes** (2027-01-02 12:29-13:28Z matched queue, load1 2.3-6.3 noisy host, [evidence](2027-01-02-xinfer-concurrent-path-m1max.md)): 24 GiB cap pair xinfer **2/10 = 10.80/h** vs oMLX 1/10 = 6.81/h (both guard-killed at 25.0 GiB); 32 GiB cap-free pair xinfer **4/10 = 11.87/h** (58 turns, 8111 tokens, decode 6.74 tok/s, TTFT median 24.2 s, peak 29.0 GiB, 4 budget aborts) vs oMLX **8/10 = 25.95/h** (74 turns, 10357 tokens, decode 10.97, TTFT median 23.7 s, cached 223K, peak 26.0 GiB); 4x accepted/hour, 3x decode, TTFT 97.9→24.2 s vs baseline. Remaining gap: lockstep prefill/decode vs oMLX continuous batching (253 vs 177 combined tok/s). **LABS-20 continuous batching** (2027-01-02 13:49–15:28Z, matched pairs, load1 4.1–16.7 noisy host, [evidence](2027-01-02-xinfer-continuous-batching-m1max.md)): 32 GiB cap xinfer **5/10 = 14.73/h** (62 req, 8196 tok, decode 7.09, TTFT med 24.5 s, peak 29.0 GiB pre-trim) vs oMLX **8/10 = 26.02/h** (76 req, 11208 tok, decode 10.97, TTFT 19.4 s, peak 27.0 GiB); fresh+completion tok/s 44.0 vs 49.5. 28 GiB cap (trimmed): xinfer 4/10 = 11.94/h, peak 28.0 GiB at cap no kill vs oMLX 7/10 = 21.27/h, 27.0 GiB. 24 GiB cap: both guard-killed at 25.0 GiB. +24% accepted/hour vs LABS-19. **Prefill-path profile + head/tail fixes** (2027-01-02 15:35-16:44Z, m1-max, load 2.9-8.1, [evidence](2027-01-02-xinfer-prefill-path-m1max.md), commits `b58903b6`/`e4bd97ef`): chunk forward is qmm-bound at the MLX kernel floor (qmm_all 12.45 ms/row at 2048 rows, linear in 32-row tiles; attention 2.6% net at 1K / 6.7% at 8K at 64 rows; elementwise ~3%; XSH build 15-16 ms; stock MLX BF16 12.9-13.6 ms/row; oMLX single-stream prompt eval 82.85 tok/s = 12.07 ms/row, three unique concurrent cold prompts 31-51 tok/s each); head trim (lm_head + softcap on sampled rows only) takes a 256-row forward 3409 to ~3250 ms and the 4-lane tick 3374 to 3257-3292 ms; per-parent hot tails keep concurrent sessions' tails (stage5 concurrent-tails gate CPU+metal) with no measured matched-count change (6841 vs 6843 of 16.3K in the 150 s probe); instrumented probe: ticks 93.6-94.7% of wall, 52-53 rows/s, decode-only ticks 165 ms (bandwidth floor). Matched 28 GiB pair `conc6` (16:04-16:44Z, load 4.8-8.1): xinfer **5/10 = 15.02 accepted/hour** (63 req, 8649 tok, decode 7.54, per-turn decode median 2.47, TTFT med 23.9 s, peak 29.0 GiB -> guard aborted at the last request) vs oMLX **8/10 = 24.41/hour** (84 req, 12364 tok, cached 86.6%, decode 11.69, per-turn 4.46, TTFT 17.6 s, peak 27.0 GiB) = 61.5% accepted/hour; vs LABS-20 conc3 xinfer 14.73/h, decode 7.09, per-turn 2.06. Remaining gap is cold-start shared-prefix reuse (LABS-21) and cap headroom, not the prefill kernel. |
| Memory | total footprint, wired, swap | M1 Max 16K with hot cache on: `rss_guard` phys_footprint peak **20.0 GB** (20480 MB warm runs; 19.0 GB concurrency), cap 24.6 GB; lever 3 no-hot 19.5 GB (21.5 GB 128K; pass `cache_hot_mb <= 2048` or 0 above ~64K context) | M1 Max same window `mx` peak 17.7 GB | M1 Max same window footprint peak **21.0 GB** (22020096 KB) | <= oMLX |
| Reliability | multi-turn tools, cancellation, cache restore | M1 Max lever 3 + hot cache: stage3/4/5 GPU green (incl. `5/metal/hot-cache`, `5/metal/hot-tail`), sentry CPU gates green (stage5 `5/synthetic/hot-cache`, `5/synthetic/hot-tail`, http_transport 23 scenarios; protocol/tokenizer need pinned metadata); real_short not re-run in this window (unchanged decode path) | — | upstream Glimmer profile (pinned); not re-run here | equal or better |
| Numerical correctness | prompt/argmax/greedy tokens/probe logits | M1 Max 16K: exact probes, tokens match its own prior run; 15/32 of MLX BF16 tokens (near-tie, probes 0.000; cross-stack divergence on M1 Max emulated bf16) | reference | not compared here (no probes in HTTP path) | equal within `max(2e-2, 2e-2*abs)` |

Sentry (M5 Max) before the 2027-01-02 host policy — historical, predates the in-place KV buffers:
prefill 16K 444-457, 32K 376, 64K 297, 128K 438; decode 16K 17.2, 32K 14.1, 64K 14.1, 128K 7.05;
oMLX 0.8.8: 16K 503 suffix-prefill, decode 23.9 cold / 27.2 warm, 8K warm TTFT 0.32 s, 17 GB idle.

**XSH pin refresh (2027-01-02, sentry):** the native kit is now on XSH `release-088cdca9`
(from `252324ac`); every sentry CPU gate passes and `native-lex --hybrid glimmer.xsh` compiles
28 of 35 functions. The per-front rows above were measured on earlier builds/kits; the new
kit's m1-max prefill A/B (2K/16K, c64/c512) and 64-row chunk graph-build timing are pending
([evidence](2027-01-02-xinfer-xsh-pin-088cdca9.md)).

Intermediate checkpoint: at least 90% of same-host plain MLX throughput. Then beat oMLX in
accepted XSH tasks per hour or memory efficiency without correctness regressions. Long term: an
MLX-independent native substrate for macOS arm64 and Linux musl (Marrow-derived).

## Constraints carried over

- No live provider calls; weights and checkpoints download only explicitly with verified URL and
  digest, with size considered; no unlicensed weights.
- Transfusion donor policy applies (GPL or unconfirmed donors are study-only; unaudited crypto
  never in production).
- Keep the old oMLX configuration (0.8.8) as rollback; keep the pinned oMLX config in
  `omlx.lock`.
- Do not weaken correctness gates: the XINF-6 tolerances and gates stay as registered.
- Heavy work on m1-max as well as sentry per the 2027-01-01 host rule; coordinate shared hosts
  with `agent-admit`/`nice`.

## Lane records (append results below this line)

### 2027-01-01 — lane B: XSH pin refresh and the three Metal equivalence obligations (sentry, M5 Max)

- **XSH pin refresh.** `ba7e3f2c` (2026-12-25) -> `release-252324ac82cfd54fd9cb2679bb10d8d9f5088dab`
  (2027-01-01). The tarball digest is pinned in `xinfer/native/build.sh`; `xsh.patch` was rebased
  by a three-way merge of the old patch between the old and new XSH trees. The new tree adds
  `SharedMap`/`Map` host capabilities, `TypeTag::Tensor` in two matches, an `xsht` surface
  `Type::Tensor` arm, and `LoweredValue::DenseList`; the patch re-adds the tensor module,
  `RuntimeOp` variants, docs and signatures, lowered dispatch and host-capability arms on top,
  and `tensor.rs` `list()` now accepts `List`, `SharedList` and `DenseList`. Commit
  `07ab3b12` on lab master. `make xinfer-native-build` and `make xinfer-native-check` pass on
  sentry with the new pin: 65 passed checks; glimmer-bf16 0 failures; tensor-sdpa 536 values 0
  failures; memory-guard 0 failures (policy=9); ceiling 0 failures (21 checks); log
  `2027-01-01-xinfer-check-pin252324ac.log`.
- **`4/metal/multi-turn` delivered.** `stage4.sh gpu` runs the multi-turn identity after the
  native loop: turn 1 generates a reply on the GPU `mini-s` server; turn 2 sends the same
  conversation with the decoded reply as the assistant turn and a follow-up user message.
  Oracle: rebuilds the turn-2 prompt from the turn-1 text (prompt ids equal), rows equal the
  reference along the candidate's tokens within 2e-2 relative / 5e-2 absolute, greedy picks and
  the completion document validated. Output: `4/metal/native-loop passed`,
  `4/metal/multi-turn passed` (`2027-01-01-xinfer-stage4-metal.log`).
- **`5/metal/hot-equivalence` delivered.** `stage5.sh gpu` runs a first request (cold, commits to
  the hot pool), then a second request for the same prompt on the same store: matched 12 (block
  size 6), restored from the hot entries without a reopen (second-run stats hits 2, restored 2,
  misses 1, blocks 3); tokens equal the cold run and every step row equal within the Metal
  tolerance, document validated (`2027-01-01-xinfer-stage5-metal.log`).
- **`5/metal/ssd-equivalence` delivered.** A first request commits blocks to disk; the store
  reopens from the same root (reopen stats blocks 3, stored 0); the restored request (matched
  12, restored 2; hits 2, misses 0, stored 0, blocks 3) equals the warm first run: equal tokens
  and every step row equal within the Metal tolerance, document validated. Output:
  `5/metal/server-restart passed`, `5/metal/hot-equivalence passed`,
  `5/metal/ssd-equivalence passed` (`2027-01-01-xinfer-stage5-metal.log`).
- **Ledger/docs.** `xinfer/cases.txt` `6 pending` now carries only `context-beyond-16k`;
  `xinfer/gate.py` holds the new ledger hash; addenda in the XINF-4, XINF-5 and XINF-6 closing
  sets; roadmap and LAB-2 record the delivery.
- **Still open in lane B:** the real 128K-context run on m1-max (the m1-max checkpoint restore
  and native kit build were in progress on 2027-01-01) and the decode-bottleneck profile/fix.

### 2027-01-01 — lane B: reduced weight-free decode profile (sentry, M5 Max 40-core, shared host)

The full checkpoint was still downloading to m1-max, so the decode gap (2.0 vs 14.6 tok/s at
16K on M1 Max, 2026-12-28) was profiled with reduced, weight-free XSH scripts that build the same
op sequence and shapes as `generation.forward_cached` for one decode token at offset 16384 (4
sliding layers per full-attention layer, bf16 activations, q4 affine weights, synthetic tensors;
no checkpoint loaded): `xinfer/native/decode_profile.xsh`, `decode_breakdown.xsh`, `decode_qmm.xsh`.
These are synthetic single-host probes on a loaded shared host (load ~9–11), not controlled
benchmarks; they indicate where the time goes, not final numbers.

- **Whole token (8 layers, 2 full-attention at 16K):** graph build 4 ms (0.5 ms/layer,
  ~1500 µs/layer in the earlier 6-layer run), MLX eval 59 ms (7.4 ms/layer), total 63 ms;
  the 6-layer run was 55 ms (9 build + 46 eval). Extrapolated to 52 layers plus lm_head this is
  ~420–480 ms/token (2.1–2.4 tok/s), reproducing the measured real decode gap. XSH dispatch and
  graph construction are a small share (~6–16%); MLX eval dominates.
- **One-eval qmm at the decode shapes** (8 calls summed, one eval, warm, 4 trials):
  q/gate/o 4096×6656: 125–167 µs (92–123 GB/s of packed weights); k/v 256×6656: 83 µs
  (11.5 GB/s: ~80 µs fixed cost per call dominates); up 19968×6656: 333–583 µs (128–224 GB/s);
  down 6656×19968: 583 µs (128 GB/s); lm_head 202048×6656: 3.0 ms (252 GB/s). Per layer the
  eight qmms are ~1.5–2.4 ms (five of them are small and carry the ~80 µs fixed cost); the
  remaining ~2–5 ms/layer is attention (sdpa_windowed, transposes, concat, slice), the four
  centered norms (each bf16↔f32 casts around ~15 ops), and elementwise ops (~130 tensor ops per
  layer total).
- **Ablations (8 layers, single runs, load-noisy):** dropping attention saved ~11 ms (1.4
  ms/layer); dropping elementwise sigmoid/mul saved ~14 ms (1.75 ms/layer); dropping lm_head
  saved ~25 ms (the standalone lm_head probe is 3 ms, so this includes in-graph effects and
  noise); dropping the norms showed no saving in that run (noise). Per-op eval synchronisation
  costs ~250 µs each (`tensor.eval` calls `mlx_synchronize`), so any path that evals per op pays
  heavily; `forward_cached` evals once per token. Tiny-node chains (4000 adds) cost 1.75 µs/node.
- **Targets this points at (to verify on the real model once weights land):** reduce the op
  count per layer (the 4 centered norms alone are ~60 bf16↔f32 ops/layer and recast per op),
  fuse the small q/k/v/gate qmms or cut their fixed per-call cost, and check the in-graph
  behaviour of the 202k-row lm_head. Native compilation in the refreshed XSH pin (commit
  `07ab3b12`) applies to the XSH side of the same profile; the real A/B is the same-host decode
  measurement on m1-max against the 2026-12-28 16K arm (2.0 tok/s).

### 2027-01-01 — lane C (bounded): Marrow donor measured on M5 Max with Blood 0.0.30 (sentry)

The bounded lane C first step: can the Marrow donor (`SyedMuzamilM/marrow` @
`a2be33a9ba9c6f0e6a55b8e0d5c65948646c4543`, MIT) be built and how do its kernels measure on
this hardware? The Blood v0.0.30 release (2027-01-01, macOS arm64 tarball, SHA-256 verified)
builds marrow natively on sentry without changes: `blood build marrow.main -o target/marrow
--opt 3` → 636,099-byte binary; `./target/marrow info` reports Metal GPU (Apple M5 Max + MPS),
Accelerate AMX (CBLAS), pure Blood SIMD, peak RSS 14.41 MiB. `./target/marrow bench`
(small-model suite, synthetic data, no checkpoint):

- Dense FP32 GEMM: 256³ 554 GFLOP/s Metal resident (127 host-copy, 79.8 pure SIMD, 1576 AMX);
  512³ 1693 GFLOP/s Metal resident (713 host-copy, 74.9 SIMD, 1484 AMX); 1024³ 2833 GFLOP/s
  Metal resident (1935 host-copy, 2454 AMX).
- Quantization (512×512, pure Blood SIMD): Q8_0 matmul 0.16 ms (288 KiB, SQNR 45.4 dB);
  Q4_0 nibble matmul 0.86 ms (160 KiB, SQNR 20.3 dB). No quantized GPU kernels exist in
  `marrow_gpu/native/marrow_metal.m` (922 lines ObjC+MSL: tiled sgemm, bias_act, rmsnorm,
  flash_attn, adamw, lion; FP32 only).
- Footprint: peak RSS 60.78 MiB, Metal pool 23.2 MiB; the arena planner reports 95–97.5%
  inference activation-memory reduction on a 12-layer D=512 transformer (T=128..1024).

Reading against xinfer's actual decode bottleneck: the dominant decode op is the Q4 affine
`quantized_matmul` at ~128–224 GB/s (memory-bandwidth bound; see the decode profile above).
Marrow's GPU kernels are FP32 compute-bound GEMM/norm/attention; its Q4 matmul is CPU SIMD at
0.86 ms for 512² (~0.6 GFLOP/s, four orders below MLX's qmm bandwidth on the same shapes).
So a Marrow-derived backend cannot compete as a drop-in on the decode op without new
quantized Metal kernels, and the transferable design (fusion pass, liveness arena, persistent
buffer pool) would land as an XSH-level graph/arena layer over the generic tensor interface,
not a kernel swap. Bounded verdict: donor build measured; no full port started; the one
cheap, concrete follow-up if lane C is continued is a weight-free comparison of a
Marrow-style fused bf16 attention/rmsnorm kernel against the MLX ops the profile flags, with
the arena planner considered for chunked prefill activations.

### 2027-01-01 — lane A (minimal restore) and the real-model measurement host

- **Glimmer oQ4e restored on m1-max and verified:** 13 files, 20,587,242,527 bytes,
  revision `a1db109e` (`glimmer_pin_verify.py` rc=0). Keys in
  `~/repos/lab/.work/tmp/x6/model`. The native kit built on the refreshed XSH pin
  (`07ab3b12`) and `make xinfer-native-check` passed on m1-max (65 checks; glimmer-bf16,
  tensor-sdpa 536 values, memory-guard policy=9, ceiling 21 all zero failures).
- **oMLX 0.8.8 rebuilt from the pinned fork** (`laputa-systems/omlx` @ `5a4b2262`,
  `qwen4-integration`) on **sentry** with `bin/build-omlx`: 1.2 GiB venv at
  `~/.omlx/builds/5a4b2262` (symlink `~/.omlx/current`), attestation verified by
  `lab/omlx_build.py verify` (native custom kernels attention/lowbit/oqh/quant_matmul/
  sparse_index all available; macOS 27.3.1; metal 32023.922). On m1-max the same build fails
  because only CommandLineTools are installed (`xcrun metal` missing — no Xcode Metal
  toolchain); building oMLX there would need an Xcode install, which is an owner decision.
  `~/.omlx` was deleted 2026-12-23; the build is restored on sentry only, the model files and
  `model_settings.json` are not restored yet.
- **oMLX 0.8.10rc1 quick drop-in check (no archaeology):** upstream `jundot/omlx` v0.8.10rc1
  is commit `2ca3748d6fe5` (2027-01-01); the pinned fork is `5a4b2262` on `qwen4-integration`.
  It is not a drop-in: adopting it means rebuilding (`bin/build-omlx` against the new commit),
  regenerating `omlx.lock`, and re-running the fork's custom-kernel attestation; keep 0.8.8 as
  the frozen control and rollback.
- **Host contention on m1-max (2027-01-01 ~22:40–22:51 UTC):** the first same-host 16K xinfer
  arm on m1-max was SIGKILLed mid-prefill after ~11 min while m1-max ran at load 100–125 from
  other agents (Virtualization.framework VM 12 GB RSS at 394% CPU, FSEvents 11 GB, rustc
  builds). Every startup phase was ~3.5× slower than the 2026-12-28 run on the same host
  (tokenizer_ms 8415 vs 1664, load_ms 813 vs 191, first_forward_ms 14154 vs 3927) and the rss
  guard recorded no cap breach. The measurement is unusable for an A/B and no number is taken
  from it. The pinned checkpoint was then fetched directly to sentry (parallel range fetch from
  the same pinned revision, ~33–40 MB/s) so the 16K decode A/B and the 128K real-context arm
  run same-host on sentry (M5 Max, 48 GB) instead, which is also the XINF-7 milestone-1 host
  (≥90% of same-host plain MLX).

### 2027-01-01 — lane B: same-host 16K decode A/B on sentry (M5 Max, 48 GB) with the refreshed XSH pin

The first same-host A/B of XINF-7 ran on **sentry** (M5 Max 40-core GPU, 48 GB, load ~5,
memory 89% free) after the pinned Glimmer oQ4e was fetched there and verified against the pin
(13 files, 20,587,242,527 bytes, revision `a1db109e`). Same prompt (16361 tokens), chunk 64,
32 greedy decode tokens, same-host plain MLX BF16 (`mlx 0.32.5`, pinned oMLX vendor mlx-vlm)
as the reference. `glimmer_real_speed.py compare`:

| arm | prompt | argmax | greedy tokens | largest logit diff | prefill tok/s | decode tok/s | peak |
|---|---|---|---|---|---|---|---|
| xinfer (XSH `07ab3b12`, MLX-C substrate) | 16361 | 328 | 32 of 32 equal | 0.000 | 219.3 (74.6 s) | 3.3 (9.65 s) | 11548 MB RSS (cap 24576) |
| plain MLX BF16 (same host) | 16361 | 328 | — | — | 339.3 (48.2 s) | 22.5 (1.42 s) | 17.37 GB peak |

- **Correctness:** prompt identical, argmax identical, all 32 greedy tokens identical, largest
  probe-logit difference 0.000 (within the restored `max(2e-2, 2e-2*abs)` bound) — the refreshed
  XSH pin keeps the 16K trajectory exact against same-host MLX BF16.
- **Throughput vs XINF-7 milestone 1 (≥90% of same-host plain MLX):** prefill is 64.6% of MLX
  (219.3 vs 339.3 tok/s); decode is 14.7% of MLX (3.3 vs 22.5 tok/s), a 6.8× gap. The gap is
  the same shape as the 2026-12-28 M1 Max run (2.0 vs 14.6 tok/s, 7.3×): the XSH pin refresh
  did not close it. Startup: xinfer tokenizer 961 ms, load 91 ms, first forward 2337 ms; MLX
  load 1836 ms.
- **Reading with the reduced profile:** on this host the fixed per-call cost and the op count
  per layer dominate decode (the weight-streaming qmm path runs at ~128–224 GB/s already). The
  next levers are op-count reduction per layer (the four centered norms and their bf16↔f32
  casts, the small q/k/v/gate qmm calls, attention transposes/concat/slice) and the 202k-row
  lm_head; each is a candidate for a measured change with this same A/B as the gate.
- Logs: `2027-01-01-xinfer-speed-xinfer-16k-sentry.{jsonl,log}`,
  `2027-01-01-xinfer-speed-mlx-bf16-16k-sentry.{json,log}`.

### 2027-01-01 — interpreters in xinfer's path (owner steering: drop python3.11 where possible)

- **`python3.11` belongs to oMLX 0.8.8, not xinfer.** oMLX's own `pyproject.toml` at
  `5a4b2262` declares `requires-python = ">=3.11,<3.14"`, and the lab tooling hardcodes the
  interpreter for its venv: `setup.sh` (L38-42), `bin/build-omlx` (L19/47/142-143),
  `lab/omlx_build.py` (`SITE = lib/python3.11/site-packages`). That is the control/rollback
  stack only.
- **xinfer's own path calls no `python3.11`:** `Makefile` and the `xinfer/native/*.sh`
  scripts call `python3` (or the oracle venv). The Python code needs only the 3.11 language
  level (`enum.StrEnum` in `xinfer/gate.py` and the oracles; `match` statements) and runs on
  the Homebrew `python3` 3.15.3 (sentry) / 3.15.2 (m1-max). On sentry the login-shell
  `python3` is `/usr/bin/python3` 3.9.6, so `make xinfer-status` needs `/opt/homebrew/bin`
  first on `PATH`; m1-max's `python3` is already Homebrew.
- **The oracle venv is the external MLX reference arm:** `mlx 0.32.5`, `mlx-vlm@36494b42`,
  `mlx-lm@0d4d3d04`, `transformers 5.25.1`, `tokenizers 0.23.3`, plus the 7 vendored oMLX
  `mlx_vlm` files. It is used only by the reference runs (`real_speed.sh bf16`,
  `glimmer_real_reference.py`, the tokenizer/template vector oracles). It was rebuilt on
  sentry on Homebrew python3 3.15.3 and verified (mlx 0.32.5 GPU available, vendor hashes
  ok, tokenizer loads); `sh xinfer/native/oracle_venv.sh` reproduces it. m1-max's venv was
  already on Homebrew 3.15.2.
- **Planned small lane (after the 128K measurements):** move the small xinfer-native
  verifiers to XSH so `make xinfer-native-check` needs no Python beyond the differential
  oracles: `glimmer_pin_verify.py` (51 lines), `glimmer_metadata_fetch.py` (47),
  `ceiling_oracle.py` (51), `glimmer_bf16_oracle.py` (34), `memory_guard_oracle.py` (78),
  `tensor_sdpa_oracle.py` (178). The large oracles (stage1–5, tokenizer/template, http
  replay, real-prompt oracles) stay as the Python differential reference for now.


### 2027-01-01 — lane B: 128K real-context arm on sentry, memory incident, substrate and cache fixes

- **Incident (23:04Z).** The first 128K real-context arm (xinfer, chunk 512, sentry M5 Max
  48 GB) exhausted the host: `top` showed the xsh process at 55 GB memory, the compressor at
  22 GB, swap at 31.6/32 GB and 0.5 GB RAM unused while `ps -o rss` reported 80 MB, so the
  RSS-based guard never tripped. The run was killed by hand; the host recovered to 88% free.
  Not a `sdpa` problem: MLX `fast.scaled_dot_product_attention` causal at 128K and chunk
  512–2048 takes 4–17 MB extra.
- **Cause 1 — MLX free-buffer cache.** Chunked prefill concatenates each full-attention
  layer's KV cache with a slab of the chunk size, so the freed buffers no longer fit the next
  allocation and MLX's cache accumulates toward the device memory limit (48.96 GB on this
  host): Python reproduction of 13 layers × 60 chunks of 512 → cache 12 GB while active was
  440 MB; `mx.set_cache_limit(2 GiB)` holds it at 2.15 GB. Fix: `tensor.rs` `init_mlx` calls
  `mlx_set_cache_limit(2 GiB)`.
- **Cause 2 — XSH capability scope.** XSH releases capability handles (tensor handles
  included) at scope exit. `cache = out.cache` in a loop therefore kept every earlier chunk's
  KV arrays alive (`forward_cached` copies nothing back). Weight-free reproduction: 1000
  concat-and-eval steps reassigning one `var` in one scope → footprint 238 GB; the same loop
  in Python MLX stays at 2.2 GB. Fix: `generation.cache_close(cache)` closes a cache's KV
  tensors; called on the old cache at every replacement site (`server.xsh` prefill chunk and
  decode step, `real_speed.xsh`, `real_short.xsh`, `glimmer_real_probe.xsh`,
  `glimmer_real_chunk_probe.xsh`).
- **Guard.** `rss_guard.sh` now samples `footprint -p PID` `phys_footprint` (includes
  compressed pages) when available, falling back to `ps -o rss`; the 16K rerun measured
  18432 MB (cap 28672) where RSS under-reported 11.5 GB.
- **Reference arm.** `glimmer_real_speed.py` sets the same 2 GiB MLX cache limit in the MLX
  arm, so both arms keep the same live set and bound the allocator cache (the earlier
  unbounded-MLX 16K arm measured 339.3 prefill / 22.5 decode tok/s; the bounded arm 420.2 /
  21.1 — recorded as a host/cache-policy difference; matched pairs now both use 2 GiB).

**Updated 16K same-host A/B on sentry (chunk 64, 32 decode tokens, both arms 2 GiB cache):**

| arm | prompt | argmax | greedy tokens | largest diff | prefill tok/s | decode tok/s | peak footprint |
|---|---|---|---|---|---|---|---|
| xinfer `cache_close` fix | 16361 | 328 | 32/32 | 0.000 | 286.6 (57.08 s) | 8.02 (3.988 s) | 18.4 GB (guard; cap 28 GB) |
| plain MLX BF16 | 16361 | 328 | — | — | 420.2 (38.94 s) | 21.1 (1.51 s) | 19.5 GB (guard ps-rss) |

Before the `cache_close` fix the same xinfer arm measured 219.3 prefill / 3.3 decode tok/s
(64.6% / 14.7% of the then-measured MLX arm 339.3 / 22.5) with peak footprint 26–29 GB
(measured while testing the guard); after the fix it is 68.2% / 38.0% of the bounded MLX arm
(gap 6.8× → 2.6×) and correctness stayed exact (prompt, argmax, all 32 tokens, probe diffs
0.000). XINF-7 milestone 1 (≥90% of same-host plain MLX) is still open.

### 2027-01-01 — lane B: 128K real-context arm (xinfer) completes on sentry

`real_speed.sh xinfer` with `SPEED_ONLY=128k` (chunk 512, 32 greedy decode tokens, footprint guard
cap 32 GB) after the two cache fixes — question: does xinfer parse and decode a ~129K prompt up
to the admitted 131072 ceiling within memory?

- prompt 129161 tokens (below the 131072 ceiling), prompt digest `f4d5bc86…`, argmax 328, the
  same 32 greedy tokens as the 16K arm's start (328, 19669, 200023, 5859, 544, 341, 22383, 517 …)
  — matching the 16K run on the same host.
- prefill 320.56 s (402.9 tok/s, chunk 512), decode 32 tokens in 5.006 s (6.39 tok/s), peak
  footprint 22528 MB (cap 32768), tokenizer 1203 ms, load 141 ms, first forward 1222 ms.
- Evidence: `2027-01-01-xinfer-speed-xinfer-128k-sentry.{jsonl,log}`.
- Not yet qualified against the MLX BF16 128K reference (same-host; being measured once as the
  correctness scalar). `6/pending/context-beyond-16k` stays open until that comparison matches
  within `max(2e-2, 2e-2*abs)`.

### 2027-01-01 — lane B: 128K real-context qualification passes (sentry, same-host MLX BF16)

`glimmer_real_speed.py compare` on the 128K case (prompt 129161 tokens, chunk 512, 32 greedy
decode tokens, both arms 2 GiB MLX cache limit):

| arm | prompt | argmax | greedy tokens | largest logit diff | prefill tok/s | decode tok/s | peak footprint |
|---|---|---|---|---|---|---|---|
| xinfer (chunk 512) | 9181 tokens equal | 328 | 32 of 32 | 0.000 | 402.9 (320.56 s) | 6.39 (5.006 s) | 22528 MB (cap 32768) |
| plain MLX BF16 (chunk 512) | ref | 328 | — | — | 449.3 (287.5 s) | 19.7 (1.63 s) | 21504 MB (guard ps-rss) |

- **Criterion met:** prompt identical, argmax identical, all 32 greedy tokens identical, largest
  probe-logit difference 0.000 within `max(2e-2, 2e-2*abs)` at 129161 tokens — real context is
  qualified beyond 16K up to 129161 (of the 131072 ceiling, which stays enforced and unit-tested).
- **Throughput at 128K:** prefill 89.7% of MLX (402.9 vs 449.3 tok/s) — up from 68% at 16K
  because chunk 512 amortizes; decode 32.5% of MLX (6.39 vs 19.7 tok/s).
- **Ledger:** `xinfer/cases.txt` `6 pending context-beyond-16k` is retired; `6 release` gains
  `context-128k-real`; gate.py hash `b9fbfeb9…`. Evidence:
  `2027-01-01-xinfer-speed-xinfer-128k-sentry.{jsonl,log}`,
  `2027-01-01-xinfer-speed-mlx-bf16-128k-sentry.{json,log}`.
- **Against the oMLX-parity milestone:** MLX numbers are the intermediate checkpoint (prefill
  passes ≥90% at 128K, fails at 16K chunk 64; decode 32–38% everywhere measured). oMLX 0.8.8
  reference numbers on sentry are next.



### 2027-01-01 — oMLX 0.8.8 reference measured on sentry (short runs: 2K and 16K, 16 tokens)

oMLX 0.8.8 (pinned fork `5a4b2262`, rebuilt on sentry, attested) served the pinned Glimmer oQ4e
on `127.0.0.1:8010` with the Fleet profile (4 slots, 4 GB hot cache, 32 GB SSD cache, memory
guard 48 GB); `xinfer/native/omlx_speed.py` sent the same prompts as `glimmer_real_speed.py`
through the streaming HTTP API, cold then warm (16 completion tokens each). Server-reported
timings (`prompt_eval_duration`, `generation_tokens_per_second`, `cached_tokens`):

| case | cached | prompt eval | prefill tok/s | generation tok/s | total |
|---|---|---|---|---|---|
| 2K cold (first request, kernel warm-up) | 0 | 7.71 s | 293 | 14.95 | 8.78 s |
| 2K warm | 2259 | 0.25 s (TTFT 0.37 s) | — | 28.83 | 0.80 s |
| 16K cold (2048 prefix cached) | 2048 | 28.46 s (TTFT 28.62 s) | 502.96 (14313 suffix) | 23.93 | 29.13 s |
| 16K warm | 16359 | 1.14 s (TTFT 1.31 s) | — | 27.18 | 1.73 s |

Server footprint 17 GB idle after the 16K warm request (engine loaded 15.93 GB). Notes: the
16K "cold" request reused 2048 tokens of the 2K prompt prefix from oMLX's own paged cache, so
its 502.96 tok/s is over the 14313-token suffix; the 2K cold number includes the first-use
kernel warm-up; oMLX reports its own `generation_tokens_per_second` (16 tokens / generation
duration) — short-run, not steady-state. Gap vs xinfer on the same host: prefill ~1.75× (503 vs
287 tok/s at 16K), decode ~3× (24–27 vs 8.0 tok/s at 16K), memory similar (17 vs 18.4 GB).
The server was stopped after the run to free the GPU. Evidence:
`2027-01-01-xinfer-speed-omlx-0.8.8-2k-16k-sentry.{json,log}`; launcher
`.work/tmp/xinf7/omlx_serve.sh`, harness `xinfer/native/omlx_speed.py`.

### 2027-01-01 — lane B: op-count experiment — MLX fast.rms_norm (rejected for exactness on centered norms)

Question: can the centered-norm rms f32 chain (10 nodes: mul, sum, scale, from_f32, broadcast,
add, rsqrt, reshape, broadcast, mul) and the qk-norm chain (12 nodes) be collapsed with one
`tensor.rms_norm` op over MLX `fast.rms_norm`, keeping the donor-exact numerics? A generic
`tensor.rms_norm(input, eps)` op was added to the tensor layer (mlx-c `mlx_fast_rms_norm`,
weightless) and probed on bf16/f32 tensors.

- **Probe equality (sentry, rms_test.xsh, 16384 values):**
  - bf16 qk norm: previous f32-manual-then-cast vs `fast.rms_norm(bf16)` → max abs 0.0, 0 unequal
    (also at 50× magnitude) — bit-exact.
  - centered norm rms in f32: manual chain vs `fast.rms_norm(f32)` → 0 unequal on small values
    but **634/16384 unequal, max abs 2.38e-7** on large-magnitude activations (1–2 ulp reduction
    order difference).
- **Variant A (fast f32 centered rms + fast bf16 qk norm), 16K chunk-64 arm:** prefill 403.5
  tok/s (40.55 s, was 286.6 / 57.08 s → **+41%**), decode 8.26 tok/s (3.874 s, was 8.02), but
  against the MLX BF16 reference largest probe-logit difference **0.875** (bound 0.02) and only
  4/32 greedy tokens equal — **rejected: the 1–2 ulp f32 difference amplifies through 52 layers**.
- **Variant B (fast bf16 qk norm only, centered norms manual), 16K arm:** exact again (32/32
  tokens, max diff 0.000), prefill 285.4 tok/s (57.32 s, same as baseline), decode 6.6 tok/s
  (4.842 s) — no prefill gain and decode slower within host noise (sentry load 8–12 from other
  agents during the run). Not adopted.
- **Outcome:** `tensor.rms_norm` and the glimmer fast path were reverted; baseline `161d3bc6`
  stands. The lever is real (prefill +41%) but needs a fused centered-RMSNorm whose f32
  reduction order matches the manual formula bit for bit (custom kernel, or precomputing small
  tensors only saves ~3 nodes of 16). Evidence:
  `2027-01-01-xinfer-speed-xinfer-16k-fastrms-rejected.jsonl` (A),
  `2027-01-01-xinfer-speed-xinfer-16k-qknorm-fast-sentry.jsonl` (B).

### 2027-01-01/02 — lane B: compiled centered RMSNorm lands (prefill 286.6 -> 456.9 tok/s at 16K, exact)

Following the rejected fast.rms_norm experiment, the centered norm now runs as one MLX-compiled
function (`tensor.centered_rms_norm(input, weight, ones, eps)` in `tensor.rs`: a C closure over
the exact manual f32 op sequence — astype, mul, sum_axis, mul by 1/N, add eps, rsqrt, reshape,
mul, weight astype + ones, mul, astype — wrapped in `mlx_compile`, so MLX fuses the elementwise
tail as the donor's `@mx.compile` `_centered_rms_norm` does). On CPU the same chain runs
directly without compile (MLX's CPU compile shells out to g++ at runtime, which the sandboxed
gates forbid; the XSH gate `glimmer-bf16` runs on CPU).

- **Exactness (`cn_probe.xsh`, 16384 values, small and 50× magnitude bf16):** compiled output vs
  the manual XSH chain → max abs 0.0, 0 unequal. Gates: glimmer-bf16 0 failures (CPU),
  tensor-sdpa 536 values 0 failures, memory-guard, ceiling 21 checks, template 42, protocol 13,
  `stage4.sh gpu` (native-loop + multi-turn), `stage5.sh gpu` (server-restart + hot/ssd
  equivalence) all pass.
- **16K chunk-64 arm (sentry, 32 greedy tokens), before → after:** prefill 286.6 → **456.9
  tok/s** (35.81 s; +59%), decode 8.02 → **10.0 tok/s** (3.200 s; +25%), footprint 18.4 GB;
  prompt/argmax/32 tokens equal, largest probe-logit difference 0.000.
- **Against the references on the same host:** prefill 456.9 vs plain MLX BF16 420.2 (108.7%)
  and vs oMLX 0.8.8 502.96 (90.8%); decode 10.0 vs MLX 21.1 (47%) and oMLX 23.9–27.2 (37–42%).
  First front where xinfer now beats plain MLX; oMLX parity still open (decode, warm TTFT,
  concurrency, 128K re-measure).
- **Wiring:** `tensor.centered_rms_norm` RuntimeOp in `xsh.patch` (registry, signature, docs,
  lowered dispatch) + `tensor.rs`; `glimmer.centered_norm` calls the op. `XINFER_TENSOR_DEBUG=1`
  prints MLX's error text (the handler previously discarded it). Evidence:
  `2027-01-01-xinfer-speed-xinfer-16k-compiledcn-sentry.{jsonl,log}`,
  `2027-01-01-xinfer-compiledcn-probe.xsh`; `xsh.patch` regenerated from the built tree
  (verified apply on a pristine release-252324ac copy).

### 2027-01-02 — lane B: fast bf16 qk norm re-attempted on top of the compiled centered norm (no gain, reverted)

Question: with the compiled centered norm in place (prefill 456.9 / decode 10.0 at 16K), does
replacing the two bf16 q/k `rms_core` chains (12 ops each) with one `tensor.rms_norm`
(MLX fast RMSNorm, probed bit-exact on bf16) add anything? Two 16K chunk-64 runs:
- 456.9 / 10.0 tok/s (baseline with the compiled centered norm alone, run at load ~8);
- 344.7 / 8.0 then 383.3 / 9.7 tok/s with fast qk norm (load 21 then 6.8–11; tokenizer_ms
  1376/1064 vs 953, first_forward_ms 4487/1910 vs 1969 — the second run is host-comparable).
No gain at comparable load and a possible small regression; the op and the `rms_core` change
were reverted (tensor layer back to `5fa2d339`). The qk norm is small ([1,32,128] per decode
token; prefill chunks of 64 rows) — its 22 nodes/layer are not where the remaining decode gap
is. Evidence: `2027-01-01-xinfer-speed-xinfer-16k-fastqk-rejected.jsonl`.

### 2027-01-02 — oMLX 0.8.8 reference at 8K (short run, cold + warm, 16 tokens)

oMLX 0.8.8 restarted on sentry (same pinned Glimmer oQ4e, port 8010, server stopped after):
8K prompt 8261 tokens. The "cold" request restored 8192 tokens from the server's persisted SSD
prefix cache (the 8K prompt shares its prefix with the earlier 2K/16K prompts), so its TTFT
5225 ms covers a 69-token suffix plus block restore — not a prefill rate (server-reported
prompt_tokens_per_second 61.8 over 69 tokens); decode 15.2 tok/s. Warm request: 8259 cached,
TTFT 320 ms, total 776 ms, decode 28.14 tok/s. Server footprint 17 GB. Evidence:
`2027-01-01-xinfer-speed-omlx-0.8.8-8k-sentry.{json,log}`. A clean oMLX 8K cold-prefill
number needs a prefix-disjoint prompt; not run (efficiency rule).

### 2027-01-02 — lane B: 2K front, and host-side argmax found to cost ~4 ms/token (iterator form)

- **2K arm on sentry (same prompts, chunks 64 and 512, 32 greedy tokens):**

| case | xinfer prefill / decode | MLX BF16 prefill / decode | tokens |
|---|---|---|---|
| 2k/64 | 320.8 / 9.62 tok/s (7.05 s / 3.33 s) | 624.2 / 17.5 | 32/32 equal, diff 0.000 |
| 2k/512 | 650.3 / 8.86 tok/s (3.48 s / 3.61 s) | 630.2 / 24.2 | 26/32 equal, last-row probes 0.000 (near-tie divergence after 26 tokens) |

  xinfer peak 20480 MB (cap 28672). Decode is flat across 2K and 16K (~9–10 tok/s) — weight-streaming
  bound, not context bound; prefill at chunk 512 matches MLX. Evidence:
  `2027-01-02-xinfer-speed-{xinfer,mlx-bf16}-2k-sentry.*`.
- **Host argmax cost (`row_bench.xsh`, 202048-logit row):** `tensor.read_f32` 1 ms; XSH argmax loop
  with `row.get(i)` 37–41 ms; with `for value in row` (iterator) 12–13 ms; `tensor.argmax` on the
  GPU returns u32 `[27]` directly. `generation.argmax_index` and `real_speed.xsh argmax_of` were
  rewritten to the iterator form (same tie rule: strict `>` keeps the lowest index; identical
  results on the probe). 16K arm after: prefill 444.0 tok/s, decode 10.48 tok/s (3.054 s; was
  3.200 s) — 32/32 tokens exact, diff 0.000. The gain is smaller than the micro-bench suggested
  (~5 ms/token rather than 25), so the forward pass itself is ~80–85 ms/token; the remaining gap
  to MLX BF16 (~47 ms/token) is inside `forward_cached`. Evidence:
  `2027-01-02-xinfer-row-bench.xsh`, `2027-01-02-xinfer-speed-xinfer-16k-iterargmax-sentry.jsonl`.



### 2027-01-02 — lane B: greedy argmax computed in the graph (16K decode 10.5 -> 15.1 tok/s)

- The host argmax (even the iterator form) still copied the 202048-logit row to the host every
  token. `forward_cached` now computes `tensor.argmax(logits, -1)` on the device after the f32
  cast (`Chunk.argmax`, `Lane.argmax`, `Generation.greedy`); greedy sampling (temperature 0, no
  grammar mask in the server path) uses it directly (`generation.sample_greedy`), and the logits
  row is unchanged. `real_speed.xsh` picks from `Chunk.argmax` instead of `argmax_of(row)`.
- **16K arm (sentry, chunk 64, 32 greedy tokens):** prefill 454.2 tok/s (36.02 s), decode 15.12
  tok/s (2.117 s; was 3.054 s with iterator argmax, 3.20–3.99 s before), 32/32 tokens exact,
  largest logit difference 0.000, peak RSS 18432 MB. Against same-host plain MLX BF16 (420.2 /
  21.1) xinfer is now 108% prefill, 72% decode. Evidence:
  `2027-01-02-xinfer-speed-xinfer-16k-gpuargmax-sentry.{jsonl,log}`.
- Gates on this change: glimmer-bf16, tensor-sdpa, memory-guard, ceiling, template/protocol
  vectors, stage4 (native-loop, multi-turn) and stage5 (server-restart, hot/ssd equivalence) all
  pass. Remaining decode gap to oMLX (23.9 cold / 27.2 warm) is inside `forward_cached`.


### 2027-01-02 — lane B: compiled q/k RMSNorm tensors; decode split from the real model (16K decode 15.1 -> 17.2 tok/s)

- **Where the decode token goes (real model, `decprof.xsh` a copy of `generation.xsh` with timers
  around the graph build and the single eval, prefix 16384, chunk 512, 4 decode steps):**
  build ~16–20 ms, eval ~42–47 ms, read ~1 ms. Same at prefix 2048: build ~10–11 ms, eval
  ~39–40 ms. So the host-side XSH graph construction is ~20–25% of a decode token (more at longer
  context in two of three runs) and MLX's GPU eval is the rest.
- **Micro-costs of the XSH tensor layer (`2027-01-02-xinfer-micro-ops.xsh`, 2000/500 iterations,
  build only):** plain tensor op 1.5 µs, MLX-compiled op apply 4 µs (rms_norm) / 6 µs (centered
  rms norm), XSH proc call 0.5 µs, single-entry map get 1.5 µs. The 52 layers issue ~35 tensor
  ops, ~40 proc calls and ~24 string-keyed weight lookups each (~200 µs/layer at 2K observed).
- **Compiled q/k norm.** `tensor.rms_norm(input, eps)` runs the same f32 op sequence as the
  previous XSH manual chain inside one `mlx_compile` closure (CPU direct). `glimmer.rms_core`
  now calls it; the op is added to the XSH patch (`xsh.patch`, regenerated unified-0 against the
  pinned tarball). Bitwise equal to the manual chain on every probe shape/dtype (`bf16`
  [1,32,128], [64,32,128], [1,8,128], [1,4096]; `f32` [64,32,128]: max_abs 0.0, 0 unequal;
  `2027-01-02-xinfer-rms-compiled-probe.xsh`).
- **16K arm (sentry, chunk 64, 32 greedy tokens, same prompts as the MLX reference):** prefill
  355.5 tok/s (host-load noisy; 454.2 in the previous arm), decode 17.2 tok/s (1.865 s; 15.1
  before, 10.5 before in-graph argmax), 32/32 tokens exact, largest logit difference 0.000,
  peak RSS 19456 MB. Same-host plain MLX BF16 reference: 420.2 prefill / 21.1 decode. Gates:
  glimmer-bf16, tensor-sdpa, memory-guard, ceiling, template/protocol vectors, stage4 and stage5
  all pass. Evidence:
  `2027-01-02-xinfer-speed-xinfer-16k-rmscompiled-sentry.{jsonl,log}`,
  `2027-01-02-xinfer-micro-ops.xsh`.


### 2027-01-02 — lane B: 32K arm (exact) and the prefix-cache serving path's capture cost

- **32K arm (sentry, chunk 64, 32 greedy tokens):** prompt 32861 tokens. xinfer prefill 376.1 tok/s
  (87.37 s), decode 14.06 tok/s (2.276 s), peak RSS 19456 MB; 32/32 tokens exact, largest logit
  difference 0.000 against same-host plain MLX BF16 (485.6 tok/s prefill / 19.9 tok/s decode,
  peak 19456 MB). Decode is now 14.1 tok/s at 32K vs 17.2 at 16K: the sliding window is 2048 so
  attention cost no longer grows, but the full-attention layers' KV concat/slice and sdpa over
  32K keys grow; prefill is host-load noisy (376 vs 444-457 at 16K). Evidence:
  `2027-01-02-xinfer-speed-{xinfer,mlx-bf16}-32k-sentry.*`; `glimmer_real_speed.py` gained 32k
  (2180 filler repeats) and 64k (4365) cases with chunk 64.
- **Warm 2K through `prefix_cache` session (`warm_probe.xsh`, in-process, real model, block 512,
  chunk 64, 8 tokens):** cold request commits 4 blocks of 512; warm request matches 2048 of 2261
  tokens, restores them, prefills the remaining 213 (4 chunks), first token at 0.90 s (0.37 s in
  a second run's b-file: first prefill chunk 369 ms, then 158/157/124 ms, first decode tick 93 ms,
  decode 92-100 ms/token), warm tokens equal cold tokens. `tokens_equal true`.
- **Capture cost (found by per-tick timing):** in the cold run the ticks that land on a block
  boundary take 3.7 s (offset 512), 6.6 s (1024), 10.0 s (1536) — the rest of a 64-token chunk
  takes 130-180 ms. `prefix_cache.capture` reads the sliding layers' whole window through
  `tensor_le_bytes`, which sliced 64 positions at a time, cast bf16 to f32, copied 32-bit floats
  into XSH lists and re-packed them (`bytes.pack_float` per value). On the real model this costs
  many seconds per block boundary and would dominate any long prompt with the cache enabled.
  Fix: `tensor.to_le_bytes(input)` host op reads the evaluated array's raw element bytes in one
  call (f32/u32/bf16, logical row-major order over the live strides), `prefix_cache.tensor_le_bytes`
  slices once and calls it; block format unchanged (f32 payload), dead chunking helpers removed.
  Probe `2027-01-02-xinfer-tole-probe.xsh`: f32 bytes equal the old per-float packing, bf16
  round trip exact, transposed (strided) order equal.
- **Warm 2K after the fix:** cold first token 5.78 s (was 42.4-44.7 s), cold total 6.96 s (was
  47.8-50.4 s); boundary capture ticks 174/201/234/267 ms at offsets 512/1024/1536/2048 (was
  3.1-3.7 s / 6.1-6.6 s / ~10 s), commit tick at close 651 ms (was ~5 s). Warm request (2048 of
  2261 matched, 213 prefilled in 4 chunks of 64) first token 0.96 s: four prefill ticks
  199/167/178/222 ms, first decode tick 184 ms; decode ticks 116-184 ms; tokens equal cold.
  Gates: glimmer-bf16, tensor-sdpa, memory-guard, ceiling, template/protocol vectors, stage5
  (server-restart, hot-equivalence, ssd-equivalence) all pass. Evidence:
  `2027-01-02-xinfer-warm-probe.xsh`, `2027-01-02-xinfer-warm2k-sentry.log` (after),
  `2027-01-02-xinfer-warm2k-before-sentry.log` (before).


### 2027-01-02 — lane B: 64K arm (exact) on a loaded host

- **64K arm (sentry, chunk 64, 32 greedy tokens, host load 21-26 from other agents' builds
  throughout):** prompt 65636 tokens. xinfer prefill 297.3 tok/s (220.8 s), decode 14.08 tok/s
  (2.273 s), peak RSS 20480 MB; 32/32 tokens exact, largest logit difference 0.000 against
  same-host plain MLX BF16 (379.9 tok/s prefill / 23.8 tok/s decode, peak 19456 MB). Decode is
  flat from 32K to 64K (14.06 -> 14.08 tok/s): the 13 full-attention layers' KV concat/slice and
  sdpa growth past 32K is not yet visible in the decode rate; the 16K -> 32K drop (17.2 -> 14.1)
  is where the context cost shows. Both arms ran under the same host load, so the prefill ratio
  is comparable even though the absolute rates are low. Evidence:
  `2027-01-02-xinfer-speed-{xinfer,mlx-bf16}-64k-sentry.*`.


### 2027-01-02 — lane B: concurrency 1/2/4 and the batched decode forward

- **Before (`decode_batch` looped over lanes calling `forward_cached` per lane):** a second or
  third lane re-read all weights, so aggregate decode throughput stayed at single-stream while
  per-request latency grew linearly. Probe (in-process server, 2K prompt, 8 tokens, no prefix
  cache, host load 20+): n=1 14.4 tok/s decode window; n=2 10.8; n=4 18.3 (~flat).
- **Batched `decode_batch`:** lanes stack on axis 0 for the input RMSNorm, q/k/v/gate
  projections, centered norms, o_proj, MLP, final norm and lm_head (each weight read serves the
  whole batch); RoPE, KV-cache update and attention stay per lane (own cache and position).
  `stage3.sh gpu` `3/metal/batched-equivalence` passes (per-lane tokens equal, logits within the
  existing tolerance vs sequential `forward_cached`); glimmer-bf16, tensor-sdpa, memory-guard,
  ceiling, template/protocol vectors, stage4 and stage5 pass.
- **After (2K prompt, 8 tokens):** n=1 prefill 6.3 s, decode 7 tokens in 555 ms = 12.6 tok/s;
  n=2 first token 9.85 s, aggregate decode 17.3 tok/s (810 ms for 14); n=4 first token 23.4 s,
  aggregate decode 31.0 tok/s (904 ms for 28). Aggregate decode scales ~2.5x at n=4 vs n=1;
  prefill is still per-request serial inside a tick (first token 3.7x at n=4).
- **oMLX 0.8.8 reference (sentry, warm prefix cache, 2K prompt, 8 tokens, streaming, warm-up
  request first):** n=1 TTFT 279 ms, wall 439 ms; n=2 TTFT 366-405 ms, wall 636 ms; n=4 TTFT
  945-1079 ms, wall 1359 ms → decode-window aggregate ≈ 43.6 / 60.5 / 99.9 tok/s. Streamed
  deltas arrive coalesced (2-4 per 8 tokens), so oMLX's decay window is approximate; TTFT
  scales ~3.9x at n=4 because its warm prefill of 8-21 tokens is batched per tick. xinfer at
  n=4 is 31 vs ~100 tok/s aggregate; its probe number has no prefix-cache restore (see the warm
  2K session: 0.80-0.96 s first token with 2048 of 2261 tokens restored).
  Evidence: `2027-01-02-xinfer-conc-probe.xsh`,
  `2027-01-02-xinfer-conc-{serial,batched}-sentry.log`,
  `2027-01-02-omlx-conc-2k-sentry.{json,log}`.


### 2027-01-02 — lane B: warm 16K through the prefix-cache session (first token 8.27 s)

- Warm 16K probe (in-process `prefix_cache` session, block 512, chunk 64, 8 tokens): cold first
  token 59.56 s (prefill 16.3K tokens), cold total 73.87 s — the last ~13 s is the commit of 32
  blocks (each block at 16K carries a 164 MB sliding-layer tail plus 13.6 MB of full-layer KV:
  5.7 GB on disk, 4.9 GB measured for the cache dir). Warm request matches 15872 of 16361 tokens
  (31 blocks), restores, prefills 489 tokens in 8 chunks; first token at 8.27 s (4.7 s + 2.0 s
  for the first two chunks — the restored tensors evaluate lazily on first use — then 0.19-0.45 s
  per chunk, decode ~0.10 s/token); warm tokens equal cold (`tokens_equal true`). oMLX 0.8.8 warm
  16K TTFT is 1.31 s (hot cache in RAM); xinfer's restore path reads 31 block files, keeps every
  block's payload bytes in the in-memory entry, concatenates them per layer and casts f32 -> bf16
  on the device. The payload format (f32 tail per block) is the next prefix-cache lever.
  Evidence: `2027-01-02-xinfer-warm16k-sentry.log`.


### 2027-01-02 — lane B: 128K re-measured on the new build (exact, decode 6.39 -> 7.05 tok/s)

- 128K arm (chunk 512, 32 greedy tokens, prompt 129161 tokens, host load 40+ for the first half of
  the run then ~15): xinfer prefill 438.0 tok/s (294.9 s), decode 7.05 tok/s (4.536 s), peak RSS
  21504 MB; 32/32 tokens exact, largest logit difference 0.000 against the same-host plain MLX
  BF16 reference (449.3 tok/s prefill / 19.7 decode, 21.5 GB) measured earlier on the same build
  of the harness. Versus the pre-optimization arm (402.9 / 6.39).
- Decode against context: xinfer 58 ms/token at 16K, 71 ms at 32K and 64K, 142 ms at 128K; MLX
  BF16 stays ~47-51 ms/token (21.1 -> 19.9 -> 23.8 -> 19.7 tok/s). The 128K token is dominated
  by the 13 full-attention layers: per step each concatenates its full KV cache (66 MB/layer),
  transposes to head-first layout, reshapes and runs sdpa over 129K keys. That per-step
  concat+transpose+reshape of the whole key cache is the long-context decode lever (keep full
  KV caches head-first, or append in place). Evidence:
  `2027-01-02-xinfer-speed-xinfer-128k-sentry.jsonl`,
  `2027-01-02-xinfer-speed-xinfer-128k-sentry.log`.
- **Build-section breakdown (instrumented `generation.xsh` copy, 16K decode token, real model,
  `decprof.xsh gpu MODEL 16384 512 4`):** total graph build 14-16 ms = emb ~1-3, lin (input norm
  + q/k/v/gate-attn projections) 2-4, qk norm + scale 2, rope 0-1, KV concat/slice 0, attention
  graph 1-2, post-attn (o_proj, norm, residual, pre-ff norm) 2-3, MLP 1-3, final norm + lm_head
  0-1. The cost is spread thinly across ~35 ops and ~40 proc calls per layer at ~1.5-4 us each
  (micro-bench: plain tensor op 1.5 us, compiled closure apply 4-6 us, proc call 0.5 us), so a
  build cut needs fewer ops per layer, not one slow spot. Under host load 30-50 the same probe
  reports 30-220 ms per build, so only comparable-load runs count. `glimmer.ones_list(hidden_size)`
  built a 6656-element list per forward call; replaced by `broadcast_to(from_f32([1],[1.0]))`
  (exact, emb 3 -> 1-3 ms within noise; smaller for every prefill chunk too). Evidence:
  `2027-01-02-xinfer-decprof-build16k-sentry.log`, `2027-01-02-xinfer-decprof-instrument.py`.


### 2027-01-02 — host policy: all local inference moves to m1-max (principal directive, 01:24Z)

- **Sentry (M5 Max) is no longer an inference host.** Per principal directive 2027-01-02 01:24Z,
  sentry keeps only non-inference work: code, XSH/xsht builds, CPU gates, weight-free synthetic
  micro-probes, docs and git. No model weights, no GPU eval, no oMLX server on sentry.
- **m1-max is the inference host** (restriction lifted): every xinfer inference arm
  (`real_speed`, `real_short`, real probes, 32K/64K/128K, warm TTFT, concurrency), the plain MLX
  BF16 reference arm and the oMLX 0.8.8 reference server run there.
- Cleanup done on sentry: removed `~/.omlx` (the pinned oMLX 0.8.8 build, its model clone and
  paged cache) and `.work/tmp/x6/model` + `.work/tmp/x6/venv-oracle` (the Glimmer oQ4e weights at
  pinned revision `a1db109e`, re-downloadable; the MLX python venv). The oMLX 0.8.8 rebuild
  recipe is kept in `2027-01-02-omlx-0.8.8-build-sentry.sh` (fork `laputa-systems/omlx` commit
  `5a4b2262`, built with `bin/build-omlx`), its server command in
  `2027-01-02-omlx-0.8.8-serve.sh` and the concurrency driver in
  `2027-01-02-omlx-0.8.8-conc-run.sh`. `xinfer/native/omlx_speed.py` is the measurement client.
- All numbers recorded above (2026-12-28…2027-01-02) were measured on sentry before this policy.
  Later measurements are on m1-max and are marked as such.


### 2027-01-02 — lane B: head-first full-attention KV cache; retry-safe cache retirement (after the host move)

- **Retry-safe cache retirement (fixes a pre-existing gate regression).** `stage5.sh cpu`
  `5/synthetic/disk-failure` had been failing with `tensor-closed` on the retry tick since the
  161d3bc6 cache-close change (verified pre-existing: it fails on the unmodified tree and passes
  with `07ab3b12` sources). Cause: `server.tick` closed the KV caches it replaced in place, but a
  prefix-cache commit failure leaves the caller's `Session` unchanged and retries the tick from
  the previous server, whose slot caches were the closed ones. Fix: `tick` no longer closes;
  `server.retire_replaced(prior, next)` closes a tick's replaced caches (a replaced cache has a
  new `offset`, which identifies it) once the ticked server is accepted —
  `prefix_cache.session_tick` after the commit loop and `http_transport.hub_step` after taking
  events. Dropped ticked servers (failed commits) also had their handles released by XSH scope
  release, so a retired list on the returned server was not viable (tested, same failure).
- **Head-first full-attention KV cache.** Full-attention layers now store KV as
  `[kv_heads, length, dim]`: a step concatenates on axis 1 and reshapes straight to
  `[1, kv_heads, length, dim]` for sdpa (no per-step transpose of the whole cache; 3 transposes
  per layer instead of 7 for decode). Sliding layers keep the position-major layout. Block
  payload format is unchanged: `prefix_cache` commit slices axis 1 and transposes the 64-row
  block (`tensor_le_bytes_hf`) and restore transposes back; `stage3` transposes full-layer
  caches for the oracle emission.
- **Gates (all pass):** sentry CPU — stage3, stage4, stage5 (including disk-failure) and the
  glimmer suite (bf16, sdpa, memory-guard, ceiling, template, protocol, tokenizer); m1-max GPU —
  stage3 (cached-equivalence, batched-equivalence), stage4 (native-loop, multi-turn), stage5
  (server-restart, hot-equivalence, ssd-equivalence).
- **m1-max 2K arm (first run on the new host, head-first build):** c64 prefill 60.2 / decode
  8.18 tok/s; c512 75.5 / 10.36 (pre-change on m1-max: 64.7 / 11.04 and 75.5 / 10.45 — host-noise
  band; m1-max prefill is ~6x slower than sentry). A 16K arm is running for the first
  long-context number on m1-max; the sentry 128K number (7.05 tok/s) predates this layout.
  Synthetic weight-free probe (`2027-01-02-xinfer-kv-layout-probe.xsh`, one full layer, 32K):
  old path 2-3 ms, head-first 1-2.7 ms per layer (ms-granularity noise, directionally no worse).
  Evidence: `2027-01-02-xinfer-kv-layout-probe.xsh`; commits `0d745056`.


### 2027-01-02 — lane B: first arms on m1-max (the new inference host)

- **m1-max 2K, head-first build (chunk 64 / 512, 32 greedy tokens):** prefill 60.2 / 75.5 tok/s,
  decode 8.18 / 10.36 tok/s; tokens identical to sentry and to the pre-head-first m1-max run, and
  the probe logits are bitwise identical before and after the head-first change on m1-max
  (`xinfly_2k.jsonl` vs `xinfly_2k_b.jsonl`) — the layout change is numerically identical.
- **m1-max 16K, head-first build:** prefill 60.7 tok/s (269.6 s), decode 2.78 tok/s (11.5 s for
  32 tokens), peak RSS 18432 MB; argmax 328. The greedy sequence misses token 544 vs sentry's
  exact run: on m1-max even the 2K probe logits differ from sentry's (e.g. probe 108746
  -6.19 vs -5.34; M1 Max vs M5 Max GPU bf16 kernel differences), so cross-host logits are not
  comparable; the exactness gate is against same-host MLX BF16.
- **Anomaly to chase on m1-max:** Dec 28 on M1 Max, plain MLX BF16 at 16K was 14.6 tok/s vs
  xinfer 2.0; today xinfer is 2.78 with the new build but there is no same-build MLX BF16
  reference on m1-max. On sentry xinfer is 17.2 vs MLX 21.1 (82%), so a 5x relative gap on
  m1-max would be a host-specific problem (M1 Max has no native bf16 ALU; its GPU may emulate
  bf16 through f32 while some parts of our path differ from the donor's). Next: re-run the plain
  MLX BF16 16K reference on m1-max and profile the decode split there.


### 2027-01-02 — lane B: m1-max same-host 16K baseline (xinfer head-first build vs plain MLX BF16)

- First same-host pair on the new inference host (m1-max, M1 Max; `real_speed.sh xinfer` and
  `real_speed.sh bf16`, chunk 64, 32 tokens, prompt 16361): xinfer prefill 60.7 tok/s (269.6 s),
  decode 2.78 tok/s (11.5 s); plain MLX BF16 prefill 73.5 tok/s (222.7 s), decode 10.0 tok/s
  (3.19 s). xinfer = 83% prefill, 28% decode of plain MLX on this host. Token prefix agrees 15
  of 32 (probes 0.000); greedy diverges at a near tie (bf16 kernels on M1 Max are emulated; the
  same-host reference is what counts). Dec 28 on m1-max was 63.6 vs 75.2 prefill and 2.0 vs
  14.6 decode (MLX decode was faster then; the MLX arm numbers move with host load and mlx
  version). m1-max is ~6x slower than sentry at prefill (M5 Max 420 tok/s MLX, 444-457 xinfer)
  and ~2x slower at decode (M5 Max MLX 21.1, xinfer 17.2).
- The 16K decode split (decprof) on m1-max is next: the relative gap is wider there (28% vs
  82% of MLX on sentry), so the bottleneck profile on M1 Max may differ (bf16 emulation makes
  GPU compute, not bandwidth, the cost).


### 2027-01-02 — oMLX 0.8.8 reference restored on m1-max by artifact copy (no Xcode Metal needed)

- m1-max has no Xcode Metal toolchain (`xcrun metal` absent; CommandLineTools only), so the
  pinned oMLX 0.8.8 (laputa-systems/omlx @ 5a4b2262) cannot be rebuilt there. Instead it was
  rebuilt on sentry (build only, allowed under the host policy) with `bin/build-omlx` (Xcode
  Metal present there) and the built venv (`~/.omlx/builds/omlx.FLd91vGm`, 1.2 GB) plus the uv
  CPython 3.11.18 it runs on (111 MB) were copied to m1-max (artifact copy; nothing executed on
  sentry). Model dir cloned from the worktree model (`cp -Rc`) to
  `~/.omlx/models/Muse-Glimmer-1.5-30B-oQ4e`. Smoke test on m1-max: `omlx serve` on port 8010
  becomes ready and `/v1/models` lists `Muse-Glimmer-1.5-30B-oQ4e` (max_model_len 1048576);
  server stopped. Driver: `2027-01-02-omlx-0.8.8-conc-run.sh` / `omlx_speed.py`.
- Principal review (2027-01-02) priorities: (1) KV head-first completion + verification (done:
  0d745056, m1-max 16K verified; next: appendable preallocated buffer via `tensor.slice_update`);
  (2) persistent prefix-cache redesign (delegated: worker `xinfer prefix-cache v2`, format v2 =
  native dtype + per-block sliding slices, window rebuilt on restore); (3) m1-max rebaseline
  incl. oMLX reference (oMLX restored as above; matched cache-state reruns needed; the earlier
  oMLX concurrency numbers were warm-prefix); (4) graph-build input to XSH — sent to the XSH
  captain (b559b4e3) with the 16K build breakdown and micro-benchmarks; XSH captain spawned a
  native-lex lane (`d85c0428`) to compile `glimmer.xsh` procs natively and test admitting opaque
  Tensor resource handles as values (the expected gate), measuring `decode_profile.xsh` build_ms
  before/after on sentry (weight-free).


### 2027-01-02 — lane B: in-place appendable full-attention KV buffer (slice_update probe: 155 ms -> 1.5 ms at 128K)

- **Probe (`2027-01-02-xinfer-kv-append-probe.xsh`, weight-free, 13 full-attention layers, kv 2,
  dim 128, bf16, per decode step over all 13 layers):**

| context | A concat (old) | B slice_update, old handle kept alive | C slice_update, old handle closed right after |
|---|---|---|---|
| 16K | 15.0 ms | 19.5 ms | 2.0 ms |
| 128K | 155.25 ms | 285.25 ms | 1.5 ms |

  The concat is the whole 128K decode gap: the measured 128K token was ~142 ms vs ~48 ms at 16K,
  and the 13 full-attention layers' concat alone costs 155 ms at 128K. MLX only updates the buffer
  in place when it is uniquely owned: keeping the previous array handle alive turns slice_update
  into a copy-on-write copy (B); freeing the old array right after the call (C) makes it O(1) per
  step regardless of context.
- **Implementation.** `tensor.zeros(shape, dtype, device)`, `tensor.kv_append(buffer, update,
  axis, start)` (mutates the capability's array in place: slice_update, free the previous array,
  store the result — the handle id is kept, so every holder of that Cache sees the appended
  buffer) and `tensor.same(a, b)` (same capability) added to tensor.rs + the XSH patch.
  `glimmer` full-attention layers now store a preallocated head-first buffer `[kv_heads,
  capacity, dim]` (capacity grown in 2048-position steps; a grown buffer is a new handle and the
  old is retired); sdpa reads the filled prefix `slice(buffer, 1, 0, len_all)`. Because an
  in-place buffer is the same handle across steps, `generation.cache_retire(prior, next)` closes
  only handles the fresh cache does not share (used by `server.retire_replaced`, `real_speed`,
  `real_short`, the real probes); `stage3` emits the filled prefix of full-attention buffers.


### 2027-01-02 — prefix-cache v2 (native dtype, no duplicated sliding snapshots) and XSH native-lex lane

- **Prefix-cache format v2 landed (`d28cdc89`, worker lane `xinfer prefix-cache v2`).**
  `BLOCK_VERSION = 2`, descriptors carry key/value dtype (0 f32, 1 bf16), payload in `cfg.dtype`
  (no f32 cast). Every block stores only its own positions for every layer: full layers
  `[bs, kv_heads, dim]` sliced from the head-first buffer axis 1 + transposed; sliding layers the
  block's own last `min(len, bs)` positions captured in `capture` (instead of a whole-window
  snapshot each block). `restore` rebuilds sliding windows from the last matched blocks until
  the window is covered, slicing the last `min(matched, window)` positions; full layers
  `from_le_bytes(..., cfg.dtype)` + transpose (no `act_cast`). Identity version 3 -> 4 (v1 cache
  dirs invalidate wholesale). New CPU identity `5/synthetic/window-rebuild` (f32 w=4, bf16 w=4,
  bf16 w=3 at bs=2, overshoot slice, warm-vs-cold exact rows, native bf16 restored caches).
  Size (13 full, 39 sliding, kv 2, dim 128, bs 512, window 2048, bf16): full 6,815,744 B/block +
  sliding 20,447,232 B/block = 27,266,825 B/block (26.0 MiB) vs v1 177,213,193 B (169 MiB) —
  6.5x per block; 16K = 32 blocks: 872,538,400 B (0.87 GB) vs 5,425,455,392 B (5.43 GB) — 6.2x
  smaller. Gates: stage3/4/5 CPU + glimmer suite pass on sentry; stage5 GPU (server-restart,
  hot-equivalence, ssd-equivalence) passes on m1-max with the v2 store.
- **XSH native-lex lane (XSH captain b559b4e3, PR laputa-systems/xsh#1958).** With the vendor
  patch on the pinned tree, `native-lex package --hybrid glimmer.xsh` compiled 4 of 36 procs
  before and 18 of 36 after admitting opaque Tensor handles as compiled values (one translator
  file, `experiments/native-lex/read.rs`, +39/-2). Remaining refusals in leverage order: Float
  parameters/results (rms_core, centered_norm, qk_scale, rope, attention_*, graph), map.empty /
  map.set inference, rest params, typed match patterns. Weight-free `decode_profile.xsh gpu 8
  full` build_ms 5/3/4 baseline vs 5/4/4 hybrid (inside the 1 ms timer; `main`/`graph` still
  interpreted). Next XSH lanes queued: Float params/results, map.empty/set, rest params, typed
  matches — then `graph`/`forward_cached` compile. Advice to the lane: use LAYERS=52
  (`decode_profile.xsh gpu 52 full`, build ~25-30 ms) for visible deltas; patch is against the
  pinned tarball extraction, not xsh master.


### 2027-01-02 — m1-max 16K with in-place KV buffers: decode 2.78 -> 11.27 tok/s (beats plain MLX BF16 10.0)

- m1-max, `real_speed.sh xinfer`, 16K chunk 64, 32 tokens, in-place buffers (75a99e6c):
  **prefill 67.3 tok/s (242.95 s), decode 11.27 tok/s (2.839 s)**, peak RSS 18432 MB.
  Before the in-place buffers on m1-max (head-first concat): 60.7 / 2.78. Plain MLX BF16 on
  m1-max (same session, chunk 64): 73.5 / 10.0. So on m1-max xinfer goes from 83% prefill /
  28% decode of MLX to **92% prefill / 113% decode** — the per-step O(context) KV concat was
  the whole decode gap on M1 Max (where bf16 is emulated and the copy cost dominated), and it
  also cost prefill (each chunk concatenated the growing full-attention cache). Probe logits
  identical to the previous m1-max 16K run (106017 -9.625, 108048 -8.6875, 108746 -7.15625):
  numerically identical.
- A 32K arm on m1-max is running to check the long-context shape; the sentry numbers (17.2 tok/s
  at 16K, 14.06 at 32K, 14.08 at 64K, 7.05 at 128K with concat) predate this change and are
  expected to be substantially better now (they are not re-measured: sentry is non-inference).


### 2027-01-02 — m1-max 32K with in-place KV buffers: 65.5 prefill / 10.55 decode tok/s

- m1-max, 32K chunk 64, 32 tokens, in-place buffers: prompt 32861 tokens, prefill 65.5 tok/s
  (501.8 s), decode 10.55 tok/s (3.034 s), argmax 328, peak RSS 19456 MB. Against m1-max 16K
  (67.3 / 11.27): decode keeps 94% at 32K — the long-context collapse seen with the per-step
  concat (sentry: 17.2 -> 14.06 at 32K, 6.39/7.05 at 128K) is gone from the KV copy. A same-host
  MLX BF16 32K reference on m1-max is not yet run (16K MLX was 73.5 / 10.0).


### 2027-01-02 — m1-max three-way table at 16K (oMLX 0.8.8 reference restored by artifact copy)

- **oMLX 0.8.8 on m1-max** (`omlx_speed.py`, streaming, 16 completion tokens, warm-up-free: 2K
  first request includes kernel warm-up): 2K cold TTFT 45.7 s (kernel warm-up), 2K warm TTFT
  543 ms, decode ~19.9 tok/s (est. from first-to-last delta; deltas coalesced ~5 per 16 tokens);
  16K request: 2048 tokens cached from the 2K prefix, 14313 re-prefilled in 187.45 s = 76.3
  tok/s prefill, warm TTFT 975 ms, decode ~19.1 tok/s; server peak footprint 22 GB.
- **m1-max same-host at 16K, chunk 64, 32 tokens:**

| stack | prefill tok/s | decode tok/s | peak RSS | notes |
|---|---|---|---|---|
| xinfer (in-place KV, 75a99e6c) | 67.3 | 11.27 | 18.4 GB | exact probes vs its own prior run |
| plain MLX BF16 | 73.5 | 10.0 | 18.4 GB | same session |
| oMLX 0.8.8 | 76.3 (suffix; 2048 cached) | ~19.1-19.9 (warm) | 22 GB | custom Metal kernels |

  xinfer = 92% / 113% of plain MLX on m1-max (prefill/decode), and 88% / 56-59% of oMLX. Decode
  vs oMLX is now the main gap on m1-max as well; the remaining single-stream levers are eval
  kernels (oMLX's custom Metal) and graph build (XSH native-lex). Under the concat path the
  m1-max 16K decode was 2.78 tok/s, so the KV work closed nearly all of the gap to MLX and about
  half of the gap to oMLX. Evidence:
  `2027-01-02-omlx-0.8.8-2k-16k-m1max.{json,log}`,
  `2027-01-02-xinfer-speed-xinfer-{16k,32k}-inplace-m1max.{jsonl,log}`.


### 2027-01-02 — warm TTFT on m1-max with prefix-cache v2 (block 512): 2K 3.64 s

- Warm 2K probe on m1-max (in-process `prefix_cache` session, block 512, chunk 64, 8 tokens,
  v2 store + in-place KV): cold first token 45.37 s (m1-max prefill is ~65 tok/s), cold total
  46.57 s; warm request matched 2048 of 2261 tokens, restored them, prefilled the 213-token
  suffix in 4 chunks (973 / 946 / 945 / 640 ms), **first token 3.64 s**, decode ticks 124-132
  ms, tokens equal cold. Restoration itself is no longer visible (the 4 suffix chunks dominate;
  on sentry v1 the same 2K warm was 0.80-0.96 s because a 64-token chunk cost ~150-200 ms
  there). oMLX 0.8.8 warm 2K TTFT on m1-max: 543 ms. The lever for warm TTFT is the matched
  suffix: with block 512 a 2261-token prompt matches only 2048 (213 suffix = 4 chunks); block 64
  would match 2240 (21 suffix = 1 chunk, ~0.65 s). v2 makes block 64 cheap (each block stores
  only its own 64 positions: ~3.4 MB, 1.8 KB of descriptors). Evidence:
  `2027-01-02-xinfer-warm2k-v2-m1max.log`.


### 2027-01-02 — warm 16K on m1-max with prefix-cache v2 (block 512): 8.28 s (suffix-dominated)

- Warm 16K probe on m1-max (v2 store + in-place KV, block 512, chunk 64, 8 tokens): cold first
  token 259.2 s (16361 tokens at ~63 tok/s), cold total 262.1 s; warm matched 15872 of 16361
  tokens, restored them, prefilled the 489-token suffix in 8 chunks (each ~1.0 s on m1-max),
  **first token 8.28 s**, tokens equal cold. The v1 collapse is gone (restore is no longer
  visible: the first warm tick is the same 1.0 s as the others; on sentry v1 the restore added
  4.7 s + 2.0 s to the first two chunks), but the 489-token suffix at block 512 costs 8 s on
  m1-max. oMLX 0.8.8 warm 16K TTFT on m1-max: 975 ms. Lever: block 64 (v2 stores only own
  positions: ~3.4 MB/block), matching 16320 of 16361 (41 suffix = 1 chunk ≈ 1 s) — testing on
  the 2K probe next. Evidence: `2027-01-02-xinfer-warm16k-v2-m1max.log`.


### 2027-01-02 — block size is the warm-TTFT lever: block 64 warm 2K 3.64 s -> 1.03 s

- Warm 2K on m1-max with block 64 (probe variant: `open_store(..., 64, 256, 64, 64)`, v2 store,
  in-place KV): matched 2240 of 2261 tokens (21-token suffix, one chunk of 787 ms), **first
  token 1.03 s** vs 3.64 s at block 512 (2048 matched, 213 suffix = 4 chunks); tokens equal
  cold. Decode ticks in this run read 211-319 ms vs 124-132 ms in the block-512 run (same
  decode path; either host noise or the restored graph shape — not chased; the 2K real arm
  decode is 10.4 tok/s). oMLX 0.8.8 warm 2K TTFT on m1-max: 543 ms. Recommendation for the
  server: use a small block size (64) with `max_persisted >= sliding_window / block_size`
  (32 blocks cover a 2048 window; more files, each ~3.4 MB at the real config; v2 capture is
  per-block own positions so 8x more blocks cost the same bytes plus ~1.8 KB descriptors each).
  Evidence: `2027-01-02-xinfer-warm2k-b64-m1max.log`.


### 2027-01-02 — concurrency rerun on m1-max (partial; host was under other-agent load 15-40)

- Probe updated first: `2027-01-02-xinfer-conc-probe.xsh` now calls `server.retire_replaced`
  after each tick, like the HTTP hub and prefix session (the raw probe otherwise kept every
  replaced sliding-layer cache alive).
- m1-max run of the concurrency probe (2K prompt, 8 tokens, batched decode + in-place KV),
  while other agents' builds held m1-max load at 15-24 (rising to 40 during n=4):
  n=1 first token 40.4 s, decode window 1152 ms for 7 tokens = **6.08 tok/s**; n=2 first token
  66.8 s, decode 1777 ms for 14 tokens = **7.88 tok/s** aggregate; n=4 was aborted at load 40
  (efficiency rule). The sentry idle-host run before the in-place change was 12.6 / 17.3 / 31.0.
  The absolute numbers are not comparable across hosts/loads; what this run shows is that the
  batched path still scales n=1 -> n=2 under contention (1.3x). A clean m1-max concurrency
  table (n=1/2/4, xinfer vs oMLX 0.8.8 with matched cache state) needs a quiet window on
  m1-max. Evidence: `2027-01-02-xinfer-conc-m1max-load24.log`.


### 2027-01-02 — HTTP serve path uses the prefix cache (block 64 default) — `0c5d20de`

- Worker lane `xinfer HTTP prefix-cache wiring` landed `0c5d20de`: `prefix_cache.Session`
  gained `session_tick_guarded` (shared `session_accept` owns boundary capture, commit and
  `retire_replaced`), `http_transport.Hub` carries an optional session, `hub_cached(hub, store)`
  attaches a store, `handle_head` submits through `session_submit`, `hub_step` ticks through the
  session (guarded or not) and syncs `h.server`/`h.session` after `cancel`; `serve_glimmer`
  opens a store under `cache-store/` with argv `cache_block` (default 64; 0 disables) and
  `cache_blocks` (default 512; `max_persisted = max_blocks`), mapping `hub_step` events as
  before. README updated. Gates (sentry CPU): `http_transport_test` 23 scenarios / 23 exact
  checks + new cached-hub identity, stage3/4/5 CPU, glimmer suite — all pass (captain re-ran
  http_transport_test and stage5 cpu on the merged tree).
- With block 64 the warm 2K session probe matched 2240/2261 (first token 1.03 s on m1-max, vs
  3.64 s at block 512, oMLX 0.54 s). An over-HTTP warm measurement on m1-max (serve_glimmer +
  two identical requests) is the next check when the host is quiet.
- GPU gates re-run on m1-max on `6b6536cf` (includes the HTTP/session changes): stage5 GPU
  (server-restart, hot-equivalence, ssd-equivalence) and stage4 GPU (native-loop, multi-turn)
  pass.


### 2027-01-02 — m1-max decode-token split at 16K (cheap real-model probe, no prefill): eval ~85%

- `2027-01-02-xinfer-decprof-fast.xsh` loads the real weights, builds zero-filled KV caches at
  the target offset (shapes/lengths only; the in-place full-attention buffers are preallocated
  at the next 2048 multiple), and runs decode steps with the instrumented `generation.xsh`
  (`BUILD n=1 total_ms=... graph_ms=... evalread_ms=...` printed from just before the argmax
  eval). First two steps include one-time kernel/materialisation cost (5.8-6.6 s) and the
  third is still warming (0.6-0.8 s); steps 3-7 are steady.
- m1-max, 16K, load ~20 from other agents' builds (steps 3-7): build **14-15 ms** (one load
  spike to 68 ms), eval+read **75-111 ms** (82, 75, 110, 103, 111). The real 16K arm measured
  88.7 ms/token (11.27 tok/s) at lighter load. So on m1-max the decode token is ~15% host XSH
  graph build and ~85% MLX GPU eval (contrast sentry: 14-16 ms build + 43 ms eval = ~25/75).
  Plain MLX BF16 on m1-max is 100 ms/token and oMLX 0.8.8 ~50-53 ms/token: xinfer's build is
  the same as on sentry; the whole m1-max gap to oMLX is GPU eval (bf16 is emulated on M1
  Max). Levers for oMLX parity on m1-max: eval kernel efficiency (f16/f32 alternatives, lane C
  substrate), not XSH graph build.
- m1-max 2K split (same probe, load ~20, steps 4-7): build 17-51 ms, eval+read **71-84 ms**
  (76, 84, 71, 78) vs ~90-100 ms at 16K — the context-dependent part (13 full layers' attention
  over 16K keys) is only ~15-25 ms; ~75 ms is the context-free per-layer weight compute, i.e.
  the eval is at plain-MLX parity (plain MLX 100 ms/token) and oMLX's ~50 ms comes from its
  custom Metal kernels over emulated bf16 on M1 Max.
- First two decode steps in both runs cost 4.7-6.6 s of one-time kernel/materialisation work
  (then 0.4-0.8 s on the third) — first-token latency on m1-max includes that.


### 2027-01-02 — warm TTFT over HTTP (serve_glimmer + prefix cache, block 64) on m1-max

- Two identical 2K requests (2261 tokens) over HTTP to `serve_glimmer` (port 8077, chunk 64,
  `cache_block` 64, `cache_blocks` 512, guard floor 2048 MB), run twice while other agents
  held m1-max load at 17-20: run 1 cold TTFT 61.45 s, warm TTFT 4.67 s; run 2 cold 63.34 s,
  warm 3.91 s (cold total 67.3 s, warm total 6.0 s; 5 streamed deltas each, same text). The run
  directory store held 36 block files (114 MB) after the cold request — 2261/64 ≈ 35 blocks of
  3.2 MB each, so the HTTP commit path works.
- The warm 3.9-4.7 s at load ~18 compares with 1.03 s for the in-process session probe at block
  64 measured at load ~5; on a loaded m1-max a single 64-token chunk plus the 36-block restore
  costs that much (the session probe's four-tick timings were ~0.95-1.0 s each at load 5).
  oMLX 0.8.8 warm 2K TTFT on m1-max: 0.54 s (idle). A quiet-window HTTP warm measure is pending.
  Before HTTP wiring the same server did a full cold prefill on the warm request too.


### 2027-01-02 03:30Z — m1-max disk cleanup (principal directive) and focus steering

- **Focus:** xinfer reaching oMLX parity; the model tournament (lane D: Puli, Cascade-3, etc.)
  is parked again by principal steering — Glimmer 1.5 30B oQ4e only.
- **Cleanup on m1-max** (48 GiB free / 95% used before; other agents own most of the disk;
  nothing under ~/repos/swarmholler or other agents' repos touched):
  - `~/.omlx/cache` (913 MB oMLX paged SSD prefix cache) and `~/.omlx/src` (219 MB oMLX source
    checkout + build worktree; the rebuild recipe re-clones) removed;
  - `~/.omlx/models/Muse-Glimmer-1.5-30B-oQ4e` (19 GB, an APFS clone of the worktree model —
    removing it freed ~0 KB, confirmed by df) replaced by a symlink to the worktree model;
    oMLX 0.8.8 starts and `/v1/models` lists the model after the change;
  - build kit `.work/tmp/xinfer-native` slimmed (kept `xsh/target/release/{xsh,xsht}` + `mlx/`,
    `built`, `build/`; removed the xsh source tree and target build artifacts);
  - stale scratch removed: `~/repos/lab/.work/tmp/x6` (pre-move logs/cache), the worktree
    `.work/tmp/{quiet,conc,warm,decprof}` run outputs and run logs;
  - verified: manifest `shasum -c built` clean, `xsh -V` runs, oMLX server ready;
  - sentry side: debug scratch dirs and old logs pruned (21 MB); sentry has 384 GiB free.
  - df: 50,090,756 KB -> 51,441,604 KB free (~1.29 GiB freed; the required state — one 19 GB
    Glimmer model, ~0.8 GB oracle venv, 1.2 GB oMLX 0.8.8 build, 0.4 GB kit, oMLX venv python —
    is what remains: worktree 20 GB, ~/.omlx/builds 1.2 GB). m1-max disk stays at 95% used; the
    rest is other agents' data.

### 2027-01-02 — decode parity split and oMLX 0.8.8's decode path (m1-max, quiet window)

Worker record: `2027-01-02-xinfer-decode-parity.md` (probe sources, raw 2K/16K logs, oMLX JSON
beside it; commit `d56deea5`). Same window (load 1-min 7.4-10.3), one shared `libmlx.dylib`,
real weights, zero KV, no prefill:

| arm | 2K ms/token | 16K ms/token |
|---|---|---|
| xinfer `forward_cached` | 82.9 (12.1 tok/s) | 85.0 (11.8) |
| stock MLX serial | 64.0-65.8 | 68.0-69.1 |
| stock MLX pipelined (`mx.async_eval` one step ahead) | 60.4-61.4 | 64.6-65.3 |
| oMLX 0.8.8 `generation_duration` | 61.3 (16.4 tok/s) | 61.9 (16.1) |

The earlier "~19-20 tok/s" oMLX decode was the client first-to-last-delta estimate with SSE burst
coalescing; oMLX's own server accounting is 16.4/16.1 tok/s and oMLX runs **no custom Glimmer
decode kernels** (stock `mx.quantized_matmul`, `RotatingKVCache` in-place, `mx.fast.rms_norm`,
compiled `_centered_rms_norm`/`_prepare_mlp_input`/`_finish_mlp`, `mx.async_eval` pipeline).
The 19-21 ms gap is ~13-15 ms serial XSH graph build (stock Python build 1.9 ms, hidden by its
pipeline) + ~5-6 ms sliding KV copies/transposes (39 layers) + ~4 ms norms (4 separate compiled
centered norms + compiled q/k closures vs `mx.fast.rms_norm` + 3 fused calls/layer) + full-layer
SDPA 1.36x at 16K; quantized matmuls at stock parity (heavy 1.04-1.11x). Ranked levers:
(1) async-eval pipeline + device-side token gather, hiding the build (~15 ms; ceiling 85 -> ~70
ms); (2) in-place rotating sliding-window KV buffer (~6 ms); (3) norm parity (~4-5 ms).

### 2027-01-02 — lever-3 three-way re-measure on m1-max, 128K arm, reliability re-run, LABS-18 agent-admit finding

Worker record: `2027-01-02-xinfer-threeway-lever3-m1max.md` (+ `.json`, raw logs
`2027-01-02-xinfer-threeway-lever3-*`; probes and queue scripts beside them). Build f7f0d7c9
with the sentry-rebuilt kit (sha256 `94535a88…`), the read-only xinfer-7 checkpoint, the
oracle venv/vendored oMLX control and oMLX 0.8.8 on the same libmlx.dylib. m1-max quiet window
06:34-08:12Z, 1-min load 3.0-5.9, one GPU arm at a time through `queue.sh`/`queue2.sh`.

- **Three-way (same window).** Prefill cold tok/s — xinfer lever 3: 2K 62.7/76.3 (c64/c512),
  16K 68.4, 32K 65.5, 128K 60.1 (c512, 2150.2 s); stock MLX BF16: 2K 73.4/81.8, 16K 75.2,
  32K 72.3; oMLX 0.8.8: 16K 76.4 suffix-prefill (14313 re-prefilled in 187.4 s, 2048 cached).
  Decode — xinfer lever 3 pipelined probe 66.8 (2K) / 71.6 (16K) ms/token; through the harness
  path (`generation.resume` after a real chunk-64 prefill) 67.5 ms = 14.82 tok/s at 2K and
  73.2 ms = 13.67 tok/s at 16K; serial `real_speed` 12.58/11.57 (2K c64/c512), 11.88 (16K),
  11.56 (32K), 8.23 (128K); oMLX same-window `generation_duration` 62.7 ms (15.96 tok/s) at
  2K and 66.0 ms (15.15 tok/s) at 16K — xinfer ~94% (2K) / ~92% (16K) of oMLX. Warm TTFT
  over HTTP — xinfer block 64 **2K 1.34 s, 16K 3.74 s** (cold 43.10 / 252.95 s), block 512
  4.12 / 9.37 s; oMLX **0.617 s / 1.030 s** from its 4 GB hot in-memory cache (2259/2261 and
  16359/16361 prompt tokens cached). Concurrency partial (not matched): xinfer cold
  in-process `server.tick` probe 11.9 / 14.3 / 20.0 aggregate decode tok/s (first token 34.4 /
  64.8 / 129.5 s), oMLX warm HTTP 25.8 / 17.1 / 42.5 with burst-coalesced SSE. Memory —
  xinfer peak RSS 19456 MB (2K/16K/32K), 21504 MB (128K), cap 24576 MB; stock MLX BF16
  17.72 GB; oMLX footprint peak 22.0 GB.
- **128K arm.** Real 129161-token prompt, chunk 512: prefill 2150.2 s = 60.07 tok/s, decode
  8.23 tok/s (serial harness loop, 32 tokens), peak RSS 21504 MB, tokens [328, 19669, 200023,
  5859] and argmax 328 as at 2K/16K/32K. The pipelined `generation.resume` was measured at
  2K/16K only; 128K pipelined is not claimed.
- **Reliability re-run post-lever-3:** stage4 gpu (native-loop, multi-turn), stage5 gpu
  (server-restart, hot-equivalence, ssd-equivalence) and http_transport (23 scenarios) pass;
  `real_short.sh gpu` decode/server/stream/cancel tokens and warm equivalence pass (max diff
  0.359375 <= 0.5, argmax 328); its 191 `logits.*` failures are the documented sentry-receipt
  host drift on m1-max (unchanged full-graph forward, max_abs 1.15625). Host-paired receipts
  remain an open gap.
- **LABS-18 agent-admit:** `~/usr/bin/agent-admit` exists on sentry and m1-max (symlink into
  `~/usr/dotfiles/base/.local/bin/agent-admit`), as does `agent-admit-stats`; job lines go to
  `~/.local/state/agent-admit/jobs.tsv`; the tool requires a cgroup tree
  (`/sys/fs/cgroup/experimental`) and registry limits (`tools/sync/hosts.json`). On macOS
  there is neither, so it takes `direct()`: it execs the command unchanged, records no job
  (`~/.local/state/agent-admit` absent on m1-max) and grants no exclusive/quiet window. The
  lever-3 queue ran through `agent-admit --class agent --name xinfer-threeway --memory-max 64G
  -- sh queue.sh` at observed load 3.0-5.9 (quiet by observation, no grant). No new
  orchestration was built. Threadripper move is not applicable to these Mac GPU measurements.
- **LABS-17 design** (sustained multi-agent coding workload through HTTP, independent grading,
  matched oMLX control) is noted in the threeway evidence file for the next milestone.

### 2027-01-02 — XSH pin refresh to release-088cdca9 (sentry, CPU gates)

Worker record: `2027-01-02-xinfer-xsh-pin-088cdca9.md` (+ `.json`, `-build.log`, `-gates.log`,
`-native-lex.log`). XSH `252324ac` -> `release-088cdca9a8f0c395cb20486eb3e496510198f185` (#1958
Tensor handles, #1967 Float values/parameters/results). The vendor patch was rebased by a
three-way merge of the old patch over the old and new tarballs (no textual conflicts); it adds
`Type::Tensor` to the new `expanded_record_mismatch_label` leaf inventory and three libc
symbols to the new XSH macOS SDK `libSystem.tbd` stub for static `libmlxc.a`; `tensor.rs` is
unchanged. build.sh sets `RUSTC_WRAPPER=`/`CARGO_BUILD_RUSTC_WRAPPER=` because kache rejects
the new `zig cc` target config, and copies the host SDK's libc++ stubs into the kit sysroot.
New `xsh` sha256 `67a3226a...` (old `94535a88...`), `xsht` `64c9d35d...`; all sentry CPU
gates pass (check, stage1-5 + sealed, glimmer-bf16, tensor-sdpa 536 values, memory guard,
ceiling 21, http 23, template 42; protocol/tokenizer skipped for missing pinned metadata).
`native-lex package --hybrid glimmer.xsh` compiles **28 of 35** functions (7 refusals:
map.empty/set, typed patterns/Union). Open: m1-max single-stream prefill A/B at 2K/16K
c64/c512 new vs old kit and 64-row chunk graph-build timing.
