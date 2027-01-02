#!/bin/sh
# Interleaved same-window A/B for lever 2 on m1-max: xinfer-old (lever0 kit, master serial),
# xinfer-lever1 (lever1 generation.xsh, [window,kv,dim] sliding caches), xinfer-lever2 (ring
# sliding caches, same lever1 binary since lever 2 adds no native ops), stock MLX pipelined.
# Prints loadavg after each arm. usage: ab.sh OFFSET STEPS ROUNDS
set -eu
W=/Users/josh/repos/lab/.work/wt/xinfer-levers
L=$W/.work/tmp/lever
X6=/Users/josh/repos/lab/.work/wt/xinfer-7/.work/tmp/x6
OFFSET=${1:-2048}
STEPS=${2:-9}
ROUNDS=${3:-3}
load() { /usr/sbin/sysctl -n vm.loadavg; }
round=1
while [ "$round" -le "$ROUNDS" ]; do
  echo "== round $round offset $OFFSET load $(load)"
  cd "$L/old"
  env DYLD_LIBRARY_PATH=$L/kit-old/mlx/lib XSH_PREPARED_CACHE=off \
    $L/kit-old/xsh/target/release/xsh 2027-01-02-xinfer-lever1-old-xsh.xsh gpu $X6/model $L/cfg $OFFSET $STEPS \
    | grep -E 'serial\.offset[0-9]+\.(ms_per_step|last_token)|out\.offset' | sed "s/^/old.$round /"
  echo "load-after-old $(load)"
  cd "$L/lever1"
  env DYLD_LIBRARY_PATH=$L/kit-new/mlx/lib XSH_PREPARED_CACHE=off \
    $L/kit-new/xsh/target/release/xsh 2027-01-02-xinfer-lever1-xsh.xsh gpu $X6/model $L/cfg $OFFSET $STEPS \
    | grep -E '(serial|pipe)\.offset[0-9]+\.(ms_per_step|last_token)|exact\.offset|out\.offset' | sed "s/^/lever1.$round /"
  echo "load-after-lever1 $(load)"
  cd "$L/lever2"
  env DYLD_LIBRARY_PATH=$L/kit-new/mlx/lib XSH_PREPARED_CACHE=off \
    $L/kit-new/xsh/target/release/xsh 2027-01-02-xinfer-lever2-xsh.xsh gpu $X6/model $L/cfg $OFFSET $STEPS \
    | grep -E '(serial|pipe)\.offset[0-9]+\.(ms_per_step|last_token)|exact\.offset|out\.offset' | sed "s/^/lever2.$round /"
  echo "load-after-lever2 $(load)"
  cd "$L"
  env XINFER_OMLX_VENDOR=$X6/vendor_mlx_vlm \
    $X6/venv-oracle/bin/python 2027-01-02-xinfer-lever1-py.py $X6/model $OFFSET $STEPS \
    | grep -E '(serial|pipe)\.offset[0-9]+\.(ms_per_step|last_token)' | sed "s/^/mlx.$round /"
  echo "load-after-mlx $(load)"
  round=$((round + 1))
done
