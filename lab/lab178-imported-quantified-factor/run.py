from pathlib import Path
import hashlib,json,os,signal,stat,subprocess,sys,time
ROOT=Path(sys.argv[1]).resolve(); FROZEN=Path(sys.argv[2]).resolve(); TOOLS=Path(sys.argv[3]).resolve(); VALIDATOR=Path(sys.argv[4]).resolve()
BINS={"xsh":(31242600,"e17a08e99089e26265b62786b0e231a4e3dc6299fa4d9bc43861d135514386f2"),"xsht":(44684136,"f7e5e2d7546ccc355ecd0fe98b3bb37aa6e36b61a66b2667df9bf527b0e9f82a")}
THRESHOLD=1572864
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def mem():return int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))
assert digest(FROZEN/"manifest.json")=="32cda7d6d4006042b2d9376f555c0c53191920695f0ace05a9e81feeb5c78f30"
manifest=json.loads((FROZEN/"manifest.json").read_text())
for n,v in manifest.items():p=FROZEN/n;assert digest(p)==v["sha256"] and p.stat().st_size==v["bytes"]
for k,(size,h) in BINS.items():
 p=TOOLS/k;assert p.is_file() and not p.is_symlink() and p.stat().st_size==size and digest(p)==h and stat.S_IMODE(p.stat().st_mode)==0o500
assert hashlib.sha1(b"blob "+str(VALIDATOR.stat().st_size).encode()+b"\0"+VALIDATOR.read_bytes()).hexdigest()=="1ec11cb9fa0db971a09032072019562d7dbfca4f"
ROOT.mkdir(mode=0o700,exist_ok=False);raw=ROOT/"raw";raw.mkdir();rows=[];deadline=time.monotonic()+400
def save():(ROOT/"rows.json").write_text(json.dumps(rows,indent=2)+"\n")
def run(tag,mode,n,kind):
 d=ROOT/"source"/tag;d.mkdir(parents=True,mode=0o700)
 rootf=f"root{n}.xsh";modf=mode+".xsh"
 (d/"root.xsh").write_bytes((FROZEN/rootf).read_bytes());(d/"identity.xsh").write_bytes((FROZEN/modf).read_bytes())
 def bodycheck():
  assert {p.name for p in d.iterdir()}=={"root.xsh","identity.xsh"} and not any(p.is_symlink() for p in d.rglob("*"))
  assert digest(d/"root.xsh")==manifest[rootf]["sha256"] and digest(d/"identity.xsh")==manifest[modf]["sha256"]
 bodycheck();temp=ROOT/"private"/tag
 for j in ("home","tmp","cache","config","data"):(temp/j).mkdir(parents=True,mode=0o700)
 env={"PATH":os.environ["PATH"],"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","HOME":str(temp/"home"),"TMPDIR":str(temp/"tmp"),"XDG_CACHE_HOME":str(temp/"cache"),"XDG_CONFIG_HOME":str(temp/"config"),"XDG_DATA_HOME":str(temp/"data"),"XSH_MODULE_PATH":".","XSH_PREPARED_CACHE":"off"}
 report=raw/(tag+".stats.json")
 cmd=[str(TOOLS/"xsht"),"runtime-stats","--json",str(report),"root.xsh"] if kind=="stats" else [str(TOOLS/"xsht"),"frontend-stats","--json","root.xsh"]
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
 row={"tag":tag,"mode":mode,"n":n,"kind":kind,"argv":cmd,"rc":rc,"stdout_bytes":out.stat().st_size,"stdout_sha256":digest(out),"stderr_bytes":err.stat().st_size,"stderr_sha256":digest(err),"guard":guard}
 rows.append(row);save()
 print(tag,rc,row["stdout_bytes"],row["stderr_bytes"],minimum,abort,flush=True)
 assert abort is None and rc==0 and not err.stat().st_size,(tag,rc,abort)
 bodycheck()
 if kind=="stats":
  assert out.read_bytes()==(FROZEN/f"expected{n}.stdout").read_bytes(),(tag,"output mismatch")
  chk=subprocess.run(["jq","-e","-f",str(VALIDATOR),str(report)],capture_output=True,timeout=10)
  (raw/(tag+".validator.out")).write_bytes(chk.stdout);(raw/(tag+".validator.err")).write_bytes(chk.stderr);(raw/(tag+".validator.status")).write_text(str(chk.returncode)+"\n")
  assert chk.returncode==0 and chk.stdout==b"true\n" and not chk.stderr,(tag,chk.stdout,chk.stderr)
  row["report_sha256"]=digest(report);row["validator"]=True
 else:
  doc=json.loads(out.read_text());assert doc["tracking_active"] is True and len(doc["files"])==1
  f=doc["files"][0];assert f["path"]=="root.xsh" and f["source_bytes"]==manifest[rootf]["bytes"] and f["diagnostics"]==0
  keys=("scheme_instantiations","successful_generic_call_resolutions","fresh_variables","instantiation_type_visits","generated_constraints","output_type_nodes","evidence_nodes")
  metrics={k:f["inference_work"][k] for k in keys};metrics.update({k:f[k] for k in ("function_body_check_entries","ast_stmt_count","ast_expr_count","ast_type_count","semantic_type_count","lowered_function_count","lowered_constructed_functions")})
  assert all(type(v) is int and 0<=v<2**53 for v in metrics.values())
  row["logical_diagnostic_counters"]=metrics
 save();return row
cells={}
for mode,n in (("mono",32),("generic",32),("mono",256),("generic",256)):
 cells[mode,n]=run(mode+str(n)+"-frontend",mode,n,"frontend")["logical_diagnostic_counters"]
m,g,M,G=(cells["mono",32],cells["generic",32],cells["mono",256],cells["generic",256])
key="successful_generic_call_resolutions";scheme="scheme_instantiations"
checks={
 "mono_quantified_zero":m[key]==M[key]==0,
 "generic_quantified_positive_rising":0<g[key]<G[key],
 "generic_vs_mono_quantified":g[key]>m[key] and G[key]>M[key],
 "generic_scheme_positive_rising":0<g[scheme]<G[scheme],
 "body_entries_constant":len({c["function_body_check_entries"] for c in cells.values()})==1,
 "constructed_functions_constant":len({c["lowered_constructed_functions"] for c in cells.values()})==1,
 "root_ast_counts_matched":all(cells["mono",n][k]==cells["generic",n][k] for n in (32,256) for k in ("ast_stmt_count","ast_expr_count"))
}
(ROOT/"admission.json").write_text(json.dumps({"checks":checks,"admitted":all(checks.values()),"cells":{f"{mode}{n}":c for (mode,n),c in cells.items()}},indent=2)+"\n")
print("TREATMENT",checks,flush=True)
assert all(checks.values()),"frontend treatment not admitted; no phase runs"
for mode,n,arm in [("mono",32,"A"),("generic",32,"A"),("mono",256,"A"),("generic",256,"A"),("generic",256,"B"),("mono",256,"B"),("generic",32,"B"),("mono",32,"B")]:
 run(f"{mode}{n}-{arm}",mode,n,"stats")
assert len(rows)==12
(ROOT/"done").write_text("all12 exact admitted factor processes completed\n")
print("DONE",flush=True)
