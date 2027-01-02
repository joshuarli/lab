#!/bin/sh
set -eu
kit=${XINFER_NATIVE_KIT:-"$PWD/.work/tmp/xinfer-native"}
check_python=${CHECK_PYTHON:-python3}
bin=$kit/xsh/target/release
test -x "$bin/xsh" || { echo "missing xsh at $bin" >&2; exit 1; }
test -x "$bin/xsht" || { echo "missing xsht at $bin" >&2; exit 1; }
orig=$PWD
export TMPDIR="$orig/.work/tmp"
mkdir -p "$TMPDIR"
run=$(mktemp -d "$TMPDIR/ceiling.XXXXXXXX")
trap 'rm -r "$run"' EXIT
interrupt_check() {
  trap - EXIT "$1"
  rm -r "$run"
  kill -s "$1" "$$"
}
trap 'interrupt_check HUP' HUP
trap 'interrupt_check INT' INT
trap 'interrupt_check TERM' TERM
cp xinfer/server.xsh xinfer/http_transport.xsh xinfer/glimmer.xsh xinfer/tokenizer.xsh \
   xinfer/glimmer_unicode.xsh xinfer/generation.xsh xinfer/glimmer_template.xsh xinfer/wire_json.xsh "$run/"
cp xinfer/policy/admission.xsh xinfer/policy/memory.xsh xinfer/policy/blocks.xsh "$run/"
cp xinfer/prefix_cache.xsh "$run/"
cp xinfer/native/ceiling_test.xsh "$run/"
"$check_python" -B "$orig/xinfer/native/stage4_oracle.py" prepare "$run"
"$check_python" -B - "$run" <<'PY'
import json, sys
from pathlib import Path
run = Path(sys.argv[1])
cfg = json.loads((run / 'mini-s.json').read_text())
text = cfg.get('text_config', cfg)
text['max_position_embeddings'] = 1048576
(run / 'mini-big.json').write_text(json.dumps(cfg))
quant = json.loads((run / 'mini-s.quant.json').read_text())
(run / 'mini-big.quant.json').write_text(json.dumps(quant))
PY
cd "$run"
isolated() {
  timeout 60 /usr/bin/sandbox-exec -D USER="$HOME" -D KIT="$kit" -D RUN="$run" -p '
    (version 1)
    (allow default)
    (deny network*)
    (deny process-fork)
    (deny file-write*)
    (allow file-write* (subpath (param "RUN")))
    (deny file-read-data (subpath (param "USER")))
    (allow file-read-data (subpath (param "KIT")) (subpath (param "RUN")))
    (deny process-exec)
    (allow process-exec (literal "/usr/bin/env") (subpath (param "KIT")))
  ' /usr/bin/env -i HOME="$run" TMPDIR="$run" XSH_PREPARED_CACHE=off DYLD_LIBRARY_PATH="$kit/mlx/lib" "$@"
}
isolated "$bin/xsht" check ceiling_test.xsh
isolated "$bin/xsh" ceiling_test.xsh > actual.jsonl
"$check_python" -B "$orig/xinfer/native/ceiling_oracle.py" check "$run/actual.jsonl"
