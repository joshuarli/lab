##! Bounded source-start expression parser over isolated LAB63 lexer.
use lexer
use schemas

## A preorder tree node with exact lexical extent and child arity.
export type Node = {kind: Str, text: Str, start: Int, end: Int, group_start: Int, group_end: Int, arity: Int}
## Complete expression tree or explicit refusal.
export type ParseResult = {admitted: Bool, reason: Str, nodes: List[Node]}
type Parsed = {ok: Bool, next: Int, nodes: List[Node]}

pure failed(at: Int) -> Parsed { Parsed(false, at, []) }

pure node(kind: Str, text: Str, start: Int, end: Int, arity: Int, group_start = -1, group_end = -1) -> Node {
  Node(kind:, text:, start:, end:, group_start:, group_end:, arity:)
}

pure ident(text: Str) -> Bool {
  return false when text.is_empty()
  for i in range(text.byte_len()) {
    let b = text.byte_at(i) ?? -1
    let valid = (b >= 97 and b <= 122) or b == 95 or (i > 0 and b >= 48 and b <= 57)
    return false unless valid
  }
  true
}

pure atom(t: lexer.Token) -> Bool {
  return true when t.tag in [12, 6, 13]
  return ident(t.lexeme) or schemas.type_name(t.lexeme) when t.tag == 0
  if t.tag == 3 {
    for i in range(t.lexeme.byte_len()) {
      let b = t.lexeme.byte_at(i) ?? -1
      return false when b < 48 or b > 57
    }
    return !t.lexeme.is_empty()
  }
  t.tag == 2 and t.lexeme in ["true", "false", "null"]
}

pure power(op: Str) -> Int {
  return 0 when op == "|>"
  return 1 when op in ["??", "or"]
  return 2 when op == "and"
  return 3 when op in ["==", "!="]
  return 4 when op in ["<", "<=", ">", ">="]
  return 5 when op in ["+", "-"]
  return 6 when op in ["*", "/", "%"]
  -1
}

pure supported(tokens: List[lexer.Token], wide = false, max_opens = 16) -> Bool {
  var operators = 0
  var comparisons = 0
  var segment: List[Int] = [0]
  var opens = 0
  var logical: List[Int] = [0]
  for i in range(tokens.len()) {
    let t = tokens[i]
    let text = t.lexeme
    if power(text) >= 0 {
      operators += 1
      if text in ["==", "!=", "<", "<=", ">", ">="] {
        comparisons += 1
        let level = segment.len() - 1
        segment[level] += 1
        return false when wide and segment[level] > 1
      }
      if text in ["and", "or"] {
        let flag = if text == "and" { 1 } else { 2 }
        let level = logical.len() - 1
        return false when logical[level] != 0 and logical[level] != flag
        logical[level] = flag
        segment[level] = 0
      }
    } else if text in ["(", "[", "{"] {
      opens += 1
      logical += [0]
      segment += [0]
      if text == "(" and i > 0 and (atom(tokens[i - 1]) or tokens[i - 1].lexeme == ")") {
        let previous = tokens[i - 1]
        return false unless previous.tag == 0 and (ident(previous.lexeme) or schemas.type_name(previous.lexeme)) and previous.end == t.start
      }
    } else if text in [")", "]", "}"] {
      if logical.len() > 1 { logical = logical[..logical.len() - 1]; segment = segment[..segment.len() - 1] }
    } else {
      if wide and text == "," { logical[logical.len() - 1] = 0; segment[segment.len() - 1] = 0 }
      return false unless atom(t) or text in ["!", ","] or (wide and text in [".", ":", "?"])
    }
  }
  if wide { operators <= 24 and opens <= max_opens } else { operators <= 5 and comparisons <= 1 and opens <= 5 }
}

pure prefix(tokens: List[lexer.Token], at: Int, depth: Int) -> Parsed {
  return failed(at) when depth > 32 or at >= tokens.len()
  let t = tokens[at]
  if schemas.type_name(t.lexeme) and at + 2 < tokens.len() and tokens[at + 1].lexeme == "." and schemas.type_name(tokens[at + 2].lexeme) {
    let name = t.lexeme + "." + tokens[at+2].lexeme
    var next = at + 3
    var arity = 0
    let args: List[Node] = collect {
      if next < tokens.len() and tokens[next].lexeme == "(" {
        next += 1
        while next < tokens.len() and tokens[next].lexeme != ")" {
          let arg = expression(tokens, next, 0, depth+1)
          return arg unless arg.ok
          yield @arg.nodes
          arity += 1
          next = arg.next
          if next < tokens.len() and tokens[next].lexeme == "," { next += 1; continue }
          break
        }
        return failed(next) when next >= tokens.len() or tokens[next].lexeme != ")"
        next += 1
      }
    }
    return Parsed(true,next,[node("qualified",name,t.start,tokens[next - 1].end,arity)] + args)
  }
  return Parsed(true, at + 1, [node(if t.tag == 12 { "bytes" } else if t.tag == 6 { "text" } else if t.tag == 13 { "regex" } else { "atom" }, t.lexeme, t.start, t.end, 0)]) when atom(t)
  if t.lexeme in ["!", "-"] {
    let right = expression(tokens, at + 1, 9, depth + 1)
    return right unless right.ok
    return Parsed(true, right.next, [node("unary", t.lexeme, t.start, right.nodes[0].end, 1)] + right.nodes)
  }
  if t.lexeme == "[" {
    var stop = at + 1
    var count = 0
    let children: List[Node] = collect {
      while stop < tokens.len() and tokens[stop].lexeme != "]" {
        let item = expression(tokens, stop, 0, depth + 1)
        return item unless item.ok
        yield @item.nodes
        count += 1
        stop = item.next
        if stop < tokens.len() and tokens[stop].lexeme == "," { stop += 1; continue }
        break
      }
    }
    return failed(stop) when stop >= tokens.len() or tokens[stop].lexeme != "]"
    return Parsed(true, stop + 1, [node("list", "[]", t.start, tokens[stop].end, count)] + children)
  }
  if t.lexeme == "{" {
    var next = at+1
    var count = 0
    let fields: List[Node] = collect {
      while next < tokens.len() and tokens[next].lexeme != "}" {
        return failed(next) when next + 2 >= tokens.len() or ! schemas.field_name(tokens[next].lexeme) or tokens[next + 1].lexeme != ":"
        let name = tokens[next]
        let value = expression(tokens, next + 2, 0, depth + 1)
        return value unless value.ok
        yield @[node("record-field", name.lexeme, name.start, value.nodes[0].end, 1)] + value.nodes
        count += 1
        next = value.next
        if next < tokens.len() and tokens[next].lexeme == "," {
          next += 1
          continue
        }

        break
      }
    }
    return failed(next) when next>=tokens.len() or tokens[next].lexeme!="}" or count==0
    return Parsed(true,next+1,[node("record","{}",t.start,tokens[next].end,count)] + fields)
  }
  if t.lexeme == "(" {
    let inner = expression(tokens, at + 1, 0, depth + 1)
    return inner unless inner.ok
    return failed(inner.next) when inner.next >= tokens.len() or tokens[inner.next].lexeme != ")"
    let close = tokens[inner.next]
    return Parsed(true, inner.next + 1, [node("group", "()", t.start, close.end, 1, group_start: t.start, group_end: close.end)] + inner.nodes)
  }
  failed(at)
}

pure call_suffix(tokens: List[lexer.Token], left: Parsed, depth: Int, opening: Int, method = "") -> Parsed {
  let root = left.nodes[0]
  let open = tokens[opening]
  return failed(left.next) when method == "" and !(root.kind == "atom" and (ident(root.text) or schemas.type_name(root.text)) and root.end == open.start)
  var at = opening + 1
  var children = left.nodes
  var arity = 1
  while at < tokens.len() and tokens[at].lexeme != ")" {
    var label = ""
    let label_at = at
    if at + 1 < tokens.len() and tokens[at + 1].lexeme == ":" {
      return failed(at) unless method == "byte_slice" and arity == 2 and tokens[at].lexeme == "length"
      label = tokens[at].lexeme
      at += 2
    }
    let arg = expression(tokens, at, 0, depth + 1)
    return arg unless arg.ok
    if label != "" { children += [node("named-argument", label, tokens[label_at].start, arg.nodes[0].end, 1)] }
    children += arg.nodes
    arity += 1
    at = arg.next
    if at < tokens.len() and tokens[at].lexeme == "," {
      at += 1
      continue
    }
    break
  }
  return failed(at) when at >= tokens.len() or tokens[at].lexeme != ")"
  let close = tokens[at]
  Parsed(true, at + 1, [node(if method == "" { "call" } else { "method" }, if method == "" { "call" } else { method }, root.start, close.end, arity, group_start: open.start, group_end: close.end)] + children)
}

pure expression(tokens: List[lexer.Token], at: Int, minimum: Int, depth: Int) -> Parsed {
  return failed(at) when depth > 32
  var left = prefix(tokens, at, depth)
  return left unless left.ok
  while left.next < tokens.len() {
    let t = tokens[left.next]
    if t.lexeme == "(" {
      left = call_suffix(tokens, left, depth, left.next)
      return left unless left.ok
      continue
    }
    if t.lexeme == "[" {
      let opening = left.next
      let item = expression(tokens, opening + 1, 0, depth + 1)
      return item unless item.ok
      return failed(item.next) when item.next >= tokens.len() or tokens[item.next].lexeme != "]"
      let literal_negative = item.next == opening + 3 and tokens[opening + 1].lexeme == "-" and tokens[opening + 2].tag == 3
      let mode = if literal_negative { "from-end" } else { "plain" }
      left = Parsed(true, item.next + 1, [node("index", mode, left.nodes[0].start, tokens[item.next].end, 2)] + left.nodes + item.nodes)
      continue
    }
    if t.lexeme == "." {
      let suffix_at = left.next
      if suffix_at + 1 < tokens.len() and schemas.field_name(tokens[suffix_at + 1].lexeme) and (suffix_at + 2 >= tokens.len() or tokens[suffix_at + 2].lexeme != "(") {
        let field = tokens[suffix_at + 1]
        left = Parsed(true, suffix_at + 2, [node("field", field.lexeme, left.nodes[0].start, field.end, 1)] + left.nodes)
        continue
      }
      return failed(suffix_at) when suffix_at + 2 >= tokens.len() or tokens[suffix_at + 1].lexeme not in ["byte_at", "len", "byte_len", "byte_slice", "parse_int", "matches"] or tokens[suffix_at + 2].lexeme != "("
      return failed(suffix_at) unless left.nodes[0].end == t.start and t.end == tokens[suffix_at + 1].start and tokens[suffix_at + 1].end == tokens[suffix_at + 2].start
      left = call_suffix(tokens, left, depth, suffix_at + 2, tokens[suffix_at + 1].lexeme)
      return left unless left.ok
      continue
    }
    if t.lexeme == "?" {
      left = Parsed(true, left.next + 1, [node("result-try", "?", left.nodes[0].start, t.end, 1)] + left.nodes)
      continue
    }
    if t.lexeme == "is" and minimum <= 4 {
      let start = left.next
      return failed(start) when start + 4 >= tokens.len() or tokens[start + 1].lexeme not in ["Ok", "Err"] or [x.lexeme for x in tokens[start + 2..start + 5]] != ["(", "_", ")"]
      left = Parsed(true, start + 5, [node("result-status", tokens[start + 1].lexeme, left.nodes[0].start, tokens[start + 4].end, 1)] + left.nodes)
      continue
    }
    let precedence = power(t.lexeme)
    break when precedence < minimum or precedence < 0
    let right_minimum = if t.lexeme == "??" { precedence } else { precedence + 1 }
    let right = expression(tokens, left.next + 1, right_minimum, depth + 1)
    return right unless right.ok
    let root = node("binary", t.lexeme, left.nodes[0].start, right.nodes[0].end, 2)
    left = Parsed(true, right.next, [root] + left.nodes + right.nodes)
  }
  left
}

pure refuse(reason: Str) -> ParseResult { ParseResult(admitted: false, reason:, nodes: []) }

## Parse one complete bounded source expression without evaluation.
export pure parse_expression(source: Str) -> ParseResult {
  return refuse("source-limit") when source.byte_len() > 160
  let scanned = lexer.lex_flat(source)
  return refuse("lexical") unless scanned.admitted and scanned.diagnostics.is_empty()
  let tokens = [t for t in scanned.tokens if t.tag != 53]
  return refuse("token-limit") when tokens.len() > 22
  return refuse("unsupported-scope") unless supported(tokens)
  let parsed = expression(tokens, 0, 0, 0)
  return refuse("syntax") unless parsed.ok and parsed.next == tokens.len()
  ParseResult(true, "", parsed.nodes)
}

# Only one widened list literal may account for the extra preframed syntax.
# Each element and the envelope with that list replaced by an atom retain
# the original syntax budget. Its AST marker requires typed record-list
# lowering; the ordinary exported parser defaults to the original bounds.
pure ordinary_slice(tokens: List[lexer.Token]) -> Bool {
  tokens.len() <= 96 and supported(tokens, wide: true)
}
pure list_elements_ordinary(tokens: List[lexer.Token], first: Int, last: Int) -> Bool {
  var start = first + 1
  var depth = 0
  for i in range(start, last) {
    let t = tokens[i].lexeme
    if t in ["(", "[", "{"] { depth += 1 }
    if t in [")", "]", "}"] { depth -= 1 }
    return false when depth < 0
    if t == "," and depth == 0 {
      return false when i == start or !ordinary_slice(tokens[start..i])
      start = i + 1
    }
  }
  depth == 0 and (start == last or ordinary_slice(tokens[start..last]))
}
pure widened_list(tokens: List[lexer.Token], nodes: List[Node]) -> Int {
  for i in range(nodes.len()) {
    let n = nodes[i]
    continue when n.kind != "list"
    var first = -1
    var last = -1
    for j in range(tokens.len()) {
      let t = tokens[j]
      if t.start == n.start and t.lexeme == "[" { first = j }
      if t.end == n.end and t.lexeme == "]" { last = j }
    }
    continue when first < 0 or last <= first
    let marker = lexer.Token(tag:3, keyword:0, start:n.start, end:n.end, lexeme:"0")
    let envelope = tokens[..first] + [marker] + tokens[last + 1..]
    return i when ordinary_slice(envelope) and list_elements_ordinary(tokens, first, last)
  }
  -1
}

# Direct bounded conditional initializer only. Each slice uses the same
# ordinary Pratt parser and the original total preframed budget.
pure conditional_close(tokens: List[lexer.Token], open: Int) -> Int {
  var depth = 0
  for i in range(open,tokens.len()) {
    if tokens[i].lexeme == "{" { depth += 1 }
    if tokens[i].lexeme == "}" {
      depth -= 1
      return i when depth == 0
    }
  }
  -1
}
pure int_value_if(tokens: List[lexer.Token]) -> ParseResult {
  return refuse("conditional-budget") when tokens.len() > 96 or [t for t in tokens if t.lexeme in ["(","[","{"]].len() > 16 or [t for t in tokens if power(t.lexeme) >= 0].len() > 24
  var first = -1
  var groups = 0
  for i in range(1,tokens.len()) {
    let t = tokens[i].lexeme
    if t == "{" and groups == 0 { first = i; break }
    if t in ["(","["] { groups += 1 }
    if t in [")","]"] { groups -= 1 }
    return refuse("conditional-syntax") when groups < 0
  }
  return refuse("conditional-syntax") when first <= 1
  let yes_end = conditional_close(tokens,first)
  return refuse("conditional-syntax") when yes_end <= first + 1 or yes_end + 2 >= tokens.len() or tokens[yes_end + 1].lexeme != "else" or tokens[yes_end + 2].lexeme != "{"
  let no_start = yes_end + 2
  let no_end = conditional_close(tokens,no_start)
  return refuse("conditional-syntax") when no_end <= no_start + 1 or no_end != tokens.len() - 1
  let condition_tokens = tokens[1..first]
  let yes_tokens = tokens[first + 1..yes_end]
  let no_tokens = tokens[no_start + 1..no_end]
  return refuse("conditional-scope") unless ordinary_slice(condition_tokens) and ordinary_slice(yes_tokens) and ordinary_slice(no_tokens)
  let condition = expression(condition_tokens,0,0,0)
  let yes = expression(yes_tokens,0,0,0)
  let no = expression(no_tokens,0,0,0)
  return refuse("conditional-syntax") unless condition.ok and yes.ok and no.ok and condition.next == condition_tokens.len() and yes.next == yes_tokens.len() and no.next == no_tokens.len()
  let head = node("int-if-value","if",tokens[0].start,tokens[-1].end,3)
  ParseResult(true,"",[head] + condition.nodes + yes.nodes + no.nodes)
}

## Parse a complete preframed expression token slice retaining original source offsets.
export pure parse_tokens(tokens: List[lexer.Token], allow_record_lists = false, allow_conditionals = false) -> ParseResult {
  return int_value_if(tokens) when allow_conditionals and !tokens.is_empty() and tokens[0].lexeme == "if"
  if ordinary_slice(tokens) {
    let parsed = expression(tokens, 0, 0, 0)
    return refuse("syntax") unless parsed.ok and parsed.next == tokens.len()
    return ParseResult(true, "", parsed.nodes)
  }
  let reason = if tokens.len() > 96 { "token-limit" } else { "unsupported-scope" }
  return refuse(reason) unless allow_record_lists and tokens.len() <= 512 and supported(tokens, wide:true, max_opens:64)
  let parsed = expression(tokens, 0, 0, 0)
  return refuse(reason) unless parsed.ok and parsed.next == tokens.len()
  let index = widened_list(tokens, parsed.nodes)
  return refuse(reason) when index < 0
  var nodes = parsed.nodes
  nodes[index] = {...nodes[index], kind:"wide-list"}
  ParseResult(true, "", nodes)
}
