use pipeline
pure replace_op(program: pipeline.Program, fi: Int, pc: Int, opcode: Str, arg: Int, data: List[Int], kind: Str) -> pipeline.Program {
  var functions = program.functions
  var code = functions[fi].code
  code[pc] = pipeline.Instruction(op: opcode, arg:, data:, kind:)
  functions[fi] = {...functions[fi], code: code}
  {...program, functions: functions}
}
pure located(program: pipeline.Program, opcode: Str) -> List[Int]? {
  for fi in range(program.functions.len()) {
    for pc in range(program.functions[fi].code.len()) {
      return [fi, pc] when program.functions[fi].code[pc].op == opcode
    }
  }
  null
}
let prefix = "type Witness = {value: Str}\n"
let cases = [
  {code: "str-concat", source: prefix + "pure main() -> Bool { \"a\" + \"b\" == \"ab\" }\nprint main()\n", replacement: "list-concat", data: [0]},
  {code: "str-byte-len", source: prefix + "pure main() -> Bool { \"a\".byte_len() == 1 }\nprint main()\n", replacement: "list-len", data: [0]},
  {code: "str-slice", source: prefix + "pure main() -> Bool { \"a\".byte_slice(0,length:1) == \"a\" }\nprint main()\n", replacement: "list-set", data: [0]},
  {code: "str-parse-int", source: prefix + "pure main() -> Bool { (\"1\".parse_int() ?? 0) == 1 }\nprint main()\n", replacement: "str-byte-len", data: [0]},
  {code: "regex-match", source: prefix + "pure main() -> Bool { rx\"^a$\".matches(\"a\") }\nprint main()\n", replacement: "list-len", data: [255]},
  {code: "optional-list-some", source: prefix + "pure f() -> List[Int]? { [1] }\npure main() -> Bool { f() != null }\nprint main()\n", replacement: "str-byte-len", data: [0]},
  {code: "optional-list-none", source: prefix + "pure f() -> List[Int]? { null }\npure main() -> Bool { f() == null }\nprint main()\n", replacement: "int", data: [0]},
  {code: "call", source: prefix + "pure inc(n: Int) -> Int { n + 1 }\npure main() -> Bool { (1 |> inc(_)) == 2 }\nprint main()\n", replacement: "str-byte-len", data: [0]},
  {code: "jump-false-pop", source: prefix + "pure f(b: Bool) -> Str { if b { \"a\" } else { \"b\" } }\npure main() -> Bool { f(true) == \"a\" }\nprint main()\n", replacement: "optional-list-some", data: [0]},
]
var count = 0
for case in cases {
  let program = pipeline.compile(case.source)
  assert program.admitted and pipeline.verify_program(program) and pipeline.generate_init(program) != null, case.code
  let loc = located(program,case.code) ?? []
  assert loc.len() == 2, case.code
  let fi = loc[0]
  let pc = loc[1]
  let old = program.functions[fi].code[pc]
  # Wrong type transfer and invalid operand channel are check-only, never executed.
  let bad_type = replace_op(program,fi,pc,case.replacement,0,[],"")
  assert !pipeline.verify_program(bad_type) and pipeline.generate_init(bad_type) == null, case.code
  let bad_kind = replace_op(program,fi,pc,old.op,old.arg,old.data,"Int")
  assert pipeline.generate_init(bad_kind) == null, case.code
  let bad_data = replace_op(program,fi,pc,old.op,old.arg,case.data,old.kind)
  assert pipeline.generate_init(bad_data) == null, case.code
  count += 3
}
print f"{count} check-only wrong-transfer, kind, and data controls rejected"
