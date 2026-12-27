from pathlib import Path
import hashlib,json,os,pathlib,re,signal,stat,subprocess,sys,tarfile,time
ROOT=Path(sys.argv[1]).resolve()
PREFLIGHT=Path(sys.argv[2]).resolve()
ARCH=Path(sys.argv[3]).resolve()
HISTORY=Path(sys.argv[4]).resolve()
VALIDATOR=Path(sys.argv[5]).resolve()
PIN="35e375a971999a07faafd7267932d69277ee4d91"
TOOLS=PREFLIGHT/"x86_64"
BINS={"xsh":(31242600,"e17a08e99089e26265b62786b0e231a4e3dc6299fa4d9bc43861d135514386f2"),"xsht":(44684136,"f7e5e2d7546ccc355ecd0fe98b3bb37aa6e36b61a66b2667df9bf527b0e9f82a")}
CASES={
 "xts":("bdde57014a1eab1e9d38f08740df59dc3d599c02ac51bdebb758b02c27a09fe0","bc629b0ab587dca90ead0ba4dc7db1c442a55866294633301c4e80e25dba28fd",572,"src/xts.xsh","--help",549,"c5758493876318ebd1183cf5d003fd760bca570350600fe31d632115347b9771"),
 "xld":("8855121130d7e90d33e2e5202b2b39554164a0f1883d3d65c819c10478ad906d","fa759b2284804b7736d9f0ce1a2a83bf24eeadae53f677e4324f5722b9944734",325,"src/main.xsh","--version",78,"3b24deddb4718cc50530c17a5361f5bba1209b8145dac87675aa98798a74368b")}
THRESHOLD=1572864
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def mem():
 return int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemAvailable:")))
def manifest(d):
 result={}
 for p in sorted(d.rglob("*")):
  assert not p.is_symlink(),("symlink",p)
  if p.is_file():result[str(p.relative_to(d))]=[digest(p),stat.S_IMODE(p.stat().st_mode)]
 return result
def private(tag):
 d=ROOT/"private"/tag
 for n in ["home","tmp","cache","config","data"]:
  (d/n).mkdir(parents=True,mode=0o700,exist_ok=False)
 return {"PATH":os.environ["PATH"],"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","HOME":str(d/"home"),"TMPDIR":str(d/"tmp"),"XDG_CACHE_HOME":str(d/"cache"),"XDG_CONFIG_HOME":str(d/"config"),"XDG_DATA_HOME":str(d/"data"),"XSH_MODULE_PATH":".","XSH_PREPARED_CACHE":"off"}
ROOT.mkdir(parents=True,mode=0o700,exist_ok=False)
rows=[]
deadline=time.monotonic()+400
def save():
 (ROOT/"rows.json").write_text(json.dumps(rows,indent=2)+"\n")
def run(tag,cmd,cwd):
 prefix=ROOT/"raw"/tag
 prefix.parent.mkdir(parents=True,exist_ok=True)
 out=prefix.with_suffix(".out");err=prefix.with_suffix(".err");guard=prefix.with_suffix(".guard.json")
 begin=mem();minimum=begin
 if begin<THRESHOLD or time.monotonic()>=deadline:
  guard.write_text(json.dumps({"start_kib":begin,"threshold_kib":THRESHOLD,"abort":"preflight memory/deadline"})+"\n")
  raise RuntimeError("preflight memory/deadline")
 env=private(tag)
 now=time.monotonic();limit=min(deadline,now+90)
 abort=None
 with out.open("xb") as stdout, err.open("xb") as stderr:
  proc=subprocess.Popen(["nice","-n","10",*map(str,cmd)],cwd=cwd,env=env,stdout=stdout,stderr=stderr,start_new_session=True)
  while proc.poll() is None:
   available=mem();minimum=min(minimum,available)
   if available<THRESHOLD or time.monotonic()>=limit:
    abort="memory" if available<THRESHOLD else "timeout"
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    proc.wait();break
   time.sleep(.05)
  rc=proc.wait()
 end=mem();minimum=min(minimum,end)
 if end<THRESHOLD and abort is None:abort="end-memory"
 guard.write_text(json.dumps({"start_kib":begin,"minimum_kib":minimum,"end_kib":end,"threshold_kib":THRESHOLD,"abort":abort},indent=2)+"\n")
 row={"tag":tag,"argv":list(map(str,cmd)),"cwd":str(cwd),"rc":rc,"stdout_sha256":digest(out),"stderr_sha256":digest(err),"stdout_bytes":out.stat().st_size,"stderr_bytes":err.stat().st_size,"guard":json.loads(guard.read_text())}
 rows.append(row);save()
 print(tag,rc,row["stdout_bytes"],row["stderr_bytes"],minimum,abort,flush=True)
 if abort:raise RuntimeError((tag,abort))
 return rc,out.read_bytes(),err.read_bytes()
def assert_equal(tag,actual,oracle):
 assert actual==oracle,(tag,actual[0],sha(actual[1]),sha(actual[2]))
# Exact pre-existing artifact identities and original validator blob.
assert hashlib.sha1(b"blob "+str(VALIDATOR.stat().st_size).encode()+b"\0"+VALIDATOR.read_bytes()).hexdigest()=="1ec11cb9fa0db971a09032072019562d7dbfca4f"
assert digest(PREFLIGHT/"SHA256SUMS.linux.pre")=="f6dc636c33a164d01df40a0cc3b1ece86e2830a929ca8de8d7656ba160b93471"
for n,(size,sha256) in BINS.items():
 p=TOOLS/n
 assert p.is_file() and not p.is_symlink() and p.stat().st_size==size and digest(p)==sha256
 p.chmod(0o500) # only own authenticated x86 members, no other files, no ARM
 rc,out,err=run("version-"+n,[p,"--version"],ROOT)
 assert rc==0 and not err and re.fullmatch(n.encode()+rb" [0-9]+\.[0-9]+\.[0-9]+ \("+PIN.encode()+rb"\)\n",out),(n,out,err)
for case,(archhash,manhash,count,entry,arg,outlen,outhash) in CASES.items():
 archive=ARCH/(case+".tgz");assert digest(archive)==archhash
 mp=HISTORY/(case+"-source-manifest.json");assert digest(mp)==manhash
 want=json.loads(mp.read_text());assert len(want)==count
 old=HISTORY/"raw"/case
 oracle=(0,(old/"xsh-offA.out").read_bytes(),(old/"xsh-offA.err").read_bytes())
 assert len(oracle[1])==outlen and sha(oracle[1])==outhash and not oracle[2]
 assert oracle==(0,(old/"xsht-offB.out").read_bytes(),(old/"xsht-offB.err").read_bytes())
 roots={}
 for arm in ["A","B"]:
  d=ROOT/"source"/case/arm
  d.mkdir(parents=True)
  with tarfile.open(archive) as t:t.extractall(d,filter="data")
  top=list(d.iterdir());assert len(top)==1 and top[0].is_dir() and not top[0].is_symlink()
  inner=top[0];temp=d.with_name(arm+".move");inner.rename(temp);d.rmdir();temp.rename(d)
  assert manifest(d)==want
  roots[arm]=d
 assert_equal(case+"-plain",run(case+"-plain",[TOOLS/"xsh",entry,"--",arg],roots["A"]),oracle)
 assert manifest(roots["A"])==want
 for arm in ["A","B"]:
  tag=f"{case}-stats-{arm}"
  report=ROOT/"raw"/(tag+".stats.json")
  assert not report.exists()
  assert_equal(tag,run(tag,[TOOLS/"xsht","runtime-stats","--json",report,entry,"--",arg],roots[arm]),oracle)
  check=subprocess.run(["jq","-e","-f",str(VALIDATOR),str(report)],capture_output=True,timeout=10)
  (ROOT/"raw"/(tag+".validator.out")).write_bytes(check.stdout)
  (ROOT/"raw"/(tag+".validator.err")).write_bytes(check.stderr)
  (ROOT/"raw"/(tag+".validator.status")).write_text(str(check.returncode)+"\n")
  assert check.returncode==0 and check.stdout==b"true\n" and not check.stderr,(tag,check.returncode,check.stdout,check.stderr)
  rows[-1]["report_sha256"]=digest(report)
  rows[-1]["validator"]=True
  save()
  assert manifest(roots[arm])==want
assert len(rows)==8
(ROOT/"done").write_text("8 processes (2 versions,2 plain,4 stats); all exact gates passed\n")
print("DONE",flush=True)
