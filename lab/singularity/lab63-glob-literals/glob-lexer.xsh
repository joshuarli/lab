## Isolated flat, raw, escaped/block, byte, path and glob literal subset.
use numeric

type Token = {tag: Int, keyword: Int, start: Int, end: Int, lexeme: Str}
type Expected = {tag: Int, keyword: Int, start: Int, end: Int}
type Fixed = {text: Str, tag: Int}
type Decoded = {start: Int, text: Str}
type DecodedBytes = {start: Int, data: List[Int]}
type DecodedPath = {start: Int, text: Str}
type DecodedGlob = {start: Int, text: Str}
type Lexed = {admitted: Bool, refused_at: Int, reason: Str, tokens: List[Token], diagnostics: List[numeric.NumericDiagnostic], decoded: List[Decoded], decoded_bytes: List[DecodedBytes], decoded_paths: List[DecodedPath], decoded_globs: List[DecodedGlob]}
type Case = {ordinal: Int, origin_start: Int, name: Str, group: Str, source: Str, eligible: Bool, expected: List[Expected], diagnostics: List[numeric.NumericDiagnostic], decoded_values: List[Decoded], parser_diagnostics: List[numeric.NumericDiagnostic], decoded_bytes_values: List[DecodedBytes], decoded_path_values: List[DecodedPath], decoded_glob_values: List[DecodedGlob]}

const keywords = ["and", "assert", "atomically", "backoff", "break", "continue", "defer", "else", "enum", "errdefer", "every", "export", "false", "for", "guard", "if", "in", "let", "const", "loop", "match", "not", "null", "or", "proc", "pure", "retry", "try", "return", "run", "spawn", "stream", "true", "type", "unless", "until", "use", "var", "wait", "when", "while", "with", "within", "yield"]
const error_redirects = [Fixed(text: "E>>", tag: 52), Fixed(text: "E>", tag: 51)]
const raw_forms = [Fixed(text: "rx\"", tag: 13), Fixed(text: "e\"", tag: 9), Fixed(text: "r\"", tag: 6)]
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
  Lexed(admitted: false, refused_at: at, reason:, tokens: [], diagnostics: [], decoded: [], decoded_bytes: [], decoded_paths: [], decoded_globs: [])
}

## Raw literal scanning has no escape or interpolation semantics. A failed
## single-line/triple delimiter emits the lexer diagnostic and no token.
type RawStep = {end: Int, value: Token?, diagnostics: List[numeric.NumericDiagnostic]}

pure raw_unterminated(start: Int, end: Int) -> RawStep {
  RawStep(end:, value: null, diagnostics: [numeric.NumericDiagnostic(code: "lex.unterminated-string", start:, end:)])
}

pure raw_quote(source: Str, start: Int, form: Fixed) -> RawStep {
  let quote = start + form.text.byte_len() - 1
  let delimiter = if numeric.prefix_at(source, quote, "\"\"\"") { 3 } else { 1 }
  var at = quote + delimiter
  while at < source.byte_len() {
    let b = numeric.peek(source, at)
    if (delimiter == 3 and numeric.prefix_at(source, at, "\"\"\"")) or (delimiter == 1 and b == 34) {
      let stop = at + delimiter
      return RawStep(stop, token(source, form.tag, start, stop), [])
    }
    return raw_unterminated(start, at) when delimiter == 1 and b in [10, 13]
    at += 1
  }
  raw_unterminated(start, at)
}

type Escape = {end: Int, data: List[Int]}
type OrdinaryStep = {admitted: Bool, reason: Str, end: Int, value: Token?, decoded: Str?, diagnostics: List[numeric.NumericDiagnostic]}

pure hex_digit(b: Int) -> Int {
  return b - 48 when b >= 48 and b <= 57
  return b - 65 + 10 when b >= 65 and b <= 70
  return b - 97 + 10 when b >= 97 and b <= 102
  -1
}

pure scalar_bytes(code: Int) -> List[Int]? {
  return null when code < 0 or code > 1114111 or (code >= 55296 and code <= 57343)
  return [code] when code < 128
  return [192 + code / 64, 128 + code % 64] when code < 2048
  return [224 + code / 4096, 128 + code / 64 % 64, 128 + code % 64] when code < 65536
  [240 + code / 262144, 128 + code / 4096 % 64, 128 + code / 64 % 64, 128 + code % 64]
}

## The boundary scanner skips escape syntax before a terminated string is
## decoded, matching the existing lexer even for malformed termination.
pure escape_boundary(source: Str, at: Int) -> Int {
  let next = numeric.peek(source, at + 1)
  if next == 117 and numeric.peek(source, at + 2) == 123 {
    var stop = at + 3
    while hex_digit(numeric.peek(source, stop)) >= 0 { stop += 1 }
    return stop + 1 when numeric.peek(source, stop) == 125
    return stop
  }
  return at + 3 when next == 13 and numeric.peek(source, at + 2) == 10
  if at + 2 < source.byte_len() { at + 2 } else { source.byte_len() }
}

pure ordinary_escape(source: Str, at: Int, limit: Int) -> Escape? {
  return null when at + 1 >= limit
  let b = numeric.peek(source, at + 1)
  let simple = match b {
    92 => 92
    34 => 34
    36 => 36
    110 => 10
    114 => 13
    116 => 9
    48 => 0
    else => -1
  }
  return Escape(at + 2, [simple]) when simple >= 0
  if b == 120 {
    return null when at + 3 >= limit
    let hi = hex_digit(numeric.peek(source, at + 2))
    let lo = hex_digit(numeric.peek(source, at + 3))
    return null when hi < 0 or lo < 0
    return Escape(at + 4, [hi * 16 + lo])
  }
  if b == 117 and numeric.peek(source, at + 2) == 123 {
    var stop = at + 3
    var value = 0
    while stop < limit and hex_digit(numeric.peek(source, stop)) >= 0 {
      value = value * 16 + hex_digit(numeric.peek(source, stop))
      return null when value > 1114111
      stop += 1
    }
    return null when stop == at + 3 or stop >= limit or numeric.peek(source, stop) != 125
    guard let encoded = scalar_bytes(value) else { return null }
    return Escape(stop + 1, encoded)
  }
  null # unsupported simple escape
}

pure decode_ordinary(source: Str, start: Int, end: Int) -> Str? {
  var at = start
  let output: List[Int] = collect {
    while at < end {
      let b = numeric.peek(source, at)
      if b == 92 {
        guard let item = ordinary_escape(source, at, end) else { return null }
        for byte in item.data { yield byte }
        at = item.end
      } else {
        yield b
        at += 1
      }
    }
  }
  if let Ok(raw) = bytes.from_ints(output) {
    if let Ok(text) = raw.utf8() { return text }
  }
  null
}

pure ordinary_refuse(at: Int, reason: Str) -> OrdinaryStep {
  OrdinaryStep(admitted: false, reason:, end: at, value: null, decoded: null, diagnostics: [])
}

pure ordinary_unterminated(start: Int, end: Int) -> OrdinaryStep {
  OrdinaryStep(admitted: true, reason: "", end:, value: null, decoded: null, diagnostics: [numeric.NumericDiagnostic(code: "lex.unterminated-string", start:, end:)])
}

pure line_break_len(source: Str, at: Int) -> Int {
  let b = numeric.peek(source, at)
  return 2 when b == 13 and numeric.peek(source, at + 1) == 10
  return 1 when b in [10, 13]
  0
}

pure horizontal(source: Str, start: Int, end: Int) -> Bool {
  var at = start
  while at < end {
    return false when numeric.peek(source, at) not in [32, 9]
    at += 1
  }
  true
}

## Rust char::is_whitespace has Unicode White_Space semantics. Match its
## UTF-8 spellings, not ASCII-only trimming (which can omit vertical tab).
pure white_space_len(source: Str, at: Int, end: Int) -> Int {
  let b = numeric.peek(source, at)
  return 1 when b in [9, 10, 11, 12, 13, 32]
  let second = numeric.peek(source, at + 1)
  return 2 when at + 2 <= end and b == 194 and second in [133, 160]
  return 0 when at + 3 > end
  let third = numeric.peek(source, at + 2)
  return 3 when b == 225 and second == 154 and third == 128
  return 3 when b == 226 and second == 128 and ((third >= 128 and third <= 138) or third in [168, 169, 175])
  return 3 when b == 226 and second == 129 and third == 159
  return 3 when b == 227 and second == 128 and third == 128
  0
}

pure blank_line(source: Str, start: Int, end: Int) -> Bool {
  var at = start
  while at < end {
    let size = white_space_len(source, at, end)
    return false when size == 0
    at += size
  }
  true
}

## Keep only actual parser-side text chunks. The lexical decode has already
## established escape/UTF8 validity in the full source token; margin removal
## happens before the independent parser's retained-chunk decoding.
pure block_decode(source: Str, content_start: Int, closing: Int, untrimmed: Str) -> Str? {
  let opening = line_break_len(source, content_start)
  return untrimmed when opening == 0
  var closing_line = closing
  while closing_line > content_start and numeric.peek(source, closing_line - 1) not in [10, 13] {
    closing_line -= 1
  }
  return untrimmed unless horizontal(source, closing_line, closing)
  var suffix_end = closing + 3
  while suffix_end < source.byte_len() and numeric.peek(source, suffix_end) not in [10, 13] { suffix_end += 1 }
  return untrimmed unless horizontal(source, closing + 3, suffix_end)

  let start = content_start + opening
  let closing_break = if closing_line > 1 and numeric.peek(source, closing_line - 2) == 13 and numeric.peek(source, closing_line - 1) == 10 {
    closing_line - 2
  } else { closing_line - 1 }
  let end = if closing_break > start { closing_break } else { start }
  let margin_size = closing - closing_line
  var at = start
  var cursor = start
  var pieces = []
  while at < end {
    var line_end = at
    while line_end < end and numeric.peek(source, line_end) not in [10, 13] { line_end += 1 }
    var matched = 0
    while matched < margin_size and at + matched < line_end and numeric.peek(source, closing_line + matched) == numeric.peek(source, at + matched) {
      matched += 1
    }
    return null when matched != margin_size and !blank_line(source, at, line_end) # missing margin
    if matched > 0 {
      if cursor < at {
        guard let piece = decode_ordinary(source, cursor, at) else { return null }
        pieces += [piece]
      }
      cursor = at + matched
    }
    at = line_end + line_break_len(source, line_end)
  }
  if cursor < end {
    guard let piece = decode_ordinary(source, cursor, end) else { return null }
    pieces += [piece]
  }
  pieces.join("")
}

pure ordinary_quote(source: Str, start: Int) -> OrdinaryStep {
  let triple = numeric.prefix_at(source, start, "\"\"\"")
  let delimiter = if triple { 3 } else { 1 }
  let content_start = start + delimiter
  var at = content_start
  while at < source.byte_len() {
    let b = numeric.peek(source, at)
    if (triple and numeric.prefix_at(source, at, "\"\"\"")) or (!triple and b == 34) {
      guard let lexical = decode_ordinary(source, content_start, at) else { return ordinary_refuse(start, "ordinary-invalid-escape-or-utf8") }
      let decoded = if triple {
        guard let value = block_decode(source, content_start, at, lexical) else { return ordinary_refuse(start, "ordinary-block-margin-or-decode") }
        value
      } else { lexical }
      return OrdinaryStep(admitted: true, reason: "", end: at + delimiter, value: token(source, 6, start, at + delimiter), decoded:, diagnostics: [])
    }
    return ordinary_refuse(start, "ordinary-interpolation") when b == 36 and (numeric.peek(source, at + 1) == 123 or ident_start(numeric.peek(source, at + 1)))
    return ordinary_unterminated(start, at) when !triple and b in [10, 13]
    if b == 92 { at = escape_boundary(source, at) } else { at += 1 }
  }
  ordinary_unterminated(start, at)
}

type ByteStep = {admitted: Bool, reason: Str, end: Int, value: Token?, decoded: List[Int]?, diagnostics: List[numeric.NumericDiagnostic]}

pure byte_refuse(at: Int) -> ByteStep {
  ByteStep(admitted: false, reason: "bytes-invalid-escape", end: at, value: null, decoded: null, diagnostics: [])
}

pure byte_unterminated(start: Int, end: Int) -> ByteStep {
  ByteStep(admitted: true, reason: "", end:, value: null, decoded: null, diagnostics: [numeric.NumericDiagnostic(code: "lex.unterminated-bytes", start:, end:)])
}

pure decode_byte_content(source: Str, start: Int, end: Int) -> List[Int]? {
  var at = start
  let content: List[Int] = collect {
    while at < end {
      let b = numeric.peek(source, at)
      if b == 92 {
        return null when numeric.peek(source, at + 1) in [36, 117] # strict lexer byte escapes
        guard let item = ordinary_escape(source, at, end) else { return null }
        for byte in item.data { yield byte }
        at = item.end
      } else {
        yield b
        at += 1
      }
    }
  }
  content
}

pure byte_quote(source: Str, start: Int) -> ByteStep {
  let triple = numeric.prefix_at(source, start + 1, "\"\"\"")
  let delimiter = if triple { 3 } else { 1 }
  let content_start = start + 1 + delimiter
  var at = content_start
  while at < source.byte_len() {
    let b = numeric.peek(source, at)
    if (triple and numeric.prefix_at(source, at, "\"\"\"")) or (!triple and b == 34) {
      guard let decoded = decode_byte_content(source, content_start, at) else { return byte_refuse(start) }
      # Arbitrary byte values: no UTF8 validation and no triple margin decode.
      return ByteStep(admitted: true, reason: "", end: at + delimiter, value: token(source, 12, start, at + delimiter), decoded:, diagnostics: [])
    }
    return byte_unterminated(start, at) when !triple and b in [10, 13]
    if b == 92 { at = escape_boundary(source, at) } else { at += 1 }
  }
  byte_unterminated(start, at)
}

## PathString has its own token and payload family, not ordinary Str.
## The exported parser oracle provides decoded text; this deliberately
## never constructs an evaluated Path or normalizes its spelling.
pure path_refuse(at: Int, reason: Str) -> OrdinaryStep {
  OrdinaryStep(admitted: false, reason:, end: at, value: null, decoded: null, diagnostics: [])
}

pure path_quote(source: Str, start: Int) -> OrdinaryStep {
  let triple = numeric.prefix_at(source, start + 1, "\"\"\"")
  let delimiter = if triple { 3 } else { 1 }
  let content_start = start + 1 + delimiter
  var at = content_start
  while at < source.byte_len() {
    let b = numeric.peek(source, at)
    if (triple and numeric.prefix_at(source, at, "\"\"\"")) or (!triple and b == 34) {
      guard let decoded = decode_ordinary(source, content_start, at) else { return path_refuse(start, "path-invalid-escape-or-utf8") }
      # Keep decoded spelling exactly; even a triple path has no Str margin.
      return OrdinaryStep(admitted: true, reason: "", end: at + delimiter, value: token(source, 7, start, at + delimiter), decoded:, diagnostics: [])
    }
    return path_refuse(start, "path-interpolation") when b == 36 and (numeric.peek(source, at + 1) == 123 or ident_start(numeric.peek(source, at + 1)))
    return ordinary_unterminated(start, at) when !triple and b in [10, 13]
    if b == 92 { at = escape_boundary(source, at) } else { at += 1 }
  }
  ordinary_unterminated(start, at)
}

## Explicit GlobString token/pattern payload, not runtime expansion.
pure glob_refuse(at: Int, reason: Str) -> OrdinaryStep {
  OrdinaryStep(admitted: false, reason:, end: at, value: null, decoded: null, diagnostics: [])
}

pure glob_quote(source: Str, start: Int) -> OrdinaryStep {
  let triple = numeric.prefix_at(source, start + 1, "\"\"\"")
  let delimiter = if triple { 3 } else { 1 }
  let content_start = start + 1 + delimiter
  var at = content_start
  while at < source.byte_len() {
    let b = numeric.peek(source, at)
    if (triple and numeric.prefix_at(source, at, "\"\"\"")) or (!triple and b == 34) {
      guard let decoded = decode_ordinary(source, content_start, at) else { return glob_refuse(start, "glob-invalid-escape-or-utf8") }
      # Preserve literal pattern bytes, no normalization, block margin or matching.
      return OrdinaryStep(admitted: true, reason: "", end: at + delimiter, value: token(source, 8, start, at + delimiter), decoded:, diagnostics: [])
    }
    # Scope mask, not a claim the actual GlobString parser rejects these.
    return glob_refuse(start, "glob-interpolation-mask") when b == 36 and (numeric.peek(source, at + 1) == 123 or ident_start(numeric.peek(source, at + 1)))
    return ordinary_unterminated(start, at) when !triple and b in [10, 13]
    if b == 92 { at = escape_boundary(source, at) } else { at += 1 }
  }
  ordinary_unterminated(start, at)
}

pure lex_flat(source: Str) -> Lexed {
  var at = 0
  var diagnostics: List[numeric.NumericDiagnostic] = []
  var decoded: List[Decoded] = []
  var decoded_bytes: List[DecodedBytes] = []
  var decoded_paths: List[DecodedPath] = []
  var decoded_globs: List[DecodedGlob] = []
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
      if let form = fixed_at(source, at, raw_forms) {
        let raw = raw_quote(source, start, form)
        at = raw.end
        if let value = raw.value { yield value }
        diagnostics += raw.diagnostics
        continue
      }
      if numeric.prefix_at(source, at, "b\"") {
        let literal = byte_quote(source, start)
        return refuse(start, literal.reason) unless literal.admitted
        at = literal.end
        if let value = literal.value { yield value }
        if let data = literal.decoded { decoded_bytes += [DecodedBytes(start:, data:)] }
        diagnostics += literal.diagnostics
        continue
      }
      if numeric.prefix_at(source, at, "p\"") {
        let path = path_quote(source, start)
        return refuse(start, path.reason) unless path.admitted
        at = path.end
        if let value = path.value { yield value }
        if let text = path.decoded { decoded_paths += [DecodedPath(start:, text:)] }
        diagnostics += path.diagnostics
        continue
      }
      if numeric.prefix_at(source, at, "g\"") {
        let glob = glob_quote(source, start)
        return refuse(start, glob.reason) unless glob.admitted
        at = glob.end
        if let value = glob.value { yield value }
        if let text = glob.decoded { decoded_globs += [DecodedGlob(start:, text:)] }
        diagnostics += glob.diagnostics
        continue
      }
      if b == 34 {
        let ordinary = ordinary_quote(source, start)
        return refuse(start, ordinary.reason) unless ordinary.admitted
        at = ordinary.end
        if let value = ordinary.value { yield value }
        if let text = ordinary.decoded { decoded += [Decoded(start:, text:)] }
        diagnostics += ordinary.diagnostics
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
  Lexed(admitted: true, refused_at: -1, reason: "", tokens:, diagnostics:, decoded:, decoded_bytes:, decoded_paths:, decoded_globs:)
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
var raw_text = 0
var raw_regex = 0
var raw_env = 0
var raw_single = 0
var raw_triple = 0
var raw_escapebytes = 0
var raw_dollarbytes = 0
var raw_newline_diag = 0
var raw_eof_diag = 0
var utf8_controls = 0
var derived_newline = 0
var derived_eof = 0
var triple_control = 0
var newline_control = 0
var ordinary_tokens = 0
var ordinary_newline_diag = 0
var ordinary_eof_diag = 0
var checked_values = 0
var unqualified_values = 0
var value_diff = 0
var dollar_control = 0
var unknown_control = 0
var ordinary_invalid_refused = 0
var ordinary_interpolation_refused = 0
var ordinary_block_refused = 0
var ordinary_triple_tokens = 0
var ordinary_triple_values = 0
var ordinary_triple_value_diff = 0
var block_margin_control = 0
var block_value_control = 0
var byte_tokens = 0
var byte_triple = 0
var byte_values = 0
var unqualified_byte_values = 0
var byte_value_diff = 0
var byte_invalid_refused = 0
var byte_nonutf8_control = 0
var byte_dollar_control = 0
var byte_newline_diag = 0
var byte_eof_diag = 0
var byte_triple_eof_diag = 0
var path_tokens = 0
var path_triples = 0
var path_values = 0
var unqualified_path_values = 0
var path_value_diff = 0
var path_invalid_refused = 0
var path_interpolation_refused = 0
var path_trailing_control = 0
var path_interpolation_parser_control = 0
var path_interpolation_mask_control = 0
var path_newline_diag = 0
var path_eof_diag = 0
var path_triple_eof_diag = 0
var glob_tokens = 0
var glob_triples = 0
var glob_values = 0
var unqualified_glob_values = 0
var glob_value_diff = 0
var glob_invalid_refused = 0
var glob_interpolation_refused = 0
var glob_star_control = 0
var glob_invalid_star_control = 0
var glob_newline_diag = 0
var glob_eof_diag = 0
var glob_triple_eof_diag = 0
for case in cases {
  let has_triple = case.expected |> any .tag in [6, 9, 13] and numeric.prefix_at(case.source, .start + (if .tag == 13 { 2 } else { 1 }), "\"\"\"")
  let has_newline = case.diagnostics |> any .code == "lex.unterminated-string" and numeric.peek(case.source, .end) in [10, 13]
  let result = lex_flat(case.source)
  if case.eligible and !result.admitted {
    false_refusal += 1
    if has_triple { triple_control += 1 }
    if case.group == "bytes-nonutf8" { byte_nonutf8_control += 1 }
    if has_newline { newline_control += 1 }
    different += 1
    if different <= 12 { print f"false refusal {case.ordinal}:{case.name}:{result.refused_at} {result.reason}" }
    continue
  }
  if !case.eligible and result.admitted {
    wrong_admission += 1
    if case.group == "unknown-escape" { unknown_control += 1 }
    if case.group == "bytes-invalid-dollar" { byte_dollar_control += 1 }
    if case.group == "path-interpolation-parser" { path_interpolation_parser_control += 1 }
    if case.group == "path-interpolation-mask" { path_interpolation_mask_control += 1 }
    if case.group == "glob-invalid-star" { glob_invalid_star_control += 1 }
    if case.group == "block-invalid-margin" { block_margin_control += 1 }
    different += 1
    if different <= 12 { print f"wrong admission {case.ordinal}:{case.name}" }
    continue
  }
  if !result.admitted {
    declined += 1
    if result.refused_at < 0 or result.refused_at >= case.source.byte_len() or result.reason == "" or !result.tokens.is_empty() or !result.diagnostics.is_empty() or !result.decoded.is_empty() or !result.decoded_bytes.is_empty() or !result.decoded_paths.is_empty() or !result.decoded_globs.is_empty() {
      bad_refusal += 1
      different += 1
    }
    if result.reason == "quote" { quote_refused += 1 }
    if result.reason == "interpolation" { interpolation_refused += 1 }
    if result.reason == "continuation" { continuation_refused += 1 }
    if result.reason == "unexpected-byte" { unexpected_refused += 1 }
    if result.reason == "numeric-contract" { numeric_contract_refused += 1 }
    if result.reason == "ordinary-invalid-escape-or-utf8" { ordinary_invalid_refused += 1 }
    if result.reason == "ordinary-interpolation" { ordinary_interpolation_refused += 1 }
    if result.reason == "ordinary-block-margin-or-decode" { ordinary_block_refused += 1 }
    if result.reason == "bytes-invalid-escape" { byte_invalid_refused += 1 }
    if result.reason == "path-invalid-escape-or-utf8" { path_invalid_refused += 1 }
    if result.reason == "path-interpolation" { path_interpolation_refused += 1 }
    if result.reason == "glob-invalid-escape-or-utf8" { glob_invalid_refused += 1 }
    if result.reason == "glob-interpolation-mask" { glob_interpolation_refused += 1 }
    continue
  }
  accepted += 1
  if case.group == "utf8-comment" { utf8_controls += 1 }
  if case.group == "raw-newline" { derived_newline += 1 }
  if case.group == "raw-eof" { derived_eof += 1 }
  for expected in case.expected {
    if expected.tag == 8 {
      glob_tokens += 1
      if numeric.prefix_at(case.source, expected.start + 1, "\"\"\"") { glob_triples += 1 }
      continue
    }
    if expected.tag == 7 {
      path_tokens += 1
      if numeric.prefix_at(case.source, expected.start + 1, "\"\"\"") { path_triples += 1 }
      continue
    }
    if expected.tag == 12 {
      byte_tokens += 1
      if numeric.prefix_at(case.source, expected.start + 1, "\"\"\"") { byte_triple += 1 }
      continue
    }
    if expected.tag == 6 and numeric.peek(case.source, expected.start) == 34 {
      ordinary_tokens += 1
      if numeric.prefix_at(case.source, expected.start, "\"\"\"") { ordinary_triple_tokens += 1 }
      continue
    }
    if expected.tag in [6, 9, 13] {
      if expected.tag == 6 { raw_text += 1 }
      if expected.tag == 9 { raw_env += 1 }
      if expected.tag == 13 { raw_regex += 1 }
      let quote = expected.start + (if expected.tag == 13 { 2 } else { 1 })
      if numeric.prefix_at(case.source, quote, "\"\"\"") { raw_triple += 1 } else { raw_single += 1 }
      let text = case.source.byte_slice(expected.start, expected.end - expected.start)
      if "\\" in text { raw_escapebytes += 1 }
      if "$" in text { raw_dollarbytes += 1 }
    }
  }
  for diagnostic in case.diagnostics {
    if diagnostic.code == "lex.unterminated-bytes" {
      if diagnostic.end == case.source.byte_len() {
        byte_eof_diag += 1
        if numeric.prefix_at(case.source, diagnostic.start + 1, "\"\"\"") { byte_triple_eof_diag += 1 }
      }
      if numeric.peek(case.source, diagnostic.end) in [10, 13] { byte_newline_diag += 1 }
      continue
    }
    if diagnostic.code == "lex.unterminated-string" {
      if numeric.prefix_at(case.source, diagnostic.start, "g\"") {
        if diagnostic.end == case.source.byte_len() {
          glob_eof_diag += 1
          if numeric.prefix_at(case.source, diagnostic.start + 1, "\"\"\"") { glob_triple_eof_diag += 1 }
        }
        if numeric.peek(case.source, diagnostic.end) in [10, 13] { glob_newline_diag += 1 }
        continue
      }
      if numeric.prefix_at(case.source, diagnostic.start, "p\"") {
        if diagnostic.end == case.source.byte_len() {
          path_eof_diag += 1
          if numeric.prefix_at(case.source, diagnostic.start + 1, "\"\"\"") { path_triple_eof_diag += 1 }
        }
        if numeric.peek(case.source, diagnostic.end) in [10, 13] { path_newline_diag += 1 }
        continue
      }
      if numeric.peek(case.source, diagnostic.start) == 34 {
        if diagnostic.end == case.source.byte_len() { ordinary_eof_diag += 1 }
        if numeric.peek(case.source, diagnostic.end) in [10, 13] { ordinary_newline_diag += 1 }
        continue
      }
      if diagnostic.end == case.source.byte_len() { raw_eof_diag += 1 }
      if numeric.peek(case.source, diagnostic.end) in [10, 13] { raw_newline_diag += 1 }
    }
  }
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
  for expected_value in case.decoded_values {
    checked_values += 1
    let triple_value = numeric.prefix_at(case.source, expected_value.start, "\"\"\"")
    if triple_value { ordinary_triple_values += 1 }
    let found = [value for value in result.decoded if value.start == expected_value.start]
    if found.len() != 1 or found[0].text != expected_value.text {
      value_diff += 1
      mismatch = true
      if case.group == "escaped-dollar" { dollar_control += 1 }
      if triple_value { ordinary_triple_value_diff += 1 }
      if case.group == "block-nonempty-margin" { block_value_control += 1 }
    }
  }
  unqualified_values += result.decoded.len() - case.decoded_values.len()
  for expected_value in case.decoded_bytes_values {
    byte_values += 1
    let found = [value for value in result.decoded_bytes if value.start == expected_value.start]
    if found.len() != 1 or found[0].data != expected_value.data {
      byte_value_diff += 1
      mismatch = true
    }
  }
  unqualified_byte_values += result.decoded_bytes.len() - case.decoded_bytes_values.len()
  for expected_value in case.decoded_path_values {
    path_values += 1
    let found = [value for value in result.decoded_paths if value.start == expected_value.start]
    if found.len() != 1 or found[0].text != expected_value.text {
      path_value_diff += 1
      if case.group == "path-trailing-slash" { path_trailing_control += 1 }
      mismatch = true
    }
  }
  unqualified_path_values += result.decoded_paths.len() - case.decoded_path_values.len()
  for expected_value in case.decoded_glob_values {
    glob_values += 1
    let found = [value for value in result.decoded_globs if value.start == expected_value.start]
    if found.len() != 1 or found[0].text != expected_value.text {
      glob_value_diff += 1
      if case.group == "glob-star" { glob_star_control += 1 }
      mismatch = true
    }
  }
  unqualified_glob_values += result.decoded_globs.len() - case.decoded_glob_values.len()
  if mismatch {
    if has_triple { triple_control += 1 }
    if has_newline { newline_control += 1 }
    different += 1
    if different <= 12 { print f"token mismatch {case.ordinal}:{case.name} expected={case.expected.len()} actual={result.tokens.len()}" }
  }
}
print f"rows={cases.len()} admitted={accepted} refused={declined} tokens={token_count} numeric_diagnostics={diagnostics_count} ordinary={ordinary_admitted} mutation={mutation_admitted} edge={edge_admitted} pair={pair_admitted} other={other_admitted}"
print f"quote_refused={quote_refused} interpolation_refused={interpolation_refused} continuation_refused={continuation_refused} unexpected_refused={unexpected_refused} numeric_contract_refused={numeric_contract_refused}"
print f"different={different} wrong_admission={wrong_admission} false_refusal={false_refusal} bad_refusal={bad_refusal} token_count_diff={token_count_diff} tag_diff={token_tag_diff} keyword_diff={keyword_diff} span_diff={span_diff} lexeme_diff={lexeme_diff} diagnostic_diff={diagnostic_diff} redirect_span={redirect_span}"
print f"raw_text={raw_text} raw_regex={raw_regex} raw_env={raw_env} raw_single={raw_single} raw_triple={raw_triple} raw_backslash={raw_escapebytes} raw_dollar={raw_dollarbytes} raw_newline_diagnostics={raw_newline_diag} raw_eof_diagnostics={raw_eof_diag} utf8_comment_controls={utf8_controls} derived_newline={derived_newline} derived_eof={derived_eof} triple_control={triple_control} newline_control={newline_control}"
print f"ordinary_tokens={ordinary_tokens} ordinary_newline_diagnostics={ordinary_newline_diag} ordinary_eof_diagnostics={ordinary_eof_diag} checked_values={checked_values} unqualified_values={unqualified_values} value_diff={value_diff} dollar_control={dollar_control} unknown_control={unknown_control} ordinary_invalid_refused={ordinary_invalid_refused} ordinary_interpolation_refused={ordinary_interpolation_refused} ordinary_block_refused={ordinary_block_refused}"
print f"ordinary_triple_tokens={ordinary_triple_tokens} ordinary_triple_values={ordinary_triple_values} ordinary_triple_value_diff={ordinary_triple_value_diff} block_margin_control={block_margin_control} block_value_control={block_value_control}"
print f"byte_tokens={byte_tokens} byte_triple={byte_triple} byte_values={byte_values} unqualified_byte_values={unqualified_byte_values} byte_value_diff={byte_value_diff} byte_invalid_refused={byte_invalid_refused} byte_nonutf8_control={byte_nonutf8_control} byte_dollar_control={byte_dollar_control} byte_newline_diagnostics={byte_newline_diag} byte_eof_diagnostics={byte_eof_diag} byte_triple_eof_diagnostics={byte_triple_eof_diag}"
print f"path_tokens={path_tokens} path_triples={path_triples} path_values={path_values} unqualified_path_values={unqualified_path_values} path_value_diff={path_value_diff} path_invalid_refused={path_invalid_refused} path_interpolation_refused={path_interpolation_refused} path_trailing_control={path_trailing_control} path_interpolation_parser_control={path_interpolation_parser_control} path_interpolation_mask_control={path_interpolation_mask_control} path_newline_diagnostics={path_newline_diag} path_eof_diagnostics={path_eof_diag} path_triple_eof_diagnostics={path_triple_eof_diag}"
print f"glob_tokens={glob_tokens} glob_triples={glob_triples} glob_values={glob_values} unqualified_glob_values={unqualified_glob_values} glob_value_diff={glob_value_diff} glob_invalid_refused={glob_invalid_refused} glob_interpolation_refused={glob_interpolation_refused} glob_star_control={glob_star_control} glob_invalid_star_control={glob_invalid_star_control} glob_newline_diagnostics={glob_newline_diag} glob_eof_diagnostics={glob_eof_diag} glob_triple_eof_diagnostics={glob_triple_eof_diag}"
print f"covered_keywords={covered_keywords.len()}"
for tag in covered_tags { print f"covered_tag={tag}" }
exit 1 unless different == 0
