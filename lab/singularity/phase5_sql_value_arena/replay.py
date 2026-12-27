#!/usr/bin/env python3
"""Owned exact XSQLite fixture, typed arena, original consumer and guarded receipts."""
import hashlib,json,os,select,shutil,signal,subprocess as sp,sys,time
from pathlib import Path
root,source_tar,binary=map(Path,sys.argv[1:4])
phase=sys.argv[4];here=Path(__file__).resolve().parent
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
assert source_tar.stat().st_size==1562640 and sha(source_tar)=="725c1271b37f921b03ffd72f28626c7e4c2d825952cfdc7b19b5afd27e214787"
assert (binary/"xsh").stat().st_size==32867048 and sha(binary/"xsh")=="d81aadbe100f9aa2587c44f949ebdddef01c73295a88216d4d32f78fab4d8a8c"
assert (binary/"xsht").stat().st_size==46452328 and sha(binary/"xsht")=="8502c2acea8e7f5693e133e20ed5ed93f984c4c9473966bc4c968987d0d67bf9"
assert sha(here/"identity.xsh")=="e5e8e17f0cf2b037f0100aa94418bb9473c5102852e52ad417392b32d172739d"
assert sha(here/"expected-identity.txt")=="229164dc72d5498653fc71e1841f125072267513a189daccd6c7076dd41b1cc6"
source=root/"source";receipt=root/"receipt";receipt.mkdir(parents=True,exist_ok=True);db=root/"shapes.db"
FLOOR=1572864
def available():
 return int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))
def mem(pid):
 out={}
 for line in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines():
  if ":" in line and line.split(":")[0] in ("Rss","Pss","Private_Clean","Private_Dirty"):
   k,v=line.split(":",1);assert v.strip().endswith(" kB");out[k]=int(v.split()[0])
 assert len(out)==4
 return out
def run(label,script,args=(),route="default",sample=False,stats=False,driver=False,staged=False):
 out=receipt/label;out.mkdir()
 env=os.environ.copy();env.pop("XSH_INTERNAL_TEST_FORCE_FRAMES",None)
 for part in ("home","tmp","cache"): (out/part).mkdir()
 env.update(HOME=str(out/"home"),TMPDIR=str(out/"tmp"),XDG_CACHE_HOME=str(out/"cache"),
    XSH_PREPARED_CACHE="off",XSH_MODULE_PATH=str(source),PATH=f"{binary}:{env['PATH']}")
 if route=="forced":env["XSH_INTERNAL_TEST_FORCE_FRAMES"]="1"
 cmd=["nice","-n","10",str(binary/("xsht" if stats else "xsh"))]
 if stats:cmd+=["runtime-stats","--json",str(out/"stats.json")]
 cmd += [str(script),"--",*map(str,args)]
 start=time.monotonic();low=available();guard=None;snaps={};err=b""
 assert low>=FLOOR,("memory floor before launch",label,low)
 with (out/"stdout").open("wb") as stdout,(out/"stderr").open("wb") as stderr:
  p=sp.Popen(cmd,cwd=source,env=env,stdin=sp.PIPE,stdout=stdout,
    stderr=sp.PIPE if sample else stderr,start_new_session=True,bufsize=0)
  def monitor():
   nonlocal low
   low=min(low,available())
   if low<FLOOR:raise RuntimeError(f"memory floor {low} KiB")
   if time.monotonic()-start>180:raise RuntimeError("180 sec guard")
  try:
   if sample:
    buf=b""
    for marker in ((b"before\n",b"catalog\n",b"retained\n") if staged else (b"before\n",b"retained\n")):
     while b"\n" not in buf:
      monitor()
      if select.select([p.stderr],[],[],.25)[0]:
       chunk=os.read(p.stderr.fileno(),65536)
       if not chunk:raise RuntimeError("child exited before marker")
       err+=chunk;buf+=chunk
     line,buf=buf.split(b"\n",1)
     assert line+b"\n"==marker,(marker,line)
     snaps[marker.decode().strip()]=mem(p.pid)
     p.stdin.write(b"go\n")
    p.stdin.close()
    while p.poll() is None:
     monitor()
     if select.select([p.stderr],[],[],.25)[0]:err+=os.read(p.stderr.fileno(),65536)
    err+=p.stderr.read(); stderr.write(err)
   else:
    if driver:p.stdin.write(b"go\ngo\n")
    p.stdin.close()
    while p.poll() is None:
     monitor();time.sleep(.25)
  except BaseException as ex:
   guard=str(ex)
   if p.poll() is None:os.killpg(p.pid,signal.SIGKILL)
   p.wait(timeout=10)
   if sample:
    err+=p.stderr.read();stderr.write(err)
  rc=p.wait(timeout=10)
 row={"label":label,"route":route,"rc":rc,"guard":guard,"lowest_mem_available_kib":low,
      "snapshots_kib":snaps,"sha256_stdout":sha(out/"stdout"),"sha256_stderr":sha(out/"stderr"),"command":cmd}
 if stats and (out/"stats.json").is_file():
  data=json.loads((out/"stats.json").read_text());row["execution"]=data["execution"];row["construction"]=data["construction"];row["tracking_active"]=data["tracking_active"]
 (out/"summary.json").write_text(json.dumps(row,indent=2,sort_keys=True)+"\n")
 print(label,rc,guard,low,snaps,row.get("execution",""),flush=True)
 assert rc==0 and guard is None,(label,(out/"stderr").read_text()[-4000:])
 assert (out/"stderr").read_bytes()==((b"before\ncatalog\nretained\n" if staged else b"before\nretained\n") if driver else b""),(label,(out/"stderr").read_text()[-4000:])
 if stats:assert row["tracking_active"]
 return row
if phase=="setup":
 source.mkdir()
 sp.run(["tar","xzf",source_tar,"--strip-components=1","-C",source],check=True)
 files={"src/contracts/value.xsh":"e66cc1bb6604a9e92327c4d6bf3de74a39191075a19d6ea50a76bd16e058b7f1",
 "src/contracts/schema.xsh":"bb7afcddd7372e7fd4853c14b43bab8b29df711286fd3bf1f697b125af536cdb",
 "src/catalog/catalog.xsh":"f3b6639388422bca242cbe613ca15d405e6f467fedf2b1066d0140a8b86a98e2",
 "src/rel/operators/sort.xsh":"c1f1771f0514412b88e3e02f5d842dfaabe1503b33626a60cf3042e27ddcad74",
 "src/storage/tree/index.xsh":"531fda83f332c45228ea2137aeee1a264e83d0cae631cb4e6e66c12d39ee58d6",
 "src/storage/codec/record.xsh":"4aa8c5a277ece2122c0d280839fe290f9b94ece271e6c2c778b7fac03c1b9c43",
 "tests/storage/tree/shapes.xsh":"96f948f18c643919a7b8413b9a8307e4b5b1c12a6a47fc081d226a736853ef8a",
 "tests/rel/query/core_reference.xsh":"ee4d1f5e0378bbada35947e2d57562bae20e1ec4e657e838c0b5c2200393edc2"}
 for name,digest in files.items():assert sha(source/name)==digest
 for name in ("layout","consumer","driver","correctness"):
  shutil.copyfile(here/(name+".xsh"),source/("lab96_"+name+".xsh"))
 sp.run([sys.executable,str(here/"fixture.py"),str(source/"tests/storage/tree/shapes.xsh"),str(source/"lab96_fixture.xsh")],check=True)
 run("identity",here/"identity.xsh")
 assert sha(receipt/"identity/stdout")==sha(here/"expected-identity.txt")
 assert not db.exists()
 run("fixture",source/"lab96_fixture.xsh",[db])
 assert db.is_file() and not (root/"shapes.db-wal").exists() and not (root/"shapes.db-shm").exists()
 assert "shapes ok" in (receipt/"fixture/stdout").read_text()
 row={"bytes":db.stat().st_size,"sha256":sha(db)}
 (receipt/"fixture-db.json").write_text(json.dumps(row,indent=2)+"\n")
 print(row,flush=True)
elif phase=="fixture":
 assert sha(receipt/"identity/stdout")==sha(here/"expected-identity.txt")
 sp.run([sys.executable,str(here/"fixture.py"),str(source/"tests/storage/tree/shapes.xsh"),str(source/"lab96_fixture.xsh")],check=True)
 assert not db.exists()
 run("fixture",source/"lab96_fixture.xsh",[db])
 assert db.is_file() and not (root/"shapes.db-wal").exists() and not (root/"shapes.db-shm").exists()
 assert "shapes ok" in (receipt/"fixture/stdout").read_text()
 row={"bytes":db.stat().st_size,"sha256":sha(db)}
 (receipt/"fixture-db.json").write_text(json.dumps(row,indent=2)+"\n")
 print(row,flush=True)
elif phase=="control":
 assert sha(db)==json.loads((receipt/"fixture-db.json").read_text())["sha256"]
 for route in ("default","forced"):
  run("C-"+route,source/"lab96_correctness.xsh",[db],route)
  for mode in "AB":run(mode+"-"+route,source/"lab96_driver.xsh",[mode,db],route,driver=True)
 assert sha(receipt/"C-default/stdout")==sha(receipt/"C-forced/stdout")
 baseline=receipt/"A-default/stdout"
 assert all(sha(receipt/f"{mode}-{route}/stdout")==sha(baseline) for mode in "AB" for route in ("default","forced"))
 assert len(baseline.read_text().splitlines())==7639
 print((receipt/"C-default/stdout").read_text(),flush=True)
 assert sha(db)==json.loads((receipt/"fixture-db.json").read_text())["sha256"]
elif phase=="measure":
 expected=sha(receipt/"A-default/stdout")
 for kind in ("rss","stats"):
  for i,mode in enumerate("ABBA"):
   row=run(f"{kind}-{i}-{mode}",source/"lab96_driver.xsh",[mode,db],sample=kind=="rss",stats=kind=="stats",driver=True)
   assert row["sha256_stdout"]==expected,row
 assert sha(db)==json.loads((receipt/"fixture-db.json").read_text())["sha256"]
elif phase=="stage":
 expected=sha(receipt/"A-default/stdout")
 shutil.copyfile(here/"stage-driver.xsh",source/"lab96_stage_driver.xsh")
 for i,mode in enumerate("ABBA"):
  row=run(f"stage-{i}-{mode}",source/"lab96_stage_driver.xsh",[mode,db],sample=True,driver=True,staged=True)
  assert row["sha256_stdout"]==expected,row
 assert sha(db)==json.loads((receipt/"fixture-db.json").read_text())["sha256"]
else:raise ValueError(phase)
