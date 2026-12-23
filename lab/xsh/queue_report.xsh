##! Check completed development queues and locate independently verified submissions.

type Track = {harness: Str, module_revision: Str, guide: Str, api: Str}
type Template = {enable_thinking: Bool}
type Sampling = {chat_template_kwargs: Template}
type Plan = {tasks: List[Str], lanes: Int?, aid: Str, tools: Str?, calls: Int, grace: Int?, max_tokens: Int, harness: Str,
  module_revision: Str, guide: Str, api: Str, build: Str, models: Map[Str], timing_preflight: Bool?, sampling: Sampling?}
type Call = {output: Int?, reasoning: Int?, prompt_tokens: Int?, seconds: Float?, first_output_s: Float?}
type Agent = {task: Str, lane: Int, start_s: Float, recorded_output_per_s: Float, first_output_s: List[Float]}
type Edit = {observed_s: Float, sha256: Str, accepted: Bool, final: Bool}
type Ticket = {task: Str, cases: Int, outcome: Str, accepted: Bool, edits: List[Edit],
  first_correct_s: Float?, first_observed_pass: Bool?, agent_s: Float, total_s: Float,
  calls: List[Call], proposal_sha256: Str?, lane: Int?, start_s: Float?}
type Summary = {fixture: Bool, setup_s: Float, server_start_s: Float, wall_s: Float,
  completed: Int, verified: Int, verified_per_hour: Float, first_observed_pass: Int,
  unobserved: Int, output: Int, reasoning: Int, missing_output: Int, missing_reasoning: Int}
type Review = {task: Str, cases: Int, outcome: Str, accepted: Bool, edits: Int, calls: Int,
  first_observed_pass: Bool?, first_correct_s: Float?, agent_s: Float, source: Str?, patch: Str?,
  output: Int, reasoning: Int, missing_output: Int, missing_reasoning: Int, max_prompt: Int?}

proc read(file: Path) -> Result[Any, Error] {
  guard file.is_file() else { fail f"expected a regular file at {file}" }
  json.read(file)
}

proc review(dir: Path, name: Str, ticket: Ticket, plan: Plan) -> Result[Review, Error] {
  if ticket.task != name or ticket.cases <= 0 or ticket.calls.is_empty() or ticket.calls.len() > plan.calls + (plan.grace ?? 0) {
    fail f"{name} has inconsistent task or call counts"
  }
  if ticket.outcome == "call_limit" and ticket.calls.len() < plan.calls {
    fail f"{name} stopped short of the call limit"
  }
  if ticket.outcome not in ["submitted", "agent_failed", "no_artifact", "timeout", "call_limit"] {
    fail f"{name} has unknown outcome"
  }
  var first = null
  var correct = null
  var delivered: Edit? = null
  var previous = 0.0
  var seen = []
  for edit in ticket.edits {
    if edit.observed_s < previous or edit.observed_s > ticket.agent_s or edit.sha256 in seen {
      fail f"{name} has invalid edit observations"
    }
    previous = edit.observed_s
    seen += [edit.sha256]
    if first == null { first = edit.accepted }
    if correct == null and edit.accepted { correct = edit.observed_s }
    if edit.final {
      guard delivered == null else { fail f"{name} has multiple final edits" }
      delivered = edit
    }
  }
  let accepted = if let final = delivered { final.accepted } else { false }
  let submitted = ticket.outcome == "submitted"
  if ticket.accepted != accepted or submitted != (delivered != null)
      or ticket.first_observed_pass != first or ticket.first_correct_s != correct {
    fail f"{name} grade disagrees with observed edits"
  }
  var source = null
  var patch = null
  if let final = delivered {
    let file = dir / "solution.xsh"
    if !file.is_file() or hash.sha256(file)?.hex() != final.sha256 {
      fail f"{name} source differs from the judged submission"
    }
    if accepted { source = f"{name}/solution.xsh" }
  }
  if let digest = ticket.proposal_sha256 {
    let file = dir / "proposal.patch"
    if !accepted or !file.is_file() or hash.sha256(file)?.hex() != digest {
      fail f"{name} proposal differs from the saved receipt"
    }
    patch = f"{name}/proposal.patch"
  }
  var output = 0
  var reasoning = 0
  var missing_output = 0
  var missing_reasoning = 0
  var max_prompt = null
  for call in ticket.calls {
    let tokens = call.output ?? 0
    let thought = call.reasoning ?? 0
    if tokens < 0 or tokens > plan.max_tokens or thought < 0 or thought > tokens or (call.prompt_tokens ?? 0) < 0 {
      fail f"{name} has invalid token counts"
    }
    output += tokens
    reasoning += thought
    if call.output == null { missing_output += 1 }
    if call.reasoning == null { missing_reasoning += 1 }
    if let prompt = call.prompt_tokens {
      if prompt > (max_prompt ?? -1) { max_prompt = prompt }
    }
  }
  Review(task: name, cases: ticket.cases, outcome: ticket.outcome, accepted:, edits: seen.len(),
    calls: ticket.calls.len(), first_observed_pass: first, first_correct_s: correct, agent_s: ticket.agent_s,
    source:, patch:, output:, reasoning:, missing_output:, missing_reasoning:, max_prompt:)
}

proc report(root: Path, known: List[Str], tracks: List[Track]) -> Result[Str, Error] {
  guard root.is_dir() else { fail "expected a local queue directory" }
  let plan = read(root / "plan.json")?.require(Plan)?
  let track = Track(harness: plan.harness, module_revision: plan.module_revision, guide: plan.guide, api: plan.api)
  guard track in tracks else { fail "unknown XSH development track" }
  let saved = read(root / "complete.json")?.require(Summary)?
  if !saved.fixture or saved.wall_s <= 0.0 or plan.tasks.is_empty() {
    fail "expected a completed ticket queue"
  }
  var tasks: List[Review] = []
  let ready = saved.setup_s + saved.server_start_s
  var elapsed = ready
  var previous = ready
  var ends: Map[Float] = {}
  var active_s = 0.0
  var active_until = 0.0
  var agents: List[Agent] = []
  if let lanes = plan.lanes {
    if lanes not in [1, 2, 4] or lanes > plan.tasks.len() { fail "invalid lane count" }
  }
  var verified = 0
  var first_observed_pass = 0
  var unobserved = 0
  var output = 0
  var reasoning = 0
  var missing_output = 0
  var missing_reasoning = 0
  for name in plan.tasks {
    if name not in known or name in [item.task for item in tasks] { fail "unknown or duplicate task" }
    let dir = root / name
    if !dir.is_dir() { fail f"expected a ticket directory for {name}" }
    let ticket = read(dir / "result.json")?.require(Ticket)?
    let row = review(dir, name, ticket, plan)?
    tasks += [row]
    if ticket.agent_s < 0.0 or ticket.total_s < ticket.agent_s { fail f"{name} has invalid times" }
    if let lanes = plan.lanes {
      let lane = ticket.lane ?? 0
      let start = ticket.start_s ?? -1.0
      if lane < 1 or lane > lanes or start < previous or start < (ends.get(f"{lane}") ?? ready) {
        fail f"{name} has an inconsistent lane or start time"
      }
      let finish = start + ticket.total_s
      ends = ends.set(f"{lane}", finish)
      previous = start
      if finish > elapsed { elapsed = finish }
      guard ticket.agent_s > 0.0 else { fail f"{name} has no agent interval" }
      let stop = start + ticket.agent_s
      if stop > active_until {
        let begin = if start > active_until { start } else { active_until }
        active_s += stop - begin
        active_until = stop
      }
      let latencies = collect {
        for call in ticket.calls {
          if let first = call.first_output_s {
            if first < 0.0 or first > (call.seconds ?? ticket.agent_s) or first > ticket.agent_s {
              fail f"{name} has invalid first output timing"
            }
            yield first
          }
        }
      }
      agents += [Agent(task: name, lane:, start_s: start, recorded_output_per_s: row.output.float() / ticket.agent_s,
                       first_output_s: latencies)]
    } else {
      if ticket.lane != null or ticket.start_s != null { fail "missing lane count" }
      elapsed += ticket.total_s
    }
    if row.accepted { verified += 1 }
    if row.first_observed_pass == true { first_observed_pass += 1 }
    if row.first_observed_pass == null { unobserved += 1 }
    output += row.output
    reasoning += row.reasoning
    missing_output += row.missing_output
    missing_reasoning += row.missing_reasoning
  }
  if saved.setup_s < 0.0 or saved.server_start_s < 0.0 or elapsed > saved.wall_s {
    fail "inconsistent queue wall time"
  }
  let rate = verified.float() * 3600.0 / saved.wall_s
  if (rate - saved.verified_per_hour).abs() > 0.000000001 { fail "inconsistent throughput" }
  let summary = Summary(fixture: true, setup_s: saved.setup_s, server_start_s: saved.server_start_s,
    wall_s: saved.wall_s, verified_per_hour: saved.verified_per_hour, completed: tasks.len(),
    verified:, first_observed_pass:, unobserved:, output:, reasoning:, missing_output:, missing_reasoning:)
  if summary != saved { fail "queue totals disagree with ticket records" }
  let config: Map[Any] = {aid: plan.aid, tools: plan.tools, harness: track.harness, module_revision: track.module_revision,
    guide: track.guide, api: track.api, build: plan.build, models: plan.models, timing_preflight: plan.timing_preflight}
  if let lanes = plan.lanes {
    guard ends.len() == lanes else { fail "unused lane" }
    let timing = {active_s, recorded_output_per_active_s: output.float() / active_s,
                  recorded_output_per_wall_s: output.float() / saved.wall_s, agents}
    var options = config.set("lanes", lanes)
    if let sampling = plan.sampling {
      options = options.set("enable_thinking", sampling.chat_template_kwargs.enable_thinking)
    }
    if let grace = plan.grace {
      options = options.set("budget", {calls: plan.calls, grace, max_tokens: plan.max_tokens})
    }
    return json.encode({config: options, summary, tasks, timing})
  }
  json.encode({config, summary, tasks})
}

match report(fp"{args[0]}", json.decode(args[1])?.require()?, json.decode(args[2])?.require()?) {
  Ok(line) => print $line
  Err(problem) => {
    eprint $problem.message
    exit 1
  }
}
