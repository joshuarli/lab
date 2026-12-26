# XINF-7 proposal: optimize generic XSH runtime overhead first

2026-12-26. Proposal only; XINF-7 is not started. Written at the XINF-6 close-out
on the principal's steering (67d95cde, 5eec0b9b). It supersedes nothing in
[LAB-2](../../../docs/research/LAB-2-xinfer.md#milestones); XINF-7 still needs the
owner's acceptance of XINF-6 and an explicit start.

## Constraint

- Optimize XSH itself wherever the bottleneck is generic runtime overhead:
  typed arrays, tensor dispatch, allocation, graph construction and compiled
  execution. xinfer is the driver workload; the fixes belong to the generic
  runtime and tensor bridge.
- Extract reduced, weight-free benchmarks for each confirmed bottleneck so the
  optimization hillclimb stays predominantly offline. Real Glimmer runs stay
  milestone proofs and final confirmation.
- Do not move model-specific logic into Rust.
- Do not replace MLX kernels without compelling measured evidence. Match plain
  MLX BF16 before pursuing more ambitious kernel work.
- Backend boundary: keep the generic tensor contract free of MLX-specific
  details (a typed tensor backend contract; portable XSH inference engine and
  inference policy; platform-specific numerical backends — macOS MLX/Metal now,
  future Linux CPU/SIMD and Linux GPU Vulkan/CUDA). Do not implement another
  backend yet. No portability abstraction inside hot numerical kernels and no
  model-specific logic buried in backends. On macOS, match native MLX
  performance before considering a direct Metal backend.

## Baseline (release build, pinned Glimmer 1.5 30B oQ4e, Metal)

Recorded in [the release record](2026-12-26-xinfer-release.md) and
`2026-12-26-xinfer-speed-*.{json,jsonl}`. The host was shared and loaded, so the
numbers are upper bounds and not a clean benchmark; the ratio direction is
consistent across rows: xinfer decode is about one third of FP32 MLX and well
below BF16 MLX, and prefill is 1.5–8x slower than BF16 MLX.

| case | xinfer prefill | MLX BF16 prefill | xinfer decode | MLX BF16 decode |
| --- | --- | --- | --- | --- |
| 2k/64 (2261 tokens) | 127.1 | 192.4 | 5.5 | 19.7 |
| 2k/512 | 110.7 | 525.3 | 5.0 | 16.0 |
| 8k/64 (8261 tokens) | 156.7 | 389.8 | 1.4 | 3.9 |
| 8k/512 | 77.9 | 636.8 | 1.6 | 18.7 |

Plain MLX BF16 reads ~329 GB/s at 19.7 decode tok/s over 16.71 GB of weights,
at least Blood's reported ~316 GB/s, so Metal kernel efficiency is not the
first target: plain MLX uses the same Metal backend and is much faster, which
points at the surrounding execution machinery.

## Named hypotheses (not individually profiled yet)

1. **Per-op stream wrapper.** `tensor.rs`'s `with_stream()` obtains a default
   stream handle, queries and validates its device, dispatches the op, then
   frees the stream — for every tensor op, thousands per token. Test: count the
   FFI round trips per token and compare a weight-free op loop against calling
   MLX directly.
2. **XSH interpreter dispatch per tensor op.** Argument marshalling, value
   construction, resource-owner checks and opcode dispatch run in the generic
   runtime for every op. Test: dispatch-only loop of tiny ops on tiny shapes
   against a direct C call.
3. **Tensor handle allocation and bookkeeping.** Every op pushes a host
   capability entry, clones an Arc owner and builds map entries. Test:
   allocation and handle churn on a fixed-shape op loop.
4. **Explicit attention-mask construction and full score materialisation.**
   `glimmer.xsh` builds `seq x seq` mask lists, and `forward_cached` builds a
   fresh chunk mask per layer and tick; full-attention layers materialise the
   whole score matrix. Test: weight-free attention microbenchmark comparing
   mask building plus generic ops against `tensor.sdpa` with causal or
   windowed modes (full-attention layers can use the causal mode; chunk masks
   can be reused across layers).
5. **KV cache concatenation per step.** `forward_cached` rebuilds the full
   key/value tensor with `concatenate` on every chunk and decode token. Test:
   weight-free KV append benchmark at increasing context lengths against an
   in-place cache update primitive (a generic tensor append/slice-write op).
6. **Graph construction and compilation.** Each XSH call builds a fresh MLX
   lazy graph, with no compiled execution path. Test: repeated identical-shape
   graph build and eval in XSH versus MLX compiled callables; measure build
   time versus evaluation time per tick.
7. **Unnecessary sync and readback.** Each tick reads back the last-row logits
   after `eval`; intermediate record/trace paths and prefill chunks may sync
   more than once. Test: count `eval`/`synchronize` calls per token.

## Reduced weight-free benchmarks to extract

Each confirmed bottleneck gets a reduced, deterministic, weight-free benchmark
under `xinfer/` (tiny synthetic config and tensors, no Glimmer checkpoint, no
MLX weights): fixed op loops, chunk-mask and attention microbenchmarks, KV
append scaling, graph-build/eval split and per-op FFI counters. They run
offline on Metal or CPU and report operation counts, allocations and time so
the hillclimb can iterate without restoring the 30B checkpoint. The real
Glimmer release sessions remain the milestone proof and final confirmation.

## Proposed order (for authorization)

1. Instrument and extract the reduced benchmarks; attribute the decode and
   prefill time to the hypotheses above.
2. Fix generic runtime and tensor-bridge overheads in measured order, keeping
   the tensor contract generic and MLX-native kernels untouched.
3. Re-measure release xinfer against plain MLX BF16 (same prompts and chunk
   sizes, serialized GPU); iterate until decode and prefill match MLX BF16
   within measurement noise, with memory guard behavior recorded.
4. Only then evaluate further kernel or backend work against measured evidence.

## Exit criteria (proposed)

- Decode and prefill within noise of plain MLX BF16 on the pinned checkpoint at
  2k and 8k prompts, with the full-graph bit-exactness and chunked-path
  tolerance gates still passing, and no model-specific logic added to Rust.
