# Reproducing `xts-native-startup-and-production`

All receipts in this directory were recorded on `2026-12-29` on a 4-vCPU GNU Linux x86-64 devbox (`Linux 6.18.65`, `rustc 1.100.0`, Cargo `--profile verification`). They are explicitly labeled **GNU verification-profile** measurements, separate from shipping musl/Crabc static PIE qualification (which waits on Dot's current revision-bound runtime kit).

## 0. Offline Receipt Verification (Zero External Dependencies)

```bash
python3 experiments/singularity/xts-native-startup-and-production/verify_receipts.py
```

Verifies every SHA-256 in `RECEIPTS.sha256`, every parity/census/dispatch invariant, Milestone C downstream oracle pass + negative-control rejection, direct in-process startup attribution invariants, embedded-proof safety controls, Cache v7 10/10 invariants + cross-engine byte-identity, A/B medians and noise flags, and exported donor patch integrity.

## 1. Pinned Repository Revisions

- `laputa-systems/xts`: `2a38f877116e6481f5c525f75a7c9a00d875db9a`
- `laputa-systems/xsh`: `0a7fcdc96024a503284df6a764bdc32c0b067d33`
- `laputa-systems/stuff`: `2979593b82cc7280888c4ec5305a23d3bee3ba47`
- `voxl` fixture pin: `11102c1`
- `tsc`: `7.1.2` (`linux-x64`, SHA-256 `f76823e3c40a8aa7536129bb806afdc6d5c4ecde6d59cf5f275940ad5bc9176f`)
- `bun`: `1.2.14` (SHA-256 `d8ba3e2f0938f8ee2322d48dcc4f2937a57aa843be6bcdf8f6773eb9a4299e3f`)
- `node`: `v22.23.5`

## 2. Build Unmodified Native XTS (`default`, `hybrid`, and Embedded-Proof Donor)

```bash
# Clean xsh@0a7fcdc9 toolchain
cargo build --locked --profile verification -p xsh --features native-lex --bin xsh --bin native-lex

# Package & build unmodified xts@2a38f87 (default and --hybrid)
mkdir -p /tmp/pkg-default /tmp/pkg-hybrid
XSH_MODULE_PATH=. target/verification/native-lex package /path/to/xts/src/xts.xsh /tmp/pkg-default
XSH_NATIVE_PROGRAM=/tmp/pkg-default cargo build --locked --profile verification -p xsh --features native-lex --bin native-program

XSH_MODULE_PATH=. target/verification/native-lex package --hybrid /path/to/xts/src/xts.xsh /tmp/pkg-hybrid
XSH_NATIVE_PROGRAM=/tmp/pkg-hybrid cargo build --locked --profile verification -p xsh --features native-lex --bin native-program
```

To reproduce the embedded-proof startup donor, apply the exported patch onto a disposable worktree at `xsh@0a7fcdc9`:

```bash
git -C /path/to/xsh worktree add --detach /tmp/xsh-proof-donor 0a7fcdc96024a503284df6a764bdc32c0b067d33
git -C /tmp/xsh-proof-donor am /path/to/lab/experiments/singularity/xts-native-startup-and-production/patches/0001-perf-native-lex-embed-verified-XSH-483-proof-for-nat.patch
# Build native-lex, package --hybrid (emits image + proof + sources + compiled.rs), and build native-program
```

## 3. Re-run Harnesses

- **12-workload census, parity, and named native dispatch:** `xts_census_and_parity.py`
- **Quiet alternating A/B & startup attribution:** `xts_startup_and_ab.py ab` / `xts_startup_and_ab.py attr`
- **Milestone C downstream product oracles (Stuff Dashboard, Stuff Catalog MiniSearch DOM, Stuff Worker ESM, Voxl 4 IIFE + VLQ v3 source-map verifier + negative controls):** `xts_downstream_oracles.py`
- **Profile-weighted admission & greedy blocker ladder (cross-checked against `native-lex coverage --json`):** `xts_hybrid_coverage.py`
- **XTS environment cache (`format_version=8` on `xts@2a38f87`) disabled/cold/warm/source-edit/lib-edit qualification:** `xts_env_cache_qual.py --expected-format 8 --use-json`
