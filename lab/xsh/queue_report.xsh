##! Check completed development queues and locate independently verified submissions.

type Track = {harness: Str, module_revision: Str, guide: Str, api: Str}
type Plan = {tasks: List[Str], aid: Str, tools: Str?, calls: Int, max_tokens: Int, harness: Str,
  module_revision: Str, guide: Str, api: Str, build: Str, models: Map[Str], timing_preflight: Bool?}
type Call = {output: Int?, reasoning: Int?, prompt_tokens: Int?}
type Edit = {observed_s: Float, sha256: Str, accepted: Bool, final: Bool}
type Ticket = {task: Str, cases: Int, outcome: Str, accepted: Bool, edits: List[Edit],
  first_correct_s: Float?, first_observed_pass: Bool?, agent_s: Float, total_s: Float,
  calls: List[Call], proposal_sha256: Str?}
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
  if ticket.task != name or ticket.cases <= 0 or ticket.calls.is_empty() or ticket.calls.len() > plan.calls {
    fail f"{name} has inconsistent task or call counts"
  }
  if ticket.outcome not in ["submitted", "agent_failed", "no_artifact", "timeout"] {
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
  var elapsed = saved.setup_s + saved.server_start_s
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
    elapsed += ticket.total_s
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
  let config = {aid: plan.aid, tools: plan.tools, harness: track.harness, module_revision: track.module_revision,
    guide: track.guide, api: track.api, build: plan.build, models: plan.models, timing_preflight: plan.timing_preflight}
  json.encode({config, summary, tasks})
}

match report(fp"{args[0]}", json.decode(args[1])?.require()?, json.decode(args[2])?.require()?) {
  Ok(line) => print $line
  Err(problem) => {
    eprint $problem.message
    exit 1
  }
}
