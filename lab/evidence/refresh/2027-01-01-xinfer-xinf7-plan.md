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

## Lanes

Five lanes run in parallel; GPU qualification stays serialized per host.

- **A — Restore and refresh.** Restore the pinned Muse Glimmer 1.5 30B oQ4e baseline on m1-max
  (`mlx-community/Muse-Glimmer-1.5-30B-oQ4e` @ `a1db109ecb5c61a0d95db69aa093311d5c7a0165`, 13
  files, 20,587,242,527 bytes, digest-verified by `xinfer/native/glimmer_pin_verify.py`).
  Refresh oMLX: upstream `jundot/omlx` has v0.8.10rc1 (2027-01-01) with Glimmer, speculative
  decoding and SSD-streamed experts; the lab fork `laputa-systems/omlx` is at 0.8.8
  (`5a4b2262`) — keep 0.8.8 frozen as the historical control and as rollback. Inspect the upstream
  diff, pick a pin, record it in `omlx.lock` per [refresh](../../../docs/refresh.md).
- **B — XINF-7 correctness gates and performance.** Hard gates first: real 128K-context
  qualification (ceiling enforced since `84de57fe`; run it on m1-max), and close
  `4/metal/multi-turn`, `5/metal/hot-equivalence`, `5/metal/ssd-equivalence`. Refresh the XSH pin
  (`xinfer/native/build.sh` pins `ba7e3f2c`, 2026-12-25; XSH master is `5e35891a`, release
  `release-b9063095` 2027-01-01, with the recent native compilation work — captured top-level
  vars, module handles, plain-return errors, recursive frames, duplex poll ~400x faster,
  BTreeMap) and re-apply `xsh.patch`; profile decode and exploit native compilation. The XINF-7
  named hypotheses stay (see [the proposal](2026-12-26-xinfer-xinf7-proposal.md)): per-op stream
  wrapper, XSH interpreter dispatch per tensor op, tensor handle allocation, explicit mask
  construction, graph fusion/compilation, unnecessary sync.
- **C — Marrow adaptation.** `SyedMuzamilM/marrow` @
  `a2be33a9ba9c6f0e6a55b8e0d5c65948646c4543` (MIT, Blood 0.0.30): `marrow_core` (typed tensor
  substrate), `marrow_quant` (F16/Q4/Q8), `marrow_graph` (operator fusion, liveness, static arena
  planning), `marrow_nn` (attention, normalization), `marrow_gpu` (Metal/AMX/CUDA/portable SIMD),
  `marrow_io` (checkpoint serialization); claims 604 KiB binary and 95–97.5% activation-memory
  reduction on small-model evidence only. Do not build a second server around it: adapt it through
  Transfusion (`laputa-systems/transfusion` main `89d07813`; `corpus/blood/fleet-mapping.json`
  maps marrow→xvmm as donor) into a **Marrow-derived tensor backend competing with MLX inside
  xinfer**, behind the generic tensor/execution interface below xinfer: MLX incumbent vs
  Marrow-derived XSH+Metal vs portable native SIMD. The end state is the path to removing
  MLX/MLX-C/Python.
- **D — Model tournament.** Orthogonal to engine work. Canonical incumbent Glimmer 1.5 30B oQ4e;
  official Glimmer INT4 QAT checkpoint (retest); Loyal Puli 1.5 30B (LoyalAI, ternary, 6.9 GB,
  derived from Glimmer, reportedly ~90% of parent average over 7 evals, specialized kernels,
  nonstandard license — most interesting for xinfer, needs license review before any weight
  download); Nemotron-Labs Cascade-3 30B-A3B (MoE 3B active, 1M ctx, hybrid Mamba/MoE);
  Mistral 5 Nano (95B MoE, 6.7B active, 64 GB only at aggressive quant); Sage-NCP-Preview-9B-Agent
  (bounded scout only). Glimmer stays default until decisively beaten.
- **E — Runtime tournament.** oMLX 0.8.8 frozen control (P0), refreshed oMLX (P0), plain MLX
  (P0), xinfer+MLX (P0), xinfer+Marrow-derived (P0), llama.cpp (P1), WarpGrid 1.0 (P1),
  Oxil latest (P2). Matched workloads only.

The end state named by the principal: Glimmer default; Puli challenger for memory; Cascade-3
challenger for coding; engine eventually xinfer; substrate Marrow-derived; harness XFX (dogfood
XFX for the local provider once demonstrated instead of continuing the old FX integration);
evaluation in lab.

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

1. At least 90% of same-host plain MLX throughput on the admitted Glimmer workloads (first
   milestone).
2. Parity with refreshed oMLX on the admitted Glimmer profile.
3. Beat oMLX in accepted XSH tasks per hour or in memory efficiency without correctness
   regressions.
4. Long term: an MLX-independent native substrate for macOS arm64 and Linux musl (Marrow-derived).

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

(to be filled as milestones land)
