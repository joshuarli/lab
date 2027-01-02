#!/bin/sh
# In-process xinfer concurrency probe on m1-max (2K prompt, 8 tokens, n=1/2/4 batched lanes).
# usage: conc.sh OUTDIR
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
W=/Users/josh/repos/lab/.work/wt/xinfer-levers
K=$W/.work/tmp/xinfer-native
X6=/Users/josh/repos/lab/.work/wt/xinfer-7/.work/tmp/x6
OUTDIR=$1
mkdir -p "$OUTDIR"
OUTDIR=$(cd "$OUTDIR" && pwd)
run=$(mktemp -d "$W/.work/tmp/measure/conc.XXXXXX")
trap 'rm -rf "$run"' EXIT
for f in server.xsh tokenizer.xsh glimmer_unicode.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh; do cp "$W/xinfer/$f" "$run/"; done
cp "$W/xinfer/policy/admission.xsh" "$W/xinfer/policy/memory.xsh" "$run/"
cp "$W/lab/evidence/refresh/2027-01-02-xinfer-conc-probe.xsh" "$run/conc_probe.xsh"
cp "$X6/hf/config.json" "$X6/hf/tokenizer.json" "$run/"
cd "$run"
export DYLD_LIBRARY_PATH=$K/mlx/lib XSH_PREPARED_CACHE=off
$K/xsh/target/release/xsht check conc_probe.xsh
echo "start load=$(/usr/sbin/sysctl -n vm.loadavg)"
$K/xsh/target/release/xsh conc_probe.xsh gpu "$X6/model" 140 8 | tee "$OUTDIR/xinfer-conc-2k.log"
echo "end load=$(/usr/sbin/sysctl -n vm.loadavg)"
