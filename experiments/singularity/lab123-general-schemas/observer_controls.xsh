use pipeline

const entry = "match main() { Ok(value) => print (json.encode({ok: true, value: value})?); Err(error) => print (json.encode({ok: false, nominal: error is Fault.Bad, message: error.message})?) }\n"
const programs = [
  "error Fault = Bad\npure main() -> Result[Bytes] { Ok(b\"a\") }\n",
  "type Packet = {raw: Bytes}\nerror Fault = Bad\npure main() -> Result[Packet] { Ok({raw: b\"a\"}) }\n",
  "enum Level { Low }\nerror Fault = Bad\npure main() -> Result[Level] { Ok(Low) }\n",
  "error Fault = Bad | Other(code: Int)\npure main() -> Result[Int] { Err(Fault.Other(1)) }\n",
]
for source in programs {
  let program = pipeline.compile(source + entry)
  assert !program.admitted and program.functions.is_empty() and program.reason.starts_with("result-observer"), program.reason
}
print "unsupported direct result observer type and incomplete error message observer contract explicitly refused (four sources)"
