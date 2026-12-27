"""Generate exact driver variants and frozen compact output oracle (no XSH execution)."""
import gzip
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).parent
OLD=HERE.parent/"lab76-event-invalidation"
IMPLS=("baseline","candidate","root-scoped")
SETS=("regression","large")
MARKER="let mode = args[0]\n"
TYPES="""
# Measurement driver only; original function text above byte-identical.
type Trace = {event: Int, status: Str, effects: List[Str], nodes: List[Node], patches: List[Patch]}
type Compact = {event: Int, status: Str, effects: List[Str], nodes: Int, patch_counts: List[Int]}
let policy = args[0]
let input = json.decode(p"input.json".read_text()?)?.require(Input)?
var state = initial()
var traces: List[Trace] = []
var compact: List[Compact] = []
"""
DRIVER="""
for i in range(input.events.len()) {
  let e = input.events[i]
  let action = transition(state, e, "normal")
  CORE
  let patches = diff_nodes(OLD_NODES, NEW_NODES, "normal")
  let counts = [[p for p in patches if p.kind == kind].len() for kind in ["insert","remove","move","update"]]
  compact += [Compact(event: i, status: action.status, effects: action.effects, nodes: NEW_NODES.len(), patch_counts: counts)]
  if policy != "compact" {
    traces += [Trace(event: i, status: action.status, effects: action.effects, nodes: NEW_NODES, patches: patches)]
  }
  state = action.state
  cache = next
}
if policy == "verify" {
  for row in traces { print (json.encode(row)?) }
} else {
  let final = if policy == "compact" { FINAL_NODES } else { traces[traces.len()-1].nodes }
  print (json.encode({events: compact, final: final, retained: traces.len()})?)
}
"""
def source(impl):
    original=(OLD/f"{impl}.xsh").read_text()
    assert original.count(MARKER)==1
    prefix=original.split(MARKER)[0]
    base=impl=="baseline"
    init="var cache = empty()\n" if base else "var cache = fresh()\n"
    core='let next = derive(action.state, cache, "normal")?' if base else ('let committed = e.kind == "complete" and action.status == "accepted"\n  let next = reactive(state, action.state, cache, committed, "normal")?')
    body=DRIVER.replace("CORE",core).replace("OLD_NODES","cache.nodes" if base else "cache.data.nodes").replace("NEW_NODES","next.nodes" if base else "next.data.nodes").replace("FINAL_NODES","cache.nodes" if base else "cache.data.nodes")
    return prefix,prefix+TYPES+init+body
def trace(dataset,impl):
    with gzip.open(OLD/"receipts"/f"{dataset}-{impl}-normal.stdout.gz","rt") as f:
        return [json.loads(l) for l in f]
def reduced(row):
    return {k:row[k] for k in ("event","status","effects","nodes","patches")}
def compact(rows,retained):
    events=[dict(event=r["event"],status=r["status"],effects=r["effects"],nodes=len(r["nodes"]),
                 patch_counts=[sum(p["kind"]==k for p in r["patches"]) for k in ("insert","remove","move","update")])
            for r in rows]
    return dict(events=events,final=rows[-1]["nodes"],retained=len(rows) if retained else 0)
def build():
    source_records=[]
    for impl in IMPLS:
        prefix,out=source(impl)
        (HERE/f"{impl}.xsh").write_text(out)
        source_records.append({"arm":impl,"original_sha256":hashlib.sha256((OLD/f"{impl}.xsh").read_bytes()).hexdigest(),
          "exact_prefix_bytes":len(prefix.encode()),"prefix_sha256":hashlib.sha256(prefix.encode()).hexdigest(),
          "driver_sha256":hashlib.sha256(out.encode()).hexdigest()})
    (HERE/"source-manifest.json").write_text(json.dumps(source_records,indent=2)+"\n")
    for dataset in SETS:
        rows=trace(dataset,"baseline")
        for impl in IMPLS[1:]:
            assert [reduced(r) for r in trace(dataset,impl)]==[reduced(r) for r in rows]
        for retained in (False,True):
            name="retained" if retained else "compact"
            (HERE/f"{dataset}-{name}-oracle.json").write_text(json.dumps(compact(rows,retained),separators=(",",":"),ensure_ascii=False)+"\n")
if __name__=="__main__":
    build()
