"""Static projection of already independently qualified LAB76 oracle, not a new model."""
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
HERE=Path(__file__).parent
OLD=HERE.parent/"lab76-event-invalidation"
# Primary 35 trace overlapping settled states; collapse actual manual failure
# and recovery to visible retention only. 109 additional actual prepared-host
# gate for larger flow, not mandatory on first qualified small parity.
SELECTED={
 "regression":[1,2,4,6,7,8,10,11,12,13,14,15,17,21,25,27,28,29,31,33],
 "large":[1,2,3,5,7,9,11,13,15,17,19,21,23,25,27,29,31,33,35,36,37,38,40,42,44,46,48,50,51,53,54,55,56,58,60,62,64,65,66,68,70,75,78,83,85,86,87,88,89,90,92,94,96,98,100,102,104,106,107,108]
}
class Fragment(HTMLParser):
    def __init__(self,markup):
        super().__init__(convert_charrefs=True)
        self.attrs={}
        self.spans={}
        self.current=None
        self.text=[]
        self.feed(markup)
    def handle_starttag(self,tag,attrs):
        if tag=="article":self.attrs=dict(attrs)
        elif tag=="span":
            self.current=dict(attrs).get("class")
            if self.current:self.spans[self.current]=""
    def handle_endtag(self,tag):
        if tag=="span":self.current=None
    def handle_data(self,data):
        self.text.append(data)
        if self.current:self.spans[self.current]+=data

def project(row):
    table=[];away=[];summary=None;notice=False
    for node in row["nodes"]:
        key=node["key"]
        p=Fragment(node["html"])
        if key=="summary":
            summary="".join(p.text);continue
        if key=="notice":
            notice=True;continue
        if key=="pending":continue
        assert p.attrs["data-key"]==key
        entry=dict(key=key,host=p.attrs["data-host"],region=p.attrs["data-region"],
                   name=p.spans["name"],status=p.spans["status"],
                   cpu=None if p.spans["cpu"]=="-" else int(p.spans["cpu"]),
                   guests=int(p.attrs["data-guests"]),expanded=p.attrs["data-open"]=="true")
        (away if key.startswith("away/") else table).append(entry)
    return dict(table=table,away=away,summary=summary,notice=notice)

def extract():
    out={}
    for label,selected in SELECTED.items():
        ip=OLD/f"{label}-input.json";op=OLD/f"{label}-oracle.json"
        inp=json.loads(ip.read_text())["events"];oracle=json.loads(op.read_text())
        rows=[]
        for i in selected:
            e=inp[i];r=oracle[i]
            assert i==r["event"] and r["status"]=="accepted"
            rows.append(dict(event=i,kind=e["kind"],text=e["text"],n=e["n"],
                             expected=project(r)))
        out[label]=dict(input_sha256=hashlib.sha256(ip.read_bytes()).hexdigest(),
                        oracle_sha256=hashlib.sha256(op.read_bytes()).hexdigest(),
                        checkpoints=rows)
    return out
if __name__=="__main__":
    (HERE/"checkpoints.json").write_text(json.dumps(extract(),ensure_ascii=False,separators=(",",":"))+"\n")
