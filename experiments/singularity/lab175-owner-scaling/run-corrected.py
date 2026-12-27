from pathlib import Path
import hashlib,json,os,signal,stat,subprocess,sys,time
ROOT,FROZEN,PREFLIGHT,VALIDATOR=map(lambda v:Path(v).resolve(),sys.argv[1:])
TOOLS=PREFLIGHT/"x86_64"
BINS={"xsh":(31242600,"e17a08e99089e26265b62786b0e231a4e3dc6299fa4d9bc43861d135514386f2"),"xsht":(44684136,"f7e5e2d7546ccc355ecd0fe98b3bb37aa6e36b61a66b2667df9bf527b0e9f82a")}
THRESHOLD=1572864
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def mem():return int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))
def exact(v):return type(v) is int and 0<=v<2**53
assert digest(FROZEN/"manifest.json")=="da608048d0e23e295bc971df12ef4aa08e208de063d37913e22720b077339667"
assert digest(PREFLIGHT/"SHA256SUMS.linux.pre")=="f6dc636c33a164d01df40a0cc3b1ece86e2830a929ca8de8d7656ba160b93471"
assert hashlib.sha1(b"blob "+str(VALIDATOR.stat().st_size).encode()+b"\0"+VALIDATOR.read_bytes()).hexdigest()=="1ec11cb9fa0db971a09032072019562d7dbfca4f"
manifest=json.loads((FROZEN/"manifest.json").read_text())
def bodycheck(d,spec):
    assert sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file())==sorted(spec)
    assert not any(p.is_symlink() for p in d.rglob("*"))
    for name,info in spec.items():
        p=d/name;assert p.stat().st_size==info["bytes"] and digest(p)==info["sha256"],p
for name,variant in manifest["variants"].items():bodycheck(FROZEN/name,variant["files"])
for k,(size,h) in BINS.items():
    p=TOOLS/k;assert p.is_file() and not p.is_symlink() and p.stat().st_size==size and digest(p)==h and stat.S_IMODE(p.stat().st_mode)==0o500
ROOT.mkdir(mode=0o700,exist_ok=False);raw=ROOT/"raw";raw.mkdir();rows=[];deadline=time.monotonic()+400
def save():(ROOT/"rows.json").write_text(json.dumps(rows,indent=2)+"\n")
def run(tag,variant,kind):
    spec=manifest["variants"][variant]
    d=ROOT/"source"/tag;d.mkdir(parents=True,mode=0o700)
    for name in spec["files"]:
        p=d/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((FROZEN/variant/name).read_bytes())
    bodycheck(d,spec["files"])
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
    bodycheck(d,spec["files"])
    if kind!="frontend":
        expected=spec["expected_stdout"].encode()
        assert sha(expected)==spec["expected_stdout_sha256"] and len(expected)==spec["expected_stdout_bytes"]
        assert out.read_bytes()==expected,(tag,"output mismatch")
    if kind=="stats":
        chk=subprocess.run(["jq","-e","-f",str(VALIDATOR),str(report)],capture_output=True,timeout=10)
        (raw/(tag+".validator.out")).write_bytes(chk.stdout);(raw/(tag+".validator.err")).write_bytes(chk.stderr);(raw/(tag+".validator.status")).write_text(str(chk.returncode)+"\n")
        assert chk.returncode==0 and chk.stdout==b"true\n" and not chk.stderr,(tag,chk.stdout,chk.stderr)
        doc=json.loads(report.read_text());assert doc["stdout_bytes"]==spec["expected_stdout_bytes"] and doc["stderr_bytes"]==0
        worker=doc["workers"];assert all(worker[k]==0 for k in ("stage_count","alloc_count","alloc_bytes","peak_thread_bytes"))
        assert all(x["alloc_count"]==x["alloc_bytes"]==0 for x in worker["attributions"])
        row["report_sha256"]=digest(report);row["validator"]=True
    if kind=="frontend":
        doc=json.loads(out.read_text());assert doc["tracking_active"] is True and len(doc["files"])==1
        f=doc["files"][0];assert f["path"]=="entry.xsh" and f["source_bytes"]==spec["files"]["entry.xsh"]["bytes"] and f["diagnostics"]==0
        keys=("ast_stmt_count","ast_expr_count","ast_type_count","ast_pattern_count","cst_node_count","token_count","source_bytes","lowered_function_count","lowered_constructed_functions","function_body_check_entries")
        metrics={k:f[k] for k in keys};assert all(exact(v) for v in metrics.values())
        inference=f["inference_work"];assert inference and all(exact(v) for v in inference.values())
        row["logical_diagnostic_counters"]={**metrics,"inference_work":inference}
    save()
for variant in manifest["order_A"]:run(variant+"-plain",variant,"plain")
for arm in ("A","B"):
    for variant in manifest["order_"+arm]:run(variant+"-"+arm,variant,"stats")
for variant in manifest["order_A"]:run(variant+"-frontend",variant,"frontend")
assert len(rows)==40
(ROOT/"done").write_text("40 exact gates passed (10 plain,20 stats,10 diagnostic frontend)\n")
print("DONE",flush=True)
