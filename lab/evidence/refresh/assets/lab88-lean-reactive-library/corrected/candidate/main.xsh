use component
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
