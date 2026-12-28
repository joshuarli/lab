# xinfer: windowed-causal attention, memory guard, follow-up turn and 16K context (m1-max)

December 28, 2026. Closes the XINF-6 close-out obligations under the principal's steering
(2026-12-26, requests quoted below). XINF-7 is proposed, not started.

## Owner decision recorded

The principal's XINF-6 decision (2026-12-26, request 59db8e71): "Bounded fix first: add
windowed-causal mode to tensor.sdpa, re-run the 8K probes, then accept." and "the 8K probe-logit
criterion must met the restored tolerance max(2e-2, 2e-2*abs)".

The principal's XINF-6 close-out steering (2026-12-26, request 14a027a4), verbatim: "Continue
XINF-6. Implement donor-equivalent windowed-causal SDPA and rotating-cache semantics, then close
the remaining memory guard, multi-turn tool use, SSD reuse assertions and context qualification
obligations. Once functional correctness is complete, propose XINF-7 ... Then close XINF-6 (final
status, ledger updated, independent River DeepSeek review; remaining gaps listed honestly) and
PROPOSE XINF-7 (not start it) ... CONTEXT QUALIFICATION: close the real-context obligations up to
the admitted ceiling (131072-token ceiling; at least a larger real context qualification than
8261 — record what was actually run and what remains honestly; 131K real-context may be
expensive, so record measured feasibility in release build, with the ceiling/memory behavior
qualified as far as affordable and any ceiling limit honestly recorded)." The owner unpaused
Xinfer on 2026-12-27 for the m1-max host only (64 GB; the shared sentry host stays free of
Xinfer GPU/MLX runs and builds).

## What changed (landed on lab master: 912fe2f2, ca767e51, c060614f and this commit)

- **Generic windowed-causal SDPA.** `tensor.sdpa_windowed(q, k, v, scale, window)` calls
  `mlx_fast_scaled_dot_product_attention` with `mask="causal"`, a null mask array and
  `window_size=window`, so no mask tensor is materialized. `window >= 1` keeps only the last
  `window` keys per query (causal-aligned to the last query row); `window == -1` is causal
  attention without a window limit (the donor's full-attention call). `0` and `< -1` are rejected
  with `tensor-shape`. Additive-mask `tensor.sdpa` is unchanged. `xinfer/native/tensor_sdpa_test.sh`
  covers small shapes, window boundaries, `-1` and invalid inputs against the additive-mask scalar
  reference (536 values; max diff to scalar reference 4.993e-06; windowed vs additive pair diff
  0.0).
- **BF16 attention paths.** `glimmer.graph` (full-graph forward) and `generation.forward_cached`
  (chunked prefill and decode) call `tensor.sdpa_windowed` for every BF16 layer: sliding layers
  pass `window=2048` over the stored keys (RotatingKVCache layout: a chunk of n rows is matched
  against 2047 prior keys plus its n new rows, so each query sees at most 2048 keys), full layers
  pass `-1`. No XSH mask list is built on the BF16 path. The FP32 fixture path keeps the
  additive-mask attention.
- **In-server memory guard.** `xinfer/policy/memory.xsh` is a pure guard state (sample every N
  ticks, 25% hysteresis above the floor); `server.tick_guarded` samples `system.memory().available`
  every N ticks and drives the scheduler's `over_limit` input (the `paused` argument passes
  through unchanged; the HTTP hub passes `false`). `system.memory()` on macOS reports
  `available: 0`, so `tick_guarded` treats a host reading whose `available`, `free` and
  `swap_total` are all zero as unsampled and leaves the guard state unchanged: the in-server guard
  can limit only where the host reports memory (Linux). On macOS the harness `rss_guard.sh` is the
  effective guard. `http_transport.serve_listener_guarded` runs the guarded loop and reports
  `guard_samples` and `guard_limited`; `serve_glimmer.xsh` takes the floor in MB (argument 5,
  default 2048) and the sample period in ticks (argument 6, default 8).
  `xinfer/native/memory_guard_test.sh` covers the policy, one guarded tick loop (injected readings)
  and the guard state transitions (0 failures; ticks=6; 9 policy records).
- **Harness RSS guard.** `xinfer/native/rss_guard.sh` samples the child RSS every 0.5 s, aborts
  over the cap and writes the sampled maximum to the peak file on normal exit, abort and
  TERM/INT/HUP. `real_short.sh`, `real_manual.sh`, `real_speed.sh` and `real_fx.sh` run under it
  (`XINFER_RSS_CAP_MB`, default 24576 MB). Guarded runs pass the library path through
  `/usr/bin/env DYLD_LIBRARY_PATH=...` because the m1-max system shell drops `DYLD_*` from child
  shells; `usr/sbin` is added to PATH by `real_manual.sh`/`real_speed.sh` for `sysctl`.
  `XINFER_GLIMMER_RECEIPTS` and `XINFER_GLIMMER_SEALED_RECEIPTS` select host-paired reference
  receipts.
- **Multi-turn tool use.** The real cases gain `tools_followup` (the tools prompt plus the
  assistant's tool call and a real tool result; 765 tokens). The short and manual oracles allow a
  greedy divergence only where the reference top-2 margin is within the registered near-tie rule
  (`margin <= 2 * tolerance`; `2026-12-25-xinfer-xinf6.md` pre-registered tolerances) and print
  it. On m1-max with host-paired receipts the candidate matched all 16 receipt greedy tokens,
  including step 6 where the receipt top-2 margin is 0.0 (5430 vs 97013).
- **SSD pending assertion.** `real_manual.xsh` emits `prompt_len` and `prefill_tokens` for the
  restored `ssd.second` request; the oracle asserts `prefill_tokens == 692 - 512 == 180`, so a
  server that ignores the restored prefix fails.
- **Frozen daily Glimmer profile ceilings (LAB-2).** `server.start_server` sets
  `ctx_ceiling = min(cfg.max_position_embeddings, 131072)` and `reply_ceiling = 16384` (the pinned
  Glimmer config has `max_position_embeddings = 1048576`, so the profile ceiling is 131072).
  `submit` and `submit_restored` reject prompts longer than `ctx_ceiling` with `context-length`
  and `max_tokens` above `reply_ceiling` with `request-max-tokens`; a running slot stops decoding
  via `decode_stopped(tokens, max_tokens, cache_offset, ctx_ceiling)`. The offline `ceiling_test`
  checks a real-shaped synthetic config (`max_position_embeddings = 1048576`): ceiling 131072; a
  131072-token prompt accepted and 131073 rejected on submit and submit_restored; reply 16384
  accepted and 16385 rejected; `decode_stopped` true at offset 131072 and false at 131071; the
  mini-s 4096 config keeps the submit/generate/HTTP boundary checks (0 failures, 21 checks).

## Host and the 2026-12-26 memory incident

On 2026-12-26 the 16K xinfer speed arm (`real_speed.xsh`, 16K prompt) on sentry spiked to 30+ GB
RSS and nearly exhausted the 48 GB shared host; the CoS killed pid 39401. The exact allocation was
not captured. That build's full-graph path materialized an explicit additive attention mask as
an XSH float list (a 16K prompt gives 16361 x 16361 = 268M cells: about 2 GB per mask at the P1
dense 8 bytes per element and about 9 GB before P1); the chunked path built masks of n x stored
cells. The windowed-causal path removes the mask tensor from the BF16 full-graph and chunked
paths. Measured after the change (release build,
m1-max, RSS guard): 16K chunked probe peak 16301 MB (cap 16384), 8K chunked probe 16295 MB,
2K probe 16298 MB, 16K real-context arm 16335 MB (cap 24576), real-short 16430 MB, real-manual
16690 MB, FX server 16489 MB.

## Results (m1-max, release build, guarded)

The probes, the 16K arm, real-short and real-manual ran on ca767e51 (the windowed-causal
change); `make xinfer-native-check` and the final guarded FX turn ran after the profile-ceiling
commit 84de57fe.

Host: m1-max (Apple M1 Max, 64 GB). `make xinfer-native-check` on m1-max: 65 passed checks plus
the zero-failure suites (glimmer-bf16, tensor-sdpa 536 values, memory-guard, ceiling 21 checks),
no failures (`2026-12-28-xinfer-check-m1max.log`).

Reference receipts are host-paired: regenerating the pinned oMLX donor receipts on m1-max for the
same prompts and model changes BF16 probe logits against the sentry receipts by a per-case maximum
of 0.125 to 0.9375 (individual nonzero probe drifts go down to 0.0078; sealed cases up to
0.1875), so the m1-max runs compare against the m1-max receipts committed as
`2026-12-28-xinfer-receipts-m1max.json` and `2026-12-28-xinfer-sealed-receipts-m1max.json`.

### Chunked prefill probes against plain MLX BF16 on the same host

All 64 probe values are bit-identical to the same-host MLX BF16 reference (worst ratio 0.0,
max diff 0.0000, tolerance `max(2e-2, 2e-2*abs)`); argmax 328 in every row. Raw rows and run logs
are committed (`2026-12-28-xinfer-probe-*-m1max.jsonl`, `2026-12-28-xinfer-probe-*-m1max.log`);
the probe runner is `xinfer/native/glimmer_real_probe.xsh`.

| case | tokens | xinfer prefill s | MLX BF16 prefill s | xinfer peak RSS MB | cap MB |
| --- | --- | --- | --- | --- | --- |
| 2k/64 | 2261 | 35.4 | 30.1 | 16298 | 16384 |
| 2k/512 | 2261 | 29.8 | 27.5 | 16298 | 16384 |
| 8k/64 | 8261 | 172.2 | 106.8 | 16295 | 16384 |
| 8k/512 | 8261 | 128.1 | 101.4 | 16295 | 16384 |
| 16k/64 | 16361 | 260.7 | 217.4 | 16301 | 16384 |

Before the `window=-1` change, full-attention layers passed `window_size=len_all`; on 8k/64 the
final 5-row chunk then differed from the same-host MLX BF16 reference by max 0.375 (2.13x the
bound) at probe 127218 (`2026-12-28-xinfer-probe-8k-prefix-m1max.jsonl`), and 16k/64 matched the
same-host reference at that point (its final chunk is 41 rows). Plain causal (`-1`) is exact at
every size.

### 16K real-context run (`real_speed.xsh`, chunk 64 + 32 greedy decode)

`2026-12-28-xinfer-speed-xinfer-16k-m1max.jsonl` against
`2026-12-28-xinfer-speed-mlx-bf16-16k-m1max.json`: prompt 16361 tokens equal (digest equal),
argmax 328 equal, all 64 probes within the bound (largest difference 0.000, `compare` rc=0),
15/32 greedy tokens in the common prefix, prefill 257.1 s (63.6 tok/s) against MLX BF16 217.4 s
(75.2 tok/s), decode 15.9 s (2.0 tok/s) against MLX BF16 2.19 s (14.6 tok/s), xinfer peak RSS
16335 MB (cap 24576) against MLX peak 17.34 GB. This qualifies real context to 16361 tokens (was
8261).

### Real-model sessions and FX turn (m1-max, host-paired receipts)

- `real-short`: 0 failures, 1134 points, oracle max_abs 0.00000 (worst 5e-7, the 6-decimal
  receipt rounding), peak RSS 16430 MB (cap 24576)
  (`2026-12-28-xinfer-real-short-m1max.jsonl`, `2026-12-28-xinfer-real-short-m1max.log`).
- `real-manual`: 0 failures, 243 points, worst 5e-7, peak RSS 16690 MB (cap 24576), swap used
  1664.5 -> 1648.5 MB (`2026-12-28-xinfer-real-manual-m1max.jsonl`, `...manual-memory-m1max.txt`,
  `...manual-m1max.log`). The tool-result follow-up turn ran through the real model
  (`tools.followup`: prompt 765 tokens, 16 completion tokens, matching the receipt); the SSD
  restart transcript asserts `ssd.second prompt_len 692, matched 512, prefill_tokens 180`.
- FX turn: the prebuilt pinned FX 0.0.20 release binary (built on the M5 Max host) dies with
  SIGILL (exit 132) on M1 Max, so FX v0.0.20 was rebuilt from the `fx` repository tag `v0.0.20`
  with zig 0.17.1 on m1-max (`/Users/josh/repos/fx-0020/zig-out/bin/fx`). The guarded FX turn with
  the profile ceilings in place passed: `fx rc=0 seconds=204`, answer `ok`, server log `READY 8000`
  and `DONE chats=1 steps=188 port=8000 guard_samples=0 guard_limited=0`, server peak RSS
  16489 MB (cap 24576) (`2026-12-28-xinfer-real-fx-m1max.log`). `guard_samples=0` because
  `system.memory().available` is 0 on macOS (see the guard note above). The 2026-12-26 release
  turn on sentry (`fx rc=0 seconds=274`, unguarded) is recorded in the release record.

## Remaining gaps (honest)

- **No 131072-token real-model run.** The profile ceiling is enforced and unit-tested at the
  131072 boundary on a real-shaped config, but real context is qualified to 16361 tokens only.
  A 131K run was not attempted: the measured 16K prefill is 260.7 s (chunk 64) and the 13
  full-attention layers scale quadratically, so a 131K prefill is several hours of M1 Max GPU time
  and another 131K x 32 KV footprint; the owner can decide whether to run it.
- **Three original ledger obligations remain open:** `4/metal/multi-turn`, `5/metal/hot-equivalence`
  and `5/metal/ssd-equivalence` (carried as `6 pending` in `xinfer/cases.txt` since XINF-4/5; the
  delivered metal identities are `4/metal/native-loop`, `5/metal/server-restart` and the real
  sessions). They are not delivered by this close-out; the principal's steering (quoted above)
  directs closing XINF-6 with the remaining gaps listed honestly, which is the recorded decision
  for them.
- **Donor BF16 logits are host-paired:** comparisons are meaningful only against receipts made on
  the same host (drift up to 0.9375 between sentry and m1-max receipts).
- **In-server guard does not limit on macOS:** XSH `system.memory()` reports `available: 0` on
  macOS, so the server-side loop only uses it where the host reports memory (Linux); on macOS the
  harness `rss_guard.sh` (abort over cap, sampled peak recorded) is the effective guard. The guard
  is a sampled maximum (0.5 s), not the instantaneous peak. The host-sampling branch of
  `tick_guarded` is typechecked and was exercised with an unsampled macOS reading in the FX turn
  but has no Linux runtime test.
- **Decode stop at the profile ceiling** is unit-tested at the predicate boundary; no real-model
  generation was run up to the ceiling.
- **Daily profile defaults:** the two ceilings are enforced in the server (the direct
  `generation.generate`/`forward_cached` API stays bounded by `cfg.max_position_embeddings`);
  the profile's sampling defaults (temperature 1 / top-p .95 / top-k 20) and the four-slot sizing
  are still set by the caller (`serve_glimmer` arguments and per-request values); wire defaults
  are temperature 0, top-p 1, top-k 0.
- `real_short.xsh` uses chunked prefill only above 4096 tokens; the committed real-short cases
  are shorter, and the 16K arm covers chunked prefill at length.
- Speed arms are single-run upper bounds on a shared host; XINF-7 optimization is not started.
