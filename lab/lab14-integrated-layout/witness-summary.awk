# Summarize actual candidate trace, not RSS or allocator traffic.
# awk -f witness-summary.awk < atom-witness.stderr
BEGIN { FS="\t"; OFS="\t" }
function fail(msg) { print "ERROR",NR,msg > "/dev/stderr"; bad=1; exit 1 }
$1=="xsh-lab14-packed" {
  if (NF!=7 || $3 !~ /^0x[0-9a-f]+$/ || $4 !~ /^[0-9]+$/ || $5 !~ /^[0-9]+$/ || $6!=72 || $7 !~ /^[0-9]+$/ || $5<$4) fail("bad backing event")
  e=$2; id=$3; rows=$4+0; cap=$5+0; rsize=$6+0; ssize=$7+0
  events[e]++
  if (e=="pack" || e=="pack-slice" || e=="push" || e=="store") {
    lens[id]=rows; caps[id]=cap; bytes[id]=cap*rsize+ssize
  } else if (e=="drop") {
    if (!(id in lens)) unregistered_drops++
    delete lens[id]; delete caps[id]; delete bytes[id]
  } else if (e=="fallback-push" || e=="fallback-store") {
    if (!(id in lens)) fail("fallback has no registered backing")
  } else if (e=="read-materialize") {
    if (!(id in lens)) fail("read has no registered backing")
    if (lens[id]!=rows || caps[id]!=cap) fail("read disagrees with known live backing")
    if (in_list) {
      list_reads++
      if (list_id=="") list_id=id
      else if (list_id!=id) list_multiple=1
    }
  } else fail("unknown event")
  next
}
$1=="LAB14_CHECKPOINT" {
  if (NF!=1 || checkpoint++ || in_list || lists) fail("bad checkpoint")
  for(id in lens) { at_checkpoint[id]=lens[id]; cp_bytes[id]=bytes[id]; live_lists++;live_rows+=lens[id];live_bytes+=bytes[id] }
  next
}
$1=="LAB14_LIST_BEGIN" {
  if(NF!=4 || checkpoint!=1 || in_list || $3 !~ /^[0-9]+$/ || $4 !~ /^[0-9]+$/) fail("bad list begin")
  key=$2 SUBSEP $3
  if (key in emitted) fail("duplicate object/list marker")
  emitted[key]=1; in_list=1; want_rows=$4+0; list_reads=0; list_id=""; list_multiple=0
  lists++; total_rows+=want_rows
  if (want_rows>=16) { eligible_lists++; eligible_rows+=want_rows }
  next
}
$1=="LAB14_LIST_END" {
  if (NF!=3 || !in_list || key!=$2 SUBSEP $3) fail("bad list end")
  if (list_reads) {
    if (list_multiple || list_reads!=want_rows || want_rows==0) { ambiguous_lists++; ambiguous_reads+=list_reads }
    else if (!(list_id in at_checkpoint)) { late_lists++; late_rows+=want_rows }
    else if (at_checkpoint[list_id]!=want_rows) { ambiguous_lists++; ambiguous_reads+=list_reads }
    else {
      matched_lists++; matched_rows+=want_rows
      if (!(list_id in matched)) {
        matched[list_id]=1; matched_unique++; matched_unique_rows+=at_checkpoint[list_id]; matched_unique_bytes+=cp_bytes[list_id]
      }
    }
  }
  in_list=0
  next
}
{ fail("unknown stderr line") }
END {
  if(bad) exit 1
  if(checkpoint!=1 || in_list || lists!=13731 || total_rows!=45828 || eligible_lists!=580 || eligible_rows!=26834) fail("incomplete actual cohort")
  print "actual_lists",lists
  print "actual_rows",total_rows
  print "policy_eligible_lists",eligible_lists
  print "policy_eligible_rows",eligible_rows
  print "checkpoint_all_traced_backings",live_lists+0
  print "checkpoint_all_traced_rows",live_rows+0
  print "checkpoint_all_traced_capacity_plus_struct_bytes",live_bytes+0
  print "matched_actual_lists",matched_lists+0
  print "matched_actual_rows",matched_rows+0
  print "matched_unique_checkpoint_backings",matched_unique+0
  print "matched_unique_checkpoint_rows",matched_unique_rows+0
  print "matched_unique_capacity_plus_struct_bytes",matched_unique_bytes+0
  print "late_actual_lists",late_lists+0
  print "late_actual_rows",late_rows+0
  print "ambiguous_actual_lists",ambiguous_lists+0
  print "ambiguous_read_events",ambiguous_reads+0
  print "unregistered_partial_drops",unregistered_drops+0
  names[1]="pack";names[2]="pack-slice";names[3]="push";names[4]="store";names[5]="drop";names[6]="fallback-push";names[7]="fallback-store";names[8]="read-materialize"
  for(i=1;i<=8;i++) print "event_" names[i],events[names[i]]+0
}
