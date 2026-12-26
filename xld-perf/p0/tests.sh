#!/bin/sh
# Runs in the xld-lab container: checks semantics with the patched runtime.
# Uses the patched verification xsht (same source tree at /src) to run native tests.
set -eu
OUT=/perf/p0/results
mkdir -p "$OUT"
export XSH_PREPARED_CACHE=off
xsht=/xshbin/xsht-be6-p0
cat /proc/loadavg >"$OUT/tests-load.txt"
"$xsht" test tests/xsh/shared-list-values.xsh tests/xsh/generic-comprehension-list-builds.xsh tests/xsh/typing-generic-comprehensions.xsh tests/xsh/scalar-iteration.xsh tests/xsh/root-binding-publication.xsh tests/xsh/negative-index.xsh --jobs 4 >"$OUT/tests-targeted.out" 2>"$OUT/tests-targeted.err" || echo "targeted exit=$?" >>"$OUT/exits.txt"
# The full native tests/xsh suite under the patched runtime (bounded; quiet host check first).
"$xsht" test tests/xsh --jobs 8 >"$OUT/tests-xsh.out" 2>"$OUT/tests-xsh.err" || echo "xsh-suite exit=$?" >>"$OUT/exits.txt"
echo done
