#!/bin/sh
set -eu

root=$PWD
native=$root/xinfer/native
export TMPDIR="$root/.work/tmp"
work=$TMPDIR/xinfer-native
export XSH_SOURCE_REVISION=088cdca9a8f0c395cb20486eb3e496510198f185
export XSH_SOURCE_DIRTY=1 CARGO_BUILD_JOBS=4
# XSH's macOS cargo config compiles C through `zig cc`; kache's rustc wrapper is
# prepended to CC by cc-rs and kache rejects the `zig` subcommand, so keep Cargo
# from passing the wrapper for this build.
export RUSTC_WRAPPER= CARGO_BUILD_RUSTC_WRAPPER=
mkdir -p "$work"
shasum -a 256 xinfer/native/build.sh xinfer/native/FindMLX.cmake \
  xinfer/native/tensor.rs xinfer/native/xsh.patch \
  xinfer/native/stage1.xsh xinfer/native/stage1.sh xinfer/native/stage1_oracle.py \
  xinfer/native/stage2.xsh xinfer/native/stage2_sealed.xsh xinfer/native/stage2.sh \
  xinfer/native/stage2_sealed.sh xinfer/native/stage2_oracle.py \
  xinfer/native/stage3.xsh xinfer/native/stage3.sh xinfer/native/stage3_oracle.py \
  xinfer/native/stage4.xsh xinfer/native/stage4.sh xinfer/native/stage4_oracle.py \
  xinfer/native/stage5.xsh xinfer/native/stage5.sh xinfer/native/stage5_oracle.py \
  xinfer/glimmer.xsh xinfer/tokenizer.xsh xinfer/generation.xsh xinfer/server.xsh \
  xinfer/prefix_cache.xsh xinfer/policy/admission.xsh xinfer/policy/blocks.xsh xinfer/policy/memory.xsh \
  xinfer/glimmer_template.xsh xinfer/glimmer_unicode.xsh xinfer/wire_json.xsh \
  xinfer/http_transport.xsh \
  xinfer/reference/glimmer.py xinfer/reference/tokenizer.py \
  xinfer/fixtures/glimmer-pin.json xinfer/fixtures/glimmer-tensors.json xinfer/fixtures/glimmer-vendor.json \
  xinfer/native/glimmer_tokenizer_test.sh xinfer/native/glimmer_tokenizer_test.xsh \
  xinfer/native/glimmer_tokenizer_oracle.py xinfer/native/glimmer_tokenizer_vectors.json \
  xinfer/native/glimmer_template_test.sh xinfer/native/glimmer_template_test.xsh \
  xinfer/native/glimmer_template_oracle.py xinfer/native/glimmer_template_vectors.json \
  xinfer/native/http_transport_test.sh xinfer/native/http_transport_test.xsh \
  xinfer/native/http_replay_oracle.py xinfer/native/http_fixtures.py \
  xinfer/native/http_serve_smoke.xsh xinfer/native/http_live_smoke.py \
  xinfer/native/glimmer_protocol_test.sh xinfer/native/glimmer_protocol_test.xsh \
  xinfer/native/glimmer_protocol_oracle.py xinfer/native/glimmer_protocol_vectors.json \
  xinfer/native/glimmer_bf16_test.sh xinfer/native/glimmer_bf16_test.xsh \
  xinfer/native/glimmer_bf16_oracle.py xinfer/native/glimmer_bf16_oracle.json \
  xinfer/native/glimmer_real_trace.py xinfer/native/glimmer_real_trace.xsh \
  xinfer/native/glimmer_real_chunk.py xinfer/native/glimmer_real_chunk_probe.xsh \
  xinfer/native/tensor_sdpa_test.sh xinfer/native/tensor_sdpa_test.xsh \
  xinfer/native/tensor_sdpa_oracle.py \
  xinfer/native/memory_guard_test.sh xinfer/native/memory_guard_test.xsh \
  xinfer/native/memory_guard_oracle.py \
  xinfer/native/ceiling_test.sh xinfer/native/ceiling_test.xsh \
  xinfer/native/ceiling_oracle.py \
  xinfer/fixtures/glimmer-protocol-bodies.json \
  xinfer/fixtures/mini-a-bf16.json xinfer/fixtures/mini-a-bf16.safetensors \
  xinfer/fixtures/glimmer-real-cases.json xinfer/fixtures/glimmer-real-sealed.json \
  xinfer/native/glimmer_real_cases.py xinfer/native/glimmer_real_reference.py \
  xinfer/native/glimmer_real_short_oracle.py xinfer/native/glimmer_real_manual_oracle.py \
  xinfer/native/glimmer_real_sealed.py xinfer/native/glimmer_pin_verify.py \
  xinfer/native/glimmer_metadata_fetch.py \
  xinfer/native/rss_guard.sh \
  xinfer/native/glimmer_real_probe.xsh \
  xinfer/native/real_short.xsh xinfer/native/real_short.sh \
  xinfer/native/real_manual.xsh xinfer/native/real_manual.sh \
  xinfer/native/real_short_extra.xsh xinfer/native/real_short_extra.sh \
  xinfer/native/serve_glimmer.xsh xinfer/native/real_fx.sh \
  xinfer/native/glimmer_real_speed.py xinfer/native/real_speed.sh xinfer/native/real_speed.xsh \
  xinfer/native/glimmer_real_receipts.json xinfer/native/glimmer_real_receipts_f32.json \
  xinfer/native/glimmer_real_sealed_receipts.json \
  xinfer/native/check.sh xinfer/native/witness.xsh > "$work/built.new"
cd "$work"
if test -e built; then rm built; fi
case "$1" in
  setup)
    timeout 120 gh api "repos/laputa-systems/xsh/tarball/$XSH_SOURCE_REVISION" > xsh.tar.gz.new
    timeout 120 gh api repos/ml-explore/mlx-c/tarball/3a6834635226a4c3d72135ade8a5cbc8fd2cfd76 > mlx-c.tar.gz.new
    mv xsh.tar.gz.new xsh.tar.gz
    mv mlx-c.tar.gz.new mlx-c.tar.gz
    uv pip install --target . --no-deps 'mlx-metal==0.32.5'
    ;;
  build) export CARGO_NET_OFFLINE=true ;;
  *) exit 2 ;;
esac

shasum -a 256 -c <<'HASHES'
d54d42ff7d2a16e87cacaea1c5d00de8d2c7db4b5c455637eff66662a303249d  xsh.tar.gz
e8d73bed53523e617eec26b6f896f1d70c31dde1ffb610b4efaba2cdfe365a28  mlx-c.tar.gz
94b91ccb496760bf0f72e0a8f766fadd020c2772ca8fc93105b1620f015fb11d  mlx/lib/libjaccl.dylib
0b8158bf29ecac60049f9163dda9537aab10d6fd8aa3d7614c646c3e6f810750  mlx/lib/libmlx.dylib
HASHES
rm -rf xsh mlx-c
mkdir -p xsh mlx-c
tar xzf mlx-c.tar.gz --strip-components 1 -C mlx-c
tar xzf xsh.tar.gz --strip-components 1 -C xsh
cmake -S mlx-c -B build -DMLX_C_USE_SYSTEM_MLX=ON -DMLX_C_BUILD_EXAMPLES=OFF \
  -DCMAKE_MODULE_PATH="$native" -DMLX_ROOT="$work/mlx"
cmake --build build -j 4
cd "$root"
if git apply --check --directory=.work/tmp/xinfer-native/xsh --unidiff-zero "$native/xsh.patch" 2>/dev/null; then
  git apply --directory=.work/tmp/xinfer-native/xsh --unidiff-zero "$native/xsh.patch"
elif ! git apply --reverse --check --directory=.work/tmp/xinfer-native/xsh --unidiff-zero "$native/xsh.patch" 2>/dev/null; then
  echo "xsh.patch does not match the prepared XSH tree; rerun make xinfer-native-setup" >&2
  exit 1
fi
cp "$native/tensor.rs" "$work/xsh/src/runtime/eval/tensor.rs"
# The vendor patch links libmlxc.a, which needs the C++ runtime; the XSH SDK
# stubs carry no C++ library, so add the host macOS SDK's exact stubs.
sdk=$(xcrun --sdk macosx --show-sdk-path)
cp "$sdk/usr/lib/libc++.tbd" "$sdk/usr/lib/libc++abi.tbd" "$work/xsh/sdk/usr/lib/"
cd "$work/xsh"
cargo build --release --locked -p xsh -p xsht
cargo test --release --locked -p xsh-registry --lib managed_resource
cd "$root"
shasum -a 256 "$work/xsh/target/release/xsh" "$work/xsh/target/release/xsht" \
  "$work/mlx/lib/libmlx.dylib" "$work/mlx/lib/libjaccl.dylib" >> "$work/built.new"
shasum -a 256 -c "$work/built.new"
mv "$work/built.new" "$work/built"
