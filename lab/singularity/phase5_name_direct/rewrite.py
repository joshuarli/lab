#!/usr/bin/env python3
from pathlib import Path
import hashlib
import sys
p=Path(sys.argv[1])/'src/elf/object.xsh'; raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='f313ae9ea154a63a94c5dac4b145e74d8417287cb46769f99833a04a5b7f9a3c'
assert hashlib.sha256((p.parent/'names.xsh').read_bytes()).hexdigest()=='4905fbe7e623798d14287756bc309193f921638b3b917e0f0962b15ff25d8cc1'
old=b'  Ok(names.decode(table[offset..end]))\n'
new=b'''  let raw = table[offset..end]
  if raw.find(b"\\xef") == null {
    match raw.utf8() {
      Ok(text) => return Ok(text)
      Err(_) => ()
    }
  }
  Ok(names.decode(raw))
'''
assert raw.count(old)==1 and b'pure text_at(name: Str, table: Bytes, offset: Int)' in raw
p.write_bytes(raw.replace(old,new));print(hashlib.sha256(p.read_bytes()).hexdigest())
