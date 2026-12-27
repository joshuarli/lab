##! Compose the existing simple header, statement and expression parser with bounded statement blocks.
use function_parser
use lexer
use parser

## Preorder statement, with exact child counts for each lexical branch.
export type Node = {value: function_parser.Statement, first_count: Int, second_count: Int, has_else: Bool, index_tree: List[parser.Node]}
## Complete bounded function source syntax.
export type Function = {header: function_parser.Head, nodes: List[Node]}
type Block = {ok: Bool, reason: Str, next: Int, nodes: List[Node]}
## Full parse or no-output refusal.
export type Parsed = {admitted: Bool, reason: Str, declaration: Function?}

pure failed(reason: Str, at: Int) -> Block { Block(false, reason, at, []) }
pure refused(reason: Str) -> Parsed { Parsed(false, reason, null) }

# Only a simple named List index assignment, not generalized lvalues.
pure indexed(part: List[lexer.Token]) -> Node? {
  return null when part.len() < 5 or part[0].tag != 0 or part[1].lexeme != "["
  var depth = 0
  var close = -1
  for i in range(1, part.len()) {
    if part[i].lexeme == "[" { depth += 1 }
    if part[i].lexeme == "]" {
      depth -= 1
      if depth == 0 { close = i; break }
    }
  }
  return null when close < 0 or close + 2 >= part.len() or part[close + 1].lexeme != "="
  let index = parser.parse_tokens(part[2..close])
  let rhs = parser.parse_tokens(part[close + 2..])
  return null unless index.admitted and rhs.admitted
  let value = function_parser.Statement(kind: "index-assign", target: part[0].lexeme, op: "=", start: part[0].start, end: part[-1].end, tree: rhs.nodes)
  Node(value:, first_count: 0, second_count: 0, has_else: false, index_tree: index.nodes)
}

pure parse_block(tokens: List[lexer.Token], start: Int, depth: Int, allow_record_lists = false, allow_foreach = false, allow_conditionals = false, single_if = false) -> Block {
  return failed("block-depth", start) when depth > 6
  let n = tokens.len()
  return failed("block-open", start) when start >= n or tokens[start].lexeme != (if single_if { "if" } else { "{" })
  var at = if single_if { start } else { start + 1 }
  var nodes: List[Node] = []
  while at < n {
    let first = tokens[at]
    return Block(true, "", at + 1, nodes) when first.lexeme == "}"
    if first.tag in [14, 15, 24] { at += 1; continue }
    if first.lexeme in ["if", "while", "for"] {
      var body = at + 1
      var bound_start = body
      var target = ""
      var foreach = false
      if first.lexeme == "for" {
        return failed("for-range", at) when at + 3 >= n or tokens[at + 1].tag != 0 or tokens[at + 2].lexeme != "in"
        target = tokens[at + 1].lexeme
        if at + 4 < n and [t.lexeme for t in tokens[at + 2..at + 5]] == ["in", "range", "("] {
          bound_start = at + 5
        } else {
          return failed("for-range", at) unless allow_foreach
          foreach = true
          bound_start = at + 3
          body = bound_start
        }
      }
      if foreach {
        var closing: List[Str] = []
        while body < n {
          let t = tokens[body]
          break when t.lexeme == "{" and closing.is_empty()
          return failed("condition-boundary", body) when t.tag in [14, 15, 24]
          if t.lexeme in ["(", "[", "{"] {
            closing += [if t.lexeme == "(" { ")" } else if t.lexeme == "[" { "]" } else { "}" }]
          } else if t.lexeme in [")", "]", "}"] {
            return failed("condition-group", body) when closing.is_empty() or closing[-1] != t.lexeme
            closing = closing[..closing.len() - 1]
          }
          body += 1
        }
        return failed("condition-open", body) when body >= n or !closing.is_empty()
      } else {
        var groups = 0
        while body < n and tokens[body].lexeme != "{" {
          let t = tokens[body]
          return failed("condition-boundary", body) when t.tag in [14, 15, 24] or t.lexeme == "}"
          if t.lexeme == "(" { groups += 1 }
          if t.lexeme == ")" { groups -= 1 }
          return failed("condition-group", body) when groups < 0
          body += 1
        }
        return failed("condition-open", body) when body >= n or groups != 0
        if first.lexeme == "for" { return failed("for-range", body) when tokens[body - 1].lexeme != ")" }
      }
      let bound_end = if first.lexeme == "for" and !foreach { body - 1 } else { body }
      let condition = parser.parse_tokens(tokens[bound_start..bound_end], allow_record_lists)
      return failed("condition:" + condition.reason, at) unless condition.admitted
      let yes = parse_block(tokens, body, depth + 1, allow_record_lists, allow_foreach, allow_conditionals)
      return yes unless yes.ok
      var no: List[Node] = []
      var has_else = false
      var chain = false
      at = yes.next
      if first.lexeme == "if" and at < n and tokens[at].lexeme == "else" {
        chain = allow_conditionals and at + 1 < n and tokens[at + 1].lexeme == "if"
        let otherwise = parse_block(tokens, at + 1, depth + 1, allow_record_lists, allow_foreach, allow_conditionals, single_if:chain)
        return otherwise unless otherwise.ok
        no = otherwise.nodes
        has_else = true
        at = otherwise.next
      }
      return failed("control-terminator", at) when at < n and tokens[at].tag not in [14, 15, 24] and tokens[at].lexeme != "}"
      let value = function_parser.Statement(kind: if foreach { "foreach" } else if chain { "if-chain" } else { first.lexeme }, target:, op: "", start: first.start, end: tokens[at - 1].end, tree: condition.nodes)
      nodes += [Node(value:, first_count: yes.nodes.len(), second_count: no.len(), has_else:, index_tree: [])]
      nodes += yes.nodes
      nodes += no
      if single_if {
        return failed("statement-limit", at) when nodes.len() > 64
        return Block(true,"",at,nodes)
      }
    } else {
      var stop = at
      var groups = 0
      var braces = 0
      var guard_at = -1
      while stop < n {
        let t = tokens[stop]
        break when t.tag == 24 or (t.lexeme == "}" and braces == 0) or (groups == 0 and braces == 0 and t.tag in [14, 15])
        if t.lexeme == "{" { braces += 1 }
        if t.lexeme == "}" { braces -= 1 }
        if t.lexeme in ["(", "["] { groups += 1 }
        if t.lexeme in [")", "]"] { groups -= 1 }
        return failed("statement-group", stop) when groups < 0
        if t.lexeme == "when" and groups == 0 {
          return failed("guard-scope", stop) when first.lexeme not in ["return", "break"] or guard_at >= 0
          guard_at = stop
        }
        stop += 1
      }
      return failed("statement-boundary", stop) when groups != 0 or braces != 0 or stop == at
      let end = if guard_at >= 0 { guard_at } else { stop }
      let part = [t for t in tokens[at..end] if t.tag not in [14, 15]]
      if guard_at < 0 {
        if let assignment = indexed(part) {
          nodes += [assignment]
          at = stop
          continue
        }
      }
      if first.lexeme == "break" {
        return failed("break-scope", at) unless guard_at >= 0 and part.len() == 1
        let condition = parser.parse_tokens([t for t in tokens[guard_at + 1..stop] if t.tag not in [14, 15]], allow_record_lists)
        return failed("break-condition:" + condition.reason, at) unless condition.admitted
        let value = function_parser.Statement(kind: "break-when", target: "", op: "", start: first.start, end: tokens[stop - 1].end, tree: condition.nodes)
        nodes += [Node(value:, first_count: 0, second_count: 0, has_else: false, index_tree: [])]
        at = stop
        continue
      }
      guard let value = function_parser.statement(part,allow_record_lists,allow_conditionals) else { return failed("statement", at) }
      if guard_at >= 0 {
        let condition = parser.parse_tokens([t for t in tokens[guard_at + 1..stop] if t.tag not in [14, 15]], allow_record_lists)
        return failed("guard-condition:" + condition.reason, at) unless condition.admitted
        let branch = function_parser.Statement(kind: "if", target: "", op: "", start: first.start, end: tokens[stop - 1].end, tree: condition.nodes)
        nodes += [Node(value: branch, first_count: 1, second_count: 0, has_else: false, index_tree: [])]
      }
      nodes += [Node(value:, first_count: 0, second_count: 0, has_else: false, index_tree: [])]
      at = stop
    }
    return failed("statement-limit", at) when nodes.len() > 64
  }
  failed("unclosed-block", at)
}

## Parse a complete function with simple lexical if/else and while statements.
export pure parse(source: Str) -> Parsed {
  return refused("function-source-limit") when source.byte_len() > 4096
  let scan = lexer.lex_flat(source)
  return refused("lexical") unless scan.admitted and scan.diagnostics.is_empty()
  let tokens = [t for t in scan.tokens if t.tag != 53]
  parse_local_tokens(tokens, source.byte_len())
}

## Parse local-offset syntax tokens, not an authenticated source or Program.
## The source-only compiler constructs its own bounded view of its fresh scan.
export pure parse_local_tokens(tokens: List[lexer.Token], byte_len: Int, allow_record_lists = false, allow_foreach = false, allow_conditionals = false) -> Parsed {
  return refused("function-source-limit") when byte_len > 4096
  return refused("function-token-limit") when tokens.len() > 512
  guard let header = function_parser.head(tokens) else { return refused("header") }
  let body = parse_block(tokens, header.body_at, 0, allow_record_lists, allow_foreach, allow_conditionals)
  return refused(body.reason) unless body.ok
  return refused("trailing-function-source") unless body.next == tokens.len() and tokens[0].start == 0 and tokens[-1].end == byte_len
  Parsed(true, "", Function(header:, nodes: body.nodes))
}
