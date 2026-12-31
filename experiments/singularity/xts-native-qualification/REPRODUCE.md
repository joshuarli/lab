# Reproducing Native XTS Qualification (Milestones A & B)

All scripts in this directory are deterministic, self-contained Python 3 harnesses.

## 0. Offline Receipt Verification (Zero External Tooling Required)

```sh
python3 experiments/singularity/xts-native-qualification/verify_receipts.py
```

Verifies every receipt's SHA-256 against `receipts/RECEIPTS.sha256`, checks 8/8 native parity booleans, 256 dispatched native functions, 10/10 Cache v7 checks on both ordinary and native engines, cross-engine v7 artifact byte identity, verified `proof=trusted` prepared-cache warmup receipts, coverage unlock monotonicity, and exported patch integrity.

## 1. Prerequisites

- Clean `laputa-systems/xts` checkout at `3b56d5c8b70bda657be2e2af2ca005edd715d965` with pinned `aeff83c0` tools acquired via `dev/acquire` into `.work/tools/{xsh,xsht}` and Microsoft TypeScript `7.1.2` Linux x64 (`@typescript/typescript-linux-x64-7.1.2.tgz`, SHA-256 `aebf2043dea481bfe914e5c5243c3cd988ab3b390a12340de0f96583938e866`) extracted into `.work/tmp/climb/package/lib/`.
- Clean `laputa-systems/xsh` checkout at `93c3c8301446b4137618ece5aa8d296d49145a2a` built with:
  ```sh
  cargo build --locked --profile verification -p xsh --features native-lex --bin xsh --bin native-lex
  ```
- Detached `voxl` worktree at `11102c1988737199b3320958dabb30046d66a815`.

## 2. Package & Build Unmodified Native XTS

```sh
XSH_MODULE_PATH=. /path/to/xsh/target/verification/native-lex package \
  src/xts.xsh /tmp/native-xts-pkg-unmodified > /tmp/native-xts-pkg-unmodified.stdout

XSH_NATIVE_PACKAGE=/tmp/native-xts-pkg-unmodified \
  cargo build --locked --profile verification -p xsh --features native-lex --bin native-program
```

## 3. Milestone A — Observer Audit & Patch Verification

Apply `patches/0001-feat-checker-add-typed-unresolved-observer-and-check.patch` to a clean worktree of `xts@3b56d5c8`, then run:

```sh
XSH_MODULE_PATH=. .work/tools/xsht check src dev tests bench
XSH_MODULE_PATH=. .work/tools/xsh dev/smoke.xsh
XSH_MODULE_PATH=. .work/tools/xsh tests/unresolved_observer.xsh
XSH_MODULE_PATH=. .work/tools/xsh tests/environment_cache.xsh
python3 experiments/singularity/xts-native-qualification/xts_check_json_audit.py \
  --xts-wt /path/to/patched-xts-wt \
  --xsh-bin /path/to/xts/.work/tools/xsh \
  --lib-dir /path/to/climb/package/lib \
  --voxl-dir /path/to/voxl-11102c1 \
  --out receipts/unresolved-ops-census.json
```

## 4. Milestone A — Cache v7 Qualification (Ordinary & Native)

```sh
python3 experiments/singularity/xts-native-qualification/xts_cache_v7_qual.py \
  --xts-root /path/to/xts \
  --xsh-bin /path/to/xts/.work/tools/xsh \
  --lib-dir /path/to/climb/package/lib \
  --out receipts/cache-v7-ordinary-aeff83c0.json

python3 experiments/singularity/xts-native-qualification/xts_cache_v7_qual.py \
  --xts-root /path/to/xts \
  --xsh-bin /path/to/xsh/target/verification/xsh \
  --native-bin /path/to/xts-native-unmodified \
  --lib-dir /path/to/climb/package/lib \
  --out receipts/cache-v7-native-unmodified.json
```

## 5. Milestone B — Parity, Dispatch Witness, Quiet Alternating A/B & Coverage

```sh
# 1. Alternating A/B benchmarks (pre-warm XTS_ENV_CACHE first for Stuff + Mitt)
python3 -u experiments/singularity/xts-native-qualification/xts_native_qual.py \
  --xts-root /path/to/xts \
  --xsh-bin /path/to/xsh/target/verification/xsh \
  --native-bin /path/to/xts-native-unmodified \
  --lib-dir /path/to/climb/package/lib \
  --tsc-bin /path/to/climb/package/lib/tsc \
  --rounds 3 --skip-parity \
  --workloads stuff-check-clean,mitt-check-clean,tinyspy-check-clean \
  --env-cache-dir /tmp/bench-env-cache \
  --dispatch-log receipts/native-unmodified-dispatch.tsv \
  --out receipts/native-unmodified-ab-check.json

python3 -u experiments/singularity/xts-native-qualification/xts_native_qual.py \
  --xts-root /path/to/xts \
  --xsh-bin /path/to/xsh/target/verification/xsh \
  --native-bin /path/to/xts-native-unmodified \
  --lib-dir /path/to/climb/package/lib \
  --voxl-dir /path/to/voxl-11102c1 \
  --bun-bin /usr/local/bun/bin/bun \
  --rounds 3 --skip-parity \
  --workloads stuff-worker-transpile,voxl-bundle-client \
  --env-cache-dir /tmp/bench-env-cache \
  --dispatch-log receipts/native-unmodified-dispatch.tsv \
  --out receipts/native-unmodified-ab-emit.json

# 2. Profile-weighted exclusive coverage + transitive blocker queue
python3 experiments/singularity/xts-native-qualification/xts_coverage.py \
  --compiled-rs /tmp/native-xts-pkg-unmodified/compiled.rs \
  --package-stdout /tmp/native-xts-pkg-unmodified.stdout \
  --profile profile-stuff-check-clean.json \
  --dispatch-tsv receipts/native-unmodified-dispatch.tsv \
  --out receipts/coverage-stuff-check-clean.json
```
