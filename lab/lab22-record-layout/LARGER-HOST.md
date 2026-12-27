# LAB22: resume exact observation on a larger isolated Linux host

This is a research-only continuation. Source task and observational source patch were merged in Lab ab1f00ff1a84ecee1231a302480d0e4915e0ca39. Actual typed controls passed published XSH4201 normal+forced; **no new observer compiled, no actual RecordVec clone or storage result**, and LAB14 candidate build was stopped by the memory guard even serially. Do not continue that build on Dot or turn this into an XSH product PR. Parent/shared compiler captain must authorize actual build slot and record prospective exact source/patch/toolchain/binary hashes in Lab before execution. Keep unrelated native owner, LAB14 representation and LAB15 ownership out of this experiment.

## 1. Freeze inputs and prepare isolated subtree

Use existing authorized Fleet build tooling and a resource-admitted host with enough memory/disk. GNU verification is an experimental compiler environment only, not static-musl release qualification. If targeting a Fleet musl toolchain instead, build **both** arms on that exact same verification/release profile and record prospective change before running. No mixed compiler/profile or pre-existing packed candidate artifact as baseline.

- Original XSH source: 4201fdd5ccafb958839a81aa25558a671ed31d9c.
- Final reviewed B+alias substrate patch from Lab `lab/singularity/phase4-b-4201/patches/final-b.patch` SHA256 a59eccbfa142d3bfdb5dbfa6516e77f102ce131f337fd1980040aef41ffbe206. This is the latest known isolated B substrate, not production.
- LAB22 observation patch `lab/lab22-record-layout/record-observation.patch` SHA0625fb68cc1dce5127003482904b7258396c8a1cc2537e941f580914ea96a31c. Three files, exact source-only. Do **not** apply LAB14 packed-runtime or LAB15 ownership patches.
- XTS unchanged source 296bb3346211fa91a6b28aeca644ea636430ac5c, scanner blob4f13c35eea59a91e4d2fea839e7b77a8444e1aa8 / SHAfab47733a0945e05dc84c56c60c101be78666e47215a17830d6ae7792b2da2ca, parser SHA35760066ff3a3d6cfb29f20b16782ca69d169e2ec312f2112a8387f661af9cad.
- Prior verification pinned rustc nightly-2026-11-09, exact rustc commit5b7b37aefcb5b2fba3c2392bc9065b9e4602d494, cargo c07ac2c4d; Cargo.lock SHA07719d70995e8215804515ded4ffcbc4e1b15af7f492a547f199430f0ea3be03 and toolchain file SHA66bb8d8f43ba11ffd86a053b83ac51066a000eef20731235b545dc0606e8fd44. Reuse existing pinned Buildlib inputs/cache; no floating downloads or repins.

Prepare private isolated worktree; environment variables `LAB`, `XSH_SOURCE`, `XTS`, `WORK` identify already authorized exact checkouts and new private scratch. `WORK` must not exist. Commands below presume GNU verification with the exact installed pinned Rust toolchain on PATH and an offline cache already provisioned by approved tooling. If resources/toolchain unavailable, stop, do not substitute.

```sh
set -eu
test ! -e "$WORK"
mkdir -p "$WORK"
LAB=$(realpath "$LAB"); XSH_SOURCE=$(realpath "$XSH_SOURCE")
XTS=$(realpath "$XTS"); WORK=$(realpath "$WORK")
test "$(git -C "$XTS" rev-parse HEAD)" = 296bb3346211fa91a6b28aeca644ea636430ac5c
test -z "$(git -C "$XTS" status --porcelain)"
git -C "$XSH_SOURCE" worktree add --detach "$WORK/xsh" 4201fdd5ccafb958839a81aa25558a671ed31d9c
cd "$WORK/xsh"
test -z "$(git status --porcelain)"
BP="$LAB/lab/singularity/phase4-b-4201/patches/final-b.patch"
OP="$LAB/lab/lab22-record-layout/record-observation.patch"
test "$(sha256sum "$BP" | cut -d' ' -f1)" = a59eccbfa142d3bfdb5dbfa6516e77f102ce131f337fd1980040aef41ffbe206
test "$(sha256sum "$OP" | cut -d' ' -f1)" = 0625fb68cc1dce5127003482904b7258396c8a1cc2537e941f580914ea96a31c
test "$(sha256sum Cargo.lock | cut -d' ' -f1)" = 07719d70995e8215804515ded4ffcbc4e1b15af7f492a547f199430f0ea3be03
test "$(sha256sum rust-toolchain.toml | cut -d' ' -f1)" = 66bb8d8f43ba11ffd86a053b83ac51066a000eef20731235b545dc0606e8fd44
rustc --version --verbose | tee "$WORK/rustc.txt"
grep -Fx 'commit-hash: 5b7b37aefcb5b2fba3c2392bc9065b9e4602d494' "$WORK/rustc.txt"
cargo --version | tee "$WORK/cargo.txt"
grep -F c07ac2c4d "$WORK/cargo.txt"
git apply --check "$BP"
git apply "$BP"
git diff --full-index --binary >"$WORK/baseline-source.patch"
git apply --check "$OP"
# STOP: register exact actual baseline diff hash / clean exact OP / pinned
# toolchain/profile and approved resource-host limits before starting a build.
```

Build baseline in isolation and preserve actual binaries separately before applying observation patch. Existing pinned verification profile and same source pathname avoid duplicate dependency cache. Use admitted jobs count and CPU slot from the host owner; below jobs1 ensures no accidental parallel core builds. Do not lower memory guard to try to finish on a starved host; previous guard trip invalidated LAB14 qualification even serially.

```sh
cd "$WORK/xsh"
export CARGO_INCREMENTAL=0 CARGO_TARGET_DIR="$WORK/target"
mkdir -p "$WORK/a" "$WORK/b"
cargo build -v -Z unstable-options --locked --offline --jobs 1 \
  --profile verification --target x86_64-unknown-linux-gnu \
  -p xsh -p xsht --features xsh/native-lex --bin xsh --bin xsht \
  --artifact-dir "$WORK/a" >"$WORK/baseline-build.log" 2>&1
test -x "$WORK/a/xsh" && test -x "$WORK/a/xsht"
sha256sum "$WORK/a/xsh" "$WORK/a/xsht" > "$WORK/a.sha256"
git apply --check "$OP"
git apply "$OP"
git diff --full-index --binary >"$WORK/observer-source.patch"
git diff --check
# Review exact combined source; only B+alias and approved observation.
# STOP: register observer combined diff hash before actual second build.
cargo build -v -Z unstable-options --locked --offline --jobs 1 \
  --profile verification --target x86_64-unknown-linux-gnu \
  -p xsh -p xsht --features xsh/native-lex --bin xsh --bin xsht \
  --artifact-dir "$WORK/b" >"$WORK/observer-build.log" 2>&1
test -x "$WORK/b/xsh" && test -x "$WORK/b/xsht"
sha256sum "$WORK/b/xsh" "$WORK/b/xsht" > "$WORK/b.sha256"
sha256sum -c "$WORK/a.sha256"
cat "$WORK/a.sha256" "$WORK/b.sha256" > "$WORK/artifacts.sha256"
# STOP: prospectively record exact four binary hashes, toolchain/source receipts,
# and exact gate source hashes in Lab before first execution.
```

## 2. Actual typed trace controls

Use Lab branch containing the merged/approved control files and all previous source/prereg. Driver checks exact source and binary hashes, three controls A/O/B normal and forced, including actual known typed Cursor/Context shape/clone positive and two actual same-width negative shapes, malformed flag off, width, full57 and selective restore. Scope is control qualification, not product performance. A failed positive due legitimate optimizer behavior requires a new prospective fixture amendment or inconclusive decision, not silent weakening.

```sh
D="$LAB/lab/lab22-record-layout"
AH=$(sha256sum "$WORK/a/xsh" | cut -d' ' -f1)
BH=$(sha256sum "$WORK/b/xsh" | cut -d' ' -f1)
sh "$D/qualify-trace-control.sh" "$WORK/a/xsh" "$AH" "$WORK/b/xsh" "$BH" "$XTS" "$WORK/control"
test -f "$WORK/control/COMPLETE"
```

## 3. Actual fixed XTS cohorts

Run serially. The driver keeps the exact seven Tinyspy source and five Tinyspy test inputs, compares all JS filenames and bytes/status/stdout/nonwitness stderr; baseline and observer off are ordinary xsh default/forced. Observer on uses xsht runtime-stats **for actual trace-only worker witness** (its tracking contains diagnostic allocation overhead; never compare its timing or allocation totals as performance). Baseline A/A xsht stats with trace off are the matched denominator. Confirm no worker activity, no overflow or unknown events, review raw shapes and ambiguous fields; if pointer-owner concurrency not actually excluded, do not count those as confirmed COW clone. Trace actual new Vec capacity counts conservative slot allocation lower bound, not live physical retained memory, all record types or process RSS. No representation code until the observed threshold decision.

```sh
sh "$D/run-observation-pair.sh" "$WORK/a" "$WORK/b" "$WORK/artifacts.sha256" "$XTS" "$WORK/actual" "$WORK/control"
test -f "$WORK/actual/COMPLETE"
```

Retain exact full source/build logs, artifact and script hashes, control and actual raw stdout/stderr/shape traces/JS manifests/stats and disposition. Record coverage gaps and counts with exact bytes, apply registered LAB22 <5% defer/≥10% candidate threshold only on conservative same-workload actual target slot traffic divided by same-profile baseline execution allocation traffic; intermediate or missing data inconclusive. Never count spread-source cloned fields as another Vec allocation. No trial is complete merely because a compiler built. No production merge, repin, native wrapper or speculative code architecture; root decides follow-on.
