use lexer
type Case = {id: Str, source: Str, offset: Int, specs: List[{text: Str, tag: Int}], want: Int?}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  let got = lexer.fixed_probe(case.source, case.offset, case.specs)
  assert got == case.want, case.id
  print json.encode({id: case.id, actual: got})?
}
