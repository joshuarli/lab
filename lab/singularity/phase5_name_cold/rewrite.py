#!/usr/bin/env python3
from pathlib import Path
import hashlib
import sys
p=Path(sys.argv[1])/'src/elf/names.xsh'; raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='4905fbe7e623798d14287756bc309193f921638b3b917e0f0962b15ff25d8cc1'
assert b'pure decode_escaped(' not in raw
old=b'''export pure decode(raw: Bytes) -> Str {
  if !has_lookalike(raw) {
    match raw.utf8() {
      Ok(text) => return text
      Err(_) => ()
    }
  }
  var parts: List[Bytes] = []
'''
new=old.replace(b'  var parts: List[Bytes] = []\n',b'''  decode_escaped(raw)
}

pure decode_escaped(raw: Bytes) -> Str {
  var parts: List[Bytes] = []
''')
assert raw.count(old)==1
p.write_bytes(raw.replace(old,new));print(hashlib.sha256(p.read_bytes()).hexdigest())
