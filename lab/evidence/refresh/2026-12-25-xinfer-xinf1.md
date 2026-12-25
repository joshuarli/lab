# XINF-1 closing set · 2026-12-25

Registered before XINF-1 implementation. Follows
[LAB-2](../../../docs/research/LAB-2-xinfer.md) and the
[XINF-0 closure](2026-12-25-xinfer-rehearsal.md). The ledger identity list is
fixed in [cases.txt](../../../xinfer/cases.txt); this file maps every XINF-1
identity to a check and a proof obligation. No identity may be dropped.

## Scope

Generic native tensor substrate, no checkpoint, no model. XSH owns graphs and
policy; the lab-local native bridge owns only tensor mechanisms. Synthetic
inputs only. CPU differential proof uses an independent Python scalar oracle
outside candidate execution; Metal microproofs run only inside the trusted
native harness after CPU proof, one GPU job at a time.

## Identity mapping

| Identity | Check | Proof |
| --- | --- | --- |
| `1/cpu/handles` | `xinfer/native/stage1.xsh` handle transcript | create, alias, close, double close error, stale alias error, scope release, distinct identity; non-handle and pure-effect use are rejected statically by the checker |
| `1/cpu/shape-dtype` | transcript + Python scalar oracle | ranks 1..32 and 33, positive dims, zero dim, product overflow, dtype round trip f32/f16/bf16/u32, readback dtype rule, shape metadata |
| `1/cpu/errors` | transcript error codes | runtime-reachable `tensor-*` codes produced by public calls (rank, shape, size, count, nonfinite, device, dtype, buffer, mismatch, axis, slice, mode, pending, closed, op); evaluator usable after an error. Owner/thread/handle/list faults need a foreign evaluator or untyped handle and are statically rejected from typed XSH |
| `1/cpu/lazy-eval` | transcript + oracle | pending read fails; chain evaluates once; operands closed before eval; double eval stable; seeded elementwise chain equals oracle |
| `1/cpu/streams` | transcript | CPU stream explicit; no implicit GPU choice; synchronize; repeated evals stable |
| `1/cpu/safetensors` | `tensor.load_safetensors` + oracle | valid synthetic safetensors container loaded into lazy tensors whose names, dtypes, shapes and values equal the oracle |
| `1/cpu/malformed-shards` | `tensor.load_safetensors` negative rows | truncated, bad header length, malformed JSON, out-of-bounds offsets, unsupported dtype, size mismatch, overlapping offsets, hole, trailing payload, duplicate header key, empty and missing files rejected; a valid zero-length range is accepted; escapes are rejected statically by the RelPath type and rechecked by the bridge |
| `1/cpu/affine4` | oracle + native | entry layout, `bits+scale+bias` counts, dequantize and quantized matmul for 4-bit groups of 64 |
| `1/cpu/affine5` | same | 5-bit fields across byte boundaries, including production widths (6656, 19968) on small rows |
| `1/cpu/affine6` | same | 6-bit fields and head-sized rows |
| `1/metal/handles` | trusted Metal microproof | same handle/lifetime transcript on GPU stream |
| `1/metal/streams` | trusted Metal microproof | explicit GPU stream, synchronize, repeated eval stability |
| `1/metal/affine4` | trusted Metal microproof | quantized matmul equals CPU proof within registered tolerance |
| `1/metal/affine5` | trusted Metal microproof | same for 5-bit |
| `1/metal/affine6` | trusted Metal microproof | same for 6-bit |
| `1/metal/production-shapes` | trusted Metal microproof | production-shaped synthetic matmul and 64-group affine operands |

## Pre-registered numeric tolerances

- Integer bit unpacking, offsets, shapes, error codes: exact.
- FP32 elementwise ops: exact where inputs are exactly representable and the
  operation is a single IEEE op; otherwise absolute 1e-6 or relative 1e-5,
  whichever is larger. Any non-finite result is rejected.
- Quantized dequantize / matmul: synthetic scales and biases are powers of two
  and integer codes/inputs, so every product and partial sum is exact in FP32
  below the 24-bit integer range; compare exactly against the Python scalar
  reference. Packed word lists and group counts are exact. Any non-exact or
  non-finite result fails.
- Metal microproofs: compare to the CPU proof with the same tolerances, and
  require argmax agreement only when the reference margin exceeds the
  tolerance.

## Acceptance mechanics

- `xinfer/native/stage1.xsh` is trusted fixed test code beside `witness.xsh`;
  `xinfer/native/stage1_oracle.py` holds the independent scalar oracle and
  fixture generator. `build.sh` records their digests in the `built` manifest
  and every gate verifies that manifest before running.
- `make xinfer-native-stage1-cpu` runs the CPU identities in the same macOS
  sandbox as the boundary gate and fails on any mismatch.
- `make xinfer-native-stage1-metal` is manual-only until CPU identities pass;
  it records its transcript under `.work/tmp` and is never part of default
  checks for other work.
- `make xinfer-native-check` runs the boundary witnesses, negative controls
  and the CPU stage1 identities together, so stage1 regressions fail the
  default native gate.
- The independent Python scalar oracle under `xinfer/` is tooling only; it
  never runs inside candidate execution.
