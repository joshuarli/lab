#!/bin/sh
# Runs in the xld lab container: isolates field-read and parameter-copy rules.
set -eu
OUT=/perf/results
export XSH_PREPARED_CACHE=off
cat /proc/loadavg >"$OUT/batch-f-load.txt"
for mode in base f_res_len f_obj_name f_symbol_value f_symbols_len f_unit_symbol f_row f_row_let f_positions_len f_list_arg f_int_list f_sections_data_len f_bytes_len f_bytes_byte f_bytes_unpack inline_symbol inline_row; do
    /opt/xsh/xsht runtime-stats --json "$OUT/rules-$mode.json" /perf/repro/copy_rules.xsh -- "$mode" >/dev/null 2>&1 || true
done
echo done
