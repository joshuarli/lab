"""Independently verify frozen outcome, raw receipts and deterministic marker sets."""
from pathlib import Path
import csv,gzip,hashlib,json
HERE=Path(__file__).parent
R=HERE/"receipts"
def verify():
    raw={}
    for row in csv.DictReader((R/"raw-ledger.tsv").open(),delimiter="\t"):
        value=gzip.decompress((R/row["storage"]).read_bytes())
        assert hashlib.sha256(value).hexdigest()==row["sha256"] and len(value)==int(row["bytes"])
        raw[row["name"]]=value
    assert len(raw)==88
    for p in ("main","child"):
        assert raw[f"initial-{p}.status"].strip()==b"0" and not raw[f"initial-{p}.stdout"]
    for p,code in (("initial-check-with-handle","parse.expected-token"),
                   ("corrected-with-handle","check.with-resource"),
                   ("initial-check-forged-handle","check.type-mismatch"),
                   ("initial-check-direct-consumed","check.use-after-release")):
        assert raw[p+".status"].strip()==b"2"
        assert [json.loads(l)["code"] for l in raw[p+".stdout"].splitlines()]==[code]
    for mode in ("explicit","split","wrong","deadline","foreign"):
        expected=(HERE/f"{mode}.expected").read_bytes()
        wanted={"sibling-ready":b"ready"}
        if mode!="foreign":
            wanted.update({"peer-ready":b"ready","token":b"+","reader-ready":b"read"})
        if mode not in ("foreign","wrong"):
            wanted.update({"reader-done":b"done","reader-release":b"release"})
        for route in ("default","forced"):
            tag=f"{mode}-{route}"
            assert raw[tag+".status"].strip()==b"0"
            assert raw[tag+".cmp.status"].strip()==b"0" and not raw[tag+".cmp"]
            assert raw[tag+".stdout"]==expected and not raw[tag+".stderr"]
            actual=dict(l.decode().split("\t") for l in raw[tag+".marker-sha256"].splitlines())
            assert actual=={k:hashlib.sha256(v).hexdigest() for k,v in wanted.items()}
            actual_sizes=dict(l.decode().split("\t") for l in raw[tag+".markers"].splitlines())
            assert actual_sizes=={k:str(len(v)) for k,v in wanted.items()}
    assert raw["explicit-default.stdout"]==raw["split-default.stdout"]
    print("2 positive checker, 4 negative checker (including original parse), 10 exact runtime and marker gates verified")
if __name__=="__main__":verify()
