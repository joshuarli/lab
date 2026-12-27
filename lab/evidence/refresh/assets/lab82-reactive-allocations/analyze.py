"""Verify all raw receipt bytes, repeats, and semantic outputs; summarize allocations."""
from pathlib import Path
from hashlib import sha256
import csv
import gzip
import json
from prepare import HERE,IMPLS,SETS,trace,reduced

R=HERE/"receipts"
def read_all():
    contents={}
    with (R/"raw-ledger.tsv").open() as f:
        for row in csv.DictReader(f,delimiter="\t"):
            p=R/row["storage"]
            data=gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes()
            assert len(data)==int(row["bytes"]) and sha256(data).hexdigest()==row["sha256"]
            assert row["name"] not in contents
            contents[row["name"]]=data
    assert len(contents)==393,len(contents)
    return contents
def analyze():
    raw=read_all(); table=[]
    def gate(tag):
        assert raw[tag+".status"].strip()==b"0"
        assert raw[tag+".verify.status"].strip()==b"0"
        assert raw[tag+".stderr"]==b"" and raw[tag+".verify.err"]==b""
        return raw[tag+".stdout"]
    for arm in IMPLS:
        assert raw[f"check-{arm}.status"].strip()==b"0"
        assert raw[f"check-{arm}.stdout"]==b""
    for dataset in SETS:
        for arm in IMPLS:
            originals=trace(dataset,arm)
            prior=gzip.decompress((HERE.parent/"lab76-event-invalidation"/"receipts"/f"{dataset}-{arm}-normal.stdout.gz").read_bytes())
            for route in ("default","forced"):
                assert gate(f"original-{dataset}-{arm}-{route}")==prior
                for mode in ("verify","compact"):
                    actual=gate(f"gate-{dataset}-{arm}-{mode}-{route}")
                    assert actual==raw[f"gate-{dataset}-baseline-{mode}-default.stdout"]
                    if mode=="verify": assert [json.loads(l) for l in actual.splitlines()]==[reduced(r) for r in originals]
                    else: assert json.loads(actual)==json.loads((HERE/f"{dataset}-compact-oracle.json").read_text())
            for policy in ("retained","compact"):
                for rep in (1,2):
                    tag=f"alloc-{dataset}-{arm}-{policy}-{rep}"
                    actual=gate(tag)
                    assert actual==raw[f"alloc-{dataset}-baseline-{policy}-1.stdout"]
                    assert json.loads(actual)==json.loads((HERE/f"{dataset}-{policy}-oracle.json").read_text())
                    report=json.loads(raw[tag+".json"])
                    assert report["tracking_active"] and report["status"]==0 and report["stderr_bytes"]==0
                    assert report["stdout_bytes"]==len(actual)
                    assert all(report["workers"][k]==0 for k in ("stage_count","alloc_count","alloc_bytes","peak_thread_bytes"))
                    for phase in ("construction","controller","execution"):
                        s=report[phase]
                        table.append([dataset,arm,policy,rep,phase,*[s[k] for k in ("alloc_count","alloc_bytes","peak_bytes","live_bytes")]])
    print("3 checker + 12 original + 24 driver gate + 24 runtime-stats receipts verified; all outputs exact, worker stages zero")
    return table
if __name__=="__main__":
    rows=analyze()
    with (HERE/"allocations.tsv").open("w") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow(["dataset","arm","policy","repeat","phase","alloc_count","alloc_bytes","peak_bytes","live_bytes"])
        w.writerows(rows)
