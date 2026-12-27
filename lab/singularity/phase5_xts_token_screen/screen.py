#!/usr/bin/env python3
"""No candidate: actual pinned public XTS production activation screen."""
import hashlib,json,os,signal,shutil,subprocess as sp,sys,time
from pathlib import Path
root,checkout,binary=map(Path,sys.argv[1:4])
phase=sys.argv[4];here=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sp.check_output(["git","-C",checkout,"rev-parse","HEAD"]).decode().strip()=="da7241273b4f8fc5f8f86f0f6dad70dd20646851"
assert (binary/"xsh").stat().st_size==32807272 and sha(binary/"xsh")=="4c98d578490d755316c8922bc7d582004b96dd26af490d204b3b36361b0b016f"
assert (binary/"xsht").stat().st_size==46367592 and sha(binary/"xsht")=="8083ce60ddf32bf51e7036a4b2a30a996f99e1eebede9d4e1d82bdfced582fa7"
receipt=root/"receipt";receipt.mkdir(parents=True,exist_ok=True);source=root/"source"
spec={"src/scanner/scanner.xsh":"ad0f0f7b231a3daed269429e6ccf865c51d1c6a35b7cbf72206be2490c9ad509",
 "src/parser/parser.xsh":"7ccf24f70feaee5a87478e6767d8e55df1762d0c6da5fe343064919cbf7156bd",
 "src/project/exports.xsh":"6b6789dd1ef84781385483b7089069ff59eb72c6ddec89a438678df94c871128",
 "src/project/program.xsh":"379d16ded69e75d1170fdf264b47229d3c2ce4aadb6a3326e540dd5c78232dbf",
 "src/checker/binder.xsh":"8801ae20dacfb90c91b7e626cbfea7756aaf9cae1ed805fb70edad3f867a57b8",
 "src/checker/entry.xsh":"d851e6ca920569bebefe3c83891a42718994bbe04bc9c41402482b9db050df60",
 "src/checker/checker.xsh":"99407286118719da32d465ccbfdff7906af29326e34956b4b67bfc960279ce7c",
 "src/core/model.xsh":"22e9567c7775573c8a3a8eb0994aa34a4f2d3f1d4320d943765bdd9b80737b9c"}
for name,digest in spec.items():assert sha(checkout/name)==digest
assert sha(checkout/"dev/scanner_oracle.xsh")=="20214a4aac29f1bd87c6fd151e5983b8527b1ddb8ab4e780d068493c11471529"
assert sha(checkout/"dev/scanner-oracle.xsh")=="409f6e22b30ae2b825af8f95b198a158999f736eb0c2160aa4f494808f6fbc9a"
manifest={line.split("  ",1)[1]:line.split("  ",1)[0] for line in (here/"inputs.sha256").read_text().splitlines()}
tiny=[Path(x).name for x in manifest if x.startswith("tests/external/tinyspy/src/")]
assert len(tiny)==7
FLOOR=1572864
def available():
 return int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))
def run(label,case,route="default",profile=False):
 out=receipt/label;out.mkdir()
 env=os.environ.copy();env.pop("XSH_INTERNAL_TEST_FORCE_FRAMES",None)
 for part in ("home","tmp","cache"):(out/part).mkdir()
 env.update(HOME=str(out/"home"),TMPDIR=str(out/"tmp"),XDG_CACHE_HOME=str(out/"cache"),
    XSH_PREPARED_CACHE="off",XSH_MODULE_PATH=str(source),PATH=f"{binary}:{env['PATH']}")
 if route=="forced":env["XSH_INTERNAL_TEST_FORCE_FRAMES"]="1"
 cmd=["nice","-n","10",str(binary/("xsht" if profile else "xsh"))]
 if profile:cmd+=["profile","--json",str(out/"profile.json"),"--quiet"]
 if case=="tinyspy":
  cmd+=["src/xts.xsh","--","transpile","tests/external/tinyspy/src",str(out/"emit"),*tiny]
 elif case=="census":
  cmd+=["lab108_census.xsh","--","tests/project/main.ts","tests/multiple/main.ts"]
 else:
  assert case in ("project","multiple")
  cmd+=["src/xts.xsh","--","check","tests/"+case]
 start=time.monotonic();low=available();guard=None;assert low>=FLOOR
 with (out/"stdout").open("wb") as stdout,(out/"stderr").open("wb") as stderr:
  p=sp.Popen(cmd,cwd=source,env=env,stdin=sp.DEVNULL,stdout=stdout,stderr=stderr,start_new_session=True)
  while p.poll() is None:
   low=min(low,available())
   if low<FLOOR or time.monotonic()-start>180:
    guard="memory floor" if low<FLOOR else "180 sec guard"
    os.killpg(p.pid,signal.SIGKILL)
    break
   time.sleep(.25)
  rc=p.wait(timeout=10)
 hashes={str(f.relative_to(out/"emit")):sha(f) for f in sorted((out/"emit").rglob("*")) if f.is_file()}
 row={"case":case,"label":label,"route":route,"rc":rc,"guard":guard,"lowest_available_kib":low,
      "sha256_stdout":sha(out/"stdout"),"sha256_stderr":sha(out/"stderr"),"emit":hashes,"command":cmd}
 if profile and (out/"profile.json").is_file():
  data=json.loads((out/"profile.json").read_text())
  row["profile_complete"]=data["complete"];row["profile_execution_status"]=data["execution_status"]
  fields={"src/scanner/scanner.xsh":["first","scan","peek"],"src/parser/parser.xsh":["parse","parse_checked","parse_as"],
          "src/project/exports.xsh":["type_tokens","type_only_diagnostics","proven_bindings"],
          "src/checker/binder.xsh":["identifier_tokens","identifiers","bind"],
          "src/checker/entry.xsh":["checks","index_context"],"src/checker/checker.xsh":["check","build_arena"],
          "src/project/program.xsh":["compile","finish","parse_entry"],"src/project/library.xsh":["transpile"]}
  sites={}
  for path,names in fields.items():
   for name in names:
    actual=[s for s in data["sites"] if s["name"]==name and s["file"].endswith("/"+path)]
    sites[path+"::"+name]={"calls":sum(s["calls"] for s in actual),"alloc_count":sum(s["alloc_count"] for s in actual),
       "alloc_bytes":sum(s["alloc_bytes"] for s in actual),"sites":actual}
  row["selected_sites"]=sites
 (out/"summary.json").write_text(json.dumps(row,indent=2,sort_keys=True)+"\n")
 print(label,rc,guard,low,hashes,flush=True)
 assert guard is None
 return row
def same(a,b):
 assert all(a[k]==b[k] for k in ("rc","sha256_stdout","sha256_stderr","emit")), (a["label"],b["label"])
if phase=="setup":
 source.mkdir()
 # No sealed or unrelated tests are exported. Only exact original product
 # source and predeclared public fixture paths.
 archive=root/"source.tar"
 with archive.open("wb") as f:
  sp.run(["git","-C",checkout,"archive","HEAD","src","tools.toml","tests/external/tinyspy/src","tests/project","tests/multiple"],stdout=f,check=True)
 sp.run(["tar","xf",archive,"-C",source],check=True)
 for name,digest in {**spec,**manifest}.items():assert sha(source/name)==digest
 shutil.copyfile(here/"census.xsh",source/"lab108_census.xsh")
 with (receipt/"source-inventory.txt").open("wb") as out:
  for pat in (r"type_only_diagnostics|type_tokens\(",r"List\[scanner\.(Cursor|Peek|Kind)\]|List\[Cursor\]|List\[Lexeme\]|type Lexeme",
      r"identifier_tokens\(|binder.bind\(",r"value_refs|type_refs|value_decls|comma_sites",r"ParseOutcome|parsed = model.Parsed"):
   out.write(("PATTERN "+pat+"\n").encode())
   proc=sp.run(["git","-C",checkout,"grep","-n","-E",pat,"HEAD","--","src","dev/corpus/candidate.xsh","dev/scanner_oracle.xsh","tests/names.xsh"],capture_output=True)
   assert proc.returncode in (0,1)
   out.write(proc.stdout)
 (receipt/"source-archive.json").write_text(json.dumps({"sha256":sha(archive),"bytes":archive.stat().st_size})+"\n")
elif phase=="controls":
 for case in ("tinyspy","project","multiple","census"):
  a=run(case+"-default",case)
  b=run(case+"-forced",case,"forced")
  same(a,b)
  if case=="census":assert a["rc"]==0
  if case=="tinyspy" and a["rc"]==0:assert len(a["emit"])==7
elif phase=="profiles":
 for case in ("tinyspy","project","multiple"):
  baseline=json.loads((receipt/f"{case}-default"/"summary.json").read_text())
  p=run(case+"-profile",case,profile=True)
  same(baseline,p)
  assert p["profile_complete"] and p["profile_execution_status"]==p["rc"]
  for name,stats in p["selected_sites"].items():
   print(name,stats["calls"],stats["alloc_count"],stats["alloc_bytes"],flush=True)
 for name,digest in {**spec,**manifest}.items():assert sha(source/name)==digest
else:raise ValueError(phase)
