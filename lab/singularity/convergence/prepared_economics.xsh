use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
let mode = args[1]
let repeat = args[2].parse_int() ?? 0
guard repeat > 0 and repeat <= 8 else { exit 2 }
guard args[3] in ["each", "once"] else { exit 2 }
let once = args[3] == "once"
var observed = 0
var fuel = 0
var total = 0
var cells = 0
var scalar = 0
for case in cases {
  let batch = pipeline.execute_source_batch(case.source, mode, repeat, once)
  assert batch.admitted and batch.results.len() == repeat
  cells += batch.slots
  scalar += batch.scalar_slots
  for result in batch.results {
    assert result.result.ok and pipeline.render(result.result.value)? + "\n" == case.reference_stdout
    observed += 1
    total += result.result.value.integer
    fuel += result.remaining
  }
}
print f"cases={cases.len()} runs={observed} scalar_count={total} remaining={fuel} declared_slot_cells={cells} scalar_slot_cells={scalar}"
