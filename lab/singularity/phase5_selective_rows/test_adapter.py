#!/usr/bin/env python3
"""Actual restored-row adaptor, exact existing 225 ELF/reloc/emit + 108 resolver/version gate."""
import json,os,subprocess as sp,sys
from pathlib import Path
root,binary=map(Path,sys.argv[1:3])
shared=Path(__file__).resolve().parent.parent/"phase5_elf_header"
original=json.loads((shared/"ids.json").read_text())
extra=json.loads((Path(__file__).resolve().parent.parent/"phase5_column_resolution"/"resolver-ids.json").read_text())
selected=sorted(original+extra); assert len(original)==225 and len(extra)==108 and len(set(selected))==333
ids=root/"combined-test-ids.json"; ids.write_text(json.dumps(selected,indent=2)+"\n")
d=root/"B"
for mode in ("default","forced"):
 out=root/"receipt"/("adapter-tests-"+mode); out.mkdir()
 env=os.environ.copy(); env.pop("XSH_INTERNAL_TEST_FORCE_FRAMES",None)
 if mode=="forced": env["XSH_INTERNAL_TEST_FORCE_FRAMES"]="1"
 env.update(HOME=str(d/"home"),TMPDIR=str(d/"tmp"),XDG_CACHE_HOME=str(d/"cache"),XSH_PREPARED_CACHE="off",XSH_MODULE_PATH=str(d),PATH=f"{binary}:{env['PATH']}")
 cmd=["nice","-n","10",str(binary/"xsht"),"test","-j","2","--exact-ids-file",str(ids),"--events-jsonl",str(out/"events.jsonl")]
 p=sp.run(cmd,cwd=d,env=env,capture_output=True,timeout=180)
 (out/"stdout").write_bytes(p.stdout);(out/"stderr").write_bytes(p.stderr)
 events=[json.loads(x) for x in (out/"events.jsonl").read_text().splitlines()]
 end=events[-1]
 (out/"summary.json").write_text(json.dumps({"command":cmd,"rc":p.returncode,"result":end},sort_keys=True)+"\n")
 assert p.returncode==0
 assert events[0]["selected"]==selected
 assert end["selected"]==333 and end["completed"]==333 and end["status"]==0 and end["counts"]["passed"]==333 and all(v==0 for k,v in end["counts"].items() if k!="passed")
 cases=[x for x in events if x["event"]=="case_finished"]
 assert len(cases)==333 and {x["case_id"] for x in cases}==set(selected) and all(x["outcome"]=="passed" and x["reason"] is None for x in cases)
 print(mode, end["counts"],flush=True)
