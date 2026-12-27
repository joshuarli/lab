use pipeline
use lexer
use control_parser

type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str}
pure check_views(source: Str) -> Int {
  let scan = lexer.lex_flat(source)
  return 0 unless scan.admitted and scan.diagnostics.is_empty()
  let tokens = [t for t in scan.tokens if t.tag != 53]
  var at = 0
  var count = 0
  while at < tokens.len() {
    if tokens[at].lexeme != "pure" { at += 1; continue }
    var depth = 0
    var opened = false
    var last = -1
    for i in range(at,tokens.len()) {
      if tokens[i].lexeme == "{" { depth += 1; opened = true }
      if tokens[i].lexeme == "}" {
        depth -= 1
        if opened and depth == 0 { last = i; break }
      }
    }
    if last < at { break }
    guard let view = pipeline.source_token_view(source,tokens,at,last) else { return -1 }
    let start = tokens[at].start
    let length = tokens[last].end - start
    let original = control_parser.parse(source.byte_slice(start,length))
    let reused = control_parser.parse_local_tokens(view,length)
    return -2 unless original == reused
    count += 1
    at = last + 1
  }
  count
}
let source = "# preceding comment\r\npure first() -> Int { 1 }\r\npure second() -> Int { 2 }\nprint second()\n"
let tokens = [t for t in lexer.lex_flat(source).tokens if t.tag != 53]
let first = [i for i in range(tokens.len()) if tokens[i].lexeme == "pure"][0]
let last = [i for i in range(tokens.len()) if tokens[i].lexeme == "}"][0]
let next_last = [i for i in range(tokens.len()) if tokens[i].lexeme == "}"][1]
assert pipeline.source_token_view(source,tokens,first,last) != null
assert pipeline.source_token_view(source,tokens,first,next_last) == null
assert pipeline.source_token_view(source,tokens,first,last - 1) == null
assert pipeline.source_token_view(source,tokens,-1,last) == null
assert pipeline.source_token_view(source,tokens,first,tokens.len()) == null
assert pipeline.source_token_view(source.replace("1",with:"3"),tokens,first,last) == null
let one = [i for i in range(tokens.len()) if tokens[i].lexeme == "1"][0]
let omitted = tokens[..one] + tokens[one + 1..]
assert pipeline.source_token_view(source,omitted,first,last - 1) == null
var premature = tokens
premature[one] = lexer.Token(tag: 53,keyword: -1,start: tokens[one].start,end: tokens[one].start,lexeme: "")
assert pipeline.source_token_view(source,premature,first,last) == null
for input in [source,"pure main() -> Int { if true { return 1 }; 2 }\nprint main()\n","pure main() -> Int { # hi 雪\n  1 }\nprint main()\n", "pure main() -> Int { let x = 1; x }\nprint main()\n", "pure main() -> Int { 1 2 }\nprint main()\n", "pure main() -> Int { 0 / 0 }\nprint main()\n", "pure main() -> Int { 0o9 }\nprint main()\n", "pure main() -> Int { \"unterminated }\nprint main()\n"] {
  assert check_views(input) >= 0
}
var total = 0
let input = json.read(fp"{args[0]}")?.require(List[Case])?
for case in input {
  let n = check_views(case.source)
  assert n >= 0, case.id
  total += n
}
print f"cases={input.len()} exact AST views={total}; explicit wrong-range, stale-source, omission, premature EOF controls passed"
