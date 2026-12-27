#!/usr/bin/env python3
"""Retain exact original checked-in private SQLite shapes build + walk fixture."""
import hashlib,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:])
raw=src.read_text()
assert hashlib.sha256(raw.encode()).hexdigest()=="96f948f18c643919a7b8413b9a8307e4b5b1c12a6a47fc081d226a736853ef8a"
start=raw.index("proc main() {")
out.write_text(raw[:start]+"""proc main() {
  assert args.len() == 1
  let path = Path(args[0])
  build(path)?
  let bad = walk(path)?
  assert bad == 0, f"{bad} trees disagree with SQLite"
  print "shapes ok"
}
""")
