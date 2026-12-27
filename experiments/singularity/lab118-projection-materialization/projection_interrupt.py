#!/usr/bin/env python3
"""Own child only. Ready-before-batch signal witness, not exact poll timing."""
import hashlib,json,os,signal,sys,time,subprocess as sp
from pathlib import Path
bin_path,root=map(Path,sys.argv[1:3])
assert hashlib.sha256((bin_path/"xsh").read_bytes()).hexdigest()=="67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d"
def available():return int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))
records=[]
for route in ("default","forced"):
 for mode in ("cert","probe","replace"):
  out=root/("projection-interrupt-"+route+"-"+mode);out.mkdir();ready=out/"ready"
  e=os.environ.copy();e.pop("XSH_INTERNAL_TEST_FORCE_FRAMES",None);e.update(XSH_PREPARED_CACHE="off")
  if route=="forced":e["XSH_INTERNAL_TEST_FORCE_FRAMES"]="1"
  for d in ("home","tmp","cache"):(out/d).mkdir()
  e.update(HOME=str(out/"home"),TMPDIR=str(out/"tmp"),XDG_CACHE_HOME=str(out/"cache"))
  signal_sent=False;guard=None;seen=False;low=available();assert low>=1572864;start=time.monotonic()
  cmd=["nice","-n","10",str(bin_path/"xsh"),"projection_interrupt_runner.xsh","--",mode,str(ready)]
  with (out/"stdout").open("wb") as so,(out/"stderr").open("wb") as se:
   p=sp.Popen(cmd,env=e,stdin=sp.DEVNULL,stdout=so,stderr=se,start_new_session=True)
   while p.poll() is None:
    low=min(low,available())
    if low<1572864 or time.monotonic()-start>10:
     guard="memory" if low<1572864 else "duration"
     os.killpg(p.pid,signal.SIGKILL);break
    if ready.exists() and ready.read_bytes()==b"ready":
     seen=True
     # Marker precedes source compile/admission and batch; do not assert
     # which pure host checkpoint sees the signal.
     time.sleep(.05)
     if p.poll() is None:
      os.killpg(p.pid,signal.SIGTERM);signal_sent=True
     break
    time.sleep(.005)
   try:rc=p.wait(timeout=10)
   except sp.TimeoutExpired:
    guard="termination watchdog";os.killpg(p.pid,signal.SIGKILL);rc=p.wait()
  result=dict(route=route,mode=mode,ready=seen,sent=signal_sent,rc=rc,guard=guard,lowest_available_kib=low,
   stdout_sha256=hashlib.sha256((out/"stdout").read_bytes()).hexdigest(),stderr_sha256=hashlib.sha256((out/"stderr").read_bytes()).hexdigest(),
   completed=b"completed" in (out/"stdout").read_bytes())
  (out/"summary.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n");records.append(result);print(result)
for route in ("default","forced"):
 arms=[x for x in records if x["route"]==route]
 assert all(x["ready"] and x["sent"] and not x["completed"] and x["guard"] is None and x["rc"]!=0 for x in arms)
 assert len({x["rc"] for x in arms})==1 and all(x["stdout_sha256"]==arms[0]["stdout_sha256"] and x["stderr_sha256"]==arms[0]["stderr_sha256"] for x in arms)
