#!/usr/bin/env python3
"""Exact source witness or candidate for LAB37, never edit upstream checkout."""
from pathlib import Path
import hashlib
import sys
path = Path(sys.argv[1])/'src/parser/parser.xsh'
kind = sys.argv[2]
raw = path.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='7ccf24f70feaee5a87478e6767d8e55df1762d0c6da5fe343064919cbf7156bd'
old=b'''    checked = false
    s = part.cursor
    types += [part.target]
    break when s.text != operator
    # Leave && and || to the expression enclosing an assertion.
    break when s.source.text.byte_at(s.end) == operator.byte_at(0)
    s = expect(s, operator)
  }
  return ParsedType(s, types[0]) when ! leading and types.len() == 1
'''
assert raw.count(old)==1
if kind=='candidate':
    # Only early return for the same exact singleton normal-exit value.
    new=old.replace(b'    types += [part.target]\n',b'''    if !leading and types.is_empty() {
      return part when s.text != operator or s.source.text.byte_at(s.end) == operator.byte_at(0)
    }
    types += [part.target]
''')
elif kind=='witness':
    # Identity calls in a separately profiled arm, not timing or allocation evidence.
    new=old.replace(b'    types += [part.target]\n',b'''    let observed = if leading {
      lab37_leading(part)
    } else if !types.is_empty() {
      lab37_multiple(part)
    } else if s.text != operator or s.source.text.byte_at(s.end) == operator.byte_at(0) {
      lab37_singleton(part)
    } else {
      lab37_pending_expect(part)
    }
    types += [observed.target]
''')
    start=b'pure union_or_intersection(state: scanner.Cursor,'
    assert raw.count(start)==1
    raw=raw.replace(start,b'''pure lab37_leading(part: ParsedType) -> ParsedType { part }
pure lab37_multiple(part: ParsedType) -> ParsedType { part }
pure lab37_singleton(part: ParsedType) -> ParsedType { part }
pure lab37_pending_expect(part: ParsedType) -> ParsedType { part }

'''+start)
else: raise ValueError(kind)
assert raw.count(old)==1
path.write_bytes(raw.replace(old,new))
print(hashlib.sha256(path.read_bytes()).hexdigest())
