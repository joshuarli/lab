"""Read extracted bounded control evidence; never execute scanner/compiler."""
from pathlib import Path
import hashlib,json,sys
p=Path(sys.argv[1]).resolve()
def read(n): return (p/n).read_bytes()
def sha(b): return hashlib.sha256(b).hexdigest()
def obj(n): return json.loads(read(n))
def manifest(n):
 return [(h,f) for h,f in (line.split("  ",1) for line in read(n).decode().splitlines())]
def check(n, h): assert sha(read(n))==h,n
mapping={x["path"]:x for x in obj("NORMALIZATION.json")}
omitted={x["path"]:x for x in obj("OMITTED-METADATA.json")}
assert len(mapping)==21 and len(omitted)==8
for n,x in mapping.items():
 check(n,x["normalized_sha256"]);assert len(read(n))==x["normalized_bytes"]
 assert all(read(n).count(k.encode())==v for k,v in x["replacements"].items()),n
def original_hash(n):
 if n in mapping: return mapping[n]["original_sha256"]
 if n in omitted: return omitted[n]["sha256"]
 return sha(read(n))
for path,h in [
 ("original/RAW-RECEIPTS.sha256","5eff93cca56f11d90b264b98f73c0f661412692ea0ef51a67f0966f792f75c5d"),
 ("amended/RAW-RECEIPTS.sha256","805f887a7673e0f8295c62c89ec329fdbf6bcc76479dae432d954d4209ad5169"),
 ("derivative/DERIVATIVE-CANDIDATE.sha256","3a62be34c5a5e9486e2cc3ebd4e83f268aebf9cbec651b06453e94a5cfa1f0f0"),
 ("derivative/DERIVATIVE-INPUTS.sha256","3401c8d65f68103a89860f48820bdc1e40e8b3ac46e683d2e3e9f101d843bc9c"),
 ("amended/amendment1/CANDIDATE.sha256","2168f52e416827b436822ec8edee39747162ee47a6966074d10814eae2816959"),
 ("amended/amendment1/PROSPECTIVE.sha256","be8322cbf7d04f76b79bcc5c7cb68132ed68008dda9adce1fc40997ab4a0984d")]:check(path,h)
for folder,filename in [("common","SOURCE.sha256"),("common","PREREG-INPUTS.sha256"),("common","CONTROLS.sha256"),("common","ERRATUM.sha256"),("original","CANDIDATE.sha256"),("derivative","DERIVATIVE-INPUTS.sha256"),("derivative","DERIVATIVE-CANDIDATE.sha256"),("amended","amendment1/PROSPECTIVE.sha256"),("amended","amendment1/CANDIDATE.sha256")]:
 for h,f in manifest(folder+"/"+filename):check(folder+"/"+f,h)
files=obj("common/SOURCE-IDENTITY.json")["files"]
assert len(files)==25
for x in files:
 data=read("common/"+x["local"]);assert len(data)==x["bytes"]
 assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==x["git"]
for folder,count in [("original",5),("amended",56)]:
 entries=manifest(folder+"/RAW-RECEIPTS.sha256")
 assert len(entries)==count and len(set(f for h,f in entries))==count
 for h,f in entries:assert original_hash(folder+"/"+f)==h,(folder,f)
assert read("original/controller.exit").strip()==b"1" and read("amended/controller.exit").strip()==b"0"
assert b"Runtime impl not unique" in read("original/evidence/screen.stderr")
def rows(folder):
 lines=read(folder+"/evidence/screen.stdout").decode().splitlines()
 return [json.loads(x) for x in lines if x.startswith("{")]
old=rows("original"); new=rows("amended")
assert len(old)==13 and all(x["kind"]=="control" and x["pass"] is True for x in old)
assert len(new)==43
controls=obj("common/controls/expected.json")
excerpts=obj("common/controls/GENERATED-EXPECTATIONS.json")
expected={x["name"]:x for x in controls}
expected.update({k:v for k,v in excerpts.items() if k!="scope"})
header={x["name"]:x["expected"] for x in obj("derivative/HEADER-CONTROLS.json")+obj("amended/amendment1/HEADER-CONTROLS-ADD.json")}
actual_controls={x["name"]:x for x in new if x["kind"]=="control"}
actual_header={x["name"]:x for x in new if x["kind"]=="header-control"}
assert len(actual_controls)==19 and actual_controls.keys()==expected.keys()
assert len(actual_header)==18 and actual_header.keys()==header.keys()
for name,w in expected.items():
 x=actual_controls[name]
 assert x["pass"] is True and x["actual"]["screen"]==w["screen"] and x["actual"]["pairs"]==w["pairs"]
for name,w in header.items():
 x=actual_header[name];assert x["pass"] is True and x["actual"]==w
corpora={x["epoch"]:x for x in new if x["kind"]=="corpus"}
want=[("before",52,77,547),("after",52,80,549),("master",53,86,558),("pr1754",55,87,558),("pr1755",54,87,560),("pr1756",54,87,560)]
assert len(corpora)==6
for n,s,h,l in want:
 x=corpora[n];a=x["actual"]
 assert (x["signatures"],x["known_helpers"],a["screen"],a["pairs"],a["candidates"])==(s,h,"hold",[],[])
 assert len(a["holds"])==1 and (a["holds"][0]["outer"],a["holds"][0]["reason"],a["holds"][0]["line"])==("word_sar","unsupported-nested-scope",l)
assert read("amended/evidence/rustc-version.stdout").strip()==b"rustc 1.102.0-nightly (5b7b37aef 2026-11-08)"
summary={x["name"]:x for x in obj("amended/evidence/compile-summary.json")}
assert len(summary)==13
for x in controls:
 n=x["name"]; result=summary[n];w=x["rust"]
 if w=="ok": assert result["status"]==0 and result["codes"]==[] and result["metadata_sha256"]==omitted["amended/emitted/"+n+".rmeta"]["sha256"]
 else:
  assert result["status"]!=0 and result["codes"]==[w]*(2 if n=="multiple-hazards" else 1)
  assert "amended/emitted/"+n+".rmeta" not in omitted
  diag=[json.loads(x) for x in read("amended/evidence/"+n+".stderr").splitlines()]
  assert [x["code"]["code"] for x in diag if x.get("level")=="error" and x.get("code")]==result["codes"]
for folder,n,status,limit,timeout in [("original","screen",1,128*1024**2,10),("amended","screen",0,128*1024**2,10),("amended","rustc-version",0,1536*1024**2,30)]+[("amended",n,x["status"],1536*1024**2,30) for n,x in summary.items()]:
 prefix=folder+"/evidence/"+n
 x=obj(prefix+".receipt.json")
 assert (x["status"],x["limit_bytes"],x["timeout_s"])==(status,limit,timeout)
 assert x["stdout_sha256"]==original_hash(prefix+".stdout") and x["stderr_sha256"]==original_hash(prefix+".stderr")
 assert x["env"]=={"PATH":"/usr/bin:/bin","LC_ALL":"C","PYTHONDONTWRITEBYTECODE":"1"}
print("PASS metadata-only readback: original held; 37 amended controls; 13 pinned Rust metadata receipts; six corpus holds. No rerun.")
