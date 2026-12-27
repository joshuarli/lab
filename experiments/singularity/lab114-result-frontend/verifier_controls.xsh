use pipeline

pure ins(op: Str, arg = 0, data: List[Int] = []) -> pipeline.Instruction { pipeline.Instruction(op:, arg:, data:) }

pure program(code: List[pipeline.Instruction], return_type = "Int") -> pipeline.Program {
  let fn = pipeline.Compiled(name: "main", params: [], return_type:, slots: 0, slot_types: [], code:)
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

# Valid Bytes -> OptionalInt -> lazy Int fallback with typed join.
let byte_code = [ins("bytes", data: [0, 255]), ins("int", 0), ins("byte-at"), ins("fallback-skip", 2), ins("int", 9), ins("return")]
assert pipeline.verify_program(program(byte_code))
var bad_payload = byte_code
bad_payload[0] = ins("bytes", data: [256])
assert !pipeline.verify_program(program(bad_payload))
bad_payload[0] = ins("bytes", data: [-1])
assert !pipeline.verify_program(program(bad_payload))
var bad_receiver = byte_code
bad_receiver[0] = ins("int", 1)
assert !pipeline.verify_program(program(bad_receiver))
var bad_index = byte_code
bad_index[1] = ins("bool", 0)
assert !pipeline.verify_program(program(bad_index))
var bad_fallback = byte_code
bad_fallback[2] = ins("+")
assert !pipeline.verify_program(program(bad_fallback))
var bad_join = byte_code
bad_join[4] = ins("bool", 1)
assert !pipeline.verify_program(program(bad_join))
assert !pipeline.verify_program(program([ins("int", 7), ins("byte-len"), ins("return")]))
assert !pipeline.verify_program(program([ins("int", 7), ins("fallback-skip", 2), ins("int", 9), ins("return")]))
print "verified real typed Bytes/OptionalInt/fallback join; rejected invalid bytes, receiver/index/fallback/join/len"

# Verified homogeneous list construction, update, closed record and read.
let collection = [ins("int", 1), ins("int", 2), ins("list-build", 2), ins("int", 0), ins("int", 7), ins("list-set"), ins("bool", 1), ins("wide-record"), ins("field-value"), ins("int", 1), ins("list-index"), ins("return")]
assert pipeline.verify_program(program(collection))
var wrong_element = collection
wrong_element[0] = ins("bool", 1)
assert !pipeline.verify_program(program(wrong_element))
var wrong_count = collection
wrong_count[2] = ins("list-build", 3)
assert !pipeline.verify_program(program(wrong_count))
var wrong_index = collection
wrong_index[3] = ins("bool", 1)
assert !pipeline.verify_program(program(wrong_index))
var wrong_store = collection
wrong_store[4] = ins("bool", 1)
assert !pipeline.verify_program(program(wrong_store))
var wrong_record = collection
wrong_record[6] = ins("int", 1)
assert !pipeline.verify_program(program(wrong_record))
var wrong_field = collection
wrong_field[8] = ins("field-overflow")
assert !pipeline.verify_program(program(wrong_field))
assert !pipeline.verify_program(program([ins("int", 1), ins("list-build", 1), ins("int", 2), ins("list-concat"), ins("return")], "List[Int]"))
assert !pipeline.verify_program(program([ins("int", 1), ins("bool", 1), ins("range-step"), ins("return")]))
let callee = pipeline.Compiled(name: "identity", params: ["List[Int]"], return_type: "List[Int]", slots: 1, slot_types: ["List[Int]"], code: [ins("load", 0), ins("return")])
let caller = pipeline.Compiled(name: "main", params: [], return_type: "List[Int]", slots: 0, slot_types: [], code: [ins("int", 1), ins("list-build", 1), ins("call", 0), ins("return")])
assert pipeline.verify_program(pipeline.Program(true, "", [callee, caller]))
var wrong_call = caller
wrong_call.code = [ins("bool", 1), ins("call", 0), ins("return")]
assert !pipeline.verify_program(pipeline.Program(true, "", [callee, wrong_call]))
print "verified List[Int]/WideSum/typed call; rejected element/count/index/store/record/field/append/range/call"

# Compiler-owned typed success/Err branches and the result propagation edge.
let result_join = [ins("bool", 1), ins("jump-false-pop", 4), ins("int", 7), ins("result-ok"), ins("jump", 3), ins("tar-invalid", data: [195, 169]), ins("result-err"), ins("result-try"), ins("result-ok"), ins("return")]
assert pipeline.verify_program(program(result_join, "Result[Int]"))
assert pipeline.verify_program(program([ins("tar-invalid", data: [65]), ins("result-err"), ins("result-is-err"), ins("return")], "Bool"))
var mismatch = result_join
mismatch[6] = ins("int", 1)
assert !pipeline.verify_program(program(mismatch, "Result[Int]"))
assert !pipeline.verify_program(program([ins("tar-invalid", data: [255]), ins("result-err"), ins("return")], "Result[Int]"))
assert !pipeline.verify_program(program([ins("tar-invalid", data: [256]), ins("result-err"), ins("return")], "Result[Int]"))
assert !pipeline.verify_program(program([ins("bool", 1), ins("result-ok"), ins("return")], "Result[Int]"))
assert !pipeline.verify_program(program([ins("int", 7), ins("result-err"), ins("return")], "Result[Int]"))
assert !pipeline.verify_program(program([ins("int", 7), ins("result-is-ok"), ins("return")], "Bool"))
assert !pipeline.verify_program(program([ins("int", 7), ins("result-try"), ins("result-ok"), ins("return")], "Result[Int]"))
assert !pipeline.verify_program(program([ins("int", 7), ins("result-ok"), ins("result-try"), ins("return")], "Int"))
assert !pipeline.verify_program(program([ins("break-placeholder"), ins("int", 1), ins("result-ok"), ins("return")], "Result[Int]"))
assert !pipeline.verify_program(program([ins("jump", 6), ins("int", 1), ins("result-ok"), ins("return")], "Result[Int]"))
print "verified typed checked-result join and status/propagation; rejected malformed join, UTF8/byte, Ok, Err, status, try type/context, and unresolved/invalid break"
