# LABS-20 continuous batching and memory trim: mixed prefill/decode forward per tick — matched run on m1-max

January 2, 2027 (UTC). Request 84869c8e (Xinfer captain; LABS-15/LABS-19, LABS-20).
Follow-up to [LABS-19](2027-01-02-xinfer-concurrent-path-m1max.md): at the 32 GiB cap xinfer 4/10
accepted = 11.87/hour vs oMLX 8/10 = 25.95/hour (decode 6.74 vs 10.97 tok/s, TTFT median equal
24.2 vs 23.7 s, peak 29.0 vs 26.0 GiB). Raw logs: `2027-01-02-xinfer-continuous-batching-m1max-runs/`.

## What was measured before changing anything (m1-max probes, build `ef512ac4`)

**1. The tick serialized a prefill chunk and the decode batch.** Instrumented 4-slot probe: a tick
with 1 prefilling lane (64-token chunk) and 3 decoding lanes took ~1067 ms (890 ms chunk forward
+ 173 ms 4-lane decode batch); 4 prefilling lanes took 4 × 890 = 3560 ms; decode-only ticks
172–181 ms. So decoding lanes advanced one token per ~1.07 s while any other lane prefilled.

**2. Quantized matmuls cost whole 32-row tiles.** `2027-01-02-xinfer-mixed-probe.xsh` (real
Glimmer oQ4e weights, offset 1024; `probes/mixed-probe-scaling.log`): one `forward_cached`
forward takes ≈ 480 ms for 1–32 rows (4 rows 161, 8 168, 16 269, 32 480), ≈ 900 ms for 33–64
rows (33 917, 48 925, 64 890–958), ≈ 1350 ms for 65–96 rows (65 1353); 128 + 2 rows 2236 ms
(5 tiles), 256 rows 3400 ms (8 tiles). Decode lanes batched: 1 → 94 ms, 2 → 129 ms, 4 → 175 ms,
8 → 213 ms. A naive mixed forward (64 + 3 = 67 rows, 3 tiles = 1372 ms) is therefore *slower*
than serial (958 + 175 = 1133 ms): the 3 decode rows push the batch over the 64-row tile
boundary for one extra ~450 ms tile.

**3. Memory: finished requests kept their KV caches.** `prefix_cache.session_accept` committed
and marked closed slots but never closed their KV tensors: each closed slot kept its
full-attention buffers (2048-row capacity steps, up to ~109 MB at 8K context) and 39 sliding
rings (82 MB) until process exit. 58 requests in the LABS-19 run retained several GiB; the
24 GiB guard kill at 666 s in conc1 happened while four fresh prompts were prefilling on top of
that.

## Changes

| Commit | Change |
| --- | --- |
| `b96577bf` `feat(xinfer): continuous batching — one forward for prefill chunks and decode rows` | `generation.forward_lanes`: stacks every lane's rows (prefill chunk rows + 1 decode row per lane) into one `[N, hidden]` batch so each quantized weight read serves both kinds of work; `attend_rows` (extracted from `forward_core`) keeps rope, KV append/ring and attention per lane, shared by `forward_core`, `decode_batch` and `forward_lanes`. `server.tick` builds the work list (prefilling lanes' chunks + decode tokens) and runs one `forward_lanes` call; with r decode rows the prefilling lanes share a budget of `k * chunk - r` rows so the forward fills exactly the same `32`-row tiles a full chunk each would and the decode rows ride along without a separate decode-only forward (guard keeps ≥1 row per prefilling lane). `prefix_cache.session_accept` → `server.release_closed_cache` closes a closed slot's KV tensors after the commit read them and swaps in an empty cache (tokens, logits, finish reason stay inspectable). Stage3 gains CPU + metal mixed-forward gates: a 3-row chunk lane + 1-row decode lane in one forward equal the serial `forward_cached` results and the reference model; greedy path returns the same argmax with no logits rows. |

Gates on the final build: sentry CPU stage3/4/5 + http_transport 23 green; m1-max Metal
stage3/4/5 green (stage3 includes the new mixed-forward checks).

## Instrumented 4-slot probe with the change (150 s, 4 slots, `mixprobe/`)

| tick kind | median | serial equivalent | delta |
| --- | --- | --- | --- |
| 1 prefill (61 rows) + 3 decode | **944 ms** (n=55) | 890 + 173 = 1063 ms | **-11%** |
| 1 prefill (62 rows) + 2 decode | 922 ms | 890 + 130 = 1020 ms | -10% |
| 2 prefill (126 rows) + 2 decode | 1786 ms | 2×890 + 130 = 1910 ms | -6% |
| 4 prefill (252–256 rows) | **3374 ms** (n=18) | 4×890 = 3560 ms | -5% |
| decode only: 4 lanes / 3 / 2 / 1 | 174 / 168 / 130 / 77 ms | same | — |

Footprint sampled every second (`footprint -p`, `mixprobe/footprint.log`): 18–19 GB during the
run (9 requests / 733 tokens), flat — no accumulation from closed requests.

## Matched run on m1-max (same window, serialized arms)

Window 13:49–15:0xZ, one host; an unrelated Virtualization.framework VM and a swarmholler
metadata sync ran throughout (load1 in `load.log`: 4.1→7.3 during the xinfer arm, 7.3→5.9 during
the oMLX arm). Arms: `serve_glimmer` (hot 4096 MB, block 512, 4 slots, build `b96577bf` =
continuous batching + cache release) vs oMLX 0.8.8 (LABS-16 reference flags), same harness,
10 tasks, N=4, 1200 s budget, independent grader.

### Pair `conc3` — 32 GiB rss guard (primary; same cap as LABS-19 conc2)

| metric | xinfer (`b96577bf`) | oMLX 0.8.8 | LABS-19 conc2 xinfer / oMLX |
| --- | --- | --- | --- |
| **accepted tasks / 10** | **5** (`heads-write`, `visible-repair`, `layers-write`, `heads-repair`, `unpack-repair`) | **8** | 4 / 8 |
| **accepted per machine-hour** | **14.73** | **26.02** | 11.87 / 25.95 |
| elapsed s | 1222.0 (budget hit) | 1106.9 | 1213.3 / 1109.7 |
| requests / completed / failed / aborted | 62 / 58 / 0 / 4 | 76 / 76 / 0 / 0 | 58 / 54 / 0 / 4 · 74 / 74 |
| completion tokens | 8196 | 11208 | 8111 / 10357 |
| fresh prompt tokens (est. xinfer stack / oMLX cached ledger) | ~45.6K | 43.6K (cached 252780) | ~43.3K / 47.0K |
| fresh + completion tok/s (wall) | 44.0 | 49.5 | 42.4 / 51.7 |
| aggregate decode tok/s | **7.09** | **10.97** | 6.74 / 10.97 |
| effective / wall tok/s | 6.84 / 6.71 | 10.13 / 10.13 | 6.77 / 6.69 · 9.33 / 9.33 |
| TTFT ms median / p90 / max | 24518 / 62275 / 127909 (n=60) | 19414 / 46455 / 95737 (n=76) | 24180 / 66185 / 112497 · 23708 / 60288 / 104559 |
| TTFT first-turn / continuation median | 18024 / 26154 | 9215 / 21731 | 19682 / 24228 · 18314 / 23708 |
| per-turn decode tok/s median | 2.20 (n=39) | 4.37 (n=55) | 2.19 / 3.98 |
| tool calls | 56 | 69 | 52 / 66 |
| peak RSS (`rss_guard` phys_footprint) | **29.0 GiB** (29696 MB; still over oMLX) | 27.0 GiB (27648 MB) | 29.0 / 27.0 |
| reliability events | 4 budget_abort + 4 request_aborted_budget + 1 max_turns_reached | 2 max_turns_reached | 4+4+1 / 1 max_turns |
| task states | 6 finished (`unpack-write` max_turns rejected, `layout-repair` done rejected), 4 cancelled at the wall | 10 finished (8 accepted; `heads-write`, `unpack-write` max_turns) | 6 finished / 10 finished |

What the change did in the same pair: accepted/hour 11.87 → **14.73** (+24%), accepted 4 → 5,
requests 58 → 62, decode 6.74 → 7.09 tok/s, per-request decode window 2.59 → 2.73 tok/s,
fresh-token throughput 42.4 → 44.0 tok/s (oMLX 49.5). TTFT and per-turn decode medians are
within noise of conc2 (0.3 s, 0.01 tok/s) — the change removes the decode stall behind another
lane's prefill chunk (~11% of mixed-tick wall), not the dominant cost.

What still separates xinfer from oMLX (conc3): oMLX turns the same ~44K fresh prompt tokens and
11.2K completion tokens into 26.0 accepted/hour vs 14.7 (1.77x): it runs 76 requests against 62
and finishes all 10 tasks while xinfer finishes 6 (4 tasks still mid-flight at the wall). Its
fresh prefill rate per slot-second is 33.0 vs 25.7 tok/s and its decode window rate 5.10 vs
2.73 tok/s (per-slot prompt_eval/generation accounting in `turns.jsonl`). xinfer's per-tick
forward is ~13.3 ms/row for any row count ≥ 33 (32-row tiles), so its prefill and decode cost
per token are fixed by the kernel; oMLX keeps decoding while prefilling at ~2x the per-slot rate,
which points at its larger prefill batches (fewer, longer steps) rather than at tick structure.


### Pair `conc5` — 28 GiB rss guard (cap that holds; xinfer `44a76e88`)

Window 14:48–15:28Z, load1 4.3→16.7 during the xinfer arm, 16.7→4.4 during the oMLX arm (host noisy: the Virtualization VM (4 CPU) and metadata sync were active throughout). Same arms/harness/tasks/grader, budget 1200 s.

| metric | xinfer | oMLX 0.8.8 |
| --- | --- | --- |
| **accepted tasks / 10** | **4** (`heads-write`, `visible-repair`, `layers-write`, `heads-repair`) | **7** (`heads-write`, `visible-repair`, `layers-write`, `heads-repair`, `unpack-repair`, `visible-write`, `layers-repair`) |
| **accepted per machine-hour** | **11.94** | **21.27** |
| elapsed s | 1205.6 (budget hit) | 1184.7 (all 10 tasks finished before the wall) |
| requests / completed / failed / aborted | 58 / 54 / 0 / 4 | 76 / 76 / 0 / 0 |
| completion tokens | 7835 | 11214 |
| aggregate decode tok/s | 7.14 | 9.97 |
| TTFT ms median / p90 / max | 23653 / 61385 / 108230 | 20114 / 57878 / 118053 |
| TTFT first-turn / continuation median | 17948 / 24089 | 9970 / 21249 |
| per-turn decode tok/s median | 2.33 | 4.26 |
| peak RSS (`rss_guard`) | **28.0 GiB** (29360128 kB = the 28 GiB cap; not killed) | 27.0 GiB (27648 MB), no kill |
| reliability events | 4 budget_abort + 4 request_aborted_budget + 1 max_turns_reached | 2 max_turns_reached |

With the 4 GiB hot cache budget xinfer settles right at the 28 GiB cap at N=4 (28.0 GiB sample,
no guard kill) after the trims (LABS-19: 29.0 GiB peak); 24 GiB is below its floor (weights
19.1 GiB + hot 4 GiB + slots + allocator) and below oMLX's too (26.0–27.0 GiB peaks).

### Memory after the trims

Trims landed: closed sorts' KV caches released on commit (`b96577bf`), persisted block payloads
disk-only (`44a76e88`, measured `Store.entries` held ~26 MiB per block: ~89 blocks → ~2.3 GiB
for a full session). Peak RSS after the trims at N=4 still reaches ~25+ GiB with the 4 GiB hot
cache budget: the floor is weights ~19.1 GiB + hot cache 4 GiB + 4 slot caches (~0.8 GiB) + MLX
freed-buffer cache (bounded at 2 GiB) + transient logits (~0.3 GiB). Measured via the 24 GiB
cap pair below: xinfer still crossed 24 GiB (guard killed at its 25.0 GiB sample) and so did
oMLX (25.0 GiB). The 28 GiB pair (`conc5`, above) is the cap that holds for xinfer at N=4 with the
4 GiB hot cache. `XINFER_HOT_MB` (xinfer arm) and `OMLX_HOT_GB` (oMLX arm) were
added to the arm scripts for a labelled smaller-hot-cache comparison; default stays 4096 MB /
4GB.

### Pair `conc4` — 24 GiB rss guard (reference cap attempt; xinfer `44a76e88`)

| metric | xinfer | oMLX 0.8.8 |
| --- | --- | --- |
| outcome | **guard killed at 670 s** (peak 25.0 GiB = 26214400 kB) | **guard killed at 500 s** (peak 25.0 GiB) |
| accepted at kill / hour | 3/10, 16.11/h | 3/10, 21.60/h |
| requests / completed / failed | 39 / 34 / 5 | 39 / 36 / 3 |
| completion tokens | 4295 | 4413 |
| aggregate decode tok/s | 7.07 | 10.42 |
| TTFT median ms | 35541 | 24452 |
| reliability events | 4 missing_done + 5 request_error (reset at the kill) | 4 missing_done + 3 request_error |

Both engines exceed a 24 GiB cap at N=4 with 4 GiB hot caches; the cap is not usable for either
without shrinking the hot cache.

## Conclusion

## Conclusion

**Continuous batching landed and helped: at the 32 GiB cap xinfer went from 4/10 = 11.87
accepted/hour (LABS-19) to 5/10 = 14.73 (+24%), requests 58→62, decode 6.74→7.09 tok/s, with
TTFT unchanged (24.2→24.5 s median).** The 32-row qmm tile is the governing cost: mixing is only
a win if the tick fills whole tiles, so `server.tick` gives the prefilling lanes `k*chunk - r`
rows when r decode lanes ride along; instrumented mixed ticks are 944 ms (61 prefill + 3 decode)
vs 1063 ms serial (−11%), 4-lane prefills 3374 ms vs 3560 ms (−5%), decode-only ticks unchanged.
A naive mix (67 rows = 3 tiles = 1372 ms) is slower than serial; that is why the budget exists.

**Memory**: closed-slot KV caches are released after commit (`release_closed_cache`) and persisted
block payloads are no longer kept in RAM (`Store.entries` metadata only, ~2.3 GiB saved on a
90-block session). N=4 peak went from 29.0 GiB (LABS-19/conc3, pre-trim) to 28.0 GiB sample at
the 28 GiB guard (conc5, no kill). **24 GiB does not hold at N=4** for either engine with the
4 GiB hot cache: conc4 guard-killed xinfer at 25.0 GiB (670 s) and oMLX at 25.0 GiB (500 s).
The xinfer floor is weights ~19.1 GiB + hot cache 4 GiB + slot caches ~0.8 GiB + MLX freed-buffer
cache (2 GiB limit) + logits buffers. 28 GiB is the cap that holds; a 24 GiB fit needs the hot
cache lowered (`XINFER_HOT_MB=2048` / `OMLX_HOT_GB=2` are now available on the arm scripts).

**Still separating xinfer from oMLX** (same windows, conc3 and conc5):
- useful token rate (fresh prompt + completion)/wall: xinfer 44.0 / 41.0 tok/s vs oMLX 49.5 /
  44.7 (gap 11–12%, down from ~20% in LABS-19) — the engines now move nearly the same tokens in
  the same wall time;
- oMLX converts them into more turns and finished tasks: 76 requests and all 10 tasks finished
  (8 accepted at 32 GiB, 7 at 28 GiB) vs xinfer 58–62 requests and 6 finished (4–5 accepted),
  because per slot-second oMLX advances decode 4.37 tok/s vs xinfer 2.33 (conc3 4.37/2.20) and
  fresh prefill 33.0 vs 25.7 tok/s. xinfer's lockstep tick still makes every decode lane wait the
  full prefill tick (~0.94 s for a 61-row chunk while 3 lanes decode; 3.37 s for four 64-row
  chunks, giving 19 tok/s per slot), while oMLX's per-slot prompt_eval makes progress on all
  slots concurrently at a higher aggregate prefill rate than xinfer's measured qmm ceiling
  (76 tok/s for M=256–512 rows). Closing that needs a faster large-batch prefill/attention path
  (bigger chunk rows per tick at the same tile efficiency, or a fused/dequantized kernel), not
  more tick restructuring; its 64-token chunk at 2 tiles/64 rows is already tile-optimal.
- xinfer `unpack-repair` was accepted in conc3 (5th accepted) where LABS-19 had 4; turn counts
  per task still vary with the sampling stack (e.g. `unpack-write` loops without a write_file
  call under xinfer).
