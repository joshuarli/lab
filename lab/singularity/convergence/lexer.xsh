##! Isolated flat, raw, escaped/block, byte, path and glob literal subset.
use numeric

## A lexical token with source byte extent.
export type Token = {tag: Int, keyword: Int, start: Int, end: Int, lexeme: Str}
type Fixed = {text: Str, tag: Int}
## Independent ordinary text payload.
export type Decoded = {start: Int, text: Str}
## Independent arbitrary byte payload.
export type DecodedBytes = {start: Int, data: List[Int]}
## Independent path literal text payload.
export type DecodedPath = {start: Int, text: Str}
## Independent glob literal pattern text.
export type DecodedGlob = {start: Int, text: Str}
## A complete lexical result or explicit no-output refusal.
export type Lexed = {admitted: Bool, refused_at: Int, reason: Str, tokens: List[Token], diagnostics: List[numeric.NumericDiagnostic], decoded: List[Decoded], decoded_bytes: List[DecodedBytes], decoded_paths: List[DecodedPath], decoded_globs: List[DecodedGlob]}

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
  let first = numeric.peek(source, at)
  for item in specs {
    let item_first = numeric.peek(item.text, 0)
    if item_first < 0 or first == item_first {
      return item when numeric.prefix_at(source, at, item.text)
    }
  }
  null
}

pure quote_at(source: Str, at: Int) -> Bool {
  let first = numeric.peek(source, at)
  return true when first == 34
  return false unless first == 98 or first == 112 or first == 103 or first == 101 or first == 102 or first == 114
  let second = numeric.peek(source, at + 1)
  return true when second == 34
  return false unless (first == 114 and second == 120) or (first == 102 and second == 112)
  numeric.peek(source, at + 2) == 34
}

pure token(source: Str, tag: Int, start: Int, end: Int, keyword = -1) -> Token {
  Token(tag:, keyword:, start:, end:, lexeme: source.byte_slice(start, end - start))
}

pure refuse(at: Int, reason: Str) -> Lexed {
  Lexed(admitted: false, refused_at: at, reason:, tokens: [], diagnostics: [], decoded: [], decoded_bytes: [], decoded_paths: [], decoded_globs: [])
}

# Raw literal scanning has no escape or interpolation semantics. A failed
# single-line/triple delimiter emits the lexer diagnostic and no token.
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

# The boundary scanner skips escape syntax before a terminated string is
# decoded, matching the existing lexer even for malformed termination.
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

# Rust char::is_whitespace has Unicode White_Space semantics. Match its
# UTF-8 spellings, not ASCII-only trimming (which can omit vertical tab).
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

# Keep only actual parser-side text chunks. The lexical decode has already
# established escape/UTF8 validity in the full source token; margin removal
# happens before the independent parser's retained-chunk decoding.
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

# PathString has its own token and payload family, not ordinary Str.
# The exported parser oracle provides decoded text; this deliberately
# never constructs an evaluated Path or normalizes its spelling.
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

# Explicit GlobString token/pattern payload, not runtime expansion.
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

## Lex the bounded previously qualified source subset.
export pure lex_flat(source: Str) -> Lexed {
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
      if b == 98 and numeric.prefix_at(source, at, "b\"") {
        let literal = byte_quote(source, start)
        return refuse(start, literal.reason) unless literal.admitted
        at = literal.end
        if let value = literal.value { yield value }
        if let data = literal.decoded { decoded_bytes += [DecodedBytes(start:, data:)] }
        diagnostics += literal.diagnostics
        continue
      }
      if b == 112 and numeric.prefix_at(source, at, "p\"") {
        let path = path_quote(source, start)
        return refuse(start, path.reason) unless path.admitted
        at = path.end
        if let value = path.value { yield value }
        if let text = path.decoded { decoded_paths += [DecodedPath(start:, text:)] }
        diagnostics += path.diagnostics
        continue
      }
      if b == 103 and numeric.prefix_at(source, at, "g\"") {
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

