#!/bin/sh
set -eu

OMLX_VERSION=0.8.6rc1
PI_VERSION=1.10.0
PI_SUBAGENTS_VERSION=0.90.0
PI_RUNTIME="${XDG_DATA_HOME:-$HOME/.local/share}/pi-runtime/current"
USR_ROOT="${USR_ROOT:-$HOME/usr}"

fail() {
  echo "setup.sh: $*" >&2
  exit 1
}

for tool in brew uvx jaq; do
  command -v "$tool" >/dev/null || fail "$tool is required"
done

MODELS="$HOME/.omlx/models"
SETTINGS="$HOME/.omlx/model_settings.json"

if ! brew list --formula jundot/omlx/omlx >/dev/null 2>&1; then
  brew tap jundot/omlx
  formula="$(brew --repository jundot/omlx)/Formula/omlx.rb"
  grep -q 'refs/tags/v0.8.6rc1.tar.gz' "$formula" ||
    fail "the jundot/omlx tap no longer builds v0.8.6rc1; check out the tap revision that does, or install $OMLX_VERSION manually"
  brew install jundot/omlx/omlx --with-custom-kernel --with-grammar
fi

[ "$(omlx --version 2>/dev/null || true)" = "$OMLX_VERSION" ] ||
  fail "oMLX $OMLX_VERSION is required, found $(omlx --version 2>/dev/null || echo none)"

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
  | .models["Qwen4-35B-A3B-oQ4e-mtp"] = ((.models["Qwen4-35B-A3B-oQ4e-mtp"] // {}) + {
      is_pinned: true, is_default: true, trust_remote_code: true,
      max_context_window: 131072, max_tokens: 16384,
      temperature: 1.0, top_p: 0.95, top_k: 20, ttl_seconds: null,
      activation_fp16_enabled: true, mtp_enabled: false,
      qwen4_ple_ssd_offload: true, qwen35_ane_prefill_enabled: false,
      dflash_enabled: true, dflash_draft_model: env.DRAFT})
  | .models["Qwen4-35B-A3B-Dflash2"] = {is_hidden: true}
' "$SETTINGS" > "$tmp"
mv "$tmp" "$SETTINGS"
