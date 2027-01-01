#!/usr/bin/env python3
"""Prospectively frozen 5-pair same-context allocation diagnostic.

This is not a matrix or a performance comparison. All ten independent stats
processes have identical program argv, cwd, env and fixed stats/cache/output
paths. Raw outputs copied outside process only after exit. Failed original
matrix untouched; its parse50 bytes/output are a fixed oracle.
"""
from __future__ import annotations
import argparse
import hashlib
import shutil
import sys
from pathlib import Path

from gen2_matrix import need, proc, digest, manifest, fresh, provenance, read_json, write_json

MAIN={"head":"ca65e6cb88f213a00456235acb3d174c1d4e03c5","tree":"72891b940c2c2c6a0a85e13d4d1d701394c52ffc"}
XSHT_SHA="3c94380c0c9ec8f32a25b1bce88938febc6a9f2220d483634c6dec9ed5daacee"
INPUT_PIN="f5d828ea43ce37a49963ed59a6dba8a8543f3a035cc6dcb72c267355c5e3a1f3"
STDOUT={"bytes":2,"sha256":"4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865"}
STDERR={"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}
ARTIFACT={"input.js":{"bytes":1503,"sha256":"233f5d1c42dd7d30c8fb58bedc9fc8b977b5be655d80d8d786671a03421b5e86"}}

def main():
    ap=argparse.ArgumentParser()
    for k in ("main","xsht","failed","out"):
        ap.add_argument("--"+k,type=Path,required=True)
    a=ap.parse_args()
    for k in ("main","xsht","failed","out"):
        setattr(a,k,getattr(a,k).resolve())
    need(provenance(a.main)==MAIN,"wrong or dirty pristine source")
    need(digest(a.xsht)=={"bytes":47880808,"sha256":XSHT_SHA},"wrong pinned xsht")
    old=a.failed/"samples/scaling--parse_calls_transpile--50/00-main-a"
    need(digest(old/"inputs.json")["sha256"]==INPUT_PIN,"failed witness input manifest pin")
    expected=read_json(old/"inputs.json")
    need(manifest(a.failed/"input-snapshots/scaling--parse_calls_transpile--50")==expected,"failed witness input bytes differ")
    a.out.mkdir(parents=True,exist_ok=False)
    work=a.out/"work";work.mkdir()
    inp=work/"input";shutil.copytree(a.failed/"input-snapshots/scaling--parse_calls_transpile--50",inp)
    need(manifest(inp)==expected,"diagnostic input copy differs")
    target=work/"output"
    stat=work/"stats.json"
    cache=work/"prepared"
    env={"PATH":f"{a.xsht.parent}:/usr/bin:/bin","TMPDIR":str(work),
         "XSH_MODULE_PATH":".","XSH_PREPARED_CACHE":str(cache),"XTS_ENV_CACHE":"","XTS_LIB_DIR":""}
    argv=[str(a.xsht),"runtime-stats","--json",str(stat),"src/xts.xsh","--","transpile","--script",str(inp),str(target),"input.ts"]
    write_json(a.out/"plan.json",{"identity":MAIN,"xsht":digest(a.xsht),"input":expected,"argv":argv,"cwd":str(a.main),"env":env,
        "pairs":5,"per_child_timeout_s":120,"outer_timeout_s":900,
        "oracle":{"stdout":STDOUT,"stderr":STDERR,"artifacts":ARTIFACT},
        "note":"Identical ten stats processes; no prepared hit claim, no candidate performance comparison."})
    pairs=[]
    for pair in range(5):
        observations=[]
        for label in ("a","b"):
            out=a.out/f"pair-{pair:02d}"/label
            out.mkdir(parents=True)
            fresh(target)
            stat.unlink(missing_ok=True)
            p=proc(argv,a.main,env,out/"process",timeout=120)
            need(p["argv"]==argv and p["cwd"]==str(a.main) and p["env"]==env,"child invocation drift")
            need(p["exit"]==0 and not p["timed_out"],"diagnostic child failure")
            need(p["stdout"]==STDOUT and p["stderr"]==STDERR and manifest(target)==ARTIFACT,"diagnostic semantic oracle mismatch")
            need(manifest(inp)==expected and provenance(a.main)==MAIN,"source/input drift")
            shutil.copyfile(stat,out/"stats.json")
            shutil.copytree(target,out/"artifacts")
            raw=read_json(out/"stats.json")
            need(raw["status"]==0 and raw["tracking_active"] is True,"stats tracking/status mismatch")
            ex=raw["execution"]
            for k in ("alloc_count","alloc_bytes","live_bytes","peak_bytes"):
                need(type(ex[k]) is int and ex[k]>=0,"invalid allocation counter")
            r={"pair":pair,"label":label,"process":p,"stats_file":digest(out/"stats.json"),"execution":ex,
               "construction":raw["construction"],"controller":raw["controller"],"workers":raw["workers"],
               "wall_time_ns":raw["wall_time_ns"],"cpu_time_ns":raw.get("cpu_time_ns"),"artifacts":ARTIFACT}
            write_json(out/"receipt.json",r)
            observations.append(r)
        a1,b1=observations
        result={"pair":pair,"records":observations,"equal_execution_allocations":all(a1["execution"][k]==b1["execution"][k] for k in ("alloc_count","alloc_bytes")),
                "deltas":{k:b1["execution"][k]-a1["execution"][k] for k in ("alloc_count","alloc_bytes","peak_bytes","live_bytes")}}
        write_json(a.out/f"pair-{pair:02d}/pair.json",result)
        pairs.append(result)
        print("diagnostic pair",pair,result["equal_execution_allocations"],result["deltas"],flush=True)
    need(provenance(a.main)==MAIN and manifest(inp)==expected,"terminal source/input drift")
    records=[r for b in pairs for r in b["records"]]
    ranges={k:[min(r["execution"][k] for r in records),max(r["execution"][k] for r in records)] for k in ("alloc_count","alloc_bytes","peak_bytes","live_bytes")}
    summary={"pairs":5,"records":10,"allocation_ranges":ranges,"pair_equality":[b["equal_execution_allocations"] for b in pairs],
       "construction_equal":all(r["construction"]==records[0]["construction"] for r in records),
       "controller_equal":all(r["controller"]==records[0]["controller"] for r in records),
       "note":"Descriptive same-context allocation variation only; no threshold or performance qualification decision."}
    write_json(a.out/"summary.json",summary)
    print("same-context diagnostic complete",summary,flush=True)
    return 0

if __name__=="__main__":
    sys.exit(main())
