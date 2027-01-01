#!/bin/sh
set -eu
# Create the offline oracle venv used only by the external MLX reference arm
# (real_speed.sh bf16, glimmer_real_reference.py, the tokenizer/template vector
# oracles). It is not needed by the xinfer engine or by make xinfer-native-check.
# The interpreter is the host's Homebrew python3 (3.15 on sentry/m1-max); the
# packages are pinned to the XINF-6 oracle versions. Needs gh for the vendored
# oMLX mlx_vlm files; no checkpoint is loaded.
#
# usage: sh xinfer/native/oracle_venv.sh [DEST]    (default .work/tmp/x6/venv-oracle)
root=$PWD
dest=${1:-"$root/.work/tmp/x6/venv-oracle"}
vendor=${XINFER_OMLX_VENDOR:-"$root/.work/tmp/x6/vendor_mlx_vlm"}
py=${XINFER_ORACLE_BASE_PYTHON:-"$(command -v python3)"}
[ "$("$py" -c 'import sys; print(sys.version_info >= (3, 11))')" = True ] || {
  echo "oracle_venv: python3 at $py is older than 3.11 (Homebrew python3 is 3.15 here)" >&2
  exit 1
}
rm -rf "$dest"
uv venv "$dest" --python "$py"
vp="$dest/bin/python"
uv pip install --python "$vp" mlx==0.32.5 numpy transformers==5.25.1 tokenizers==0.23.3
uv pip install --python "$vp" \
  "mlx-vlm @ git+https://github.com/Blaizzy/mlx-vlm@36494b42c7676081aa3c14878b3175b90c2fedf4" \
  "mlx-lm @ git+https://github.com/ml-explore/mlx-lm@0d4d3d04f8ab7ce4a51e7209e8615755a48ba94d"
mkdir -p "$vendor"
"$vp" - "$root" "$vendor" <<'PY'
import base64, hashlib, json, subprocess, sys
from pathlib import Path
root, vendor = Path(sys.argv[1]), Path(sys.argv[2])
manifest = json.loads((root / "xinfer/fixtures/glimmer-vendor.json").read_text())
rev, prefix = manifest["omlx_revision"], manifest["omlx_path"]
for rel, digest in manifest["files"].items():
    target = vendor / rel
    if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
        continue
    url = f"repos/laputa-systems/omlx/contents/{prefix}/{rel}?ref={rev}"
    out = subprocess.run(["gh", "api", url, "--jq", ".content"], capture_output=True, text=True, check=True).stdout
    data = base64.b64decode(out)
    assert hashlib.sha256(data).hexdigest() == digest, rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
print("vendor ok", vendor)
PY
"$vp" -c "import sys, mlx.core as mx; print('oracle venv python', sys.version.split()[0], 'mlx', mx.__version__, 'gpu', mx.metal.is_available())"
