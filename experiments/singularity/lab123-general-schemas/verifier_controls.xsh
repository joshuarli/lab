use pipeline
use schemas
const checked = "Result[Int,Fault]"

pure ins(op: Str, arg = 0, data: List[Int] = [], kind = "") -> pipeline.Instruction { pipeline.Instruction(op:, arg:, data:, kind:) }

pure program(code: List[pipeline.Instruction], return_type = "Int", all: List[schemas.Schema] = []) -> pipeline.Program {
  let fn = pipeline.Compiled(name: "main", params: [], return_type:, slots: 0, slot_types: [], code:)
  pipeline.Program(admitted:true, reason:"",functions:[fn],schemas:all, observer:"")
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


let p = schemas.Schema(name: "Packet", kind: "record", fields: [
  {name: "id", kind: "Int"}, {name: "flag", kind: "Bool"}, {name: "data", kind: "List[Int]"},
], variants: [])
let twin = schemas.Schema(name: "Twin", kind:"record",fields:p.fields,variants:[])
let f = schemas.Schema(name:"Fault",kind:"error",fields:[],variants:[{name:"Bad",fields:[{name:"code",kind:"Int"},{name:"message",kind:"Str"}]}])
let other = schemas.Schema(name:"OtherFault",kind:"error",fields:[],variants:f.variants)
let e = schemas.Schema(name:"Tag",kind:"enum",fields:[],variants:[{name:"Red",fields:[]},{name:"Blue",fields:[{name:"_0",kind:"Int"}]}])
let all=[p,twin,f,other,e]
assert schemas.valid(all)
assert !schemas.valid(all+[p])
assert !schemas.valid(all+[schemas.Schema(name:"Duplicate",kind:"record",fields:[p.fields[0],p.fields[0]],variants:[])])
assert !schemas.valid(all+[schemas.Schema(name:"Nest",kind:"record",fields:[{name:"x",kind:"Packet"}],variants:[])])
assert !schemas.valid(all+[schemas.Schema(name:"OtherTag",kind:"enum",fields:[],variants:[{name:"Red",fields:[]}])])
# Source expression order is bool, int, List even though declaration is Int, Bool, List.
let record = [ins("bool",1),ins("int",7),ins("int",5),ins("list-build",1),ins("record-build",0,data:[1,0,2]),ins("record-field",0,data:[2]),ins("int",0),ins("list-index"),ins("return")]
assert pipeline.verify_program(program(record,all:))
var bad=record
bad[4]=ins("record-build",0,data:[0,1,2])
assert !pipeline.verify_program(program(bad,all:))
bad[4]=ins("record-build",0,data:[1,1,2])
assert !pipeline.verify_program(program(bad,all:))
bad[4]=ins("record-build",0,data:[1,0,3])
assert !pipeline.verify_program(program(bad,all:))
bad[4]=ins("record-build",0,data:[1,0])
assert !pipeline.verify_program(program(bad,all:))
bad=record
bad[5]=ins("record-field",1,data:[2])
assert !pipeline.verify_program(program(bad,all:))
bad[5]=ins("record-field",0,data:[-1])
assert !pipeline.verify_program(program(bad,all:))
bad[5]=ins("record-field",0,data:[2,0])
assert !pipeline.verify_program(program(bad,all:))
assert !pipeline.verify_program(program([ins("bool",1),ins("list-build",1),ins("return")],"List[Int]",all))
assert !pipeline.verify_program(program([ins("int",1),ins("list-build",3),ins("return")],"List[Int]",all))
assert !pipeline.verify_program(program([ins("int",1),ins("list-build",1),ins("bool",0),ins("list-index"),ins("return")],all:))
assert !pipeline.verify_program(program([ins("int",1),ins("list-build",1),ins("int",0),ins("bool",1),ins("list-set"),ins("return")],"List[Int]",all))
assert !pipeline.verify_program(program([ins("int",1),ins("list-build",1),ins("int",2),ins("list-concat"),ins("return")],"List[Int]",all))
assert !pipeline.verify_program(program([ins("int",1),ins("bool",1),ins("range-step"),ins("return")],all:))
let callee=pipeline.Compiled(name:"identity",params:["Packet"],return_type:"Packet",slots:1,slot_types:["Packet"],code:[ins("load",0),ins("return")])
let caller=pipeline.Compiled(name:"main",params:[],return_type:"Packet",slots:0,slot_types:[],code:record[..4]+[ins("record-build",0,data:[1,0,2]),ins("call",0),ins("return")])
assert pipeline.verify_program(pipeline.Program(admitted:true,reason:"",functions:[callee,caller],schemas:all,observer:""))
let wrong_call={...caller,code:record[..4]+[ins("record-build",1,data:[1,0,2]),ins("call",0),ins("return")]}
assert !pipeline.verify_program(pipeline.Program(admitted:true,reason:"",functions:[callee,wrong_call],schemas:all,observer:""))
print "general schema record ordering, field identity, duplicate declarations, finite leaf and exact call signature checks passed"
# Result branch may return same error type with a different success type, but not unrelated nominal error kind.
let result=[ins("int",4),ins("text",data:[195,169]),ins("variant-build",2,data:[0]),ins("result-err",kind:checked),ins("result-try"),ins("result-ok",kind:checked),ins("return")]
assert pipeline.verify_program(program(result,checked,all))
assert pipeline.verify_program(program([ins("variant-build",4,data:[0]),ins("return")],"Tag",all))
assert pipeline.verify_program(program([ins("int",7),ins("variant-build",4,data:[1]),ins("return")],"Tag",all))
var wrong=result
wrong[2]=ins("variant-build",3,data:[0])
assert !pipeline.verify_program(program(wrong,checked,all))
wrong=result
wrong[2]=ins("variant-build",2,data:[1])
assert !pipeline.verify_program(program(wrong,checked,all))
wrong=result
wrong[1]=ins("text",data:[255])
assert !pipeline.verify_program(program(wrong,checked,all))
wrong[1]=ins("text",data:[256])
assert !pipeline.verify_program(program(wrong,checked,all))
wrong=result
wrong[0]=ins("bool",1)
assert !pipeline.verify_program(program(wrong,checked,all))
wrong=result
wrong[3]=ins("result-err",kind:"Result[Int,OtherFault]")
assert !pipeline.verify_program(program(wrong,checked,all))
wrong=result
wrong[3]=ins("result-ok",kind:checked)
assert !pipeline.verify_program(program(wrong,checked,all))
assert !pipeline.verify_program(program([ins("int",1),ins("result-is-ok"),ins("return")],"Bool",all))
assert !pipeline.verify_program(program([ins("int",1),ins("result-try"),ins("result-ok",kind:checked),ins("return")],checked,all))
assert !pipeline.verify_program(program([ins("int",1),ins("result-ok",kind:checked),ins("result-try"),ins("return")],"Int",all))
assert !pipeline.verify_program(program([ins("int",1),ins("result-ok",kind:checked),ins("result-try"),ins("result-ok",kind:"Result[Int,OtherFault]"),ins("return")],"Result[Int,OtherFault]",all))
assert !pipeline.verify_program(program([ins("variant-build",4,data:[1]),ins("return")],"Tag",all))
assert !pipeline.verify_program(program([ins("bool",1),ins("variant-build",4,data:[1]),ins("return")],"Tag",all))
assert !pipeline.verify_program(program([ins("break-placeholder"),ins("int",1),ins("return")],all:))
print "nominal enum/error payload, UTF8, concrete Result propagation context and malformed opcode checks passed"

let noncanonical_enum = schemas.Schema(name:"External",kind:"enum",fields:[],variants:[{name:"Foreign",fields:[{name:"not_a_position",kind:"Int"}]}])
assert !schemas.valid(all+[noncanonical_enum])
print "noncanonical externally supplied enum payload field name refused"
