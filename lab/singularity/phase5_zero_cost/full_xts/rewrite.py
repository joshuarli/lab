#!/usr/bin/env python3
"""Apply only the exact source experiment, to an isolated XTS copy."""
from pathlib import Path
import hashlib
import sys

path = Path(sys.argv[1]) / 'src/parser/parser.xsh'
raw = path.read_bytes()
assert hashlib.sha256(raw).hexdigest() == '7ccf24f70feaee5a87478e6767d8e55df1762d0c6da5fe343064919cbf7156bd'
old = b'''    let conflict = match pair.kind {
      1 => !prior.is_empty()
      2 => ![kind for kind in prior if kind != 2].is_empty()
      3 => ![kind for kind in prior if kind != 4].is_empty()
      else => ![kind for kind in prior if kind != 3].is_empty()
    }
'''
new = b'''    var conflict = false
    if pair.kind == 1 {
      conflict = !prior.is_empty()
    } else {
      let allowed = match pair.kind {
        2 => 2
        3 => 4
        else => 3
      }
      for kind in prior {
        if kind != allowed { conflict = true }
      }
    }
'''
assert raw.count(old) == 1
path.write_bytes(raw.replace(old, new))
print(hashlib.sha256(path.read_bytes()).hexdigest())
