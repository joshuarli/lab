#!/usr/bin/env python3
import base64, hashlib, json, pathlib, resource, subprocess, sys
root=pathlib.Path(sys.argv[1]).resolve()
binpath=pathlib.Path(sys.argv[2]).resolve()
out=pathlib.Path(sys.argv[3]).resolve()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(binpath.read_bytes())=="07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9"
assert not out.exists()
out.mkdir(mode=0o700)
home=out/"home"; home.mkdir(mode=0o700)
def limits():
 resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
 resource.setrlimit(resource.RLIMIT_FSIZE,(4*1024**2,4*1024**2))
file="check-only-field-supplement.xsh"
rows=[]
for route in ("normal","forced"):
 with open("/proc/meminfo") as f:
  assert int(next(s.split()[1] for s in f if s.startswith("MemAvailable:")))>=1536*1024
 env={"PATH":"/usr/bin:/bin","HOME":str(home),"XDG_CACHE_HOME":str(home),"LC_ALL":"C.UTF-8","XSH_PREPARED_CACHE":"off"}
 if route=="forced":env["XSH_INTERNAL_TEST_FORCE_FRAMES"]="1"
 p=subprocess.run([str(binpath),"check",file],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,preexec_fn=limits)
 rows.append({"label":file,"program":"xsht","args":["check",file],"route":route,"status":p.returncode,"source_sha256":sha((root/file).read_bytes()),"stdout_b64":base64.b64encode(p.stdout).decode(),"stderr_b64":base64.b64encode(p.stderr).decode(),"stdout_sha256":sha(p.stdout),"stderr_sha256":sha(p.stderr)})
 (out/"receipts.json").write_text(json.dumps(rows,indent=2)+"\n")
 assert p.returncode==2 and not p.stdout and b"not_a_field" in p.stderr and b"check.bare-print-ident" not in p.stderr,(route,p.returncode,p.stderr)
print("supplement checker PASS, two nonexecuted ordinary reference routes")
