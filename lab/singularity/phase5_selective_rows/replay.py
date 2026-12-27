#!/usr/bin/env python3
"""Preregistered LAB87 selective symbol rows at real version/export decision."""
import hashlib,json,os,select,shutil,subprocess as sp,sys
from pathlib import Path

root,source_tar,archive,binary,objects=map(Path,sys.argv[1:6])
phase=sys.argv[6]
here=Path(__file__).resolve().parent
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source_tar)=="8855121130d7e90d33e2e5202b2b39554164a0f1883d3d65c819c10478ad906d"
assert archive.stat().st_size==6880890 and sha(archive)=="a0e0870039c61cde91053276a3debf48380d7e8c3c075984f07236cb812e85de"
assert sha(binary/"xsh")=="67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d"
assert sha(binary/"xsht")=="07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9"
manifest_path=here.parent/"phase5_elf_header/object.manifest.tsv"
assert sha(manifest_path)=="b725b7d16471a46f05b3d9f5f4674ed133bba9b359448d3f0b77a93d4338e762"
manifest=[x.split("\t") for x in manifest_path.read_text().splitlines()]
assert len(manifest)==64 and len({n for n,_,_ in manifest})==64
assert sp.check_output(["ar","t",archive]).decode().splitlines()[2:]==[n for n,_,_ in manifest]
inputs=[]
for n,size,digest in manifest:
    member=objects/n
    assert member.stat().st_size==int(size) and sha(member)==digest
    inputs.append(str(member))
source=root/"source"; receipt=root/"receipt"; receipt.mkdir(parents=True,exist_ok=True)
def mem(pid):
    fields={}
    for line in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines():
        if ":" in line and line.split(":")[0] in ("Rss","Pss","Private_Clean","Private_Dirty"):
            k,v=line.split(":",1); assert v.strip().endswith(" kB"); fields[k]=int(v.split()[0])
    assert len(fields)==4
    return fields
def run(label,mode,route="default",sample=False,stats=False,control=False,malformed=False,profile=False):
    out=receipt/label; out.mkdir()
    env=os.environ.copy(); env.pop("XSH_INTERNAL_TEST_FORCE_FRAMES",None)
    for d in ["home","tmp","cache"]: (out/d).mkdir()
    env.update(HOME=str(out/"home"),TMPDIR=str(out/"tmp"),XDG_CACHE_HOME=str(out/"cache"),
        XSH_PREPARED_CACHE="off",XSH_MODULE_PATH=str(source),PATH=f"{binary}:{env['PATH']}")
    if route=="forced": env["XSH_INTERNAL_TEST_FORCE_FRAMES"]="1"
    cmd=["nice","-n","10",str(binary/("xsht" if stats or profile else "xsh"))]
    if stats: cmd+=["runtime-stats","--json",str(out/"stats.json")]
    if profile: cmd+=["profile","--json",str(out/"profile.json"),"--quiet"]
    cmd+=(["lab87_correctness.xsh","--",*inputs] if control else ["lab87_driver.xsh","--",mode,*inputs])
    snaps={}
    if sample:
        with (out/"stdout").open("wb") as stdout:
            p=sp.Popen(cmd,cwd=source,env=env,stdin=sp.PIPE,stdout=stdout,stderr=sp.PIPE,bufsize=0)
            err=b""
            try:
                for marker in (b"before\n",b"retained\n"):
                    assert select.select([p.stderr],[],[],180)[0], marker
                    observed=p.stderr.readline(); err+=observed
                    assert observed==marker, (marker,observed)
                    snaps[marker.decode().strip()]=mem(p.pid)
                    p.stdin.write(b"go\n")
                p.stdin.close(); p.stdin=None
                _,tail=p.communicate(timeout=180);err+=tail
            except BaseException:
                p.kill(); _,tail=p.communicate(timeout=10);err+=tail
                (out/"stderr").write_bytes(err)
                raise
            rc=p.returncode; (out/"stderr").write_bytes(err)
    else:
        p=sp.run(cmd,cwd=source,env=env,input=b"go\ngo\n",capture_output=True,timeout=180)
        (out/"stdout").write_bytes(p.stdout);(out/"stderr").write_bytes(p.stderr);rc=p.returncode
    row={"label":label,"mode":mode,"route":route,"rc":rc,"sha256_stdout":sha(out/"stdout"),
      "sha256_stderr":sha(out/"stderr"),"snapshots_kib":snaps,"command":cmd}
    if stats:
        stat=json.loads((out/"stats.json").read_text()); assert stat["tracking_active"]
        row["execution"]=stat["execution"];row["construction"]=stat["construction"]
    (out/"summary.json").write_text(json.dumps(row,indent=2,sort_keys=True)+"\n")
    print(label,rc,snaps,row.get("execution",""),flush=True)
    assert rc==0, (label, (out/"stderr").read_text()[-3000:])
    assert (out/"stderr").read_bytes()==(b"" if control or malformed else b"before\nretained\n"),label
    return row

if phase=="setup":
    source.mkdir()
    sp.run(["tar","xzf",source_tar,"--strip-components=1","-C",source],check=True)
    for name,digest in {"src/contracts/object.xsh":"eac647b105958637488af91b7389dd3037ab66690caf26bc7a643d9f914074b1",
      "src/resolve/select.xsh":"21e41cb5e2e866d11731b2bbeb3131229c3523a0bededa93f4d60a70f4a0c207",
      "src/elf/object.xsh":"f313ae9ea154a63a94c5dac4b145e74d8417287cb46769f99833a04a5b7f9a3c"}.items():
        assert sha(source/name)==digest
    shutil.copyfile(here.parent/"phase5_symbol_columns/layout.xsh",source/"lab66_layout.xsh")
    for src in ("driver","correctness"):
        shutil.copyfile(here/(src+".xsh"),source/("lab87_"+src+".xsh"))
    sp.run([sys.executable, str(here.parent/"phase5_direct_symbol_columns/rewrite.py"), str(source/"src/elf/object.xsh"),
        str(source/"src/elf/lab72_direct_reader.xsh")],check=True)
    assert sha(source/"src/elf/lab72_direct_reader.xsh")=="1345feb041f1743f61f7def3528fa4da3557f15f457c02dd32c8aea533f4daf9"
    for name,digest in {"src/resolve/symbols.xsh":"30dab55cd292e991e7d4d80e25d38843d4b88da774498b7f5cf7774c3ca7750f",
      "src/version/names.xsh":"5630c4eb4b493340310881b7702b4ba8f33d4d5c064beba1841b6078a2583406",
      "src/contracts/plan.xsh":"9bbbd5c90fbd4747805940b59819ed9b923646ca4b42ab87849558b5ad54b8fa"}.items():
        assert sha(source/name)==digest
    sp.run([sys.executable,str(here.parent/"phase5_column_resolution/rewrite_resolver.py"),str(source/"src/resolve/symbols.xsh"),
        str(source/"lab79_resolution.xsh"),str(root/"adapter-symbols.xsh")],check=True)
    assert sha(source/"lab79_resolution.xsh")=="34cbd22425f5143c00b326f74870c841958c241d73040bbcacb5412309e496f5"
    assert sha(source/"src/linker/versioning.xsh")=="b49ca7771d4212217d8e847db7941ab27b99c053571ad02594529b7843abda1d"
    assert sha(source/"src/contracts/request.xsh")=="987f4704051acaea0300c00e1c02a70ef127ede89b972047f80733ffcfa3d151"
    sp.run([sys.executable,str(here/"rewrite.py"),str(source/"src/linker/versioning.xsh"),
      str(source/"lab87_e.xsh"),str(source/"lab87_g.xsh"),str(root/"adapter-versioning.xsh")],check=True)
elif phase=="control":
    for route in ("default","forced"):
        run("C-"+route,"C",route,control=True)
        for mode in "FEG": run(mode+"-"+route,mode,route)
    assert sha(receipt/"C-default/stdout")==sha(receipt/"C-forced/stdout")
    lines=(receipt/"C-default/stdout").read_text().splitlines()
    assert lines[1:-1]==[n for n,_,_ in manifest] and json.loads(lines[-1])["objects"]==64 and json.loads(lines[-1])["rows"]==19850
    baseline=receipt/"F-default/stdout"
    assert all(sha(receipt/f"{mode}-{route}/stdout")==sha(baseline) for mode in "FEG" for route in ("default","forced"))
    rows=[json.loads(x) for x in baseline.read_text().splitlines()[:-1]]
    assert [x["name"] for x in rows]==[n for n,_,_ in manifest]
    print("actual rows",sum(x["rows"] for x in rows),"result",lines[-1],flush=True)
elif phase=="measure":
    expected=sha(receipt/"F-default/stdout")
    for kind in ("rss","stats"):
        for i,mode in enumerate("FEGGEF"):
            row=run(f"{kind}-{i}-{mode}",mode,sample=kind=="rss",stats=kind=="stats")
            assert row["sha256_stdout"]==expected,row
elif phase=="profile":
    expected=sha(receipt/"F-default/stdout")
    demand=json.loads((receipt/"C-default/stdout").read_text().splitlines()[-1])["demanded_rows"]
    for mode in "FEG":
        label="profile-"+mode
        row=run(label,mode,profile=True)
        assert row["sha256_stdout"]==expected
        p=json.loads((receipt/label/"profile.json").read_text())
        assert p["complete"] and p["execution_status"]==0
        matching=[x for x in p["sites"] if x["name"]=="row" and x["file"].endswith("/lab66_layout.xsh")]
        count=sum(x["calls"] for x in matching)
        counts={"mode":mode,"row_constructor_calls":count,"expected":dict(F=19850,E=0,G=demand)[mode],"sites":matching}
        (receipt/label/"row-count.json").write_text(json.dumps(counts,indent=2,sort_keys=True)+"\n")
        print(mode,counts["row_constructor_calls"],counts["expected"],flush=True)
        assert count==counts["expected"],counts
elif phase=="small":
    fixture=Path(sys.argv[7])
    shared=here.parent/"phase5_elf_header"
    assert sha(receipt/"F-default/stdout")==sha(receipt/"E-default/stdout")
    for arm in "AB":
        d=root/arm; d.mkdir()
        sp.run(["tar","xzf",source_tar,"--strip-components=1","-C",d],check=True)
        for part in ("home","tmp","cache"): (d/part).mkdir()
        if arm=="B":
            shutil.copyfile(source/"lab66_layout.xsh",d/"lab66_layout.xsh")
            shutil.copyfile(source/"src/elf/lab72_direct_reader.xsh",d/"src/elf/object.xsh")
            shutil.copyfile(source/"lab79_resolution.xsh",d/"lab79_resolution.xsh")
            shutil.copyfile(root/"adapter-symbols.xsh",d/"src/resolve/symbols.xsh")
            shutil.copyfile(source/"lab87_g.xsh",d/"lab87_g.xsh")
            shutil.copyfile(root/"adapter-versioning.xsh",d/"src/linker/versioning.xsh")
    with (receipt/"small-cli.log").open("wb") as log:
        sp.run(["sh",str(shared/"small-cli.sh"),str(root),str(binary),str(fixture)],stdout=log,stderr=sp.STDOUT,timeout=180,check=True)
else: raise ValueError(phase)
