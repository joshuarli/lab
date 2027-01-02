# Lever 1: async-eval decode pipeline and device-side token gather (XINF-7)

January 2, 2027 (UTC). Request 25e5e832 (Xinfer captain, XINF-7 decode parity). Follows the
[decode parity split](2027-01-02-xinfer-decode-parity.md): the 2K/16K decode gap against oMLX
0.8.8 (61-62 ms/token) is ~15 ms of serial XSH graph build per token plus ~5-6 ms of sliding-KV
copies and ~4-5 ms of norms. This record covers the first lever only.

## Change

- `tensor.rs` / `xsh.patch`: `mlx_take_axis` (`tensor.take`), `mlx_async_eval` over a tensor list
  (`tensor.async_eval`), and `tensor.wait` (waits for that tensor's own event only, no stream
  synchronize). `eval` is unchanged and still synchronizes.
- `generation.xsh`: `forward_core` factors the lazy layer stack out of `forward_cached`;
  `forward_step_device` takes the token as a `[1]` u32 device tensor, gathers the quantized
  embedding row with `tensor.take` and returns lazy `argmax` + f32 logits tensors (`Step`).
  `decode_pipelined` is the greedy decode loop: it schedules step N with
  `tensor.async_eval([logits, argmax])`, then builds step N+1 from step N's device argmax and
  schedules it before waiting only for step N's argmax (read to the host for output and
  stop-token checks). `run_generation` uses it only for teacher-free temperature-0 runs; the
  serial `forward_cached`/host-token path stays for prefill, chunked prefill, teacher and
  sampling.

## Same-host A/B (m1-max, Glimmer 1.5 30B oQ4e, embedded-argmax greedy, 3 rounds interleaved)

Probes: `2027-01-02-xinfer-lever1-{xsh,old-xsh}.xsh`, `2027-01-02-xinfer-lever1-py.py`, driver
`2027-01-02-xinfer-lever1-ab.sh`. Both xinfer arms run the same start token (42) on fresh
zero-filled caches at the target offset; each timed arm reports steady-state steps (3 warm decode
steps excluded) after a full-window load. 1-min load 9.0-11.7 during the window.

| arm (ms/token) | 2K offset (rounds) | 16K offset (rounds) | median 2K / 16K |
|---|---|---|---|
| xinfer `forward_cached` serial (master code) | 84.2, 85.0, 93.0 | 87.3, 87.8, 85.2 | 85.0 / 87.3 |
| xinfer `decode_pipelined` (this lever) | 72.5, 86.4*, 71.7 | 77.3, 75.8, 77.0 | **72.5 / 77.0** |
| stock MLX serial | 67.7, 65.1, 64.8 | 67.4, 67.4, 68.6 | 65.1 / 67.4 |
| stock MLX pipelined (`GenerationBatch._step` style) | 61.4, 61.2, 61.3 | 64.4, 64.0, 65.3 | 61.3 / 64.2 |

\* round 2 with load 11.0; the same arm measured 71.7-72.5 ms in the other rounds and
70.8-72.4 ms in earlier single probes. Exactness was checked in every round: greedy tokens equal,
last token equal, and final logits row bit-identical (`logits_max_diff 0.0`, 202048 values) at both
2K and 16K. The serial arm through the new code measured 81.7-83.0 / 86.5-89.5 ms, unchanged
within noise.

Effect: **85.0 -> 72.5 ms/token at 2K (-12.5 ms, -14.7%, 11.8 -> 13.8 tok/s)** and
**87.3 -> 77.0 ms/token at 16K (-10.3 ms, -11.8%, 11.5 -> 13.0 tok/s)** in the same window. The
pipeline now hides the ~13-15 ms XSH graph build behind the GPU step; the residual ~11 ms over
stock MLX pipelined is the sliding-KV copies and norm/elementwise work (levers 2-3).

## Gates

- sentry (M5 Max, CPU): `xsht check generation.xsh`; `stage1.sh cpu`, `stage2.sh cpu`,
  `stage3.sh cpu` (greedy, cancel-restart decode and the teacher-free stop cases now run through
  `decode_pipelined`, all exact), `stage4.sh cpu`, `stage5.sh cpu`, `check.sh`
  (0/boundary), `glimmer_bf16_test.sh` (0 failures, max diff 5e-7), `tensor_sdpa_test.sh`
  (0 failures, 536 values), `memory_guard_test.sh`, `ceiling_test.sh`, `http_transport_test.sh`,
  `glimmer_template_test.sh`. `glimmer_protocol_test.sh`/`glimmer_tokenizer_test.sh` need the
  pinned metadata under `.work/tmp/x6/hf`, which is only staged on m1-max.
- m1-max (Metal): `stage3.sh gpu` (cached-equivalence, batched-equivalence),
  `stage4.sh gpu` (native-loop, multi-turn), `stage5.sh gpu` (server-restart, hot-equivalence,
  ssd-equivalence) all pass. Kit rebuilt on sentry with the regenerated
  `xinfer/native/xsh.patch`; `built` manifest refreshed.
