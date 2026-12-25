# XINF-1 native tensor substrate · 2026-12-25

Follows [LAB-2](../../../docs/research/LAB-2-xinfer.md) and the
[registered XINF-1 closing set](2026-12-25-xinfer-xinf1.md). XINF-0 closed
with the [rehearsal record](2026-12-25-xinfer-rehearsal.md).

## Delivered

- `xinfer/native/tensor.rs`: explicit `cpu`/`gpu` device, `from_u32`,
  `from_le_bytes`, `load_safetensors`, `shape`/`dtype`/`device`, lazy `add`,
  `sub`, `mul`, `div`, `matmul`, `scale`, `astype`, `reshape`, `transpose`,
  `broadcast_to`, `slice`, `concatenate`, `negative`, `exp`, `log`, `sqrt`,
  `tanh`, `sigmoid`, `sum`, `max`, `argmax`, affine `dequantize` and
  `quantized_matmul`, `eval`, `read_f32`, `read_u32`, `close`.
  Readback walks live MLX strides so transposed, broadcast and sliced views
  return exact values. Affine bits are restricted to 4/5/6 with mode `affine`.
  `load_safetensors` validates the safetensors container generically (header
  length, bounded JSON parse, dtypes, shapes, offsets, alignment and overlap)
  before MLX loads lazy tensors into a name map.
- `xinfer/native/xsh.patch`: registers the new `RuntimeOp`s, signatures, docs
  and the lowered module-call route; no model-specific operation.
- `xinfer/native/stage1.xsh`, `stage1.sh`, `stage1_oracle.py` and
  `make xinfer-native-stage1-cpu` / `make xinfer-native-stage1-metal`: fixed
  trusted test script, macOS sandbox runner and independent Python scalar
  oracle outside candidate execution.

## Results · passed

Built offline from the pinned XSH 5490e600 archive and MLX 0.32.5 wheel on
Darwin arm64 with the pinned nightly (build log: 2m 39s first full pair, later
incremental). Build inputs and binaries verified by `shasum -a 256 -c`:

```text
42dd32fee9f5ed00fa02dc5ba1f0c03baa9e9e0aa1f214788caa2c9b1d66fcd6  xinfer/native/tensor.rs
a336b6c8af7412197e617e1a05c59ccd00a3e8cc6ca58b6d6b808763b801cb85  xinfer/native/xsh.patch
d9423ced1cdd4c9c0c1767137664cb79318c17042afdde2b7ea48cccd7bd8d58  target/debug/xsh
bd230bf88dcb77337fd1cafbc993249b0c60137232c13a0ec32547e35c5d5a42  target/debug/xsht
```

- `make xinfer-native-check`: `0/boundary/mlx-c-link passed` and
  `0/boundary/xsh-tensor-lifetime passed`. The four negative checker controls
  still reject invalid programs with exact codes; witness updated for the
  explicit device argument.
- `make xinfer-native-stage1-cpu`: 117 emitted cases, all 10 XINF-1 CPU
  identities passed: `1/cpu/handles`, `shape-dtype`, `errors`, `lazy-eval`,
  `streams`, `safetensors`, `malformed-shards`, `affine4`, `affine5`,
  `affine6`; `oracle: all groups passed`. Runs inside the macOS sandbox with
  network, writes and forks denied.
- `make xinfer-native-stage1-metal` (manual only, executed once):
  118 emitted cases and all 6 Metal identities passed: `1/metal/handles`,
  `streams`, `affine4`, `affine5`, `affine6`, `production-shapes`;
  `oracle: all groups passed`. Same trusted script on the explicit GPU stream,
  compared against the same independent Python scalar oracle; no timing or
  performance claim.

Defects found and fixed during the proof before acceptance: transposed,
broadcast and sliced readback needed live MLX strides; affine bits are now
limited to 4/5/6; `from_f32`, `from_u32`, `from_le_bytes` and
`load_safetensors` copy to the requested GPU stream (`mlx_copy`) so a `gpu`
tensor is not merely a label on a CPU constant; overlapping and misaligned
safetensors offsets needed an explicit generic container validator because
MLX's loader accepts them; empty zero-length safetensors ranges do not count
as overlap. No real checkpoint, prompt or generated token was loaded or
produced; zero paid calls.

Review findings resolved before acceptance: rank-0 reductions now read
back through a zero-rank stride path; `from_le_bytes` copies unaligned bytes
into aligned element storage; `quantized_matmul` validates FP32 activations;
the safetensors validator requires contiguous payload coverage, rejects
duplicate keys without quadratic scans and accepts empty ranges; every stream
is verified against MLX's reported device type so device labels cannot be
tautological; `load_safetensors` takes an `FsRoot` capability plus a validated
`RelPath`; stage1 files are pinned in the `built` manifest and the CPU stage
runs under the default `make xinfer-native-check`; oracle tolerance is the
registered larger-of rule and empty ranges group with malformed inputs. Oracle
self-test and all gates pass after the fixes.

Limitations: CPU and Metal proofs use synthetic inputs only and grant no
checkpoint, tokenizer, cache, server or real-logit credit. The Metal gate is
manual-only pending XINF-2. The bridge still accepts raw host `Path` only
through `FsRoot`; `from_f32` and `from_u32` copy host lists into tensors and
do not accept external memory views.
