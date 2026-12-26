use admission
use memory
use server
use tokenizer
use glimmer

let root = fs.open_root(p".")?

type FakeFile = {bodies: Map[Str, Str]}
type TickRow = {tick: Int, limited: Bool, samples: Int, limited_ticks: Int, last_available: Int,
                waiting: List[Str], prefilling: List[Str], running: List[Str]}

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let start_neg = match memory.start(-1, 1) {
    Err(e) => e.message
    Ok(_) => "ok"
  }
  let start_zero = match memory.start(1000, 0) {
    Err(e) => e.message
    Ok(_) => "ok"
  }
  emit("policy.start_neg", start_neg)?
  emit("policy.start_zero", start_zero)?
  let base = memory.start(1000, 1)?
  let obs_neg = match memory.observe(base, -1) {
    Err(e) => e.message
    Ok(_) => "ok"
  }
  emit("policy.observe_neg", obs_neg)?
  let seq1 = memory.observe(base, 900)?
  emit("policy.observe_900", {limited: memory.over_limit(seq1), samples: seq1.samples, ticks: seq1.ticks,
    limited_ticks: seq1.limited_ticks})?
  let seq2 = memory.observe(seq1, 1100)?
  emit("policy.observe_1100", {limited: memory.over_limit(seq2), samples: seq2.samples, ticks: seq2.ticks,
    limited_ticks: seq2.limited_ticks})?
  let seq3 = memory.observe(seq2, 1250)?
  emit("policy.observe_1250", {limited: memory.over_limit(seq3), samples: seq3.samples, ticks: seq3.ticks,
    limited_ticks: seq3.limited_ticks})?
  let seq4 = memory.observe(seq3, 999)?
  emit("policy.observe_999", {limited: memory.over_limit(seq4), samples: seq4.samples, ticks: seq4.ticks,
    limited_ticks: seq4.limited_ticks})?
  let cadence = memory.start(1000, 2)?
  emit("policy.due_0", memory.due(cadence))?
  let adv = memory.advance(cadence)
  emit("policy.advance", {due: memory.due(adv), ticks: adv.ticks, samples: adv.samples})?

  let tok = tokenizer.parse_tokenizer(root.read_text(p"tok-full.json")?)?
  let cfg = glimmer.parse_config(root.read_text(p"mini-s.json")?)?
  let quant = glimmer.parse_quant(root.read_text(p"mini-s.quant.json")?)?
  let fake = json.decode(root.read_text(p"fake.json")?)?.require(FakeFile)?
  let body = fake.bodies.get("basic")?
  var script: List[List[Float]] = []
  for i in range(80) {
    script += [[1.0]]
  }
  var scripts: Map[Str, List[List[Float]]] = map.empty()
  scripts = scripts.set("a", script)
  scripts = scripts.set("b", script)
  let empty_weights: Map[Str, Tensor] = map.empty()
  var srv = server.start_server("fx", tok, "fake", "cpu", cfg, quant, empty_weights, scripts, 4, 2)?
  srv = server.submit(srv, "a", body)?
  srv = server.submit(srv, "b", body)?
  var gate = memory.start(1000, 2)?
  let readings = [500, 0, 1000, 0, 1250, 2000]
  var tick = 0
  for reading in readings {
    let stepped = server.tick_guarded(srv, gate, false, reading)?
    srv = stepped.server
    gate = stepped.guard
    let taken = server.take_events(srv)
    srv = taken.server
    tick += 1
    emit(f"tick.{tick}", TickRow(tick: tick, limited: memory.over_limit(gate), samples: gate.samples,
      limited_ticks: gate.limited_ticks, last_available: gate.last_available, waiting: srv.admit.waiting,
      prefilling: srv.admit.prefilling, running: srv.admit.running))?
  }
  Ok(())
}
