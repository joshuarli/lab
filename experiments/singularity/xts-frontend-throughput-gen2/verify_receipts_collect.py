#!/usr/bin/env python3
"""Offline integrity and qualification verifier; no subprocess or network.

Call --seal only after the matrix, startup, v8 and external conformance controls
are present. Manifest covers every receipt file outside the disposable work
directory. A hash match alone cannot pass semantic or measurement checks.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tomllib
from types import SimpleNamespace
from pathlib import Path

from capture_qualification import source_commands
from gen2_matrix_collect import (need, read_json, digest, manifest, prepared_receipts,
    sample_semantic, metrics, verify_block, summary, orders, artifact_pins,
    CONSUMERS, SCALES, BUN_ROWS, FAIL_EXIT, bytes_only, verify_v8_headers,
    expected_regular, expected_regular_proc, expected_canonical_proc, bind_proc, normalized_bun_stdout, bun_specs, lib_closure)

ROWS={"consumer/"+r for r in CONSUMERS}|{"scaling/"+c+"/"+str(n) for c,ns in SCALES.items() for n in ns}|{"bun/"+n for n in BUN_ROWS}
ROLES={"main-a":"main","main-b":"main","252-a":"donor252","252-b":"donor252","gen2":"gen2"}
PHASES=("disabled","miss","first-hit","trusted-warm","lib-dom","dependency","dependency-content","corrupt-cache","cache-unwritable","missing-dependency")
BUN_DRIVER="8419916d9201e3485bbfdf670b59e4aa35b3ec3a9c01a3d15272b81cdd4a02b5"

def receipts_inventory(root):
    out={}
    for p in sorted(root.rglob("*")):
        rel=p.relative_to(root)
        if rel.parts[0]=="work" or rel.as_posix()=="RECEIPTS.sha256":
            continue
        need(not p.is_symlink(),f"symlink receipt {p}")
        if p.is_file():
            need("\n" not in rel.as_posix() and "\r" not in rel.as_posix(),"noncanonical path")
            out[rel.as_posix()]=digest(p)["sha256"]
        else:
            need(p.is_dir(),f"unsupported file {p}")
    return out

def check_manifest(root,seal=False):
    expected=receipts_inventory(root)
    p=root/"RECEIPTS.sha256"
    if seal:
        need(not p.exists(),"refuse to overwrite receipt seal")
        p.write_text("".join(f"{h}  {name}\n" for name,h in expected.items()))
    rows=p.read_text().splitlines()
    actual={}
    for line in rows:
        m=re.fullmatch(r"([0-9a-f]{64})  (.+)",line)
        need(m is not None,f"bad checksum line {line}")
        h,n=m.groups()
        need(n not in actual,"duplicate receipt checksum")
        actual[n]=h
    need(actual==expected,"receipt inventory or digest mismatch")

def process(p,root,expected):
    need(type(p["exit"]) is int and p["exit"]==expected and p["timed_out"] is False,"child status mismatch")
    need(all(type(p[k]) is int and p[k]>=0 for k in ("wall_ns","user_ns","sys_ns","max_rss_kib")),"invalid process metrics")
    need(p["wall_ns"]>0,"zero wall time")
    need(p["stdout"]==digest(root/"stdout") and p["stderr"]==digest(root/"stderr"),"raw stream hash mismatch")
    stored=read_json(root/"process.json")
    need(all(p[k]==stored[k] for k in stored),"process receipt differs from indexed sample")

def canonical_steps(trace,raw,expected,trust=False):
    need({p.name for p in trace.glob("*.json")} in ({f"{i}.json" for i in range(len(expected))},{"round.json",*(f"{i}.json" for i in range(len(expected)))}),"canonical step inventory")
    for i,p in enumerate(expected):
        r=read_json(trace/f"{i}.json")
        need(r["exit"]==p["exit"] and r["argv"]==p["argv"] and r["cwd"]==p["cwd"],"canonical child identity mismatch")
        need(all(r[k]==p[k] for k in ("wall_ns","user_ns","sys_ns")) and r["cpu_ns"]==p["user_ns"]+p["sys_ns"] and r["max_rss_bytes"]//1024==p["max_rss_kib"],"canonical metrics mismatch")
        for stream in ("stdout","stderr"):
            b=(raw/str(i)/stream).read_bytes()
            need(b.hex()==r[stream+"_hex"] and p[stream]=={"sha256":r[stream+"_sha256"],"bytes":r[stream+"_bytes"]},"canonical raw hex mismatch")
        rec=trace/f"{i}.prepared.jsonl"
        if trust:
            prepared_receipts(rec,1)
            need(rec.read_bytes()==(raw/f"prepared-{i}.jsonl").read_bytes(),"canonical trusted receipt copy mismatch")
            opts=[v.split("=",1)[1] for v in r["argv"] if v.startswith("XSH_PREPARED_CACHE_RECEIPT=")]
            need(len(opts)==1 and Path(opts[0]).name==rec.name and Path(opts[0]).parent.name==trace.name,"canonical receipt path mismatch")
        else:
            need(not rec.exists(),"warmups/stats/Bun cannot count as measured trusted")
    need(len(list(trace.glob("*.prepared.jsonl")))==(len(expected) if trust else 0),"canonical extra prepared receipts")
    if (trace/"round.json").exists():
        q=read_json(trace/"round.json")
        need(q["exit"]==0,"canonical round failed")
        for stream in ("stdout","stderr"):
            b=b"".join((raw/str(i)/stream).read_bytes() for i in range(len(expected)))
            need(q[stream+"_sha256"]==hashlib.sha256(b).hexdigest() and q[stream+"_bytes"]==len(b),"canonical aggregate mismatch")
        return q
    return None

def verify_resolved_check(path):
    doc=read_json(path)
    need(type(doc.get("unresolved")) is int and doc["unresolved"]==0,"offline unresolved check operations")

def stats(p,root,expected):
    process(p,root,expected)
    index=int(root.name)
    sp=root.parent/f"stats-{index}.json"
    need(p["stats_file"]==digest(sp),"raw stats digest")
    d=read_json(sp)
    need(d["status"]==expected and d["tracking_active"] is True,"runtime stats status")
    need(d["execution"]==p["execution"] and d["wall_time_ns"]["execution_exclusive"]==p["execution_exclusive_ns"],"stats raw fields mismatch")
    for k in ("alloc_count","alloc_bytes","peak_bytes","live_bytes"):
        need(type(d["execution"][k]) is int and d["execution"][k]>=0,"bad allocation count")
    need(d["cpu_time_ns"]["clock"]=="process_cpu" if "cpu_time_ns" in d else True,"unexpected stats clock")

def warmup_processes(where,steps,expected,prov,row,ordinal,role,trace=None):
    for n in range(2):
        folder=where/f"warm-{n}"
        records=[read_json(folder/str(i)/"process.json") for i in range(steps)]
        for i,p in enumerate(records):
            process(p,folder/str(i),expected)
            bind_proc(p,expected_canonical_proc(prov,row[4:],role,f"warm-{n}",i) if trace is not None else expected_regular_proc(prov,row,ordinal,role,f"warm-{n}",i))
        if trace is not None:
            canonical_steps(trace/f"warmup-{n}",folder,records)

def canonical_report(root,provenance,row,identity):
    q=read_json(root/"report.json")
    driver_proc=read_json(root/"driver/process.json")
    process(driver_proc,root/"driver",0)
    av=driver_proc["argv"]
    need(av[0]==provenance["tool_paths"]["xsh"] and av[1]==provenance["canonical_driver_path"] and av[2:5]==["--","--driver-path",av[1]] and "--rev" in av and av[av.index("--rev")+1]==identity["head"],"canonical actual invocation mismatch")
    tools=provenance["tool_paths"]
    evidence_root=Path(provenance["evidence_root"])
    if row is None:
        original=evidence_root/"startup"/root.name
        mode="startup"
    else:
        original=evidence_root/"samples"/("bun--"+row)/root.name
        mode="warm"
    expected=[tools["xsh"],provenance["canonical_driver_path"],"--","--driver-path",provenance["canonical_driver_path"],"--xsh",tools["xsh"],"--xsht",tools["xsht"],"--bun",tools["bun"],"--only",mode,"--rounds","1","--warmups","2","--rev",identity["head"],"--json",str(original/"report.json")]
    if row is not None:expected+=["--rows",row]
    need(av==expected,"canonical outer argv mismatch")
    expected_role=root.name.split("-",1)[1]
    need(driver_proc["cwd"]==provenance["arm_paths"][expected_role],"canonical outer cwd mismatch")
    need(driver_proc["env"]=={"PATH":f"{Path(tools['xsh']).parent}:/usr/bin:/bin","XSH_MODULE_PATH":".","TMPDIR":provenance["runner_work"]},"canonical outer environment mismatch")
    need(q["version"]==2 and q["tool"]=="xsh-bun-equivalent" and q["rounds"]==1 and q["warmups"]==2 and q["xts_rev"]==identity["head"],"canonical report identity")
    pins={v["name"]:{"sha256":v["sha256"],"bytes":v["bytes"]} for v in q["pins"]}
    for k in ("xsh","xsht","bun"):
        need(pins["tool:"+k]==provenance["tools"][k],"canonical executable pin")
    driver=[v for k,v in pins.items() if k.startswith("driver:")]
    need(driver==[provenance["canonical_driver"]] and driver[0]["sha256"]==BUN_DRIVER,"canonical driver pin")
    if row is not None:
        need(len(q["rows"])==1 and q["rows"][0]["row"]==row,"canonical row mismatch")
        need(q["rows"][0]["inputs"]==provenance["historical_bun_inputs"][row],"canonical historical input drift")
        return q["rows"][0]
    need(q["rows"]==[] and q["startup"]["rounds"]==1,"canonical startup")
    return q

def sample(root,r,prov,row,ordinal,role):
    where=root/"samples"/row.replace("/","--")/f"{ordinal:02d}-{role}"
    need(read_json(where/"sample.json")==r,"indexed sample mismatch")
    need(r["row"]==row and r["ordinal"]==ordinal and r["role"]==role and r["identity"]==prov["source_identities"][ROLES[role]],"sample identity")
    need(r["input_manifest"]==digest(where/"inputs.json"),"input manifest digest")
    inp=read_json(where/"inputs.json")
    if row.startswith("bun/"):
        _,_,_,pins=bun_specs(SimpleNamespace(work=Path(prov["runner_work"]),main=Path(prov["arm_paths"]["main-a"])))[row[4:]]
        need(set(inp["full"])==set(pins) and inp["canonical"]==prov["historical_bun_inputs"][row[4:]],"canonical input inventory")
        for i,pin in enumerate(pins):need(manifest(root/"input-snapshots"/row.replace("/","--")/str(i))==inp["full"][pin],"canonical raw input snapshot mismatch")
        for pin in inp["canonical"]:
            candidates=[(i,base) for i,base in enumerate(pins) if pin["name"].startswith(base+"/")]
            need(len(candidates)==1,"canonical input pin outside frozen roots")
            i,base=candidates[0]; rel=pin["name"][len(base)+1:]
            need(inp["full"][base][rel]=={"sha256":pin["sha256"],"bytes":pin["bytes"]},"canonical archived input bytes mismatch")
    else:
        need(manifest(root/"input-snapshots"/row.replace("/","--"))==inp,"regular input snapshot mismatch")
    for p in r["direct"]+r["stats"]:
        need(p["cwd"]==prov["arm_paths"][role],"sample actual cwd")
    expected=1 if row.split("/")[-1] in FAIL_EXIT else 0
    steps=4 if row=="bun/voxl-bundles" else 1
    need(len(r["direct"])==len(r["stats"])==steps,"wrong step geometry")
    for i,(p,s) in enumerate(zip(r["direct"],r["stats"])):
        process(p,where/"direct"/str(i),expected)
        stats(s,where/"stats"/str(i),expected)
        prepared_receipts(where/"direct"/f"prepared-{i}.jsonl",1)
        need(sample_semantic(p)==sample_semantic(s),"stats changes semantic output")
        if not row.startswith("bun/") and expected_regular(prov,row)[0][i][:2]==["check","--json"]:
            for folder in ("direct","stats"):
                verify_resolved_check(where/folder/str(i)/"stdout")
        for kind,rp in (("direct",p),("stats",s)):
            bind_proc(rp,expected_canonical_proc(prov,row[4:],role,kind,i) if row.startswith("bun/") else expected_regular_proc(prov,row,ordinal,role,kind,i))
    need(r["metrics"]==metrics(r["direct"]),"sample timing summary")
    need(r["artifacts"]==manifest(where/"artifacts"),"sample artifacts")
    need(r["allocations"]=={"alloc_count":sum(p["execution"]["alloc_count"] for p in r["stats"]),
        "alloc_bytes":sum(p["execution"]["alloc_bytes"] for p in r["stats"]),
        "peak_bytes":max(p["execution"]["peak_bytes"] for p in r["stats"]),
        "live_bytes_by_step":[p["execution"]["live_bytes"] for p in r["stats"]],
        "execution_exclusive_ns":sum(p["execution_exclusive_ns"] for p in r["stats"])},"allocation summary")
    if row.startswith("bun/"):
        need(r.get("canonical") is True,"Bun mirror not accepted as canonical")
        q=canonical_report(where,prov,row[4:],r["identity"])
        need(q["xts_warm_hit"] is True and q["xts_exit"]==q["bun_exit"]==0 and not q["skipped"],"unqualified canonical row")
        trace=where/"canonical-evidence"/row[4:]
        need({p.name for p in trace.iterdir()}=={"warmup-0","warmup-1","warm-0","runtime-stats","bun-0"},"canonical trace mode inventory")
        warmup_processes(where,steps,expected,prov,row,ordinal,role,trace)
        xt=canonical_steps(trace/"warm-0",where/"direct",r["direct"],trust=True)
        canonical_steps(trace/"runtime-stats",where/"stats",r["stats"])
        need(len(r["bun"])==steps,"Bun step count")
        for i,p in enumerate(r["bun"]):
            process(p,where/"bun"/str(i),0)
            bind_proc(p,expected_canonical_proc(prov,row[4:],role,"bun",i))
        need(r["bun_stdout_normalized"]==[normalized_bun_stdout((where/"bun"/str(i)/"stdout").read_bytes()) for i in range(steps)],"Bun timing-only normalization mismatch")
        bt=canonical_steps(trace/"bun-0",where/"bun",r["bun"])
        need(xt is not None and bt is not None,"missing measured artifact evidence")
        need(r["artifacts"]==artifact_pins(xt["artifacts"])==artifact_pins(q["xts_artifacts"])==manifest(where/"canonical-xts"/row[4:]),"canonical XTS artifact mismatch")
        need(r["bun_artifacts"]==artifact_pins(bt["artifacts"])==artifact_pins(q["bun_artifacts"])==manifest(where/"bun-artifacts")==manifest(where/"canonical-bun"/row[4:]),"canonical Bun artifact mismatch")
        need(r["bun_metrics"]==metrics(r["bun"]),"Bun metrics")
        for kind,rec in (("xts",xt),("bun",bt)):
            for stream in ("stdout","stderr"):
                for field in ("sha256","bytes"):
                    need(q[kind+"_"+stream+"_"+field]==rec[stream+"_"+field],"canonical row aggregate hash")
    else:
        warmup_processes(where,steps,expected,prov,row,ordinal,role)
        need(r["artifacts"]==manifest(where/"stats-artifacts"),"allocation-run artifact mismatch")

def cache(root,prov):
    lib=root/"input-snapshots/library"
    need(manifest(lib)==prov["lib"],"actual original declaration corpus bytes mismatch")
    need(lib_closure(lib,["es2022","dom","dom.iterable"])==prov["lib_closures"]["dom"] and lib_closure(lib,["es2022","webworker"])==prov["lib_closures"]["webworker"],"actual declaration closures mismatch")
    croot=root/"cache-v8"
    dom=croot/"mutation-lib-dom/lib.dom.d.ts";dep=croot/"mutation-dependency/lib.es5.d.ts";sentinel=croot/"mutation-dependency-content/lib.webworker.importscripts.d.ts"
    need(dom.read_bytes()==(lib/"lib.dom.d.ts").read_bytes()+b"\ndeclare const __gen2DominvalidationSentinel: number;\n","DOM mutation bytes mismatch")
    need(dep.read_bytes()==b'/// <reference lib="webworker.importscripts" />\n'+(lib/"lib.es5.d.ts").read_bytes(),"dependency mutation bytes mismatch")
    need(sentinel.read_bytes()==(lib/"lib.webworker.importscripts.d.ts").read_bytes()+b"\ndeclare const __gen2DependencySentinel: number;\n","dependency content mutation bytes mismatch")
    expected_lib=prov["lib"].copy()
    ledger=read_json(root/"cache-v8/ledger.json")
    need(set(ledger)==set(PHASES),"cache phase geometry")
    for i,p in enumerate(PHASES):
        if p=="lib-dom":expected_lib["lib.dom.d.ts"]=digest(dom)
        if p=="dependency":expected_lib["lib.es5.d.ts"]=digest(dep)
        if p=="dependency-content":expected_lib["lib.webworker.importscripts.d.ts"]=digest(sentinel)
        if p=="missing-dependency":del expected_lib["lib.webworker.importscripts.d.ts"]
        arms=ledger[p]
        need(set(arms)=={"main","donor252","gen2"},"cache arm geometry")
        for a,r in arms.items():
            d=root/"cache-v8"/p/a
            need(read_json(d/"receipt.json")==r and r["phase"]==p and r["arm"]==a,"cache receipt identity")
            process(r["process"],d/"process",2 if p=="missing-dependency" else 0)
            original=Path(prov["evidence_root"])/"cache-v8"/p/a
            w=Path(prov["runner_work"])/"cache-v8"
            tool=prov["tool_paths"]["xsh"]
            role={"main":"main-a","donor252":"252-a","gen2":"gen2"}[a]
            env={"PATH":f"{Path(tool).parent}:/usr/bin:/bin","XSH_MODULE_PATH":".","TMPDIR":prov["runner_work"],"XSH_PREPARED_CACHE":str(w/("prep-"+a)),"XTS_ENV_CACHE":"" if p=="disabled" else str(w/"not-a-cache-directory/nested") if p=="cache-unwritable" else str(w/("env-"+a)),"XTS_LIB_DIR":str(w/"lib"),"XSH_PREPARED_CACHE_RECEIPT":str(original/"prepared.jsonl")}
            bind_proc(r["process"],([tool,"src/xts.xsh","check","--json",str(w/"project")],prov["arm_paths"][role],env))
            prepared_receipts(d/"prepared.jsonl",1)
            need(r["prepared_receipt"]==digest(d/"prepared.jsonl"),"v8 prepared proof bytes mismatch")
            need(r["library"]==expected_lib and r["project"]==manifest(croot/"project"),"v8 phase observed input bytes mismatch")
            before,after=r["before"],r["after"]
            if i>0:
                prior=ledger[PHASES[i-1]][a]
                need((r["before_corruption"] if p=="corrupt-cache" else before)==prior["after"],"cache phase inventory discontinuity")
                previous_lib=prior["library"]
                current=r["library"]
                changed={n for n in set(previous_lib)|set(current) if previous_lib.get(n)!=current.get(n)}
                expected_changes={"lib-dom":{"lib.dom.d.ts"},"dependency":{"lib.es5.d.ts"},"dependency-content":{"lib.webworker.importscripts.d.ts"},"missing-dependency":{"lib.webworker.importscripts.d.ts"}}.get(p,set())
                need(changed==expected_changes,"cache mutation did not change exactly targeted library bytes")
            need(r["library"]==arms["main"]["library"] and r["project"]==arms["main"]["project"],"cache cross-arm input drift")
            if after:
                need(bytes_only(after)==manifest(d/"cache"),"cache raw bytes mismatch")
                verify_v8_headers(d/"cache")
            else:
                need(not (d/"cache").exists(),"unexpected cache bytes")
            need(bytes_only(after)==bytes_only(arms["main"]["after"]),"cross-arm cache bytes differ")
            need(sample_semantic(r["process"])==sample_semantic(arms["main"]["process"]),"cache cross-arm result mismatch")
            if p!="missing-dependency":
                need(sample_semantic(r["process"])==sample_semantic(ledger["disabled"][a]["process"]),"cache differs from disabled")
                verify_resolved_check(d/"process"/"stdout")
            if p=="disabled":
                need(before==after=={},"disabled cache was used")
            elif p=="miss":
                need(before=={} and after,"missing cold cache")
            elif p in ("first-hit","trusted-warm","cache-unwritable","missing-dependency"):
                need(before==after,"warm cache identity changed")
                if p=="cache-unwritable":
                    need(r["blocked_cache_sentinel"]==digest(d/"blocked-cache-sentinel"),"cache failure sentinel mismatch")
            elif p in ("lib-dom","dependency","dependency-content"):
                new=set(after)-set(before)
                need(any(n.startswith("stdlib-types-") for n in new) and any(n.startswith("stdlib-env-") for n in new),"cache invalidation missing")
            elif p=="corrupt-cache":
                need(bytes_only(before)!=bytes_only(after)==bytes_only(r["before_corruption"]),"corrupt cache did not heal")
            sel=r.get("selected")
            if p not in ("disabled","cache-unwritable","missing-dependency"):
                need(sel and "lib.dom.d.ts" in sel["names"] and "lib.es5.d.ts" in sel["names"],"selected library geometry")
                text="xts-stdlib-env-v8\n"+"".join(n+":"+r["library"][n]["sha256"]+"\n" for n in sel["names"])
                key=hashlib.sha256(text.encode()).hexdigest()
                need(key==sel["key"] and all(f"stdlib-{k}-{key}.json" in after for k in ("types","env")),"selected cache key mismatch")
                if p in ("dependency","dependency-content"):
                    need("lib.webworker.importscripts.d.ts" in sel["names"],"known transitive dependency wasn't followed")
                if p in ("miss","first-hit","trusted-warm","lib-dom"):
                    need("lib.webworker.importscripts.d.ts" not in sel["names"],"dependency was already selected")
    return True

def verify_source_receipts(q,g,prov,phase):
    checkout=g["tested_checkout"]
    tools=prov["tool_paths"]
    entry=str(Path(tools["xsh"]).parent/"buildlib/buildlib.xsh")
    need(g["buildlib_entrypoint"]==entry,"unbound Buildlib entrypoint path")
    env={"PATH":f"{Path(tools['xsh']).parent}:/usr/bin:/bin","XSH_MODULE_PATH":".","TMPDIR":str(Path(checkout)/".work/tmp")}
    need(g["environment"]==env,"qualification environment mismatch")
    records=g["source_"+phase]
    commands=source_commands(checkout,tools["xsh"],tools["xsht"],entry)
    need(set(records)==set(commands),"source-bound gate inventory")
    for k,argv in commands.items():
        d=q/("source-"+phase)/k
        p=records[k]
        process(p,d,0)
        bind_proc(p,(argv,checkout,env))
        need((d/"stderr").read_bytes()==b"","source gate stderr")
        raw=(d/"stdout").read_bytes()
        if k in ("head","tree"):
            need(raw==(prov["source_identities"]["gen2"][k]+"\n").encode(),"actual qualification checkout identity mismatch")
        elif k=="status":
            need(all(l.startswith(b"?? .work/") for l in raw.splitlines()),"actual qualification checkout dirty")
        elif k=="ignored":
            need(all(l.startswith(b".work/") for l in raw.splitlines()),"ignored source file may affect qualification")
        elif k=="config":
            need(raw==(q/"buildlib.toml").read_bytes(),"actual committed config differs from archived")
        elif k=="scanner":
            need(raw==(q/"scanner-original.xsh").read_bytes(),"actual committed scanner differs from archive")
        elif k=="buildlib":
            need(raw==f"{digest(q/'buildlib.xsh')['sha256']}  {entry}\n".encode(),"executed Buildlib entrypoint digest mismatch")
        elif k in ("xsh","xsht"):
            need(raw==f"{prov['tools'][k]['sha256']}  {tools[k]}\n".encode(),"actual qualification tool digest mismatch")
    return env

def gates(root,prov):
    q=root/"qualification"
    g=read_json(q/"gates.json")
    need(g["identity"]==prov["source_identities"]["gen2"] and g["all_passed"] is True,"gate candidate identity or result")
    for phase in ("before","after"):
        env=verify_source_receipts(q,g,prov,phase)
    need(digest(q/"buildlib.toml")["sha256"]=="2e27311842d95ad0ecd4a4e00bafade4f5b8f7dfd412845731df87cde71e58c5","candidate buildlib profile changed")
    need(digest(q/"buildlib.xsh")["sha256"]=="65b2a8b1b42695d7bc80947ad930e3c74df08329f95f098834dce8cc55f624fe","Buildlib entrypoint changed")
    cfg=tomllib.loads((q/"buildlib.toml").read_text())
    expected=set(cfg["profiles"]["conformance"]["checks"])
    need(len(expected)==46,"conformance denominator")
    closure=set(expected)
    pending=list(expected)
    while pending:
        key=pending.pop()
        for dep in cfg["checks"][key].get("needs",[]):
            if dep not in closure:
                closure.add(dep)
                pending.append(dep)
    need(closure==expected|{"check","native"},"unexpected conformance prerequisite closure")
    conf=read_json(q/"conformance.json")
    tools=prov["tool_paths"]
    checkout=g["tested_checkout"]
    cp=g["conformance"]
    process(cp,q/"conformance-process",0)
    bind_proc(cp,([tools["xsh"],g["buildlib_entrypoint"],"check","conformance","--json"],checkout,env))
    need(cp["stdout"]==digest(q/"conformance.json"),"actual conformance raw output mismatch")
    need(conf["target"]["cwd"]==checkout and conf["target"]["tool_target"]==prov["host"]["machine"]+"-unknown-linux-musl" and conf["profile"]=="conformance" and conf["operation"]=="check" and conf["ready"] is True,"conformance not ready")
    names=[r["name"] for r in conf["results"]]
    need(len(names)==len(closure)==48 and set(names)==closure and all(r["state"]=="passed" for r in conf["results"]),"conformance missing/failing row")
    commands={"check":[tools["xsht"],"check","src","dev","tests","bench"],
              "commonjs":[tools["xsh"],"tests/commonjs.xsh"],
              "scanner_negative":[tools["xsh"],"tests/frontend_throughput.xsh"],
              "scanner_restored":[tools["xsh"],"tests/frontend_throughput.xsh"]}
    for k,argv in commands.items():
        p=g[k]
        process(p,q/k,3 if k=="scanner_negative" else 0)
        bind_proc(p,(argv,checkout,env))
    orig=(q/"scanner-original.xsh").read_bytes(); mut=(q/"scanner-mutated.xsh").read_bytes(); restored=(q/"scanner-restored.xsh").read_bytes()
    need(orig==restored and hashlib.sha256(orig).hexdigest()=="480acd19bbbc6da2cdfe61d0ce731794ed9f9ba8bad194d7c16ed930d0d83ff9","scanner original/restored differs from exact witness")
    lut=re.search(rb"const fast_class = \[\n(.*?)\n\]",orig,flags=re.S)
    need(lut is not None,"scanner fast_class LUT absent")
    nums=list(re.finditer(rb"\d+",lut.group(1)))
    need(len(nums)==128 and nums[97].group()==b"2","scanner LUT witness wrong")
    offset=lut.start(1)+nums[97].start()
    need(mut==orig[:offset]+b"1"+orig[offset+1:],"scanner mutation is not exactly ASCII a class 2→1")
    need(hashlib.sha256(mut).hexdigest()=="644005564a2178888435207fd2e1654e1838d85d14e2097d7b687418c699739a","scanner mutant bytes differ")
    diagnostic=(q/"scanner_negative/stderr").read_text(errors="replace")+"\n"+(q/"scanner_negative/stdout").read_text(errors="replace")
    need("line-separators: tape/bytewise token streams diverge" in diagnostic and "punct|0|1|a" in diagnostic and "word|0|1|a" in diagnostic,"wrong scanner negative-control diagnostic")
    return True

INDEPENDENT_CACHE_CONTROL={
    "disk-end.txt":"de0a4af25016090f20ef28862e45da82e5ee2f4f29cd728f698c769c7fd44aec",
    "disk-start.txt":"15816932e5abd9a2936f1e763ca66ec227acbc188b56832b0ac224caa95444ce",
    "exit-code":"9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa",
    "finished":"5d91f28cf73e19391c6130834d14658024c7ac90826db8acae80b64e876372d3",
    "independent-verification-exit-code":"9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa",
    "independent-verification.log":"c9919bf9eaac14d852e47e77d7f9927c6f7f247464a280001fc6cd4e2e53cc44",
    "mode.txt":"21a4f3941b76c1e4a52715e3aef89215e5655c1a2e7000a9a758e218ee026281",
    "raw-evidence-seal.json":"c94a13e63dce60f319a7b97d6fc735e76157902d97ba1f6ca452b6217bb19826",
    "started":"74b5cb26fa54ff29096568a4d0adf1bb2b8439a825127a25112538057de34f65",
    "stderr.log":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "stdout.log":"c452ba294fb5af8555fd21bab121d0b0f563c3c8c48aba4e0a6fc69b78d18167",
}
INDEPENDENT_CACHE_LABEL={
    "scope":"independent-cache-correctness",
    "collector_performed_cache_phases":False,
    "original_provenance_sha256":"ee3219c15ca3da3410af5b5e41d2319fdbaaae4af9cb5a4685ff96178049fe76",
    "original_raw_seal_sha256":"c94a13e63dce60f319a7b97d6fc735e76157902d97ba1f6ca452b6217bb19826",
    "original_ledger_sha256":"d30cf80e8653dfa2db91683838599db658e6ee43f7b340996e90fc7944c18423",
    "verification":"v5 cache and gates PASS; not collector performance evidence"
}
def verify_independent_cache_scope(root,prov):
    """Bind the separately executed, previously qualified cache-only scope.

    Original provenance and absolute process paths are preserved, not rewritten
    to the collector directory. Every raw file from the independent 561-file
    seal and all actual control files must match exactly. Delegate the content,
    phase lifecycle and source gates to unchanged v5 verifier implementation.
    """
    import verify_receipts as strict_v5
    need(digest(Path(strict_v5.__file__))["sha256"]=="36ca71a3d343bdc2fd9aee464d7cdd602f1cbf42cc81c2e47445565b64473c32","independent scope v5 verifier changed")
    scope=root/"independent-cache-v8"
    control=root/"independent-cache-control"
    label=root/"independent-cache-scope.json"
    need(label.is_file() and not label.is_symlink() and read_json(label)==INDEPENDENT_CACHE_LABEL,"independent cache scope label mismatch")
    need(scope.is_dir() and not scope.is_symlink() and control.is_dir() and not control.is_symlink(),"independent cache scope/control anchor is not a real directory")
    expected_top={"cache-v8","input-snapshots","qualification","provenance.json"}
    need({p.name for p in scope.iterdir()}==expected_top,"independent cache scope contains extra or missing roots")
    for p in scope.iterdir():
        need(not p.is_symlink() and (p.is_file() if p.name=="provenance.json" else p.is_dir()),"independent cache scope root is not expected regular file/directory")
    need({p.name for p in control.iterdir()}==set(INDEPENDENT_CACHE_CONTROL),"independent cache control contains extra or missing files")
    need(all(p.is_file() and not p.is_symlink() for p in control.iterdir()),"independent cache control root is not a regular file")
    need(receipts_inventory(control)==INDEPENDENT_CACHE_CONTROL,"independent cache control evidence mismatch")
    seal=read_json(control/"raw-evidence-seal.json")
    need(set(seal)=={"files","mode","no_full_matrix_pass"} and seal["mode"]=="independent-cache-correctness" and seal["no_full_matrix_pass"] is True,"wrong independent scope seal")
    need(len(seal["files"])==561 and receipts_inventory(scope)==seal["files"],"independent cache raw file inventory/digest mismatch")
    expected_dirs={p.as_posix() for f in seal["files"] for p in Path(f).parents if p!=Path(".")}
    actual_dirs={p.relative_to(scope).as_posix() for p in scope.rglob("*") if p.is_dir()}
    need(actual_dirs==expected_dirs,"independent cache extra/missing directory")
    need(not any(p.is_dir() for p in control.rglob("*")),"independent cache control has extra directories")
    need(digest(scope/"provenance.json")["sha256"]==INDEPENDENT_CACHE_LABEL["original_provenance_sha256"],"original cache provenance mismatch")
    need(digest(scope/"cache-v8/ledger.json")["sha256"]==INDEPENDENT_CACHE_LABEL["original_ledger_sha256"],"original cache phase ledger mismatch")
    cprov=read_json(scope/"provenance.json")
    need(cprov["driver"]["sha256"]=="ee06fb9ad65dfa054e416082b030138bd28da80ead508b99765da1457107ddf4","cache was not performed by strict original runner")
    for k in ("source_identities","tools","tool_paths","arm_paths","lib","lib_closures","external_paths","historical_bun_inputs","stage_driver","canonical_driver","canonical_driver_path"):
        need(cprov[k]==prov[k],f"independent cache/collector identity mismatch: {k}")
    # The whole-run and independently archived offline exits are raw bound
    # by the control hashes above, not inferred from a prose status.
    need((control/"exit-code").read_bytes()==b"0\n" and (control/"independent-verification-exit-code").read_bytes()==b"0\n","independent cache process did not pass")
    need(strict_v5.cache(scope,cprov) and strict_v5.gates(scope,cprov),"independent cache/source verification failed")
    need(manifest(root/"qualification")==manifest(scope/"qualification"),"collector conformance copy differs from independently verified source gate")
    return True

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("--seal",action="store_true")
    args=ap.parse_args()
    root=args.root.resolve()
    if not args.seal:
        check_manifest(root)
    prov=read_json(root/"provenance.json")
    rounds=prov["rounds"]
    need(type(rounds) is int and 3<=rounds<=10,"round count")
    need(prov["canonical_driver"]["sha256"]==BUN_DRIVER,"wrong canonical v3 driver")
    need(prov["source_identities"]["main"]=={"head":"ca65e6cb88f213a00456235acb3d174c1d4e03c5","tree":"72891b940c2c2c6a0a85e13d4d1d701394c52ffc"} and prov["source_identities"]["donor252"]["tree"]=="734ec240381899814ddf3d724475494c5d868862","frozen XTS source pin mismatch")
    need(prov["source_identities"]["stuff"]=={"head":"cb1fbe765cdc752431bc6ddb38ac365ca6854d7b","tree":"9e93174fae6ca3b28f811ad114923632547c65e4"} and prov["source_identities"]["voxl"]=={"head":"58215336325085092f826e8ab132e35c474731e0","tree":"45da9f51477c4c19eec842dd5417e61a30e1c0e5"},"external repo pin mismatch")
    need(prov["host"]["system"]=="Linux","invalid measurement OS")
    exact={
        "x86_64":{"xsh":{"bytes":31745000,"sha256":"a0a332d49c2f89129bb878865d9ae92c9e448893d992ff4a3bb37f01cc5a5ca1"},"xsht":{"bytes":47880808,"sha256":"3c94380c0c9ec8f32a25b1bce88938febc6a9f2220d483634c6dec9ed5daacee"},"bun":{"bytes":159201928,"sha256":"323303f7f3d43ff465f76d452a6a3a4a95c1493f76a4441b3f819f9a4e197f63"}},
        "aarch64":{"xsh":{"bytes":25093192,"sha256":"5522a8d7e810f9d28ec66a7238daa9e19870a2784f02109a15c37c506bc3dfc3"},"xsht":{"bytes":35904712,"sha256":"d4b7d73f199bb9ed7034f509ed97dbc342875adde38c1be1c4d3b3dcfa0b950c"},"bun":{"bytes":142603096,"sha256":"7f88e16aa5cf5a683d25b6896d10f1c9bd3d3c060055f668c309904da4d04a29"}}
    }
    need(prov["tools"]==exact[prov["host"]["machine"]],"frozen binary executable mismatch")
    need(prov["stage_driver"]["sha256"]=="9b7f42767d2c575df6b506ce7c15571bb856e40ac17998ff3ba6ffce4ad96bb4","frozen staging helper mismatch")
    import gen2_matrix_collect, gen2_matrix
    need(prov["assessment_policy"]=="strict-aa-collect-v1" and prov["strict_reference_driver"]==digest(Path(gen2_matrix.__file__)) and prov["strict_reference_driver"]["sha256"]=="ee06fb9ad65dfa054e416082b030138bd28da80ead508b99765da1457107ddf4","original strict reference mismatch")
    need(prov["driver"]==digest(Path(gen2_matrix_collect.__file__)),"collector source not tied to verification source")
    need(hashlib.sha256(json.dumps(prov["historical_bun_inputs"],sort_keys=True,separators=(",",":")).encode()).hexdigest()=="e833c45b151ab023b7c3a70eea701f6707803ad20a07395de06828f13268102b","historical Bun pin set mismatch")
    need(prov["lib_closures"]=={"dom":{"files":59,"sha256":"e386a0cbffce5eba1f2c914635ebe65898a3f9061ca8dc01caf3cc5926019edc"},"webworker":{"files":58,"sha256":"b3ec77a13c2f901519906339d20853f6890394c386830a74b92eb9dd54c6b605"}},"declaration corpus mismatch")
    result=read_json(root/"summary.json")
    need(set(result)==ROWS,"incomplete 12/15/10 row matrix")
    need({p.name for p in (root/"samples").iterdir()}=={row.replace("/","--") for row in ROWS},"unexpected or missing sample root")
    need({p.name for p in root.glob("block-*.json")}=={"block-"+row.replace("/","--")+f"-{i:02d}.json" for row in ROWS for i in range(rounds)},"unexpected or missing block index")
    for row in ROWS:
        need({p.name for p in (root/"samples"/row.replace("/","--")).iterdir()}=={f"{i:02d}-{role}" for i in range(rounds) for role in ROLES},"unexpected or missing role sample")
    need({p.name for p in (root/"startup").iterdir()}=={f"{i:02d}-{role}" for i in range(rounds) for role in ROLES},"startup inventory")
    for row in sorted(ROWS):
        blocks=[]
        for ordinal,order in enumerate(orders(rounds)):
            b=read_json(root/("block-"+row.replace("/","--")+f"-{ordinal:02d}.json"))
            need(b["order"]==list(order) and [r["role"] for r in b["records"]]==list(order),"interleave order mismatch")
            for role,r in zip(order,b["records"]):
                sample(root,r,prov,row,ordinal,role)
            need(b["assessment"]==verify_block(row,b["records"]),"block eligibility assessment mismatch")
            blocks.append(b["records"])
        need(summary(row,blocks)==result[row],"derived performance summary mismatch")
    for i,order in enumerate(orders(rounds)):
        for role in order:
            d=root/"startup"/f"{i:02d}-{role}"
            canonical_report(d,prov,None,prov["source_identities"][ROLES[role]])
            p=read_json(d/"bun/0/process.json")
            process(p,d/"bun/0",0)
            bind_proc(p,expected_canonical_proc(prov,"startup",role,"bun",0))
            q=canonical_steps(d/"canonical-evidence/startup/0",d/"bun",[p])
            need(q and artifact_pins(q["artifacts"])==manifest(d/"canonical-startup/out"),"startup artifact mismatch")
    need(verify_independent_cache_scope(root,prov),"independent cache scope failed")
    gates(root,prov)
    print("Independent cache correctness evidence verified; collector did not execute cache phases")
    # Seal only after all evidence integrity and semantic gates passed; refuse
    # to report ALL CHECKS PASSED if timing is contaminated or small-project
    # non-regression hasn't been established. x86 results remain informational.
    if args.seal:
        check_manifest(root,True)
    unresolved=[]
    for row,r in result.items():
        if r["classification"]!="eligible":
            reasons=[]
            if not all(b["allocation_clean"] for b in r["noise"]):reasons.append("A/A allocation mismatch")
            if not all(b["timing_clean"] for b in r["noise"]):reasons.append("XTS A/A timing contaminated")
            if row.startswith("bun/") and not all(b["bun_timing_clean"] for b in r["noise"]):reasons.append("Bun A/A timing contaminated")
            unresolved.append(row+": "+", ".join(reasons))
        if row.startswith("bun/") and r["bun_over_xts_warm"] is None:
            unresolved.append(row+": Bun A/A timing contaminated")
        if r["original_small_nonregression_gate"] is False:
            unresolved.append(row+": small-project non-regression not established")
        if not r["full_original_row_gate"] and r["classification"]=="eligible" and r["original_small_nonregression_gate"] is not False:
            unresolved.append(row+": full original row gate not established")
    if unresolved:
        print("SEMANTIC/INTEGRITY GATES PASS; PERFORMANCE INCONCLUSIVE OR REGRESSION:",*unresolved,sep="\n")
        return 2
    if prov["host"]["machine"]!="aarch64":
        print("OFFLINE RECEIPTS VERIFIED; Linux x86_64 informational, ARM64/native shipping qualification held")
        return 2
    print("ALL CHECKS PASSED (Linux arm64 interpreted matrix; native distribution is separate)")
    return 0

if __name__=="__main__":
    sys.exit(main())
