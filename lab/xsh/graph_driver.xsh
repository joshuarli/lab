##! Compare dependency order, closure, priorities and diagnostic text.

use solution

type Trial = {declared: List[Str], needs: Map[List[Str]], targets: List[Str]}
for item in json.decode(args[0])?.require(List[Trial])? {
  match solution.prepare(item.declared, item.needs, item.targets) {
    Ok(graph) => print (json.encode(graph)?)
    Err(e) => print (json.encode(e.message)?)
  }
}
