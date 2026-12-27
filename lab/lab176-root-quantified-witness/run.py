from pathlib import Path
import json,os,signal,subprocess,sys,time,hashlib,stat
P=Path(sys.argv[1]).resolve();W=Path(sys.argv[2]).resolve();B=Path(sys.argv[3]).resolve();M=1572864
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(W/"manifest.json")=="06c3cfbcf93607e38d489d00b7781310bf4d124c8c3530ce701fe28f921d9674"
manifest=json.loads((W/"manifest.json").read_text())
for n,x in manifest.items():assert sha(W/n)==x["sha256"] and (W/n).stat().st_size==x["bytes"]
for n,x,h in (("xsh",31242600,"e17a08e99089e26265b62786b0e231a4e3dc6299fa4d9bc43861d135514386f2"),("xsht",44684136,"f7e5e2d7546ccc355ecd0fe98b3bb37aa6e36b61a66b2667df9bf527b0e9f82a")):
 assert (B/n).stat().st_size==x and sha(B/n)==h and stat.S_IMODE((B/n).stat().st_mode)==0o500
def mem():return int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))
P.mkdir(mode=0o700,exist_ok=False);(P/"raw").mkdir();deadline=time.monotonic()+180;rows=[]
def run(n,mode):
 tag=n+"-"+mode;d=P/"source"/tag;d.mkdir(parents=True,mode=0o700)
 (d/"identity.xsh").write_bytes((W/"identity.xsh").read_bytes());(d/"root.xsh").write_bytes((W/(n+".xsh")).read_bytes())
 def sourcecheck():
  assert {x.name for x in d.iterdir()}=={"root.xsh","identity.xsh"} and not any(x.is_symlink() for x in d.iterdir())
  assert sha(d/"identity.xsh")==manifest["identity.xsh"]["sha256"] and sha(d/"root.xsh")==manifest[n+".xsh"]["sha256"]
 sourcecheck();pr=P/"private"/tag
 for j in ("home","tmp","cache","config","data"):(pr/j).mkdir(parents=True,mode=0o700)
 env={"PATH":os.environ["PATH"],"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","HOME":str(pr/"home"),"TMPDIR":str(pr/"tmp"),"XDG_CACHE_HOME":str(pr/"cache"),"XDG_CONFIG_HOME":str(pr/"config"),"XDG_DATA_HOME":str(pr/"data"),"XSH_MODULE_PATH":".","XSH_PREPARED_CACHE":"off"}
 cmd=[str(B/"xsh"),"root.xsh"] if mode=="plain" else [str(B/"xsht"),"frontend-stats","--json","root.xsh"]
 out=P/"raw"/(tag+".out");err=P/"raw"/(tag+".err");guard=P/"raw"/(tag+".guard.json")
 start=mem();mn=start;limit=min(deadline,time.monotonic()+45);abort=None
 if start<M or time.monotonic()>=deadline:
  guard.write_text(json.dumps({"start_kib":start,"abort":"preflight"})+"\n");raise RuntimeError("preflight")
 with out.open("xb") as fo,err.open("xb") as fe:
  proc=subprocess.Popen(["nice","-n","10",*cmd],cwd=d,env=env,stdout=fo,stderr=fe,start_new_session=True)
  while proc.poll() is None:
   available=mem();mn=min(mn,available)
   if available<M or time.monotonic()>limit:
    abort="memory" if available<M else "timeout"
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    proc.wait();break
   time.sleep(.05)
  rc=proc.wait()
 end=mem();mn=min(mn,end)
 if end<M and abort is None:abort="end-memory"
 info={"start_kib":start,"minimum_kib":mn,"end_kib":end,"threshold_kib":M,"abort":abort}
 guard.write_text(json.dumps(info,indent=2)+"\n");r={"tag":tag,"rc":rc,"cmd":cmd,"stdout_sha256":sha(out),"stdout_bytes":out.stat().st_size,"stderr_sha256":sha(err),"stderr_bytes":err.stat().st_size,"guard":info}
 rows.append(r);(P/"rows.json").write_text(json.dumps(rows,indent=2)+"\n")
 print(tag,rc,r["stdout_bytes"],r["stderr_bytes"],mn,abort,flush=True)
 assert not abort and rc==0 and not r["stderr_bytes"],(tag,rc,abort)
 sourcecheck()
 if mode=="plain":assert out.read_bytes()==(W/(n+".stdout")).read_bytes()
 else:
  doc=json.loads(out.read_text());assert doc["tracking_active"] is True and len(doc["files"])==1
  f=doc["files"][0];assert f["path"]=="root.xsh" and f["source_bytes"]==manifest[n+".xsh"]["bytes"] and f["diagnostics"]==0
  keys=("scheme_instantiations","successful_generic_call_resolutions","fresh_variables","instantiation_type_visits","generated_constraints","output_type_nodes","evidence_nodes")
  metrics={k:f["inference_work"][k] for k in keys};metrics["function_body_check_entries"]=f["function_body_check_entries"]
  assert all(type(v) is int and 0<=v<2**53 for v in metrics.values())
  r["logical_counters"]=metrics
  (P/"rows.json").write_text(json.dumps(rows,indent=2)+"\n")
for mode in ("plain","frontend"):
 for n in ("one","eight"):run(n,mode)
assert len(rows)==4
(P/"done").write_text("4 exact witness processes passed correctness/counter format\n")
print("DONE",flush=True)
