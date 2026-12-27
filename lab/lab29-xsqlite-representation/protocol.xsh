## Exact replay splitter extracted unmodified from XSQLite dev/replay/run.xsh.
use bytes
use dev.replay.clock as replay_clock
const TK_SEMI = 0
const TK_WS = 1
const TK_OTHER = 2
const TK_EXPLAIN = 3
const TK_CREATE = 4
const TK_TEMP = 5
const TK_TRIGGER = 6
const TK_END = 7
proc is_space_byte(byte: Int) -> Bool {
  byte == 32 or byte == 9 or byte == 10 or byte == 13 or byte == 12
}

proc is_ident_byte(byte: Int) -> Bool {
  (byte >= 48 and byte <= 57) or (byte >= 65 and byte <= 90) or (byte >= 97 and byte <= 122) or byte == 95 or byte == 36 or byte >= 128
}

proc ascii_lower(text: Str) -> Str {
  var out: List[Int] = []
  for index in range(text.byte_len()) {
    let byte = text.byte_at(index) ?? 0
    if byte >= 65 and byte <= 90 {
      out += [byte + 32]
    } else {
      out += [byte]
    }
  }
  match bytes.from_ints(out) {
    Ok(data) => data.decode_lossy(),
    Err(_) => text
  }
}

pure transition(state: Int, token: Int) -> Int {
  if token == TK_WS { return state }
  if state == 0 or state == 1 {
    if token == TK_SEMI { return 1 }
    if token == TK_EXPLAIN { return 3 }
    if token == TK_CREATE { return 4 }
    return 2
  }
  if state == 2 {
    if token == TK_SEMI { return 1 }
    return 2
  }
  if state == 3 {
    if token == TK_SEMI { return 1 }
    if token == TK_CREATE { return 4 }
    if token == TK_OTHER { return 3 }
    return 2
  }
  if state == 4 {
    if token == TK_SEMI { return 1 }
    if token == TK_TEMP { return 4 }
    if token == TK_TRIGGER { return 5 }
    return 2
  }
  if state == 5 {
    if token == TK_SEMI { return 6 }
    return 5
  }
  if state == 6 {
    if token == TK_SEMI { return 6 }
    if token == TK_END { return 7 }
    return 5
  }
  if token == TK_SEMI { return 1 }
  return 5
}

proc skip_line_comment(text: Str, start: Int) -> Int {
  var index = start + 2
  let length = text.byte_len()
  while index < length and (text.byte_at(index) ?? 0) != 10 {
    index += 1
  }
  index
}

proc skip_block_comment(text: Str, start: Int) -> Int {
  var index = start + 2
  let length = text.byte_len()
  while index + 1 < length {
    if (text.byte_at(index) ?? 0) == 42 and (text.byte_at(index + 1) ?? 0) == 47 {
      return index + 2
    }
    index += 1
  }
  length
}

proc skip_quoted(text: Str, start: Int, quote: Int) -> Int {
  var index = start + 1
  let length = text.byte_len()
  while index < length {
    let byte = text.byte_at(index) ?? 0
    if byte == quote {
      if index + 1 < length and (text.byte_at(index + 1) ?? -1) == quote {
        index += 2
      } else {
        return index + 1
      }
    } else {
      index += 1
    }
  }
  length
}

proc skip_bracket(text: Str, start: Int) -> Int {
  var index = start + 1
  let length = text.byte_len()
  while index < length and (text.byte_at(index) ?? 0) != 93 {
    index += 1
  }
  if index < length { index + 1 } else { length }
}

proc keyword_token(text: Str, start: Int, end: Int) -> Int {
  let word = ascii_lower(text.byte_slice(offset: start, length: end - start))
  if word == "create" { return TK_CREATE }
  if word == "temp" or word == "temporary" { return TK_TEMP }
  if word == "trigger" { return TK_TRIGGER }
  if word == "end" { return TK_END }
  if word == "explain" { return TK_EXPLAIN }
  TK_OTHER
}

proc split_statements(text: Str) -> List[Str] {
  var statements: List[Str] = []
  let length = text.byte_len()
  var index = 0
  var start = 0
  var state = 0
  var has_code = false
  while index < length {
    let byte = text.byte_at(index) ?? 0
    if is_space_byte(byte) {
      index += 1
      continue
    }
    if byte == 45 and index + 1 < length and (text.byte_at(index + 1) ?? 0) == 45 {
      index = skip_line_comment(text, index)
      continue
    }
    if byte == 47 and index + 1 < length and (text.byte_at(index + 1) ?? 0) == 42 {
      index = skip_block_comment(text, index)
      continue
    }
    if byte == 39 or byte == 34 or byte == 96 {
      index = skip_quoted(text, index, byte)
      state = transition(state, TK_OTHER)
      has_code = true
      continue
    }
    if byte == 91 {
      index = skip_bracket(text, index)
      state = transition(state, TK_OTHER)
      has_code = true
      continue
    }
    if byte == 59 {
      index += 1
      state = transition(state, TK_SEMI)
      if state == 1 {
        if has_code {
          let statement = text.byte_slice(offset: start, length: index - start).trim()
          if statement.byte_len() > 0 {
            statements += [statement]
          }
        }
        start = index
        has_code = false
      }
      continue
    }
    if is_ident_byte(byte) {
      var end = index
      while end < length and is_ident_byte(text.byte_at(end) ?? 0) {
        end += 1
      }
      state = transition(state, keyword_token(text, index, end))
      has_code = true
      index = end
      continue
    }
    state = transition(state, TK_OTHER)
    has_code = true
    index += 1
  }
  if start < length and has_code {
    let statement = text.byte_slice(offset: start, length: length - start).trim()
    if statement.byte_len() > 0 {
      statements += [statement]
    }
  }
  statements
}

let input = Path(args[0]).read_text()?
let pinned = replay_clock.pin_clock(input)
let statements = split_statements(pinned.text)
assert !statements.is_empty()
let db = bytes.from_text("lab29.db").hex()
print f"open\tmain\t{db}\trwc"
for sql in statements { print f"exec\tmain\t{bytes.from_text(sql).hex()}" }
print "close\tmain"
print f"open\tmain\t{db}\tro"
for sql in ["SELECT name FROM sqlite_schema WHERE type = 'table' ORDER BY name", "SELECT * FROM \"_sqlx_migrations\"", "SELECT * FROM \"inflight_taskactivations\"", "SELECT * FROM \"probe\""] {
  print f"exec\tmain\t{bytes.from_text(sql).hex()}"
}
print "close\tmain"
eprint f"LAB29 statements={statements.len()} clock_rewrites={pinned.rewrites}"
