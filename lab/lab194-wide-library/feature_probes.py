import json,pathlib
# Independent syntax witnesses; not a modified donor or a result of the proposed integration.
cases=[]
def add(id,body,expected,decl=''):
 source='type Witness = {value: Str}\n'+decl+'\npure main() -> Bool {\n'+body+'\n}\nprint main()\n'
 cases.append(dict(id=id,source=source,expected=expected))
add('optional-list-signature','  f() == [1]',True,'pure f() -> List[Int]? { [1] }')
add('string-parameter-return','  f("a") == "a"',True,'pure f(s: Str) -> Str { s }')
add('string-local','  var digits = ""\n  digits == ""',True)
add('str-concat','  "a" + "b" == "ab"',True)
add('str-byte-len','  "123".byte_len() == 3',True)
add('str-byte-slice-named','  "123".byte_slice(1, length: 1) == "2"',True)
add('str-byte-slice-positional','  "123".byte_slice(1, 1) == "2"',True)
add('str-parse-int','  ("2".parse_int() ?? 0) == 2',True)
add('regex-matches','  rx"^[0-9]+$".matches("10")',True)
add('pipe-placeholder','  (1 |> inc(_)) == 2',True,'pure inc(i: Int) -> Int { i + 1 }')
add('compound-mul-assign','  var i = 1\n  for _ in range(4) { i *= 2 }\n  i == 16',True)
add('range-expression','  var i = 0\n  for j in range(1, 4) { i += j }\n  i == 6',True)
add('string-return-if','  f("") == "0"',True,'pure f(digits: Str) -> Str { if digits == "" { "0" } else { digits } }')
pathlib.Path('feature-cases.json').write_text(json.dumps(cases,indent=2)+'\n')
