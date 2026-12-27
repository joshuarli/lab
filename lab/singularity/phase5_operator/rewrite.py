#!/usr/bin/env python3
from pathlib import Path
import hashlib
import sys

path = Path(sys.argv[1]) / 'src/parser/parser.xsh'
raw = path.read_bytes()
assert hashlib.sha256(raw).hexdigest() == '7ccf24f70feaee5a87478e6767d8e55df1762d0c6da5fe343064919cbf7156bd'
for op, offset in [(b'<<',277645),(b'<',278064)]:
    old = b'operator_text(s) == "'+op+b'" and !callee and !updated and !(value is .AsExpression(_, _)) and level < 48'
    assert raw[offset:offset+len(old)] == old
    assert raw.count(old)==1
# The independent source identity guards above checked the unmodified bytes.
for op in (b'<<',b'<'):
    old = b'operator_text(s) == "'+op+b'" and !callee and !updated and !(value is .AsExpression(_, _)) and level < 48'
    new = b'text == "'+op+b'" and !callee and !updated and !(value is .AsExpression(_, _)) and level < 48'
    raw=raw.replace(old,new)
path.write_bytes(raw)
print(hashlib.sha256(raw).hexdigest())
