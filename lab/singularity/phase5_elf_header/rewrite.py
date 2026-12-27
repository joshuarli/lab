#!/usr/bin/env python3
from pathlib import Path
import hashlib
import sys
p=Path(sys.argv[1])/'src/elf/object.xsh'; raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='f313ae9ea154a63a94c5dac4b145e74d8417287cb46769f99833a04a5b7f9a3c'
start=b'pure header_at(name: Str, data: Bytes, at: Int) -> Result[Header, failure.LinkError] {\n'
assert raw.count(start)==1
new=start+b'''  if at >= 0 and at <= data.len() and SECTION_HEADER_SIZE <= data.len() - at {
    return Ok(Header(
      name: bytes.read_le(data, 4, at) ?? 0,
      kind: bytes.read_le(data, 4, at + 4) ?? 0,
      flags: bytes.read_le(data, 8, at + 8) ?? 0,
      offset: bytes.read_le(data, 8, at + 24) ?? 0,
      size: bytes.read_le(data, 8, at + 32) ?? 0,
      link: bytes.read_le(data, 4, at + 40) ?? 0,
      info: bytes.read_le(data, 4, at + 44) ?? 0,
      align: bytes.read_le(data, 8, at + 48) ?? 0,
      entry_size: bytes.read_le(data, 8, at + 56) ?? 0,
    ))
  }
'''
# The old checked path is retained exactly; only a validated fast branch is inserted.
p.write_bytes(raw.replace(start,new)); print(hashlib.sha256(p.read_bytes()).hexdigest())
