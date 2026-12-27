use component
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
