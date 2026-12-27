use lexer
type Case = {id: Str, source: Str}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  let out = lexer.lex_flat(case.source)
  print json.encode({id: case.id, lexed: out})?
}
