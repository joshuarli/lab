##! Act as a caller that must recover the original typed error after graph execution.

use check_graph

error Step = Probe(code: Int, message: Str) | Apply(code: Int, message: Str) | Verify(code: Int, message: Str)

proc record(name: Str, phase: Str) {
  if let Ok(dir) = e"CALL_LOG" {
    let log = fs.temp_sibling(fp"{dir}/event")?
    log.write(f"{name}-{phase}")
  }
}

proc probe(name: Str) -> Result[check_graph.Probe, Error] {
  record(name, "probe")
  return Err(Step.Probe(code: 31, message: "failed")) when name == "probe"
  let ready = name == "ready"
  let conflict = name == "conflict"
  Ok(check_graph.Probe(current: ready, conflict:, detail: if conflict { "failed" } else { "cached" }))
}

proc apply(name: Str) {
  record(name, "apply")
  return Err(Step.Apply(code: 47, message: "failed")) when name == "apply"
}

proc verify(name: Str) -> Result[check_graph.Probe, Error] {
  record(name, "verify")
  return Err(Step.Verify(code: 59, message: "failed")) when name == "verify"
  let failed = name == "post"
  Ok(check_graph.Probe(current: !failed, conflict: false, detail: if failed { "failed" } else { "added" }))
}

type Trial = {order: List[Str], needs: Map[List[Str]], jobs: Int}
for trial in json.decode(args[0])?.require(List[Trial])? {
  var tasks: Map[check_graph.Task] = {}
  var priority: Map[Int] = {}
  for name in trial.order {
    tasks = tasks.set(name, check_graph.Task(probe:, apply:, verify:, resources: [], reconcile: false))
    priority = priority.set(name, 0)
  }
  let graph = check_graph.Graph(order: trial.order, needs: trial.needs, priority:)
  var calls: List[Str] = []
  let settled: Result[check_graph.Settlement, Error] = tempdir room {
    let result = env ({CALL_LOG: room.display()}) { check_graph.settle(graph, tasks, trial.jobs) }?
    calls = [item.path.read_text()? for item in fs.children(room)?] |> sort()
    result
  }?
  let legacy = check_graph.reconcile(graph, tasks, trial.jobs)
  match settled {
    Err(problem) => print (json.encode({failure: problem.message, legacy: legacy is Err(_), calls})?)
    Ok(value) => {
      var causes: Map[Str] = {}
      for {key: name, value: cause} in value.causes {
        let label = match cause {
          Step.Probe {code, ..} => f"probe:{code}"
          Step.Apply {code, ..} => f"apply:{code}"
          Step.Verify {code, ..} => f"verify:{code}"
          else => "wrong type"
        }
        causes = causes.set(name, f"{label}:{cause.message}")
      }
      print (json.encode({outcomes: value.outcomes, causes, legacy: legacy? == value.outcomes, calls})?)
    }
  }
}
