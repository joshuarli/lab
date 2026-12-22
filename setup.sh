#!/bin/sh
set -eu

here=$(CDPATH='' cd -- "$(dirname "$0")" && pwd)

PINS="$here/lab/config/pins.json"
FX_REPO="${FX_REPO:-$HOME/repos/laputa-systems/fx}"
FX_DATA="${XDG_DATA_HOME:-$HOME/.local/share}/qwen4/fx"
FX_RUNTIME="$FX_DATA/current"
FX_RELEASES="$FX_DATA/releases"

fail() {
  echo "setup.sh: $*" >&2
  exit 1
}

for tool in git uv jaq xcrun rustc cargo; do
  command -v "$tool" >/dev/null || fail "$tool is required"
done

pin() {
  jaq -er "$1" "$PINS"
}

OMLX_REPO=$(pin '.omlx_repository')
OMLX_BRANCH=$(pin '.omlx_branch')
OMLX_COMMIT=$(pin '.omlx_revision')
OMLX_VERSION=$(pin '.omlx_version')
FX_VERSION=$(pin '.fx_version')
FX_COMMIT=$(pin '.fx_commit')
MODEL_REPO=$(pin '.model_repo')
MODEL_REVISION=$(pin '.model_revision')
MODEL_ID=${MODEL_REPO##*/}
DRAFT_REPO=$(pin '.draft_repo')
DRAFT_REVISION=$(pin '.draft_revision')
DRAFT_ID=${DRAFT_REPO##*/}

PY311="${PYTHON3_11:-$(command -v python3.11 || true)}"
if [ -z "$PY311" ]; then
  PY311=$(uv python find 3.11 2>/dev/null || true)
fi
[ -n "$PY311" ] && [ -x "$PY311" ] || fail "python3.11 is required (install it or uv python install 3.11)"

STATE="$HOME/.omlx"
MODELS="$STATE/models"
SETTINGS="$STATE/model_settings.json"
SRC="$STATE/src/omlx"
BUILDS="$STATE/builds"
TARGET="$BUILDS/$OMLX_COMMIT"
CURRENT="$STATE/current"

verify_build() {
  [ -x "$TARGET/bin/omlx" ] &&
    "$PY311" "$here/lab/omlx_build.py" verify "$TARGET" "$OMLX_COMMIT" "$OMLX_VERSION"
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

fx_version() {
  "$1" --version 2>/dev/null || true
}

released_fx="$FX_RELEASES/$FX_COMMIT/bin/fx"
if [ ! -x "$released_fx" ] || [ "$(fx_version "$released_fx")" != "$FX_VERSION" ]; then
  [ -d "$FX_REPO/.git" ] || fail "FX fork checkout is required at $FX_REPO (set FX_REPO)"
  actual_commit=$(git -C "$FX_REPO" rev-parse HEAD 2>/dev/null || true)
  [ "$actual_commit" = "$FX_COMMIT" ] ||
    fail "FX fork $FX_REPO is at ${actual_commit:-nothing}; expected $FX_COMMIT"
  [ -z "$(git -C "$FX_REPO" status --porcelain)" ] ||
    fail "FX fork $FX_REPO has uncommitted changes; clean it before setup"
  command -v zig >/dev/null || fail "zig is required to build FX $FX_VERSION"
  (cd "$FX_REPO" && zig build -Doptimize=ReleaseSafe)
  built_fx="$FX_REPO/zig-out/bin/fx"
  [ -x "$built_fx" ] && [ "$(fx_version "$built_fx")" = "$FX_VERSION" ] ||
    fail "built FX at $built_fx does not report $FX_VERSION"
  mkdir -p "$FX_RELEASES/$FX_COMMIT/bin"
  cp "$built_fx" "$released_fx"
  chmod 755 "$released_fx"
fi
[ "$(fx_version "$released_fx")" = "$FX_VERSION" ] ||
  fail "FX $FX_VERSION is required, found $(fx_version "$released_fx")"

fetch() {
  "$TARGET/bin/hf" download "$1" --revision "$2" --local-dir "$MODELS/$3"
  "$PY311" "$here/lab/omlx_build.py" verify-model "$MODELS/$3" "$2"
}
fetch "$MODEL_REPO" "$MODEL_REVISION" "$MODEL_ID"
fetch "$DRAFT_REPO" "$DRAFT_REVISION" "$DRAFT_ID"

mkdir -p "$(dirname "$SETTINGS")"
[ -f "$SETTINGS" ] || printf '{"version": 4, "models": {}}\n' > "$SETTINGS"
tmp=$(mktemp "$STATE/.model_settings.XXXXXXXX")
trap 'rm -f "$tmp"' EXIT INT TERM
MODEL_ID="$MODEL_ID" DRAFT_ID="$DRAFT_ID" DRAFT="$MODELS/$DRAFT_ID" jaq -e '
  if .models["Qwen4-35B-A3B-oQ4e-mtp"].is_default == true then
    .models["Qwen4-35B-A3B-oQ4e-mtp"] += {is_default: false, is_pinned: false}
  end
  | .models[env.MODEL_ID] = {
      is_pinned: true, is_default: true, trust_remote_code: false,
      max_context_window: 131072, max_tokens: 16384,
      temperature: 1.0, top_p: 0.95, top_k: 20, ttl_seconds: null,
      skip_vision_encoder: true, mtp_enabled: false, qwen35_ane_prefill_enabled: false,
      dflash_enabled: false, dflash_draft_model: env.DRAFT}
  | .models[env.DRAFT_ID] = {is_hidden: true}
' "$SETTINGS" > "$tmp"
"$PY311" "$here/lab/omlx_build.py" publish "$TARGET" "$CURRENT"
ln -sfn "$FX_RELEASES/$FX_COMMIT" "$FX_RUNTIME"
mv "$tmp" "$SETTINGS"
