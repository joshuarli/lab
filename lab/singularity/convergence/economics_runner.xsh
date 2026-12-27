use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
let mode = args[1]
let repeat = args[2].parse_int() ?? 0
guard repeat > 0 and repeat <= 3 else { exit 2 }
var observed = 0
var fuel = 0
var total = 0
var cells = 0
var scalar = 0
for case in cases {
  let program = pipeline.compile(case.source)
  assert program.admitted
  for fn in program.functions {
    cells += fn.slots
    for kind in fn.slot_types { if kind in ["Int", "Bool"] { scalar += 1 } }
  }
  for _ in range(repeat) {
    let result = pipeline.execute_mode(program, mode)
    assert result.result.ok
    assert pipeline.render(result.result.value)? + "\n" == case.reference_stdout
    observed += 1
    total += result.result.value.integer
    fuel += result.remaining
  }
}
print f"cases={cases.len()} runs={observed} scalar_count={total} remaining={fuel} declared_slot_cells={cells} scalar_slot_cells={scalar}"
