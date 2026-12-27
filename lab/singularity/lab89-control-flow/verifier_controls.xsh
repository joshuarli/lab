use pipeline

pure ins(op: Str, arg = 0) -> pipeline.Instruction { pipeline.Instruction(op:, arg:) }

pure program(code: List[pipeline.Instruction]) -> pipeline.Program {
  let fn = pipeline.Compiled(name: "main", params: [], return_type: "Int", slots: 0, slot_types: [], code:)
  pipeline.Program(true, "", [fn])
}

# Both predecessor stacks at ip5 are [Int]. A backwards edge from ip7
# re-enters the same exact stack signature; one reachable return at ip8.
let valid = [ins("bool", 1), ins("jump-false-pop", 3), ins("int", 1), ins("jump", 2), ins("int", 2), ins("bool", 1), ins("jump-false-pop", 2), ins("jump", -2), ins("return")]
assert pipeline.verify_program(program(valid))
var wrong_target = valid
wrong_target[3] = ins("jump", 99)
assert !pipeline.verify_program(program(wrong_target))
var wrong_type = valid
wrong_type[2] = ins("bool", 0)
assert !pipeline.verify_program(program(wrong_type))
var wrong_depth = valid
wrong_depth[2] = ins("jump", 3)
assert !pipeline.verify_program(program(wrong_depth))
var wrong_condition = valid
wrong_condition[0] = ins("int", 1)
assert !pipeline.verify_program(program(wrong_condition))
var fallthrough = valid
fallthrough[8] = ins("int", 1)
assert !pipeline.verify_program(program(fallthrough))
assert !pipeline.verify_program(program([ins("jump", 0)]))
print "verified valid typed join/backedge; rejected target, join type, join depth, condition, fallthrough and no-return cycle"
