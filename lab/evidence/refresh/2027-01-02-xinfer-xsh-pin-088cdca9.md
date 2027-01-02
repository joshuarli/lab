# Xinfer XSH pin refresh: 252324ac -> release-088cdca9 (2027-01-02, sentry)

Xinfer's native kit moved from XSH `252324ac82cfd54fd9cb2679bb10d8d9f5088dab`
to `088cdca9a8f0c395cb20486eb3e496510198f185` (tag
`release-088cdca9a8f0c395cb20486eb3e496510198f185`, laputa-systems/xsh; carries
#1958 Tensor handles as compiled values and #1967 Float values/parameters/results).
Sentry-only build and CPU gates; no inference, no weight downloads, no m1-max GPU work.

## Pin and artifacts

| item | value |
|---|---|
| XSH revision (`XSH_SOURCE_REVISION`, `XSH_SOURCE_DIRTY=1`) | `088cdca9a8f0c395cb20486eb3e496510198f185` |
| `xsh.tar.gz` sha256 (gh api commit tarball) | `d54d42ff7d2a16e87cacaea1c5d00de8d2c7db4b5c455637eff66662a303249d` |
| `xsh --version` / `xsht --version` | `xsh 0.0.1 (088cdca9a8f0c395cb20486eb3e496510198f185-dirty)` / same for `xsht` |
| `xsh` binary sha256 (new) | `67a3226ad4abcc34da6459ec4c4fb04012ca3da419bd05070ce33111c070b2f2` |
| `xsht` binary sha256 (new) | `64c9d35d901e3fb5987ba197c05e19e9f36b001c06ed617d056ff46b9e4ef9fd` |
| `xsh` binary sha256 (old 252324ac kit) | `94535a888543a48b4720daf5a80065cf0e12d27c18b5637a89d4579824193142` |
| `xinfer/native/xsh.patch` sha256 | `aead828db9d3ae65ab102d6d8b23dfdaa86b183471d1ca210cfa54c374dbb94e` |
| `xinfer/native/tensor.rs` sha256 (unchanged) | `14381c8b543606d381a6879ac9b69fe3bce3d6dedd7f674035683db37d38859d` |
| `xinfer/native/build.sh` sha256 | `4798401dcbf6e3710344567baa0e245539661071b944be32604c889a49636a0a` |
| `.work/tmp/xinfer-native/built` manifest sha256 | `312e4703470a1a604c89d7609795b3548a818abdd3472856bcbe67e64a5ec87d` |

The old kit's 48-file manifest was replaced by `sh xinfer/native/build.sh build` on sentry; the
build log is [2027-01-02-xinfer-xsh-pin-088cdca9-build.log](2027-01-02-xinfer-xsh-pin-088cdca9-build.log).

## Patch rebase and build adaptations

`xsh.patch` was rebased by a three-way merge: the old tarball (`252324ac`) was the old base, the
old patch was applied to it, the new release tarball was the new base, and `git merge-file`
merged each old-patched file into the new base. All 32 old patch files merged without textual
conflicts; the resulting patch is 598 lines, 76 hunks, 34 files (was 32) and was regenerated with
`git diff -U0 --abbrev=7`.

- `src/runtime/eval.rs` (`collect_lowered_resources`/`Value` capability collection) and
  `src/runtime/eval/lowered_run.rs` (Tensor op arm after the `DarwinHv` arm) landed at the new
  upstream line positions; both keep the Tensor arms and compile.
- `src/sema/check/types.rs`: the new release adds `expanded_record_mismatch_label` with an
  explicit leaf inventory over `sema::types::Type`; added `Type::Tensor` to that leaf arm
  (compile error E0004 on the unpatched merge).
- `sdk/usr/lib/libSystem.tbd`: new release builds macOS programs against its own SDK stubs
  (`dev/darwin-ld`, `.cargo/config.toml` `zig cc`/`SDKROOT=sdk`). The vendor patch links static
  `libmlxc.a`, which needs three libc symbols the minimal stub lacks; added `___cxa_atexit`,
  `_printf`, `_vsnprintf`.
- `xinfer/native/build.sh`: new release's macOS cargo config compiles C with `zig cc`; cc-rs
  prepends kache (from the host Cargo config) to `CC` and kache rejects the `zig` subcommand, so
  the build exports `RUSTC_WRAPPER=` / `CARGO_BUILD_RUSTC_WRAPPER=` for the kit build. The XSH
  SDK stubs carry no C++ runtime, so after applying the patch build.sh copies the host macOS
  SDK's `libc++.tbd` and `libc++abi.tbd` into `xsh/sdk/usr/lib`.
- `xinfer/native/tensor.rs` needed no changes; every xinfer operator (including `take`,
  `async_eval`, `wait`, `kv_append`, `zeros`, `same`, `rms_norm_fast`, `prepare_mlp_input`,
  `finish_mlp`) is preserved.

Workarounds and removal conditions: the kache/zig env override can go when kache accepts
`zig cc` or the host config stops prepending kache to a non-clang CC. The `libSystem.tbd`
symbol additions and the host SDK `libc++.tbd` copy can go when XSH/buildlib's SDK stubs carry
the vendor's libc/C++ runtime symbols (or xinfer stops linking static `libmlxc.a`).

## CPU gates (sentry, new kit)

All passed; raw output in
[2027-01-02-xinfer-xsh-pin-088cdca9-gates.log](2027-01-02-xinfer-xsh-pin-088cdca9-gates.log).

| gate | result |
|---|---|
| `xinfer/native/check.sh` | `0/boundary/mlx-c-link passed`; `0/boundary/xsh-tensor-lifetime passed`; 107 `built` manifest hashes OK |
| `stage1.sh cpu` | `oracle: all groups passed` |
| `stage2.sh cpu` | `oracle: all groups passed` |
| `stage2_sealed.sh cpu LAB-2-XINF-2-SEALED` | `2/synthetic/sealed-shapes passed` |
| `stage3.sh cpu` | `oracle: all groups passed` |
| `stage4.sh cpu` | `oracle: all groups passed` |
| `stage5.sh cpu` | `oracle: all groups passed` |
| `glimmer_bf16_test.sh` | `glimmer-bf16: 0 failures` |
| `tensor_sdpa_test.sh` | `tensor-sdpa: 0 failures; 536 values; max diff to scalar reference=4.993e-06; max windowed-additive pair diff=0.000e+00` |
| `memory_guard_test.sh` | `memory-guard: 0 failures; ticks=6 policy=9` |
| `ceiling_test.sh` | `ceiling: 0 failures; checks=21` |
| `http_transport_test.sh` | `6/http/transport passed (23 scenarios, 23 exact checks, 2 semantic suite)` |
| `glimmer_template_test.sh` | `template vectors: 42 passed, 0 failed, 42 actual rows, 42 cases` |

Skipped, not failed: `glimmer_protocol_test.sh` and `glimmer_tokenizer_test.sh` need pinned
metadata at `.work/tmp/x6/hf/{config.json,tokenizer.json}`, which is not on sentry (the pinned
metadata lives on m1-max per the 2027-01-02 host policy).

## Native-lex compile count

Built in the kit XSH tree with the rebased vendor patch:
`cargo build --release --locked -p xsh --features native-lex --bin native-lex` (binary sha256
`db250042a774359ea68218b11acbe1f6e455b191529c3a3aad0b6aaec1c9bf07`), then
`DYLD_LIBRARY_PATH=.work/tmp/xinfer-native/mlx/lib native-lex package --hybrid xinfer/glimmer.xsh <dir>`.

**`compiled: 28 of 35 functions`**, `boundaries: 6 sites in 6 functions` (log:
[2027-01-02-xinfer-xsh-pin-088cdca9-native-lex.log](2027-01-02-xinfer-xsh-pin-088cdca9-native-lex.log)).
The seven interpreted functions are `parse_config` (pattern Type), `parse_quant`, `sanitize`,
`to_f32` (map.empty/set inference), `theta_float` (Union parameter and pattern Type), `record`
(map.set on `Map[Str, List[Float]]`) and `graph` (map.empty unknown type). No changes to
`xsh.patch` were needed for native-lex to accept the release. The count differs from the XSH
captain's 26/36 estimate: this checkout's `xinfer/glimmer.xsh` at `7e62fcaa` has 35 functions and
the vendor patch also carries the later lever ops.

## Still open for m1-max

Not run: a short single-stream prefill A/B on m1-max with the new kit vs the old kit at 2K/16K
with chunk 64/512, plus graph-build timing for a 64-row chunk. Decode graph build is already
hidden by the async pipeline; the expected XSH-side win is prefill chunk graph build / server
ticks. Awaiting the m1-max GPU window.
