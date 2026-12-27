"""Mechanically extract exact ordinary normal branch and bind thin typed module API."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).parent
OLD=HERE.parent/"lab76-event-invalidation"
IMPLS=("baseline","candidate","root-scoped")
MARKER="let mode = args[0]\n"

def source(impl):
    raw=(OLD/f"{impl}.xsh").read_text()
    assert raw.count(MARKER)==1
    s=raw.split(MARKER)[0]
    transforms=[]
    def change(a,b,n=1):
        nonlocal s
        assert s.count(a)==n,(impl,a,s.count(a),n)
        s=s.replace(a,b);transforms.append(dict(before=a,after=b,count=n))
    if impl!="baseline":
        a=s.index("pure derive(");b=s.index("pure index_of(")
        change(s[a:b],"")
    for t in ("Host","Event","Input","Node","Patch"):
        change(f"type {t} =",f"export type {t} =")
    change("pure transition(old: State, e: Event, mode: Str)","pure transition(old: State, e: Event)")
    change('if mode != "epoch" and (!old.pending or n != old.epoch)',"if !old.pending or n != old.epoch")
    change("pure escape(raw: Str, mode: Str)","pure escape(raw: Str)")
    change('let amp = if mode == "escape" { raw } else { raw.replace("&", with: "&amp;") }','let amp = raw.replace("&", with: "&amp;")')
    change("pure render(i: Item, mode: Str)","pure render(i: Item)")
    change("escape(i.text, mode)","escape(i.text)",2)
    for expr in ("key","i.host","i.name"):
        change(f"escape({expr}, mode)",f"escape({expr})")
    change("pure diff_nodes(old: List[Node], wanted: List[Node], mode: Str)","pure diff_nodes(old: List[Node], wanted: List[Node])")
    change('mode == "recreate" or index_of(wanted, work[i].key) == -1','index_of(wanted, work[i].key) == -1')
    if impl=="baseline":
        change("pure derive(s: State, prior: Cache, mode: Str)","pure derive(s: State, prior: Cache)")
        change('s.sort == "cpu" and mode != "sort"','s.sort == "cpu"')
        change('(mode == "row" or old.item == i)','old.item == i')
        change("render(i, mode)","render(i)")
    else:
        change("pure reconcile(old: State, s: State, prior: Map[Host], committed: Bool, mode: Str)","pure reconcile(old: State, s: State, prior: Map[Host], committed: Bool)")
        change('''      if mode == "delete" {
        order_changed = false
      } else {
        signals += [Signal(id: h.id, added: false, removed: true, name: false, status: false, parent: false, cpu: false)]
        index = index.remove(h.id)
        writes += 1
      }''','''      signals += [Signal(id: h.id, added: false, removed: true, name: false, status: false, parent: false, cpu: false)]
      index = index.remove(h.id)
      writes += 1''')
        change('order_changed: order_changed and mode != "order"','order_changed: order_changed')
        change("pure reactive(old: State, s: State, prior: Reactive, committed: Bool, mode: Str)","pure reactive(old: State, s: State, prior: Reactive, committed: Bool)")
        change("reconcile(old, s, prior.index, committed, mode)","reconcile(old, s, prior.index, committed)")
        change(' and mode != "sort"',"")
        change('key != null and mode != "row"',"key != null")
        change('render(i, "normal")',"render(i)",2)
        change('render(item, "normal")',"render(item)")
    assert s.count("mode")==2,(impl,[l for l in s.splitlines() if "mode" in l])
    base=impl=="baseline"
    cache="Cache" if base else "Reactive"
    fresh="empty()" if base else "fresh()"
    derive='let next = derive(action.state, session.cache)?' if base else '''let committed = event.kind == "complete" and action.status == "accepted"
  let next = reactive(session.state, action.state, session.cache, committed)?'''
    path="nodes" if base else "data.nodes"
    api=f"""
# Thin public typed component adapter; algorithm and representation above.
export type Session = {{state: State, cache: {cache}}}
export type Advance = {{session: Session, status: Str, effects: List[Str], nodes: List[Node], patches: List[Patch]}}
export pure start() -> Session {{
  Session(state: initial(), cache: {fresh})
}}
export pure current(session: Session) -> List[Node] {{
  session.cache.{path}
}}
export pure advance(session: Session, event: Event) -> Result[Advance] {{
  let action = transition(session.state, event)
  {derive}
  let nodes = next.{path}
  let changes = diff_nodes(session.cache.{path}, nodes)
  Ok(Advance(session: Session(state: action.state, cache: next), status: action.status, effects: action.effects, nodes: nodes, patches: changes))
}}
"""
    return s+api,transforms
MAIN='''use component
type Compact = {event: Int, status: Str, effects: List[Str], nodes: Int, patch_counts: List[Int]}
let input = json.decode(p"input.json".read_text()?)?.require(component.Input)?
var session = component.start()
var compact: List[Compact] = []
for i in range(input.events.len()) {
  let action = component.advance(session, input.events[i])?
  let counts = [[p for p in action.patches if p.kind == kind].len() for kind in ["insert","remove","move","update"]]
  compact += [Compact(event: i, status: action.status, effects: action.effects, nodes: action.nodes.len(), patch_counts: counts)]
  session = action.session
}
let final = component.current(session)
print (json.encode({events: compact, final: final, retained: 0})?)
'''
VERIFY='''use component
type Trace = {event: Int, status: Str, effects: List[Str], nodes: List[component.Node], patches: List[component.Patch]}
let input = json.decode(p"input.json".read_text()?)?.require(component.Input)?
var session = component.start()
var traces: List[Trace] = []
for i in range(input.events.len()) {
  let action = component.advance(session, input.events[i])?
  traces += [Trace(event: i, status: action.status, effects: action.effects, nodes: action.nodes, patches: action.patches)]
  session = action.session
}
for row in traces { print (json.encode(row)?) }
'''
def generate():
    rows=[]
    for impl in IMPLS:
        d=HERE/impl;d.mkdir(exist_ok=True)
        s,transforms=source(impl)
        (d/"component.xsh").write_text(s)
        (d/"main.xsh").write_text(MAIN)
        (d/"verify.xsh").write_text(VERIFY)
        rows.append(dict(arm=impl, original_sha256=hashlib.sha256((OLD/f"{impl}.xsh").read_bytes()).hexdigest(),
                         bytes=len(s.encode()),sha256=hashlib.sha256(s.encode()).hexdigest(),transforms=transforms))
    (HERE/"source-transformations.json").write_text(json.dumps(rows,indent=2)+"\n")
if __name__=="__main__":
    generate()
