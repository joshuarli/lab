#!/usr/bin/env python3
"""LAB205 exact reference checks; no Lab compiler or fleet programs execute."""
import base64, hashlib, json, pathlib, os, subprocess, resource, sys
root=pathlib.Path(sys.argv[1]).resolve()
binroot=pathlib.Path(sys.argv[2]).resolve()
out=pathlib.Path(sys.argv[3]).resolve()
out.mkdir(mode=0o700,parents=False,exist_ok=False)
home=out/"home";home.mkdir(mode=0o700)
sha=lambda b:hashlib.sha256(b).hexdigest()
def check(p,h): assert sha(p.read_bytes())==h,(str(p.name),sha(p.read_bytes()))
check(binroot/"xsh","67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d")
check(binroot/"xsht","07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9")
meta=json.loads((root/"metadata.json").read_text())
for path,value in meta["files"].items(): check(root/path,value["sha256"])
rows=json.loads((root/"fixtures.json").read_text())
assert len(rows)==339
records=[]
def limits():
    resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
    resource.setrlimit(resource.RLIMIT_FSIZE,(4*1024**2,4*1024**2))
def available():
    with open("/proc/meminfo") as f:
        return int(next(s.split()[1] for s in f if s.startswith("MemAvailable:")))
def child(program,args,route,label):
    if available()<1536*1024: raise RuntimeError("resource hold: insufficient available memory")
    env={"PATH":"/usr/bin:/bin","HOME":str(home),"XDG_CACHE_HOME":str(home),"LC_ALL":"C.UTF-8","XSH_PREPARED_CACHE":"off"}
    if route=="forced": env["XSH_INTERNAL_TEST_FORCE_FRAMES"]="1"
    proc=subprocess.run([str(binroot/program)]+args,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,preexec_fn=limits)
    r={"label":label,"program":program,"args":args,"route":route,"status":proc.returncode,"stdout_b64":base64.b64encode(proc.stdout).decode(),"stderr_b64":base64.b64encode(proc.stderr).decode(),"stdout_sha256":sha(proc.stdout),"stderr_sha256":sha(proc.stderr)}
    records.append(r)
    (out/"receipts.json").write_text(json.dumps(records,indent=2)+"\n")
    return proc
for i in range(7):
    fn=f"batch-{i:02}.xsh"
    expect=[{k:x[k] for k in ("id","clean","marked")} for x in rows[i*50:(i+1)*50]]
    exact=[]
    for route in ("normal","forced"):
        chk=child("xsht",["check",fn],route,fn)
        assert chk.returncode==0,(fn,route,"checker refusal")
        p=child("xsh",[fn],route,fn)
        assert p.returncode==0 and p.stderr==b"", (fn,route,"runtime")
        values=[json.loads(l) for l in p.stdout.splitlines()]
        assert len(values)==len(expect),(fn,route,len(values))
        assert all(type(a) is dict and set(a)=={"id","clean","marked"} and all(type(v) is str for v in a.values()) for a in values)
        assert values==expect,(fn,route,"oracle mismatch",next((j for j,(a,b) in enumerate(zip(values,expect)) if a!=b),None))
        exact.append(p.stdout)
    assert exact[0]==exact[1],(fn,"normal/forced raw difference")
for fn in ("check-only-wrong-argument.xsh","check-only-wrong-field.xsh","check-only-wrong-result.xsh"):
    for route in ("normal","forced"):
        p=child("xsht",["check",fn],route,fn)
        assert p.returncode==2,(fn,route,"unexpected checker status")
        # xsht diagnostic display is not a fixed wire; require nonempty diagnostic
        assert p.stdout or p.stderr, (fn,route,"missing diagnostic")
print(json.dumps({"status":"PASS","rows":len(rows),"reference_values":2*len(rows),"children":len(records),"checker_refusals":6}))

