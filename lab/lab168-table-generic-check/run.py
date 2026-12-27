from pathlib import Path
import hashlib,json,os,signal,stat,subprocess,sys,time
ROOT=Path(sys.argv[1]).resolve(); FROZEN=Path(sys.argv[2]).resolve(); TOOLS=Path(sys.argv[3]).resolve(); VALIDATOR=Path(sys.argv[4]).resolve()
PIN="35e375a971999a07faafd7267932d69277ee4d91"
BINS={"xsh":(31242600,"e17a08e99089e26265b62786b0e231a4e3dc6299fa4d9bc43861d135514386f2"),"xsht":(44684136,"f7e5e2d7546ccc355ecd0fe98b3bb37aa6e36b61a66b2667df9bf527b0e9f82a")}
THRESHOLD=1572864
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def mem():return int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))
assert digest(FROZEN/"manifest.json")=="87b488c203022f4156749c6e16b14a448d2351e419891cc5508d45faf52351b1"
manifest=json.loads((FROZEN/"manifest.json").read_text())
oracle=(FROZEN/"expected.stdout").read_bytes()
assert len(oracle)==10608 and sha(oracle)=="2a0d4ca570de712919f329269a07d56bdb6af620ec118aa9fd98ef96b6be6f9f"
assert digest(FROZEN/"entry.xsh")==manifest["entry_sha256"]
for k,v in manifest["variants"].items():
 p=FROZEN/(k+".xsh");assert digest(p)==v["sha256"] and p.stat().st_size==v["bytes"]
for k,(size,h) in BINS.items():
 p=TOOLS/k;assert p.is_file() and not p.is_symlink() and p.stat().st_size==size and digest(p)==h and stat.S_IMODE(p.stat().st_mode)==0o500
assert hashlib.sha1(b"blob "+str(VALIDATOR.stat().st_size).encode()+b"\0"+VALIDATOR.read_bytes()).hexdigest()=="1ec11cb9fa0db971a09032072019562d7dbfca4f"
ROOT.mkdir(mode=0o700,exist_ok=False);raw=ROOT/"raw";raw.mkdir();rows=[];deadline=time.monotonic()+400
def save():(ROOT/"rows.json").write_text(json.dumps(rows,indent=2)+"\n")
def run(tag,variant,kind):
 d=ROOT/"source"/tag;(d/"src/cli").mkdir(parents=True,mode=0o700)
 (d/"entry.xsh").write_bytes((FROZEN/"entry.xsh").read_bytes());(d/"src/cli/table.xsh").write_bytes((FROZEN/(variant+".xsh")).read_bytes())
 def bodycheck():
  assert sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file())==["entry.xsh","src/cli/table.xsh"]
  assert not any(p.is_symlink() for p in d.rglob("*"))
  assert digest(d/"entry.xsh")==manifest["entry_sha256"] and digest(d/"src/cli/table.xsh")==manifest["variants"][variant]["sha256"]
 bodycheck()
 temp=ROOT/"private"/tag
 for n in ["home","tmp","cache","config","data"]:(temp/n).mkdir(parents=True,mode=0o700)
 env={"PATH":os.environ["PATH"],"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","HOME":str(temp/"home"),"TMPDIR":str(temp/"tmp"),"XDG_CACHE_HOME":str(temp/"cache"),"XDG_CONFIG_HOME":str(temp/"config"),"XDG_DATA_HOME":str(temp/"data"),"XSH_MODULE_PATH":".","XSH_PREPARED_CACHE":"off"}
 cmd=[str(TOOLS/"xsh")]
 report=raw/(tag+".stats.json")
 if kind=="stats":cmd=[str(TOOLS/"xsht"),"runtime-stats","--json",str(report)]
 if kind=="frontend":cmd=[str(TOOLS/"xsht"),"frontend-stats","--json"]
 cmd+=["entry.xsh"]
 begin=mem();minimum=begin;out=raw/(tag+".out");err=raw/(tag+".err");limit=min(deadline,time.monotonic()+45);abort=None
 if begin<THRESHOLD or time.monotonic()>=deadline:
  (raw/(tag+".guard.json")).write_text(json.dumps({"start_kib":begin,"abort":"preflight memory/deadline"})+"\n");raise RuntimeError((tag,"preflight"))
 with out.open("xb") as fo,err.open("xb") as fe:
  proc=subprocess.Popen(["nice","-n","10",*cmd],cwd=d,env=env,stdout=fo,stderr=fe,start_new_session=True)
  while proc.poll() is None:
   available=mem();minimum=min(minimum,available)
   if available<THRESHOLD or time.monotonic()>=limit:
    abort="memory" if available<THRESHOLD else "deadline"
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    proc.wait();break
   time.sleep(.05)
  rc=proc.wait()
 end=mem();minimum=min(minimum,end)
 if end<THRESHOLD and abort is None:abort="end-memory"
 guard={"start_kib":begin,"minimum_kib":minimum,"end_kib":end,"threshold_kib":THRESHOLD,"abort":abort}
 (raw/(tag+".guard.json")).write_text(json.dumps(guard,indent=2)+"\n")
 row={"tag":tag,"variant":variant,"kind":kind,"argv":cmd,"rc":rc,"stdout_bytes":out.stat().st_size,"stdout_sha256":digest(out),"stderr_bytes":err.stat().st_size,"stderr_sha256":digest(err),"guard":guard}
 rows.append(row);save()
 print(tag,rc,row["stdout_bytes"],row["stderr_bytes"],minimum,abort,flush=True)
 assert abort is None and rc==0 and not err.stat().st_size,(tag,rc,abort)
 bodycheck()
 if kind!="frontend":assert out.read_bytes()==oracle,(tag,"output mismatch")
 if kind=="stats":
  chk=subprocess.run(["jq","-e","-f",str(VALIDATOR),str(report)],capture_output=True,timeout=10)
  (raw/(tag+".validator.out")).write_bytes(chk.stdout);(raw/(tag+".validator.err")).write_bytes(chk.stderr);(raw/(tag+".validator.status")).write_text(str(chk.returncode)+"\n")
  assert chk.returncode==0 and chk.stdout==b"true\n" and not chk.stderr,(tag,chk.stdout,chk.stderr)
  row["report_sha256"]=digest(report);row["validator"]=True
 if kind=="frontend":
  doc=json.loads(out.read_text());assert doc["tracking_active"] is True and len(doc["files"])==1
  f=doc["files"][0];assert f["path"]=="entry.xsh" and f["source_bytes"]==(FROZEN/"entry.xsh").stat().st_size and f["diagnostics"]==0
  keys=("scheme_instantiations","successful_generic_call_resolutions","instantiation_type_visits","generated_constraints","output_type_nodes","evidence_nodes")
  metrics={k:f["inference_work"][k] for k in keys};metrics["function_body_check_entries"]=f["function_body_check_entries"]
  assert all(type(v) is int and 0<=v<2**53 for v in metrics.values())
  row["logical_diagnostic_counters"]=metrics
 save()
run("original-plain","original","plain")
for variant,arm in [("mono32","A"),("generic32","A"),("mono256","A"),("generic256","A"),("generic256","B"),("mono256","B"),("generic32","B"),("mono32","B")]:run(f"{variant}-{arm}",variant,"stats")
for variant in ("mono32","generic32","mono256","generic256"):run(variant+"-frontend",variant,"frontend")
assert len(rows)==13
(ROOT/"done").write_text("all13 exact gates passed\n")
print("DONE",flush=True)
