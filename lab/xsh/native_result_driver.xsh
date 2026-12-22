##! Evaluate local reports without starting a check process.

use solution

type Trial = {text: Str, suffix: List[Int]}
for item in json.decode(args[0])?.require(List[Trial])? {
  let body = bytes.concat([bytes.from_text(item.text), bytes.from_ints(item.suffix)?])
  print (json.encode(solution.native_result(body, "test", "build")?)?)
}
