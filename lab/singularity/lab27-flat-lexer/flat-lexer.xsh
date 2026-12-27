## Isolated boundary-discovering lexical subset, not the full XSH lexer.
use numeric

type Token = {tag: Int, keyword: Int, start: Int, end: Int, lexeme: Str}
type Expected = {tag: Int, keyword: Int, start: Int, end: Int}
type Fixed = {text: Str, tag: Int}
type Lexed = {admitted: Bool, refused_at: Int, reason: Str, tokens: List[Token], diagnostics: List[numeric.NumericDiagnostic]}
type Case = {ordinal: Int, name: Str, group: Str, source: Str, eligible: Bool, expected: List[Expected], diagnostics: List[numeric.NumericDiagnostic]}

const keywords = ["and", "assert", "atomically", "backoff", "break", "continue", "defer", "else", "enum", "errdefer", "every", "export", "false", "for", "guard", "if", "in", "let", "const", "loop", "match", "not", "null", "or", "proc", "pure", "retry", "try", "return", "run", "spawn", "stream", "true", "type", "unless", "until", "use", "var", "wait", "when", "while", "with", "within", "yield"]
const error_redirects = [Fixed(text: "E>>", tag: 52), Fixed(text: "E>", tag: 51)]
const punctuation = [Fixed(text: "->", tag: 32), Fixed(text: "=>", tag: 33), Fixed(text: "==", tag: 35), Fixed(text: "!=", tag: 37), Fixed(text: "<=", tag: 39), Fixed(text: ">=", tag: 41), Fixed(text: ">>", tag: 50), Fixed(text: "??", tag: 28), Fixed(text: "|>", tag: 48), Fixed(text: "(", tag: 16), Fixed(text: ")", tag: 17), Fixed(text: "{", tag: 18), Fixed(text: "}", tag: 19), Fixed(text: "[", tag: 20), Fixed(text: "]", tag: 21), Fixed(text: ",", tag: 22), Fixed(text: ":", tag: 23), Fixed(text: ";", tag: 24), Fixed(text: ".", tag: 25), Fixed(text: "@", tag: 26), Fixed(text: "?", tag: 27), Fixed(text: "=", tag: 34), Fixed(text: "!", tag: 36), Fixed(text: "<", tag: 38), Fixed(text: ">", tag: 40), Fixed(text: "+", tag: 42), Fixed(text: "-", tag: 43), Fixed(text: "*", tag: 44), Fixed(text: "/", tag: 45), Fixed(text: "%", tag: 46), Fixed(text: "|", tag: 47), Fixed(text: "&", tag: 49)]

pure ident_start(b: Int) -> Bool {
  (b >= 65 and b <= 90) or (b >= 97 and b <= 122) or b == 95
}

pure keyword_id(word: Str) -> Int {
  for i in range(keywords.len()) {
    return i when word == keywords[i]
  }
  -1
}

pure fixed_at(source: Str, at: Int, specs: List[Fixed]) -> Fixed? {
  for item in specs {
    return item when numeric.prefix_at(source, at, item.text)
  }
  null
}

pure quote_at(source: Str, at: Int) -> Bool {
  for prefix in ["rx", "fp", "b", "p", "g", "e", "f", "r", ""] {
    return true when numeric.prefix_at(source, at, prefix) and numeric.peek(source, at + prefix.byte_len()) == 34
  }
  false
}

pure token(source: Str, tag: Int, start: Int, end: Int, keyword = -1) -> Token {
  Token(tag:, keyword:, start:, end:, lexeme: source.byte_slice(start, end - start))
}

pure refuse(at: Int, reason: Str) -> Lexed {
  Lexed(admitted: false, refused_at: at, reason:, tokens: [], diagnostics: [])
}

pure lex_flat(source: Str) -> Lexed {
  var at = 0
  var diagnostics: List[numeric.NumericDiagnostic] = []
  let tokens: List[Token] = collect {
    while at < source.byte_len() {
      let start = at
      let b = numeric.peek(source, at)
      if b in [32, 9] { at += 1; continue }
      if b == 10 or (b == 13 and numeric.peek(source, at + 1) == 10) {
        at += if b == 13 { 2 } else { 1 }
        yield token(source, 15, start, at)
        continue
      }
      if b == 35 {
        at += 1
        while at < source.byte_len() and numeric.peek(source, at) not in [10, 13] { at += 1 }
        yield token(source, 14, start, at)
        continue
      }
      return refuse(start, "quote") when b == 39 or quote_at(source, at)
      return refuse(start, "interpolation") when b == 36
      return refuse(start, "continuation") when b == 92
      if let op = fixed_at(source, at, error_redirects) {
        at += op.text.byte_len()
        yield token(source, op.tag, start, at)
        continue
      }
      if ident_start(b) {
        at += 1
        while numeric.name_byte(numeric.peek(source, at)) or numeric.peek(source, at) == 45 { at += 1 }
        let word = source.byte_slice(start, at - start)
        let keyword = keyword_id(word)
        let tag = if keyword >= 0 { 2 } else if "-" in word { 1 } else { 0 }
        yield token(source, tag, start, at, keyword)
        continue
      }
      if numeric.digit(b) {
        guard let number = numeric.scan_number(source, start) else { return refuse(start, "numeric-contract") }
        at = number.end
        yield token(source, number.tag, number.start, number.end)
        diagnostics += number.diagnostics
        continue
      }
      if let op = fixed_at(source, at, punctuation) {
        at += op.text.byte_len()
        yield token(source, op.tag, start, at)
        continue
      }
      return refuse(start, "unexpected-byte")
    }
    yield token(source, 53, at, at)
  }
  Lexed(admitted: true, refused_at: -1, reason: "", tokens:, diagnostics:)
}

let cases = json.read(fp"{args[0]}")?.require(List[Case])?
var accepted = 0
var declined = 0
var different = 0
var token_count = 0
var diagnostics_count = 0
var wrong_admission = 0
var false_refusal = 0
var bad_refusal = 0
var token_count_diff = 0
var token_tag_diff = 0
var keyword_diff = 0
var span_diff = 0
var lexeme_diff = 0
var diagnostic_diff = 0
var redirect_span = 0
var ordinary_admitted = 0
var mutation_admitted = 0
var pair_admitted = 0
var edge_admitted = 0
var other_admitted = 0
var quote_refused = 0
var interpolation_refused = 0
var continuation_refused = 0
var unexpected_refused = 0
var numeric_contract_refused = 0
var covered_tags: List[Int] = []
var covered_keywords: List[Int] = []
for case in cases {
  let result = lex_flat(case.source)
  if case.eligible and !result.admitted {
    false_refusal += 1
    different += 1
    if different <= 12 { print f"false refusal {case.ordinal}:{case.name}:{result.refused_at} {result.reason}" }
    continue
  }
  if !case.eligible and result.admitted {
    wrong_admission += 1
    different += 1
    if different <= 12 { print f"wrong admission {case.ordinal}:{case.name}" }
    continue
  }
  if !result.admitted {
    declined += 1
    if result.refused_at < 0 or result.refused_at >= case.source.byte_len() or result.reason == "" or !result.tokens.is_empty() or !result.diagnostics.is_empty() {
      bad_refusal += 1
      different += 1
    }
    if result.reason == "quote" { quote_refused += 1 }
    if result.reason == "interpolation" { interpolation_refused += 1 }
    if result.reason == "continuation" { continuation_refused += 1 }
    if result.reason == "unexpected-byte" { unexpected_refused += 1 }
    if result.reason == "numeric-contract" { numeric_contract_refused += 1 }
    continue
  }
  accepted += 1
  if case.group == "ordinary" { ordinary_admitted += 1 }
  if case.group == "mutation" { mutation_admitted += 1 }
  if case.group == "pair" { pair_admitted += 1 }
  if case.group == "edge" { edge_admitted += 1 }
  if case.group not in ["ordinary", "mutation", "pair", "edge"] { other_admitted += 1 }
  token_count += case.expected.len()
  diagnostics_count += case.diagnostics.len()
  var mismatch = false
  if result.tokens.len() != case.expected.len() { token_count_diff += 1; mismatch = true }
  if result.diagnostics != case.diagnostics { diagnostic_diff += 1; mismatch = true }
  let common = if result.tokens.len() < case.expected.len() { result.tokens.len() } else { case.expected.len() }
  for i in range(common) {
    let expected = case.expected[i]
    let actual = result.tokens[i]
    if expected.tag not in covered_tags { covered_tags += [expected.tag] }
    if expected.keyword >= 0 and expected.keyword not in covered_keywords { covered_keywords += [expected.keyword] }
    if actual.tag != expected.tag { token_tag_diff += 1; mismatch = true }
    if actual.keyword != expected.keyword { keyword_diff += 1; mismatch = true }
    if actual.start != expected.start or actual.end != expected.end {
      span_diff += 1
      mismatch = true
      if expected.tag == 52 { redirect_span += 1 }
    }
    if actual.lexeme != case.source.byte_slice(expected.start, expected.end - expected.start) { lexeme_diff += 1; mismatch = true }
  }
  if mismatch {
    different += 1
    if different <= 12 { print f"token mismatch {case.ordinal}:{case.name} expected={case.expected.len()} actual={result.tokens.len()}" }
  }
}
print f"rows={cases.len()} admitted={accepted} refused={declined} tokens={token_count} numeric_diagnostics={diagnostics_count} ordinary={ordinary_admitted} mutation={mutation_admitted} edge={edge_admitted} pair={pair_admitted} other={other_admitted}"
print f"quote_refused={quote_refused} interpolation_refused={interpolation_refused} continuation_refused={continuation_refused} unexpected_refused={unexpected_refused} numeric_contract_refused={numeric_contract_refused}"
print f"different={different} wrong_admission={wrong_admission} false_refusal={false_refusal} bad_refusal={bad_refusal} token_count_diff={token_count_diff} tag_diff={token_tag_diff} keyword_diff={keyword_diff} span_diff={span_diff} lexeme_diff={lexeme_diff} diagnostic_diff={diagnostic_diff} redirect_span={redirect_span}"
print f"covered_keywords={covered_keywords.len()}"
for tag in covered_tags { print f"covered_tag={tag}" }
exit 1 unless different == 0
