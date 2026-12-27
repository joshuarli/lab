"""Verify every receipt, prior semantic output and actual allocation/cache phase."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import csv,gzip,json
from prepare import HERE,IMPLS
R=HERE/"receipts"
PREV=HERE.parent/"lab82-reactive-allocations"/"receipts"
def read_ledger(r):
    rows={}
    with (r/"raw-ledger.tsv").open() as f:
        for row in csv.DictReader(f,delimiter="\t"):
            p=r/row["storage"]
            data=gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes()
            assert len(data)==int(row["bytes"]) and sha256(data).hexdigest()==row["sha256"]
            assert row["name"] not in rows
            rows[row["name"]]=data
    return rows
def analyze():
    raw=read_ledger(R); prev=read_ledger(PREV)
    assert len(raw)==366
    table=[];cache_table=[]
    for arm in IMPLS:
        for entry in ("component","main","verify"):
            name=f"check-{arm}-{entry}"
            assert raw[name+".status"].strip()==b"2"
            assert Counter(json.loads(l)["code"] for l in raw[name+".stdout"].splitlines())=={"check.missing-public-doc":10,"check.public-result-error":1}
            name="corrected-"+name
            assert raw[name+".status"].strip()==b"0" and not raw[name+".stdout"]
    def gate(tag):
        assert raw[tag+".status"].strip()==b"0" and not raw[tag+".stderr"]
        return raw[tag+".stdout"]
    for dataset in ("regression","large"):
        for arm in IMPLS:
            for mode in ("verify","compact"):
                for route in ("default","forced"):
                    tag=f"gate-{dataset}-{arm}-{mode}-{route}"
                    actual=gate(tag)
                    assert actual==prev[tag+".stdout"]
                    assert raw[tag+".verify.status"].strip()==b"0" and not raw[tag+".verify.err"]
            expected=prev[f"gate-{dataset}-{arm}-compact-default.stdout"]
            for rep in (1,2):
                tag=f"cold-alloc-{dataset}-{arm}-{rep}"
                assert gate(tag)==expected
                report=json.loads(raw[tag+".json"])
                assert report["tracking_active"] and report["status"]==0 and report["stdout_bytes"]==len(expected) and not report["stderr_bytes"]
                assert all(report["workers"][k]==0 for k in ("stage_count","alloc_count","alloc_bytes","peak_thread_bytes"))
                for phase in ("construction","controller","execution"):
                    d=report[phase]
                    table.append([dataset,arm,rep,phase,*[d[k] for k in ("alloc_count","alloc_bytes","peak_bytes","live_bytes")]])
            for policy in ("off","cold","warm"):
                tag=f"cache-{dataset}-{arm}-{policy}"
                assert gate(tag)==expected
                receipt=json.loads(raw[tag+".receipt"])
                assert receipt["version"]==1
                entry=receipt["entry"]
                assert entry=={"lookup":{"off":"disabled","cold":"miss","warm":"hit"}[policy],"store":"stored" if policy=="cold" else "none","proof":"none"}
                counts={k:v["count"] for k,v in receipt["phases"].items()}
                assert counts=={"decode":int(policy=="warm"),"structure":int(policy=="warm"),"proof":0,"full":int(policy=="warm")}
                cache_table.append([dataset,arm,policy,entry["lookup"],entry["store"],entry["proof"],counts["decode"],counts["structure"],counts["full"]])
            a=f"cache-{dataset}-{arm}-"
            assert not raw[a+"off.cache-sha256"]
            assert raw[a+"cold.cache-sha256"]==raw[a+"warm.cache-sha256"]
            assert raw[a+"cold.cache-sizes"]==raw[a+"warm.cache-sizes"]
            assert len(raw[a+"warm.cache-sha256"].splitlines())==2
    tag="warm-alloc-regression-baseline-1"
    assert gate(tag)==prev["gate-regression-baseline-compact-default.stdout"]
    assert tag+".receipt" not in raw and tag+".receipt-absence" in raw
    assert raw[tag+".cache-sha256"]==raw["cache-regression-baseline-warm.cache-sha256"]
    warm=json.loads(raw[tag+".json"])
    assert warm["tracking_active"] and warm["status"]==0
    assert not any(n.startswith("warm-alloc-") and not n.startswith(tag) for n in raw)
    print("9 original rejected checks; 9 corrected checks; 24 exact semantic gates; 12 cold allocation reports; 18 ordinary Full cache receipts; one unqualified warm allocation probe")
    return table, cache_table
if __name__=="__main__":
    rows,cache=analyze()
    with (HERE/"allocations.tsv").open("w") as f:
        out=csv.writer(f,delimiter="\t",lineterminator="\n")
        out.writerow(["dataset","arm","repeat","phase","alloc_count","alloc_bytes","peak_bytes","live_bytes"])
        out.writerows(rows)
    with (HERE/"cache.tsv").open("w") as f:
        out=csv.writer(f,delimiter="\t",lineterminator="\n")
        out.writerow(["dataset","arm","policy","lookup","store","proof","decode","structure","full"])
        out.writerows(cache)
