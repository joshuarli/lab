"""Validate frozen extraction and adverse reference against exact donor files.

No execution of Stuff, XSH, rendered HTML, browser, or network. Run from
any directory with the exact expected-generation donor directory.
"""
import hashlib
import html
import json
import pathlib
import re
import sys
import urllib.parse

donor = pathlib.Path(sys.argv[1])
fixtures = pathlib.Path(__file__).parent / "fixtures"
index = (donor / "index.html").read_bytes()
catalog_bytes = (donor / "catalog.json").read_bytes()
assert hashlib.sha256(index).hexdigest() == "a1340410447e4ce0fbcad1a2a8ab7b19a85cf4adf3f9fe02a18a39dd7bbfe205"
assert hashlib.sha256(catalog_bytes).hexdigest() == "9035df6aed90b78574a671fd4d05af5913ec8050430a3eb36ddff84a40b95ba9"
catalog = json.loads(catalog_bytes)
assert catalog["registry"] == "cargo"
projection = [{k: o.get(k) for k in ["name", "source", "latest"]} for o in catalog["packages"]]
assert len(projection) == 8 and projection == json.loads((fixtures / "donor-data.json").read_bytes())
match = re.search(rb'<ol class="rows" data-packages>(.*?)</ol>', index, re.S)
assert match and match[1].count(b"<li ") == 8
assert match[1] + b"\n" == (fixtures / "donor-rows.html").read_bytes()

def row(r):
    name, src, latest = r["name"], r["source"], r["latest"]
    e = html.escape
    anchor = "cargo/" + (src + "/" if src is not None else "") + name
    href = "#" + urllib.parse.quote(anchor, safe="-._~@/:", encoding="utf-8", errors="strict")
    note = "Cargo" + (" · " + src if src is not None else "")
    return f'<li data-name="{e(name)}" data-registry="cargo" data-source="{e(src or "")}"><span class="row-name"><a href="{e(href)}">{e(name)}</a><span class="row-note">{e(note)}</span></span><span class="row-value">{e(latest)}</span></li>'

adverse = json.loads((fixtures / "adverse-data.json").read_bytes())
assert len(adverse) == 4
assert ("".join(map(row, adverse)) + "\n").encode() == (fixtures / "adverse-rows.html").read_bytes()
print("8 actual literal golden rows and 4 independent adverse oracle rows verified")
