#!/usr/bin/env python3
"""Replay only the existing frozen donor's actual qualification, fail closed."""
import os,signal,time,subprocess as sp,sys,hashlib,json
from pathlib import Path
here=Path(__file__).resolve().parent
root,origin,bins=map(Path,sys.argv[1:4]);mode=sys.argv[4]
p=root/"source"; tsc=root/"package/lib/tsc"
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def available():return int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))
assert sha(bins/"xsh")=="4c98d578490d755316c8922bc7d582004b96dd26af490d204b3b36361b0b016f"
assert sha(bins/"xsht")=="8083ce60ddf32bf51e7036a4b2a30a996f99e1eebede9d4e1d82bdfced582fa7"
assert sha(tsc)=="0adaee78a80a98212ef25e0d85ebcb73ab94e18384decb7a57a79608006d2502"
assert sha(root/"tsc.tgz")=="aebf2043dea481bfe914e5c5243c3cd988ab3b390a412340de0f96583938e866"
head="da7241273b4f8fc5f8f86f0f6dad70dd20646851"
if mode=="setup":
 sp.run(["git","clone","--no-hardlinks","--no-checkout",str(origin),str(p)],check=True)
 sp.run(["git","-C",str(p),"sparse-checkout","set","--no-cone","/src/","/dev/external/tinyspy-types.xsh","/tests/external/tinyspy/","/tools.toml"],check=True)
 sp.run(["git","-C",str(p),"checkout","--detach",head],check=True)
 (p/".work/tmp").mkdir(parents=True,exist_ok=True)
assert sp.check_output(["git","-C",str(p),"rev-parse","HEAD"]).decode().strip()==head
assert not sp.check_output(["git","-C",str(p),"status","--porcelain","--untracked-files=no"])
assert sha(p/"dev/external/tinyspy-types.xsh")=="874858b2d52a3443bca26e5aacab7411bb4132e5400393cc22a98ce9df1c5a79"
for line in (here/"inputs.sha256").read_text().splitlines():
 h,name=line.split("  ",1)
 if name.startswith("tests/external/tinyspy/"): assert sha(p/name)==h
if mode=="setup":sys.exit()
assert mode in ("normal","tamper")
out=root/("receipt-"+mode);out.mkdir()
for part in ("home","tmp","cache"):(out/part).mkdir()
e=os.environ.copy();e.pop("XSH_INTERNAL_TEST_FORCE_FRAMES",None)
e.update(PATH=str(bins)+":"+e["PATH"],HOME=str(out/"home"),TMPDIR=str(out/"tmp"),XDG_CACHE_HOME=str(out/"cache"),XSH_MODULE_PATH=str(p),XSH_PREPARED_CACHE="off")
cmd=[str(bins/"xsh"),"dev/external/tinyspy-types.xsh","--",str(tsc)]
if mode=="tamper":cmd+=["--tamper"]
start=time.monotonic();low=available();floor=1572864;guard=None;assert low>=floor
with (out/"stdout").open("wb") as so,(out/"stderr").open("wb") as se:
 child=sp.Popen(cmd,cwd=p,env=e,stdin=sp.DEVNULL,stdout=so,stderr=se,start_new_session=True)
 while child.poll() is None:
  low=min(low,available())
  if low<floor or time.monotonic()-start>180:
   guard="memory" if low<floor else "duration"
   os.killpg(child.pid,signal.SIGKILL);break
  time.sleep(.25)
 rc=child.wait(timeout=10)
r={"mode":mode,"rc":rc,"lowest_available_kib":low,"guard":guard,"command":cmd,"stdout_sha256":sha(out/"stdout"),"stderr_sha256":sha(out/"stderr")}
(out/"summary.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
print(json.dumps(r));print((out/"stdout").read_text(errors="replace"));print((out/"stderr").read_text(errors="replace"),file=sys.stderr)
