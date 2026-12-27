## Isolated existing XSH numeric-token subroutine. Input start is supplied by
## the lexical oracle; this does not discover token starts or decode values.
type NumericDiagnostic = {code: Str, start: Int, end: Int}
type NumericToken = {tag: Int, start: Int, end: Int, lexeme: Str, diagnostics: List[NumericDiagnostic]}
type Expected = {tag: Int, start: Int, end: Int, diagnostics: List[NumericDiagnostic]}
type Case = {ordinal: Int, name: Str, group: Str, source: Str, numbers: List[Expected], unpaired: Int}

pure peek(source: Str, at: Int) -> Int { source.byte_at(at) ?? -1 }
pure digit(b: Int) -> Bool { b >= 48 and b <= 57 }
pure name_byte(b: Int) -> Bool {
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

pure prefix_at(source: Str, at: Int, suffix: Str) -> Bool {
  for i in range(suffix.byte_len()) {
    return false when peek(source, at + i) != peek(suffix, i)
  }
  true
}

pure diagnostic(code: Str, start: Int, end: Int) -> NumericDiagnostic {
  NumericDiagnostic(code:, start:, end:)
}

pure token(source: Str, tag: Int, start: Int, end: Int, diagnostics: List[NumericDiagnostic] = []) -> NumericToken {
  NumericToken(tag:, start:, end:, lexeme: source.byte_slice(start, end - start), diagnostics:)
}

pure scan_number(source: Str, start: Int) -> NumericToken? {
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

pure first_nonascii(source: Str) -> Int {
  var at = 0
  while at < source.byte_len() {
    return at when peek(source, at) >= 128
    at += 1
  }
  -1
}

assert scan_number("éx", -1) == null
assert scan_number("éx", 0) == null
assert scan_number("éx", 1) == null
assert scan_number("éx", 2) == null
assert scan_number("éx", 3) == null

let cases = json.read(fp"{args[0]}")?.require(List[Case])?
var total = 0
var different = 0
var refused = 0
var tag_mismatch = 0
var span_mismatch = 0
var diag_mismatch = 0
var lexeme_mismatch = 0
var octal_control = 0
var duration_control = 0
var int_count = 0
var float_count = 0
var duration_count = 0
var octal_errors = 0
var float_errors = 0
var after_nonascii = 0
var unpaired = 0
for case in cases {
  let first = first_nonascii(case.source)
  unpaired += case.unpaired
  for expected in case.numbers {
    total += 1
    if expected.tag == 3 { int_count += 1 }
    if expected.tag == 4 { float_count += 1 }
    if expected.tag == 5 { duration_count += 1 }
    if first >= 0 and expected.start > first { after_nonascii += 1 }
    for error in expected.diagnostics {
      if error.code == "lex.invalid-octal" { octal_errors += 1 }
      if error.code == "lex.invalid-float" { float_errors += 1 }
    }
    guard let actual = scan_number(case.source, expected.start) else {
      refused += 1
      different += 1
      continue
    }
    let expected_text = case.source.byte_slice(expected.start, expected.end - expected.start)
    let bad_tag = actual.tag != expected.tag
    let bad_span = actual.start != expected.start or actual.end != expected.end
    let bad_diag = actual.diagnostics != expected.diagnostics
    let bad_text = actual.lexeme != expected_text
    if bad_tag { tag_mismatch += 1 }
    if bad_span { span_mismatch += 1 }
    if bad_diag { diag_mismatch += 1 }
    if bad_text { lexeme_mismatch += 1 }
    if bad_diag and (expected.diagnostics |> any .code == "lex.invalid-octal") { octal_control += 1 }
    if bad_span and expected.tag == 5 and expected_text.ends_with("ms") { duration_control += 1 }
    if bad_tag or bad_span or bad_diag or bad_text {
      different += 1
      if different <= 12 {
        print f"mismatch {case.ordinal}:{case.name}:{expected.start} expected tag={expected.tag} end={expected.end} actual tag={actual.tag} end={actual.end} diagnostics={bad_diag} text={bad_text}"
      }
    }
  }
}
print f"rows={cases.len()} numeric_tokens={total} int={int_count} float={float_count} duration={duration_count} octal_errors={octal_errors} float_errors={float_errors} after_nonascii={after_nonascii} unpaired_numeric_diagnostics={unpaired}"
print f"different={different} refused={refused} tag_mismatch={tag_mismatch} span_mismatch={span_mismatch} diagnostic_mismatch={diag_mismatch} lexeme_mismatch={lexeme_mismatch} octal_control={octal_control} duration_control={duration_control}"
exit 1 unless different == 0
