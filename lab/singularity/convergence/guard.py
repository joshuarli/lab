#!/usr/bin/env python3
"""Run one exact convergence case batch under strict resource guard."""
import hashlib,json,os,signal,subprocess as sp,sys,time
from pathlib import Path
root=Path(sys.argv[1]); binary=Path(sys.argv[2]); label,route,*argv=sys.argv[3:]
out=root/label;out.mkdir()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(binary/"xsh")=="67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d"
assert sha(binary/"xsht")=="07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9"
def avail():return int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))
e=os.environ.copy();e.pop("XSH_INTERNAL_TEST_FORCE_FRAMES",None);e["XSH_PREPARED_CACHE"]="off"
if route=="forced":e["XSH_INTERNAL_TEST_FORCE_FRAMES"]="1"
assert route in ("default","forced")
for part in ("home","tmp","cache"):(out/part).mkdir()
e.update(HOME=str(out/"home"),TMPDIR=str(out/"tmp"),XDG_CACHE_HOME=str(out/"cache"))
cmd=["nice","-n","10",str(binary/argv[0]),*argv[1:]]
floor=1572864;start=time.monotonic();low=avail();guard=None;assert low>=floor
with (out/"stdout").open("wb") as so,(out/"stderr").open("wb") as se:
 p=sp.Popen(cmd,env=e,stdin=sp.DEVNULL,stdout=so,stderr=se,start_new_session=True)
 while p.poll() is None:
  low=min(low,avail())
  if low<floor or time.monotonic()-start>180:
   guard="memory" if low<floor else "duration"
   os.killpg(p.pid,signal.SIGKILL);break
  time.sleep(.25)
 rc=p.wait(timeout=10)
result=dict(command=cmd,route=route,rc=rc,guard=guard,lowest_available_kib=low,stdout_sha256=sha(out/"stdout"),stderr_sha256=sha(out/"stderr"))
(out/"summary.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
print(label,json.dumps(result),flush=True)
print((out/"stdout").read_text(errors="replace"),flush=True)
print((out/"stderr").read_text(errors="replace"),file=sys.stderr,flush=True)
sys.exit(rc if rc>=0 else 1)
