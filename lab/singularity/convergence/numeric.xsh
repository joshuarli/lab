##! Isolated existing XSH numeric-token subroutine. Input start is supplied by
## the lexical oracle; this does not discover token starts or decode values.
## A lexical diagnostic code and exact byte range.
export type NumericDiagnostic = {code: Str, start: Int, end: Int}
## A complete numeric token with its byte provenance.
export type NumericToken = {tag: Int, start: Int, end: Int, lexeme: Str, diagnostics: List[NumericDiagnostic]}

## Return an ASCII/UTF-8 byte value or -1 beyond input.
export pure peek(source: Str, at: Int) -> Int { source.byte_at(at) ?? -1 }
## Is this byte an ASCII decimal digit?
export pure digit(b: Int) -> Bool { b >= 48 and b <= 57 }
## Is this byte an ASCII identifier continuation?
export pure name_byte(b: Int) -> Bool {
  digit(b) or (b >= 65 and b <= 90) or (b >= 97 and b <= 122) or b == 95
}

pure digit_end(source: Str, start: Int, last: Int) -> Int {
  var at = start
  while peek(source, at) >= 48 and peek(source, at) <= last { at += 1 }
  at
}

pure name_end(source: Str, start: Int) -> Int {
  var at = start
  while name_byte(peek(source, at)) { at += 1 }
  at
}

## Match a byte prefix at the given offset.
export pure prefix_at(source: Str, at: Int, suffix: Str) -> Bool {
  let count = suffix.byte_len()
  var i = 0
  while i < count {
    return false when peek(source, at + i) != peek(suffix, i)
    i += 1
  }
  true
}

pure diagnostic(code: Str, start: Int, end: Int) -> NumericDiagnostic {
  NumericDiagnostic(code:, start:, end:)
}

pure token(source: Str, tag: Int, start: Int, end: Int, diagnostics: List[NumericDiagnostic] = []) -> NumericToken {
  NumericToken(tag:, start:, end:, lexeme: source.byte_slice(start, end - start), diagnostics:)
}

## Scan the existing numeric token at a known ASCII digit start.
export pure scan_number(source: Str, start: Int) -> NumericToken? {
  return null when start < 0 or start >= source.byte_len() or !digit(peek(source, start))
  if prefix_at(source, start, "0o") {
    let digits_start = start + 2
    let octal_end = digit_end(source, digits_start, 55)
    let stop = name_end(source, octal_end)
    let errors: List[NumericDiagnostic] = if stop != octal_end or stop == digits_start {
      [diagnostic("lex.invalid-octal", start, stop)]
    } else { [] }
    return token(source, 3, start, stop, errors)
  }
  var at = digit_end(source, start, 57)
  let fraction = peek(source, at) == 46 and digit(peek(source, at + 1))
  if fraction { at = digit_end(source, at + 1, 57) }
  if peek(source, at) in [69, 101] {
    at += 1
    if peek(source, at) in [43, 45] { at += 1 }
    let stop = digit_end(source, at, 57)
    let errors: List[NumericDiagnostic] = if stop == at {
      [diagnostic("lex.invalid-float", start, stop)]
    } else { [] }
    return token(source, 4, start, stop, errors)
  }
  return token(source, 4, start, at) when fraction
  for suffix in ["ms", "s", "m", "h"] {
    return token(source, 5, start, at + suffix.byte_len()) when prefix_at(source, at, suffix)
  }
  for suffix in ["KiB", "MiB", "GiB", "KB", "MB", "GB"] {
    return token(source, 3, start, at + suffix.byte_len()) when prefix_at(source, at, suffix) and !name_byte(peek(source, at + suffix.byte_len()))
  }
  token(source, 3, start, at)
}

