# Reproducing XTS Algorithmic Performance Campaign

All receipts in this directory compare unmodified `laputa-systems/xts` at `30a7cf86b62256e371e764435032f1cf397af259` against the 6-patch donor stack (`733fe1381f42243b24f318403837ebb5ec896adb`) using pinned shipping musl `xsh`/`xsht` (`aeff83c035399a6307d40ce36be9f29fb9f8ff1a`), official Bun `1.5.0`, and `tsc 7.1.2`.

## 1. Apply the 6-patch donor stack to a disposable XTS worktree

```bash
git -C /path/to/xts worktree add --detach /tmp/xts-perf-opt 30a7cf86b62256e371e764435032f1cf397af259
git -C /tmp/xts-perf-opt am \
  /path/to/lab/experiments/singularity/xts-algorithmic-performance/patches/0001-*.patch \
  /path/to/lab/experiments/singularity/xts-algorithmic-performance/patches/0002-*.patch \
  /path/to/lab/experiments/singularity/xts-algorithmic-performance/patches/0003-*.patch \
  /path/to/lab/experiments/singularity/xts-algorithmic-performance/patches/0004-*.patch \
  /path/to/lab/experiments/singularity/xts-algorithmic-performance/patches/0005-*.patch \
  /path/to/lab/experiments/singularity/xts-algorithmic-performance/patches/0006-*.patch
```

Expected tree SHA: `9b9b9ec3d9a8734f50ab6d9c5d0527124cab6e24`.

## 2. Verify full repository conformance (45/45 + 131-file `xsht check`)

```bash
PATH="/path/to/xts/.work/tools:$PATH" XSH_MODULE_PATH="." \
  xsht check src dev tests bench
```

Run every check under `buildlib.toml` `[profiles.conformance]` plus `commonjs` (45 total checks, with `xsh` on `PATH` for `dev/controls.xsh`).

## 3. Run matched scaling and real-consumer benchmarks

```bash
python3 xts_scaling_and_perf.py \
  --xts-root /path/to/xts-tree \
  --xsh-bin /path/to/xts/.work/tools/xsh \
  --xsht-bin /path/to/xts/.work/tools/xsht \
  --lib-dir /path/to/xts/.work/tmp/climb/package/lib \
  --voxl-dir /path/to/voxl \
  --stuff-dir /path/to/stuff \
  --env-cache-dir /path/to/env-cache \
  --rounds 3 \
  --only scaling,consumers \
  --tag optimized-733fe13 \
  --out /tmp/optimized.json
```

## 4. Run XTS `#91` Bun 1.5.0 equivalent-work harness (trusted prepared cache)

Pass `--warmups 2` so `XSH_PREPARED_CACHE` reaches `proof=trusted` before timed round 1:

```bash
PATH="/path/to/xts/.work/tools:$PATH" XSH_MODULE_PATH="." \
  xsh dev/perf/xsh-bun-equivalent.xsh -- \
  --only warm,startup --warmups 2 \
  --bun /path/to/bun-1.5.0/bun-linux-x64/bun \
  --xsh /path/to/xts/.work/tools/xsh \
  --xsht /path/to/xts/.work/tools/xsht \
  --json /tmp/bun-equiv.json
```

## 5. Run byte-parity, `XTS_ENV_CACHE` v8 qualification, and `tsc 7.1.2` incumbent timing

```bash
python3 run_parity_cache_tsc.py
```

## 6. Offline receipt integrity verification

```bash
python3 verify_receipts.py
```

Expected final line: `ALL CHECKS PASSED`.
