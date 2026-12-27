#!/usr/bin/env python3
"""Exact guarded common-VM qualification and single-factor allocation arms."""
import hashlib,json,subprocess as sp,sys
from pathlib import Path
root,bin_path=map(Path,sys.argv[1:3])
stage=sys.argv[3]
def sha(data):return hashlib.sha256(data).hexdigest()
def invoke(label,route,cmd):
    p=root/label
    if p.exists():
        receipt=json.loads((p/"summary.json").read_text())
        assert receipt["rc"]==0 and receipt["guard"] is None and receipt["route"]==route,label
        assert sha((p/"stdout").read_bytes())==receipt["stdout_sha256"]
        assert sha((p/"stderr").read_bytes())==receipt["stderr_sha256"]
        assert receipt["command"][4:]==cmd[1:], (receipt["command"],cmd)
    else:
        sp.run([sys.executable,"guard.py",str(root),str(bin_path),label,route,*cmd],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    print(label,flush=True)
    return (p/"stdout").read_bytes()
if stage=="projection":
    invoke("data32-plans","default",["xsh","projection_plan_report.xsh","--","projection-data32.json"])
    invoke("data32-ir","default",["xsh","export_certificates.xsh","--","projection-data32.json"])
    for route in ("default","forced"):
        for file in sorted(Path(".").glob("projection-cases-*.json")):
            label="first-budget" if route=="default" and file.stem=="projection-cases-000" else f"budget-{route}-{file.stem}"
            invoke(label,route,["xsh","projection_compare.xsh","--",str(file)])
        invoke(f"budget-{route}-data32",route,["xsh","projection_compare.xsh","--","projection-data32.json"])
        for row in json.loads(Path("projection-data32.json").read_text()):
            p=root/"data32-source";p.mkdir(exist_ok=True)
            script=p/(row["id"]+".xsh")
            script.write_text(row["source"])
            stdout=invoke(f"reference-{route}-{row['id']}",route,["xsh",str(script)])
            assert stdout.decode()==row["reference_stdout"],row["id"]
elif stage=="prior":
    for manifest,prefix in (("batch-manifest.tsv",Path("/tmp/lab118-batches")),("result139-manifest.tsv",Path(".")),("schema-manifest.tsv",Path("."))):
        for line in Path(manifest).read_text().splitlines()[1:]:
            name,n,digest,*_=line.split("\t")
            file=prefix/(name+".json")
            assert sha(file.read_bytes())==digest and len(json.loads(file.read_bytes()))==int(n)
            stdout=invoke("prior-"+name,"default",["xsh","compare_modes.xsh","--",str(file)])
            assert b"errors=0" in stdout,stdout
elif stage=="economics":
    for n in (1,8):
        for mode in ("cert","probe","replace"):
            label=f"projection-alloc-{n}-{mode}"
            stats=root/label/"stats.json"
            stdout=invoke(label,"default",["xsht","runtime-stats","--json",str(stats),"projection_economics.xsh","--","projection-data32.json",mode,str(n)])
            d=json.loads(stats.read_text());assert d["tracking_active"] and d["status"]==0
            assert not (root/label/"stderr").read_bytes()
            assert f"executions={32*n}" in stdout.decode()
            assert f"eligible_build_reach={0 if mode=='cert' else 64*n}" in stdout.decode()
else:raise SystemExit("stage")
