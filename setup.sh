#!/bin/sh
set -eu

here=$(CDPATH='' cd -- "$(dirname "$0")" && pwd)

OMLX_REPO=https://github.com/laputa-systems/omlx.git
OMLX_BRANCH=qwen4-integration
OMLX_COMMIT=d476a3ab85904461777f78ad92d289ea9ae9f8dd
OMLX_VERSION=0.8.6rc2
PI_VERSION=1.10.0
PI_SUBAGENTS_VERSION=0.90.0
PI_RUNTIME="${XDG_DATA_HOME:-$HOME/.local/share}/pi-runtime/current"
USR_ROOT="${USR_ROOT:-$HOME/usr}"

fail() {
  echo "setup.sh: $*" >&2
  exit 1
}

for tool in git python3.11 uv uvx jaq xcrun rustc cargo; do
  command -v "$tool" >/dev/null || fail "$tool is required"
done

STATE="$HOME/.omlx"
MODELS="$STATE/models"
SETTINGS="$STATE/model_settings.json"
SRC="$STATE/src/omlx"
BUILDS="$STATE/builds"
TARGET="$BUILDS/$OMLX_COMMIT"
CURRENT="$STATE/current"

verify_build() {
  [ -x "$TARGET/bin/omlx" ] &&
    python3.11 "$here/lab/omlx_build.py" verify "$TARGET" "$OMLX_COMMIT" "$OMLX_VERSION"
}

select_cached_build() {
  if verify_build; then
    return 0
  fi
  if [ -d "$TARGET" ] && [ ! -L "$TARGET" ]; then
    TARGET="$BUILDS/$OMLX_COMMIT.locked"
    verify_build
    return $?
  fi
  return 1
}

if ! select_cached_build; then
  mkdir -p "$STATE/src" "$BUILDS"
  if [ ! -d "$SRC/.git" ]; then
    git clone --filter=blob:none --no-checkout "$OMLX_REPO" "$SRC"
  fi
  if ! git -C "$SRC" cat-file -e "${OMLX_COMMIT}^{commit}" 2>/dev/null; then
    git -C "$SRC" fetch --filter=blob:none origin "$OMLX_BRANCH" "$OMLX_COMMIT"
  fi
  wt="$STATE/src/build-$OMLX_COMMIT.$$"
  trap 'git -C "$SRC" worktree remove --force "$wt" 2>/dev/null || rm -rf "$wt"' EXIT INT TERM
  git -C "$SRC" worktree add --detach "$wt" "$OMLX_COMMIT"
  "$here/bin/build-omlx" "$wt" "$TARGET" "$OMLX_VERSION"
  git -C "$SRC" worktree remove --force "$wt"
  trap - EXIT INT TERM
fi

python3.11 "$here/lab/omlx_build.py" publish "$TARGET" "$CURRENT"

pi_version() {
  pi --version 2>/dev/null || true
}

pi_subagents_version() {
  jaq -r '.version' "$PI_RUNTIME/node_modules/pi-subagents/package.json" 2>/dev/null || true
}

if [ "$(pi_version)" != "$PI_VERSION" ] || [ "$(pi_subagents_version)" != "$PI_SUBAGENTS_VERSION" ]; then
  [ -x "$USR_ROOT/sync" ] ||
    fail "Pi $PI_VERSION with pi-subagents $PI_SUBAGENTS_VERSION is required; install $USR_ROOT or run 'cd $USR_ROOT && sh sync tools pi'"
  (cd "$USR_ROOT" && sh sync tools pi)
  [ "$(pi_version)" = "$PI_VERSION" ] ||
    fail "Pi $PI_VERSION is required, found $(pi_version)"
  [ "$(pi_subagents_version)" = "$PI_SUBAGENTS_VERSION" ] ||
    fail "pi-subagents $PI_SUBAGENTS_VERSION is required, found $(pi_subagents_version)"
fi

fetch() {
  uvx --from huggingface_hub==2.7.0 hf download "$1" --revision "$2" --local-dir "$MODELS/$3"
}
fetch mlx-community/Qwen4-35B-A3B-oQ4e-mtp b2ba2a33a33b9885ec2795ad418bcf54735499d1 Qwen4-35B-A3B-oQ4e-mtp
fetch RadixArk/Qwen4-35B-A3B-Dflash2 162f0a55c9d0649a91eaf7d4514df15f6c5c95c8 Qwen4-35B-A3B-Dflash2

mkdir -p "$(dirname "$SETTINGS")"
[ -f "$SETTINGS" ] || printf '{"version": 3, "models": {}}\n' > "$SETTINGS"
tmp="$SETTINGS.tmp"
trap 'rm -f "$tmp"' EXIT INT TERM
DRAFT="$MODELS/Qwen4-35B-A3B-Dflash2" jaq '
  .version = 3
  | .models["Qwen4-35B-A3B-oQ4e-mtp"] = {
      is_pinned: true, is_default: true, trust_remote_code: true,
      max_context_window: 131072, max_tokens: 16384,
      temperature: 1.0, top_p: 0.95, top_k: 20, ttl_seconds: null,
      activation_fp16_enabled: true, mtp_enabled: false,
      qwen4_ple_ssd_offload: true, qwen35_ane_prefill_enabled: false,
      dflash_enabled: true, dflash_draft_model: env.DRAFT}
  | .models["Qwen4-35B-A3B-Dflash2"] = {is_hidden: true}
' "$SETTINGS" > "$tmp"
mv "$tmp" "$SETTINGS"
