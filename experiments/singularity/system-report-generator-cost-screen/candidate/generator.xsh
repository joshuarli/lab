type Mapping = {mapper: Str, fields: List[Str]}
type PairSpec = {stem: Str, source: Str, target: Str, maps: List[Mapping]}
let specs = [
  PairSpec("observation_scope", "ObservationScope", "JsonObservationScope", [
    Mapping("text_observation", ["mount_namespace", "network_namespace", "pid_namespace", "cgroup_namespace", "uts_namespace", "ipc_namespace", "user_namespace", "time_namespace", "visible_cgroup"]),
  ]),
  PairSpec("cgroup_resource", "CgroupResource", "JsonCgroupResource", [
    Mapping("text_observation", ["path"]),
    Mapping("observation_state", ["state"]),
  ]),
  PairSpec("network_address", "NetworkAddress", "JsonNetworkAddress", [
    Mapping("text_observation", ["address", "broadcast"]),
    Mapping("network_attributes", ["attributes"]),
  ]),
]
pure emit(pair: PairSpec, reverse: Bool) -> Str {
  let suffix = if reverse { "_xsh" } else { "_json" }
  let source = if reverse { pair.target } else { pair.source }
  let target = if reverse { "Result[" + pair.source + "]" } else { pair.target }
  let propagation = if reverse { "?" } else { "" }
  var output = "pure " + pair.stem + suffix + "(value: " + source + ") -> " + target + " {\n  {\n    ...value,\n"
  for mapping in pair.maps {
    for field in mapping.fields {
      output += "    " + field + ": " + mapping.mapper + suffix + "(value." + field + ")" + propagation + ",\n"
    }
  }
  output + "  }\n}"
}
var bodies: List[Str] = []
for pair in specs { bodies += [emit(pair, false), emit(pair, true)] }
print (bodies.join("\n\n"))
