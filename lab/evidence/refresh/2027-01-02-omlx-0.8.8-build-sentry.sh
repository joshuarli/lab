#!/bin/sh
set -eu
export PATH="$HOME/.local/share/uv/python/cpython-3.11-macos-aarch64-none/bin:$HOME/.rustup/toolchains/1.100.1-aarch64-apple-darwin/bin:$HOME/.cargo/bin:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/sbin:/usr/bin:/bin"
export GIT_TERMINAL_PROMPT=0
STATE="$HOME/.omlx"
SRC="$STATE/src/omlx"
BUILDS="$STATE/builds"
COMMIT=5a4b22628d5b209bab020c29ee951bf2add16c44
here=/Users/josh/repos/lab/.work/wt/xinfer-7
mkdir -p "$STATE/src" "$BUILDS"
if [ ! -d "$SRC/.git" ]; then
  git clone --filter=blob:none --no-checkout https://github.com/laputa-systems/omlx "$SRC"
fi
if ! git -C "$SRC" cat-file -e "${COMMIT}^{commit}" 2>/dev/null; then
  git -C "$SRC" fetch --filter=blob:none origin qwen4-integration "$COMMIT"
fi
wt="$STATE/src/build-$COMMIT.$$"
git -C "$SRC" worktree add --detach "$wt" "$COMMIT"
"$here/bin/build-omlx" "$wt" "$BUILDS/$COMMIT" 0.8.8
git -C "$SRC" worktree remove --force "$wt"
ln -sfn "$BUILDS/$COMMIT" "$STATE/current"
echo OMLX_SENTRY_BUILD_DONE
