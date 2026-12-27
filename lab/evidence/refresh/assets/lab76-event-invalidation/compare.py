"""Independent comparison of archived matched actual result streams."""
import csv
import gzip
import json
from pathlib import Path
HERE = Path(__file__).parent
R = HERE/"receipts"
def trace(name):
    with gzip.open(R/f"{name}.stdout.gz","rt") as f:
        return [json.loads(s) for s in f]
def counted(c):
    return sum(c.get(k,0) for k in (
      "index_items","key_items","view_items","snapshot_reads","old_id_reads",
      "index_writes","signal_reads","stage_items","row_items",
      "root_membership_items","root_probes"))
def run():
    out=[]
    for name in ("regression","large"):
        data=json.loads((HERE/f"{name}-input.json").read_text())["events"]
        streams=[trace(f"{name}-{impl}-normal") for impl in ("baseline","candidate","root-scoped")]
        assert len(data)==len(streams[0])==len(streams[1])==len(streams[2])
        for e,*rows in zip(data,*streams):
            for field in ("event","status","effects","nodes","patches","full_equal"):
                assert all(row[field]==rows[0][field] for row in rows)
            for impl,row in zip(("baseline","candidate","root-scoped"),rows):
                c=row["counters"]
                if impl!="baseline":
                    assert c["key_items"]==0
                    if e["kind"]!="complete" or row["status"]!="accepted":
                        assert c["snapshot_reads"]==c["old_id_reads"]==c["index_writes"]==0
                out.append([name,row["event"],e["kind"],row["status"],impl,counted(c),json.dumps(c,sort_keys=True)])
        if name=="large":
            a,b,c=streams
            for i in (5,9,11,13,17,19,21,25,27,29,33,35):
                assert b[i]["counters"]["row_items"]==c[i]["counters"]["row_items"]==1
                assert b[i]["counters"]["serialized"]==c[i]["counters"]["serialized"]==0
            for i in range(92,107,2):
                assert b[i]["counters"]["sort"]==b[i]["counters"]["page"]==1
                assert c[i]["counters"]["sort"]==c[i]["counters"]["page"]==0
            assert any(p["kind"]=="remove" and p["key"]=="root/h002" for p in c[68]["patches"])
            assert any(p["kind"]=="insert" and p["key"]=="root/h002" for p in c[70]["patches"])
            for i in (73,74,77,79,80,81):
                assert not c[i]["patches"]
    print("matched semantic/patch traces, event-work invariants and deletion/reinsert controls verified")
    return out
if __name__=="__main__":
    rows=run()
    with (HERE/"per-event-work.tsv").open("w") as f:
        csv.writer(f,delimiter="\t",lineterminator="\n").writerows([["dataset","event","kind","status","arm","counted_items","counters"],*rows])
