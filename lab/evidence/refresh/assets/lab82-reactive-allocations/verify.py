"""Check reduced full trace and compact policy against preregistered external oracle."""
import json
import sys
from pathlib import Path
from prepare import HERE,trace,reduced,source
def verify(dataset,impl,mode,output):
    prefix,expected=source(impl)
    assert (HERE/f"{impl}.xsh").read_bytes()==expected.encode()
    raw=Path(output).read_text()
    if mode=="verify":
        actual=[json.loads(l) for l in raw.splitlines()]
        assert actual==[reduced(r) for r in trace(dataset,impl)]
    else:
        assert json.loads(raw)==json.loads((HERE/f"{dataset}-{mode}-oracle.json").read_text())
    print(f"{dataset} {impl} {mode} exact semantic result")
if __name__=="__main__":
    verify(*sys.argv[1:])
