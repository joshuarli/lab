use lexer
type Case = {id: Str, source: Str, offset: Int, want: Bool}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  let out = lexer.quote_at(case.source, case.offset)
  assert out == case.want, case.id
  print json.encode({id: case.id, actual: out})?
}
