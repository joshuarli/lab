##! Callable bounded function declaration parser over source-start lexer and Pratt parser.
use lexer
use parser

## Source-syntax parameter, not a resolved type.
export type Parameter = {name: Str, type_name: Str, start: Int, end: Int}
## Source-framed statement and its parsed expression tree, no evaluator.
export type Statement = {kind: Str, target: Str, op: Str, start: Int, end: Int, tree: List[parser.Node]}
## Complete declaration with original byte extents and ordered body, or explicit refusal.
export type Function = {kind: Str, name: Str, params: List[Parameter], return_type: Str, start: Int, end: Int, param_start: Int, param_end: Int, body_start: Int, body_end: Int, statements: List[Statement]}
## Full parse or no-output refusal.
export type FunctionParse = {admitted: Bool, reason: Str, declaration: Function?, tokens: List[lexer.Token]}
## Source-framed simple function header for composed frontends.
export type Head = {kind: Str, name: Str, params: List[Parameter], return_type: Str, param_start: Int, param_end: Int, body_at: Int}

pure refuse(reason: Str) -> FunctionParse { FunctionParse(false, reason, null, []) }

pure name_token(t: lexer.Token) -> Bool {
  return false when t.tag != 0 or t.lexeme.is_empty()
  for i in range(t.lexeme.byte_len()) {
    let b = t.lexeme.byte_at(i) ?? -1
    return false unless (b >= 97 and b <= 122) or b == 95 or (i > 0 and b >= 48 and b <= 57)
  }
  true
}

pure type_token(t: lexer.Token) -> Bool {
  return false when t.tag != 0 or t.lexeme.is_empty()
  let first = t.lexeme.byte_at(0) ?? -1
  return false when first < 65 or first > 90
  for i in range(1, t.lexeme.byte_len()) {
    let b = t.lexeme.byte_at(i) ?? -1
    return false unless (b >= 65 and b <= 90) or (b >= 97 and b <= 122) or (b >= 48 and b <= 57) or b == 95
  }
  true
}

type TypePart = {name: Str, next: Int}
pure type_at(tokens: List[lexer.Token], at: Int) -> TypePart? {
  return null when at >= tokens.len() or !type_token(tokens[at])
  if tokens[at].lexeme == "Result" {
    return null when at + 3 >= tokens.len() or [t.lexeme for t in tokens[at + 1..at + 4]] != ["[", "Int", "]"]
    return TypePart("Result[Int]", at + 4)
  }
  if tokens[at].lexeme == "List" {
    return null when at + 3 >= tokens.len() or [t.lexeme for t in tokens[at + 1..at + 4]] != ["[", "Int", "]"]
    return TypePart("List[Int]", at + 4)
  }
  TypePart(tokens[at].lexeme, at + 1)
}

## Parse the previously qualified simple header at source start.
export pure head(tokens: List[lexer.Token]) -> Head? {
  let n = tokens.len()
  return null when n < 5 or tokens[0].lexeme not in ["pure", "proc"] or !name_token(tokens[1]) or tokens[2].lexeme != "("
  var at = 3
  let params: List[Parameter] = collect {
    while at < n and tokens[at].lexeme != ")" {
      return null when at + 2 >= n or !name_token(tokens[at]) or tokens[at + 1].lexeme != ":"
      guard let kind = type_at(tokens, at + 2) else { return null }
      yield Parameter(name: tokens[at].lexeme, type_name: kind.name, start: tokens[at].start, end: tokens[kind.next - 1].end)
      at = kind.next
      if at < n and tokens[at].lexeme == "," { at += 1; continue }
      break
    }
  }
  return null when at >= n or tokens[at].lexeme != ")"
  let param_end = tokens[at].end
  at += 1
  var return_type = ""
  if at < n and tokens[at].lexeme == "->" {
    guard let kind = type_at(tokens, at + 1) else { return null }
    return_type = kind.name
    at = kind.next
  }
  return null when at >= n or tokens[at].lexeme != "{"
  Head(kind: tokens[0].lexeme, name: tokens[1].lexeme, params:, return_type:, param_start: tokens[2].start, param_end:, body_at: at)
}

## Parse one previously qualified source-framed simple statement.
export pure statement(tokens: List[lexer.Token]) -> Statement? {
  let n = tokens.len()
  return null when n == 0
  let first = tokens[0]
  var kind = "expr"
  var target = ""
  var op = ""
  var at = 0
  if first.lexeme in ["let", "var"] {
    return null when n < 4 or !name_token(tokens[1]) or tokens[2].lexeme != "="
    kind = first.lexeme
    target = tokens[1].lexeme
    op = "="
    at = 3
  } else if first.lexeme == "return" {
    kind = "return"
    at = 1
  } else if name_token(first) and n >= 2 and tokens[1].lexeme == "=" {
    kind = "assign"
    target = first.lexeme
    op = "="
    at = 2
  } else if name_token(first) and n >= 3 and tokens[1].lexeme in ["+", "-", "*", "/", "%"] and tokens[2].lexeme == "=" and tokens[1].end == tokens[2].start {
    kind = "assign"
    target = first.lexeme
    op = tokens[1].lexeme + "="
    at = 3
  }
  var tree: List[parser.Node] = []
  if at < n {
    let parsed = parser.parse_tokens(tokens[at..])
    return null unless parsed.admitted
    tree = parsed.nodes
  } else {
    return null unless kind == "return"
  }
  Statement(kind:, target:, op:, start: first.start, end: tokens[n - 1].end, tree:)
}

## Parse one complete bounded function declaration without evaluation or partial trees.
export pure parse_function(source: Str) -> FunctionParse {
  return refuse("source-limit") when source.byte_len() > 1024
  let scanned = lexer.lex_flat(source)
  return refuse("lexical") unless scanned.admitted and scanned.diagnostics.is_empty()
  let tokens = [t for t in scanned.tokens if t.tag != 53]
  let n = tokens.len()
  return refuse("token-limit") when n > 100
  guard let header = head(tokens) else { return refuse("header") }
  return refuse("body") when tokens[0].start != 0 or tokens[n - 1].lexeme != "}" or tokens[n - 1].end != source.byte_len() or header.body_at >= n - 1
  var part: List[lexer.Token] = []
  var statements: List[Statement] = []
  var depth = 0
  for i in range(header.body_at + 1, n) {
    let t = tokens[i]
    let closing = i == n - 1
    return refuse("nested-body") when !closing and t.lexeme in ["{", "}"]
    continue when t.tag == 14
    if closing or t.tag in [15, 24] {
      return refuse("multiline-expression") when depth != 0
      if !part.is_empty() {
        guard let value = statement(part) else { return refuse("statement") }
        statements += [value]
        return refuse("statement-limit") when statements.len() > 8
        part = []
      }
      continue
    }
    if t.lexeme == "(" { depth += 1 }
    if t.lexeme == ")" { depth -= 1 }
    return refuse("group") when depth < 0
    part += [t]
  }
  let declaration = Function(kind: header.kind, name: header.name, params: header.params, return_type: header.return_type, start: 0, end: source.byte_len(), param_start: header.param_start, param_end: header.param_end, body_start: tokens[header.body_at].start, body_end: tokens[n - 1].end, statements:)
  FunctionParse(true, "", declaration, tokens)
}
