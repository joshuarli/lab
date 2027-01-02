# LABS-17 sustained multi-agent coding workload: matched xinfer vs oMLX 0.8.8 run on m1-max

January 2, 2027 (UTC). Request 728eb603 (Xinfer captain; LABS-17, XINF-7). Harness, independent
grader and tasks are from [the design record](2027-01-02-xinfer-workload-design.md) (commit
`1068ddbd`; 10 tasks = 5 write-from-spec + 5 repair on the frozen XINF-0 fixture oracle,
N=4 sessions, max 10 turns/task, max_tokens 1024, wall budget 1200 s per arm, client-side
deadline). Host: m1-max (Apple M1 Max, 64 GB), the same checkpoint and pinned oMLX 0.8.8 build
(`~/.omlx/builds/5a4b2262…`, LABS-16 reference flags). Raw run logs: `2027-01-02-xinfer-workload-m1max-runs/`.

## Window and arms

Serialized GPU arms, 1-min load logged per arm (`load.log`, `queue.log`). Window 11:24–12:06Z,
load 2.8–4.4 throughout.

| run | arm | build | start–end UTC | load1 | status |
|---|---|---|---|---|---|
| run1 | xinfer | `e36402c6` | 11:24:35–11:25:49 | 3.25–3.52 | **server crashed** on first UTF-8 output (see bug) |
| run1 | oMLX | 0.8.8 | 11:25:49–11:35:21 | 3.52–4.33 | completed; server killed by rss guard at the end |
| run2 | xinfer | `bc690ab0` (fix) | 11:35:22–11:55:49 | 4.33–3.68 | completed (budget exhausted) |
| run3 | oMLX | 0.8.8 | 11:55:51–12:05:46 | 3.68–2.78 | completed; server killed by rss guard at the end |

The matched pair is **run2 (xinfer) vs run3 (oMLX)**, back-to-back in one quiet window with the
same budget (1200 s), N=4, tasks and grader. xinfer `serve_glimmer` args: `100000000 100000000
2048 8 512 512 4096 4` (block 512 default, hot 4096 MB, 4 concurrent slots — `e36402c6` added
the slots argv; the earlier 64-request chat cap would have stopped the server mid-workload).

## Server bug found by the workload (fixed, `bc690ab0` + `f36181d4`)

run1's xinfer arm crashed the server on the first turn: `generation.xsh:203 partial_suffix_len`
did `text.byte_slice(n - size, size)` for every suffix size; the model's first reasoning tokens
contained a multi-byte UTF-8 character, so `n - size` landed inside it and the pure function
raised `text-byte-slice: slice must align to UTF-8 boundaries`, killing the server tick. The
four in-flight streams ended without `[DONE]` (4 `missing_done_marker`), the next six requests
hit connection refused (`request_error`), run1 xinfer: 0/10 accepted, 67.7 s, 22 tokens.

Fix: byte-wise prefix comparison without slicing in `generation.partial_suffix_len` and the
audited siblings that had the same hazard (`generation.stop_suffix_len`,
`generation.recipient_from_head`, `server.think_feed` partial-marker scan,
`server.to_recipient`). Gates: stage3 gains a `utf8-multibyte` channel fixture (split marker +
em dash/CJK), stage4 gains a think-splitter UTF-8 case (split `<think>` marker, suffix inside a
multi-byte character) and an `extract_tool_calls` check with a multi-byte header before `to=`.
sentry CPU gates (stage3/4/5, http_transport 23, template, bf16, sdpa, memory_guard, ceiling)
pass on the fixed build; xinfer rerun (run2) ran 24 turns, 20 completed, 0 request errors.

## Results (matched pair, run2 xinfer vs run3 oMLX; same grader, fresh oracle seed)

| metric | xinfer (hot 4096, block 512, 4 slots) | oMLX 0.8.8 (hot 4 GB, 4 concurrent) |
|---|---|---|
| **accepted tasks / 10** | **1** (`visible-repair`) | **3** (`heads-write`, `visible-repair`, `heads-repair`) |
| **accepted per machine-hour** | **2.95** | **18.33** (run1: 19.08) |
| elapsed s (budget 1200) | 1221.3 (budget exhausted at deadline) | 589.3 (tasks finished before deadline) |
| requests / completed / failed | 24 / 20 / 0 (4 aborted at budget) | 40 / 37 / 3 (failed at guard kill) |
| completion tokens | 3080 | 4739 |
| aggregate decode tok/s (union of decode windows) | **2.65** | **11.23** (run1: 9.24) |
| effective tok/s (union of active request windows) | 2.83 | 8.04 |
| wall tok/s | 2.52 | 8.04 |
| TTFT ms median / p90 / max | 97927 / 196870 / 233453 (n=21) | 35010 / 82560 / 95043 (n=33) |
| first-turn TTFT median | 64895 | 33174 |
| continuation TTFT median | 115371 | 36055 |
| tool calls executed | 21 (all ok) | 30 (all ok) |
| peak RSS (`rss_guard` phys_footprint) | 24.0 GB (24 GiB = 24576 MB, at cap; not killed) | 25.0 GiB (25600 MB, **over the 24 GiB guard cap → rss guard killed the server**) |
| reliability events | 8: `budget_abort` 4, `request_aborted_budget` 4 | 7: `missing_done_marker` 4 (streamed usage-only chunk before kill), `request_error` 3 (connection refused after kill) |
| oMLX `cached_tokens` reported | n/a (xinfer usage has no cached field) | 79681 / 105244 prompt tokens |

Per-task states: xinfer `visible-repair` done (accepted), `heads-write`/`layout-repair`/
`unpack-write`/`layers-write` cancelled by the wall deadline, 5 tasks not started. oMLX
7 tasks done, 3 failed at the guard kill (`unpack-repair`, `visible-write`, `layers-repair`),
all three only had turn 1; 7/10 tasks had done writing before the kill (3 accepted, 4 rejected by
the oracle).

## Where xinfer loses time at N=4

- **Concurrent prefill is serialized per lane, one 64-token chunk per tick**: first-turn TTFT is
  64.9 s for four ~1.1K prompts (four lanes each prefilling a chunk per tick), and continuation
  TTFT median 115 s for prompts of 1.7–4.7K tokens that a single stream prefills at 60–76 tok/s.
- **Batched decode is slow**: the 4-lane `decode_batch` (per-lane q/k/v slices, RoPE, ring
  updates, per-lane host logits read) yields 2.65 aggregate decode tok/s against 14–15 tok/s for
  one stream — 5–6x below the single-stream rate, while oMLX keeps 11.2 aggregate at N=4.
- **Per-turn decode rate median 2.06 tok/s** (xinfer) vs 5.02 tok/s (oMLX) on the same task mix.
- Outcome: xinfer completes 5 tasks in the 1200 s budget (24 turns, 3080 tokens) and lands 1
  accepted (2.95/h); oMLX completes 7 tasks in 589 s (40 turns, 4739 tokens) and lands 3
  accepted (18.33/h) before hitting the memory cap.
- Both engines reach the 24 GiB guard cap at N=4 with 3–5K token prompts: xinfer peaks at 24.0
  GiB (not over), oMLX reaches 25.0 GiB and is killed by the guard in both oMLX runs (the last
  3 tasks fail with connection refused). The cap dominates the tail of the oMLX arm; a larger cap
  (e.g. 32 GiB on the 64 GiB host) or a lower N would let oMLX finish all 10 tasks. Recorded as
  observed, both arms ran under the identical 24 GiB guard.

## Conclusion

The workload exposed one real xinfer server bug (UTF-8 boundary crash, fixed with gate cases) and
produces the first sustained multi-agent measurement: **accepted tasks/hour 2.95 (xinfer) vs
18.33 (oMLX)**, aggregate decode **2.65 vs 11.23 tok/s**, median TTFT **97.9 s vs 35.0 s**, peak
**24.0 vs 25.0 GiB** (cap 24 GiB, oMLX killed at the end). The gap is the server's concurrent
path (batched decode and per-lane chunked prefill), not the hot cache: it is the next LABS-15/17
lever (batch prefill chunks across lanes in one forward, and a device-batched decode loop).
