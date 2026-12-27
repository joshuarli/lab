#!/bin/sh
# Frozen command wrapper, no candidate/fixture changes. Run once only after serial-slot grant.
set -u
set -e
sha256sum -c INPUTS.sha256 >manifest-check.out
printf '%s\n' 'ad56956036c7d9edf0d4503a853c61e9802d31d6b5a0c08b519a71e051eaf847  ../lab192-private.L1JKCx/bin/xsh' 'e9002873995bbcd0f61877f263a39c0bef5e007dfd60aec7a9d3c90f84743d1c  ../lab192-private.L1JKCx/bin/xsht' '564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd  /opt/codex/runtimes/codex-primary-runtime/dependencies/node/bin/node' | sha256sum -c >binary-check.out
set +e
(ulimit -v 1048576; timeout 180s node --jitless --max-old-space-size=256 verify.mjs) >v6-first.out 2>v6-first.err
vr=$?; printf '%s\n' "$vr" >v6-first.rc
printf 'V6 rc=%s\n' "$vr"
export XSH_PREPARED_CACHE=off
(ulimit -v 1048576; timeout 90s ../lab192-private.L1JKCx/bin/xsht check --format json compare.xsh) >xsh-check-first.out 2>xsh-check-first.err
cr=$?; printf '%s\n' "$cr" >xsh-check-first.rc
printf 'XSH checker rc=%s\n' "$cr"
if [ "$cr" -eq 0 ]; then
 (ulimit -v 1048576; timeout 90s ../lab192-private.L1JKCx/bin/xsh compare.xsh) >xsh-first.out 2>xsh-first.err
 xr=$?; printf '%s\n' "$xr" >xsh-first.rc
 cmp expected.txt xsh-first.out >xsh-first.cmp.out 2>xsh-first.cmp.err
 xc=$?; printf '%s\n' "$xc" >xsh-first.cmp.rc
 printf 'XSH runtime rc=%s cmp=%s\n' "$xr" "$xc"
else
 printf 'XSH execution not run; checker did not admit source.\n'
fi
