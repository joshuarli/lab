#!/bin/sh
# Installs oMLX, downloads the pinned checkpoints and writes their oMLX model settings. Safe to rerun.
set -eu

for tool in brew uvx jaq; do
  command -v "$tool" >/dev/null || { echo "setup.sh: $tool is required" >&2; exit 1; }
done

MODELS="$HOME/.omlx/models"
SETTINGS="$HOME/.omlx/model_settings.json"

brew list --formula jundot/omlx/omlx >/dev/null 2>&1 || {
  brew tap jundot/omlx
  brew install jundot/omlx/omlx --with-custom-kernel --with-grammar
}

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
      max_context_window: 49152, max_tokens: 8192,
      temperature: 1.0, top_p: 0.95, top_k: 20, ttl_seconds: null,
      activation_fp16_enabled: true, mtp_enabled: false,
      dflash_enabled: true, dflash_draft_model: env.DRAFT})
  | .models["Qwen4-35B-A3B-Dflash2"] = {is_hidden: true}
' "$SETTINGS" > "$tmp"
mv "$tmp" "$SETTINGS"
