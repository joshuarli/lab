##! Raw member spans of a JSON document for order-preserving prompt rendering.

## A byte range inside a JSON text: [start, end).
export type Span = {start: Int, end: Int}

pure is_ws(code: Int) -> Bool {
  code == 32 or code == 9 or code == 10 or code == 13
}

pure skip_ws(text: Str, pos: Int) -> Int {
  var p = pos
  let n = text.byte_len()
  while p < n and is_ws(text.byte_at(p) ?? 0) {
    p += 1
  }
  p
}

pure skip_string(text: Str, pos: Int) -> Result[Int, Error] {
  let n = text.byte_len()
  if pos >= n or (text.byte_at(pos) ?? 0) != 34 {
    return Err(error.failure("wire-json"))
  }
  var p = pos + 1
  while p < n {
    let code = text.byte_at(p) ?? 0
    if code == 92 {
      p += 2
    } else if code == 34 {
      return Ok(p + 1)
    } else {
      p += 1
    }
  }
  Err(error.failure("wire-json"))
}

pure skip_value(text: Str, pos: Int) -> Result[Int, Error] {
  let n = text.byte_len()
  if pos >= n {
    return Err(error.failure("wire-json"))
  }
  let code = text.byte_at(pos) ?? 0
  if code == 34 {
    return skip_string(text, pos)
  }
  if code == 123 or code == 91 {
    var depth = 0
    var p = pos
    while p < n {
      let c = text.byte_at(p) ?? 0
      if c == 34 {
        p = skip_string(text, p)?
      } else if c == 123 or c == 91 {
        depth += 1
        p += 1
      } else if c == 125 or c == 93 {
        depth -= 1
        p += 1
        if depth == 0 {
          return Ok(p)
        }
      } else {
        p += 1
      }
    }
    return Err(error.failure("wire-json"))
  }
  var p = pos
  while p < n {
    let c = text.byte_at(p) ?? 0
    if is_ws(c) or c == 44 or c == 125 or c == 93 {
      break
    }
    p += 1
  }
  if p == pos {
    return Err(error.failure("wire-json"))
  }
  Ok(p)
}

## First value span for an object member, or null when absent.
export proc find_member(text: Str, span: Span, key: Str) -> Result[Span?, Error] {
  let n = text.byte_len()
  if span.start >= n or (text.byte_at(span.start) ?? 0) != 123 {
    return Ok(null)
  }
  var p = skip_ws(text, span.start + 1)
  while p < span.end {
    let code = text.byte_at(p) ?? 0
    if code == 125 {
      return Ok(null)
    }
    if code != 34 {
      return Err(error.failure("wire-json"))
    }
    let key_start = p
    let key_end = skip_string(text, p)?
    let name = json.decode(text.byte_slice(key_start, key_end - key_start))?
    p = skip_ws(text, key_end)
    if (text.byte_at(p) ?? 0) != 58 {
      return Err(error.failure("wire-json"))
    }
    p = skip_ws(text, p + 1)
    let value_start = p
    let value_end = skip_value(text, p)?
    let matched = (name is Str) and (name ?? "") == key
    if matched {
      return Ok(Span(start: value_start, end: value_end))
    }
    p = skip_ws(text, value_end)
    if p < span.end and (text.byte_at(p) ?? 0) == 44 {
      p = skip_ws(text, p + 1)
    }
  }
  Ok(null)
}

pure array_items(text: Str, span: Span) -> Result[List[Span], Error] {
  var items: List[Span] = []
  let n = text.byte_len()
  if span.start >= n or (text.byte_at(span.start) ?? 0) != 91 {
    return Ok(items)
  }
  var p = skip_ws(text, span.start + 1)
  while p < span.end {
    let code = text.byte_at(p) ?? 0
    if code == 93 {
      return Ok(items)
    }
    let item_start = p
    let item_end = skip_value(text, p)?
    items += [Span(start: item_start, end: item_end)]
    p = skip_ws(text, item_end)
    if p < span.end and (text.byte_at(p) ?? 0) == 44 {
      p = skip_ws(text, p + 1)
    }
  }
  Ok(items)
}

## The byte span of the whole root value with surrounding whitespace removed.
export proc root_span(text: Str) -> Result[Span, Error] {
  let start = skip_ws(text, 0)
  let end = skip_value(text, start)?
  Ok(Span(start: start, end: end))
}

## Raw text of one object member, or null when absent.
export proc raw_member(text: Str, span: Span, key: Str) -> Result[Str?, Error] {
  if let value = find_member(text, span, key)? {
    return Ok(text.byte_slice(value.start, value.end - value.start))
  }
  Ok(null)
}

## Spans of every element in a JSON array value.
export proc raw_items(text: Str, span: Span) -> Result[List[Span], Error] {
  array_items(text, span)
}

## Raw text of a member nested through one object level, or null.
export proc raw_nested(text: Str, span: Span, outer: Str, key: Str) -> Result[Str?, Error] {
  if let inner = find_member(text, span, outer)? {
    return raw_member(text, inner, key)
  }
  Ok(null)
}
