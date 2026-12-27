# Usage: awk -f record-summary.awk shape-manifest.tsv raw-witness.stderr
# Conditional lower bound only: count construction final capacity and confirmed
# strong>1 COW new Vec capacity. Require single-worker replay independently.
BEGIN { FS=OFS="\t" }
function die(msg) { print "ERROR",FILENAME,FNR,msg >"/dev/stderr"; bad=1; exit 1 }
FNR==NR {
  if(NF!=3 || $1!~/^(cursor|context)$/ || $2!~/^[a-zA-Z_][a-zA-Z0-9_]*$/ || ($1 SUBSEP $2) in required) die("bad source manifest")
  required[$1,$2]=$3; widths[$1]++
  next
}
function shape_kind(len,shape,   group,a,n,i,k,v,seen) {
  group=(len==11?"cursor":(len==57?"context":""))
  if(group=="") return ""
  n=split(shape,a,",")
  if(n!=len)return ""
  for(i=1;i<=n;i++) {
    # Only exact actual source names/types can match. Other escaped arbitrary
    # dynamic record keys remain excluded, no decoding or projection.
    if(a[i]!~/^"[A-Za-z_][A-Za-z0-9_]*":[A-Za-z]+$/)return ""
    k=a[i]; sub(/^"/,"",k); sub(/".*$/,"",k)
    v=a[i]; sub(/^.*":/,"",v)
    if(k in seen || !((group SUBSEP k) in required) || required[group,k]!=v)return ""
    seen[k]=1
  }
  return group
}
$1=="xsh-lab22" {
  event=$2
  if(event=="overflow")die("bounded trace overflow; partial counts not qualifying")
  if(event=="construct-new") {
    if(NF!=7 || $3!~/^0x[0-9a-f]+$/ || $4!~/^[0-9]+$/ || $5!~/^[0-9]+$/ || $5<$4 || $6!=40)die("bad construction")
    g=shape_kind($4,$7)
    if(g!=""){construct[g]++;construct_bytes[g]+=$5*$6;orders[g,$7]=1}
    else other[event]++
  } else if(event=="field-cow") {
    if(NF!=13 || $4!~/^0x[0-9a-f]+$/ || $5!~/^0x[0-9a-f]+$/ || $6!~/^[0-9]+$/ || $6<1 || $7!~/^[0-9]+$/ || $8!~/^[0-9]+$/ || $9!~/^[0-9]+$/ || $10!~/^[0-9]+$/ || $9<$8 || $10<$8 || $11!=40)die("bad COW")
    g=shape_kind($8,$13)
    if(g==""){other[event]++;next}
    orders[g,$13]=1
    if($3=="strong-clone" && $4!=$5 && $6>1) {
      clones[g]++;clone_bytes[g]+=$10*$11
      clone_fields[g,$12]++
    } else if($3=="same" && $4==$5 && $6==1 && $7==0) same[g]++
    else if($3=="move-or-race" && $4!=$5 && $6==1 && $7>0) move[g]++
    else ambiguous[g]++
  } else if(event=="spread-source") {
    if(NF!=6 || $3!~/^0x[0-9a-f]+$/ || $4!~/^[0-9]+$/ || $5!~/^[0-9]+$/ || $5<$4)die("bad spread")
    g=shape_kind($4,$6)
    if(g!=""){spreads[g]++;spread_fields[g]+=$4;orders[g,$6]=1}
    else other[event]++
  } else if(event=="map-field-update" || event=="map-spread") {
    if(NF!=5 || $3!~/^0x[0-9a-f]+$/ || $4!~/^[0-9]+$/)die("bad map")
    g=shape_kind($4,$5)
    if(g!=""){maps[g,event]++;orders[g,$5]=1}
    else other[event]++
  } else die("unknown observation event")
  next
}
{ nonwitness++ }
END {
  if(bad)exit 1
  if(widths["cursor"]!=11 || widths["context"]!=57)die("wrong source manifest widths")
  groups[1]="cursor";groups[2]="context"
  for(i=1;i<=2;i++) {
    g=groups[i]; count=0
    for(key in orders){split(key,a,SUBSEP);if(a[1]==g)count++}
    print g,"exact_ordered_shapes",count
    print g,"new_constructs",construct[g]+0
    print g,"new_construct_final_slot_bytes",construct_bytes[g]+0
    print g,"strong_clone_events",clones[g]+0
    print g,"strong_clone_new_slot_bytes",clone_bytes[g]+0
    print g,"same_unique_events",same[g]+0
    print g,"weak_dissociation_events",move[g]+0
    print g,"ambiguous_events",ambiguous[g]+0
    print g,"spread_reads",spreads[g]+0
    print g,"spread_cloned_field_slots",spread_fields[g]+0
    print g,"map_field_updates_no_vec_bytes",maps[g,"map-field-update"]+0
    print g,"map_spreads_no_vec_bytes",maps[g,"map-spread"]+0
    print g,"conservative_new_slot_allocation_bytes",construct_bytes[g]+clone_bytes[g]
  }
  for(key in clone_fields){split(key,a,SUBSEP);print a[1],"clone_field",a[2],clone_fields[key]}
  for(key in other)print "other_width_match",key,other[key]
  print "nonwitness_stderr_lines",nonwitness+0
}
