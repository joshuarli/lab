# jq -e -f validate-phase-stats.jq report.json
# Validate observed successful cold preparation, not early error.
def exact:
  type == "number" and . >= 0 and . < 9007199254740992 and . == floor;
def buckets: ["project_parse_load_exclusive","check_solve_fact_build_exclusive","declaration_publication_exclusive","lower_verify_install_exclusive","preparation_other_exclusive"];
def metrics: ["alloc_count","alloc_bytes"];
. as $r | ($r.allocation_by_phase // null) as $p |
($r.tracking_active == true) and ($r.status == 0) and ($p | type == "object") and
all(metrics[]; . as $m |
  ($r.construction[$m] | exact) and all(buckets[]; . as $k | ($p[$k][$m] | exact)) and
  (([buckets[] | $p[.][$m]] | add) == $r.construction[$m])) and
all(buckets[0:4][]; . as $k |
  ($r.wall_time_ns[$k] | exact and . > 0) and ($r.cpu_time_ns[$k] | exact) and
  ($p[$k].alloc_count > 0) and ($p[$k].alloc_bytes > 0))
