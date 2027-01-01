#!/usr/bin/env python3
"""Serial, paired qualification for the Gen-2 donor, collect-and-classify variant.
Imports frozen #253 staging helpers. Strict A/A allocation equality is retained
as an eligibility gate; mismatch is recorded as inconclusive rather than ending
the independent row collection. Semantic mismatches still stop immediately.

All work is in a new caller-supplied evidence directory. The original driver is
kept unmodified for historical receipts; this runner exposes every actual step.
No timing claim is inferred from the prior single-run receipts.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import os
import platform
import re
import shutil
import signal
import statistics
import subprocess
import tempfile
import threading
import time
import tomllib
from types import SimpleNamespace
from pathlib import Path

import xts_scaling_and_perf as old

CONSUMERS = (
    "mitt-check-clean", "tinyspy-check-clean", "voxl-page-real-check",
    "voxl-worker-real-check", "voxl-worklet-real-check", "stuff-check-clean",
    "stuff-check-entry-ctrl", "stuff-check-coord-ctrl", "stuff-worker-transpile",
    "stuff-dashboard-transpile", "stuff-catalog-bundle", "voxl-bundle-client",
)
SCALES = {
    "parse_calls_transpile": [50, 100, 200, 400],
    "check_body_spans": [25, 50, 100, 200],
    "check_multi_module": [1, 2, 4, 8],
    "emit_sourcemap": [100, 200, 400],
}
BUN_ROWS = (
    "xts-emit-project", "xts-emit-mitt", "xts-transpile-mitt", "xts-bundle-mitt",
    "xts-emit-tinyspy", "xts-transpile-tinyspy", "xts-bundle-tinyspy",
    "stuff-dashboard-transpile", "stuff-worker-transpile", "voxl-bundles",
)
FAIL_EXIT = {"tinyspy-check-clean", "stuff-check-entry-ctrl", "stuff-check-coord-ctrl"}
XSH_REV = "72cf45b24b4dbb02ef9ff7f34cef86637dbacdd2"
BASE_REV = "ca65e6cb88f213a00456235acb3d174c1d4e03c5"
HEX = re.compile(r"^[0-9a-f]{64}$")
# The existing warm ladder is not a proposal to change it.
LADDER = dict(zip(BUN_ROWS, (50,50,200,200,100,None,None,None,None,500)))

def need(test, message):
    if not test:
        raise RuntimeError(message)

def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")

def read_json(path):
    def unique(pairs):
        d = {}
        for k, v in pairs:
            need(k not in d, f"duplicate field {k} in {path}")
            d[k] = v
        return d
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)

def digest(p):
    return {"bytes": p.stat().st_size, "sha256": old.sha256_file(p)}

def manifest(root):
    need(root.is_dir() and not root.is_symlink(), f"not an ordinary directory: {root}")
    rows = {}
    for p in sorted(root.rglob("*")):
        need(not p.is_symlink(), f"symlink in input/output: {p}")
        if p.is_file():
            rows[p.relative_to(root).as_posix()] = digest(p)
        else:
            need(p.is_dir(), f"unsupported entry: {p}")
    return rows

def lib_closure(lib,roots):
    todo=list(roots)
    seen=set()
    while todo:
        name="lib."+todo.pop().lower()+".d.ts"
        if name in seen:
            continue
        seen.add(name)
        todo+=re.findall(r'///\s*<reference\s+lib="([^"]+)"',(lib/name).read_text(encoding="utf-8"))
    blob="".join(f"{n}:{digest(lib/n)['sha256']}\n" for n in sorted(seen))
    return {"files":len(seen),"sha256":hashlib.sha256(blob.encode()).hexdigest()}

def normalized_bun_stdout(raw):
    # Only the pinned Bun 1.5.0 first status line timing token is dynamic.
    # Real synthetic no-bundle, multi-file, ESM and IIFE invocations verified these grammars.
    pattern=rb"^(Transpiled file in |Bundled [0-9]+ modules? in )[0-9]+ms\n"
    normalized,count=re.subn(pattern,rb"\1<TIME>ms\n",raw,count=1)
    need(count==1,"unexpected pinned Bun status-line grammar")
    return hashlib.sha256(normalized).hexdigest()

def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

def provenance(root):
    status=git(root,"status","--porcelain","--untracked-files=all")
    for line in status.splitlines():
        need(line.startswith("?? .work/"),f"dirty or untracked source: {root}: {line}")
    # Even ignored source files can alter import discovery. .work is the only
    # allowed scratch namespace, and cannot live inside these source roots.
    for opts in (("ls-files","--others","--exclude-standard"),("ls-files","--others","--ignored","--exclude-standard")):
        for name in git(root,*opts).splitlines():
            need(name.startswith(".work/"),f"untracked or ignored non-scratch path: {root}/{name}")
    return {"head": git(root, "rev-parse", "HEAD"), "tree": git(root, "rev-parse", "HEAD^{tree}")}

def proc(argv, cwd, env, out, timeout=600):
    """wait4 retains per-child RSS and CPU; no polling latency in short Bun runs."""
    out.mkdir(parents=True, exist_ok=False)
    stdout, stderr = out / "stdout", out / "stderr"
    timed_out = threading.Event()
    with stdout.open("wb") as so, stderr.open("wb") as se:
        t0 = time.monotonic_ns()
        p = subprocess.Popen([str(v) for v in argv], cwd=cwd, env=env, stdout=so, stderr=se, start_new_session=True)
        def expire():
            timed_out.set()
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        timer = threading.Timer(timeout, expire)
        timer.start()
        try:
            _, status, ru = os.wait4(p.pid, 0)
            t1 = time.monotonic_ns()
        finally:
            timer.cancel()
            timer.join()
        p.returncode = os.waitstatus_to_exitcode(status)
    result = {"argv": [str(v) for v in argv], "cwd": str(cwd), "env": env,
              "exit": p.returncode, "timed_out": timed_out.is_set(), "wall_ns": t1-t0,
              "user_ns": round(ru.ru_utime*1e9), "sys_ns": round(ru.ru_stime*1e9),
              "max_rss_kib": ru.ru_maxrss, "stdout": digest(stdout), "stderr": digest(stderr)}
    write_json(out/"process.json", result)
    return result

def fresh(root):
    # Only runner-owned scratch subdirectories are passed here.
    if root.exists():
        need(root.is_dir() and not root.is_symlink(), f"refuse {root}")
        shutil.rmtree(root)
    root.mkdir(parents=True)

def env_for(args, prep, env_cache, use_lib=True):
    return {"PATH": f"{args.xsh.parent}:/usr/bin:/bin", "XSH_MODULE_PATH": ".",
            "TMPDIR": str(args.work), "XSH_PREPARED_CACHE": str(prep),
            "XTS_ENV_CACHE": str(env_cache), "XTS_LIB_DIR": str(args.lib) if use_lib else ""}

def sample_semantic(run):
    return (run["exit"], run["stdout"], run["stderr"])

def prepared_receipts(path, steps):
    raw=path.read_bytes()
    need(raw.endswith(b"\n"),f"incomplete prepared receipt {path}")
    def unique(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,f"duplicate prepared field {k}")
            d[k]=v
        return d
    rows=[json.loads(line,object_pairs_hook=unique) for line in raw[:-1].split(b"\n")]
    # Each measured child must observe its own trusted hit; no previous warmup
    # receipt can supply a hit because the file was freshly removed.
    need(len(rows)==steps, f"prepared receipt count {len(rows)} != {steps}")
    for row in rows:
        e = row["entry"]
        need(row.get("receipt")=="xsh-prepared-cache" and type(row.get("version")) is int and row["version"]==1 and type(row.get("pid")) is int and row["pid"]>0 and row.get("policy")=="directory" and e.get("lookup")=="hit" and e.get("store")=="none" and e.get("proof")=="trusted", f"not a trusted hit: {row}")
    return rows

def run_chain(args, cwd, steps, env, out, expected=0, stats=False, receipt=False, separator=False):
    out.mkdir(parents=True, exist_ok=False)
    rs = []
    for i, step in enumerate(steps):
        here = out / str(i)
        rp = out / f"prepared-{i}.jsonl"
        se = dict(env)
        if receipt:
            se["XSH_PREPARED_CACHE_RECEIPT"] = str(rp)
        if stats:
            stats_path = out / f"stats-{i}.json"
            argv = [args.xsht, "runtime-stats", "--json", stats_path, "src/xts.xsh", "--", *step]
        else:
            argv = [args.xsh, "src/xts.xsh", *(["--"] if separator else []), *step]
        p = proc(argv, cwd, se, here)
        need(not p["timed_out"] and p["exit"]==expected, f"unexpected exit for {argv}: {p}")
        if receipt:
            prepared_receipts(rp, 1)
        if step[:2]==["check","--json"]:
            pdoc=read_json(here/"stdout")
            need(type(pdoc.get("unresolved")) is int and pdoc["unresolved"]==0,f"unresolved operations in {here}")
        if stats:
            d = read_json(stats_path)
            need(type(d.get("status")) is int and d["status"]==expected and d.get("tracking_active") is True, f"stats program status/tracking mismatch: {stats_path}")
            ex = d["execution"]
            for k in ("alloc_count","alloc_bytes","peak_bytes","live_bytes"):
                need(type(ex.get(k)) is int and ex[k]>=0, f"missing allocation metric {k}")
            need(type(d["wall_time_ns"].get("execution_exclusive")) is int
                 and d["wall_time_ns"]["execution_exclusive"]>=0, "missing execution clock")
            p["stats_file"] = digest(stats_path)
            p["execution"] = ex
            p["execution_exclusive_ns"] = d["wall_time_ns"]["execution_exclusive"]
        rs.append(p)
    return rs

def common_input(base, args):
    inp = args.work/"input"
    inp.mkdir()
    sc = old.build_scaling_fixtures(inp)
    specs = {}
    for curve, pts in sc.items():
        for n, argv, use_env in pts:
            if curve=="parse_calls_transpile":
                output = Path(argv[3])
                src = Path(argv[2])
            else:
                output = args.work/"empty-output"
                src = Path(argv[-1])
            specs["scaling/"+curve+"/"+str(n)] = ([argv], src, output,
                                                 use_env, use_env, 0)
    for name, stage, tail, ex in (
        ("mitt-check-clean", old.stage_mitt, {}, 0),
        ("tinyspy-check-clean", old.stage_tinyspy, {}, 1),
        ("stuff-check-clean", old.stage_stuff_worker, {}, 0),
        ("stuff-check-entry-ctrl", old.stage_stuff_worker, {"entry_tail": 'export const stuffTypeControl: number = "x";\n'}, 1),
        ("stuff-check-coord-ctrl", old.stage_stuff_worker, {"coord_tail": 'export const stuffModuleControl: number = "y";\n'}, 1),
    ):
        d = stage(base, inp/name, **tail)
        specs["consumer/"+name] = ([["check","--json",str(d)]], d, args.work/"empty-output", True, True, ex)
    for kind in ("page","worker","worklet"):
        name = f"voxl-{kind}-real-check"
        d = old.stage_voxl_real_entry(args.voxl, inp/name, kind)
        specs["consumer/"+name] = ([["check","--json",str(d)]], d, args.work/"empty-output", True, True, 0)
    out = args.work/"consumer-output"
    for name, src, cmd in (
        ("stuff-worker-transpile", base/"tests/external/stuff", ["transpile","--rewriteRelativeImportExtensions", "{src}", "{out}", "entry.ts","src/coordinator.ts","src/gateway.ts","src/runtime-types.ts","src/s3.ts","src/sigv4.ts","src/telemetry.ts"]),
        ("stuff-dashboard-transpile", args.stuff/"repomod/dependencies/assets", ["transpile","--script","{src}","{out}","app.ts","atlas.ts","lines.ts","search.ts","stack.ts","weight.ts"]),
        ("stuff-catalog-bundle", args.stuff/"crates/stuff-catalog/web", ["bundle-library","--iife","{src}","entry.ts","{out}/catalog.js"]),
        ("voxl-bundle-client", args.voxl/"web/src", ["bundle-library","--iife","{src}","client/main.ts","{out}/client.js"]),
    ):
        specs["consumer/"+name] = ([[v.replace("{src}", str(src)).replace("{out}",str(out)) for v in cmd]], src, out, False, True, 0)
    expected = {"consumer/"+r for r in CONSUMERS} | {"scaling/"+c+"/"+str(n) for c,ns in SCALES.items() for n in ns}
    need(set(specs)==expected, "row geometry drift")
    return specs

def orders(rounds):
    # A/A is actual repeat of incumbent in paired block, not an unrelated
    # historical mean. Each rotation places controls and candidates at each
    # position. Treat contaminated blocks as inconclusive, not an exclusion.
    roles = ("main-a","main-b","252-a","252-b","gen2")
    for k in range(rounds):
        off = k % len(roles)
        yield roles[off:]+roles[:off]

def metrics(runs):
    return {k: sum(p[k] for p in runs) for k in ("wall_ns","user_ns","sys_ns")} | {"max_rss_kib": max(p["max_rss_kib"] for p in runs)}

def sample(args, cwd, row, ordinal, role, steps, src, active_out, use_env, use_lib, expected):
    where = args.out/"samples"/row.replace("/", "--")/f"{ordinal:02d}-{role}"
    where.mkdir(parents=True)
    need((steps,src,active_out,use_env,use_lib,expected)==expected_regular(args.prov,row),"generated regular spec differs from independent frozen row")
    inp = record_expected_inputs(where,src,args.out/"input-snapshots"/row.replace("/","--"))
    write_json(where/"inputs.json", inp)
    prep = args.work/"prepared"/role
    cache = args.work/"env-cache"/role if use_env else ""
    env = env_for(args, prep, cache, use_lib)
    # One untimed invocation plus second promotion, both retained. Every timed
    # and allocation sample is itself separately proved trusted.
    for i in range(2):
        fresh(active_out)
        warm=run_chain(args,cwd,steps,env,where/f"warm-{i}",expected)
        for n,p in enumerate(warm):
            bind_proc(p,expected_regular_proc(args.prov,row,ordinal,role,f"warm-{i}",n))
    fresh(active_out)
    direct = run_chain(args,cwd,steps,env,where/"direct",expected,receipt=True)
    artifacts = manifest(active_out)
    shutil.copytree(active_out,where/"artifacts")
    fresh(active_out)
    prof = run_chain(args,cwd,steps,env,where/"stats",expected,stats=True,receipt=False)
    for mode,runs in (("direct",direct),("stats",prof)):
        for n,p in enumerate(runs):bind_proc(p,expected_regular_proc(args.prov,row,ordinal,role,mode,n))
    need([sample_semantic(p) for p in direct]==[sample_semantic(p) for p in prof], f"stats semantics differ {row}")
    need(manifest(active_out)==artifacts, f"stats artifacts differ {row}")
    shutil.copytree(active_out,where/"stats-artifacts")
    need(manifest(src)==inp, f"inputs changed {row}")
    alloc = {"alloc_count": sum(p["execution"]["alloc_count"] for p in prof),
             "alloc_bytes": sum(p["execution"]["alloc_bytes"] for p in prof),
             "peak_bytes": max(p["execution"]["peak_bytes"] for p in prof),
             "live_bytes_by_step": [p["execution"]["live_bytes"] for p in prof],
             "execution_exclusive_ns": sum(p["execution_exclusive_ns"] for p in prof)}
    rec = {"row":row,"ordinal":ordinal,"role":role,"identity":provenance(cwd),
           "input_manifest":digest(where/"inputs.json"),"direct":direct,"stats":prof,
           "artifacts":artifacts,"metrics": metrics(direct),"allocations":alloc}
    write_json(where/"sample.json",rec)
    return rec

def bun_specs(args, materialize=False):
    """Verbatim row argv from XTS ca65e6c dev/perf/xsh-bun-equivalent.xsh.
    Deliberately distinct dashboard (four rather than six inputs) and worker
    (sibling Stuff, not the vendored checker corpus) from the 12 consumer rows.
    """
    out = args.work/"bun-active"
    stage = args.work/"bun-stage"
    if materialize: stage.mkdir()
    mitt = "tests/external/mitt"
    tiny = "tests/external/tinyspy"
    mfiles = ["src/index.ts","test/index_test.ts","test/test-types-compilation.ts"]
    tfiles = ["src/"+v+".ts" for v in ("constants","index","internal","restoreAll","spy","spyOn","utils")]
    tmore = tfiles + ["test/class.test.ts","test/index.test.ts","test/mod/mod.test.ts","test/mod/mod.ts","test/mod/other.ts"]
    dash = "../stuff/repomod/dependencies/assets"
    worker = "../stuff/crates/stuff-worker"
    vox = "../voxl/web/src"
    d_files = ["app.ts","search.ts","weight.ts","atlas.ts"]
    w_files = ["entry.ts","src/coordinator.ts","src/gateway.ts","src/runtime-types.ts","src/s3.ts","src/sigv4.ts","src/telemetry.ts"]
    staged_mitt = stage/"emit-mitt"
    staged_tiny = stage/"emit-tinyspy"
    if materialize:
        staged_mitt.mkdir()
        shutil.copyfile(args.main/mitt/"src/index.ts", staged_mitt/"main.ts")
        staged_tiny.mkdir()
        for f in tfiles:
            name = "main.ts" if f=="src/index.ts" else Path(f).name
            shutil.copyfile(args.main/tiny/f, staged_tiny/name)
    xo = str(out/"xts")
    bo = str(out/"bun")
    def bc(files):
        return ["--no-bundle",*files,"--outdir",bo]
    def esm(file,name):
        return [file,"--format=esm","--target=node","--outfile",bo+"/"+name]
    entries = ("client/main.ts","worker.ts","worklets/audio.ts","worklets/mic.ts")
    names = ("client.js","worker.js","audio.js","mic.js")
    return {
      "xts-emit-project": ([["emit","tests/project"]], ".", [bc(["tests/project/main.ts","tests/project/lib.ts"])], ["tests/project"]),
      "xts-emit-mitt": ([["emit",str(staged_mitt)]], ".", [bc([str(staged_mitt/"main.ts")])], [mitt]),
      "xts-transpile-mitt": ([["transpile",mitt,xo,*mfiles]], mitt, [bc(mfiles)], [mitt]),
      "xts-bundle-mitt": ([["bundle-library",mitt,"src/index.ts",xo+"/mitt.mjs"]], ".", [esm(mitt+"/src/index.ts","mitt.mjs")], [mitt]),
      "xts-emit-tinyspy": ([["emit",str(staged_tiny)]], ".", [bc([str(staged_tiny/("main.ts" if v=="src/index.ts" else Path(v).name)) for v in tfiles])], [tiny]),
      "xts-transpile-tinyspy": ([["transpile",tiny,xo,*tmore]], tiny, [bc(tmore)], [tiny]),
      "xts-bundle-tinyspy": ([["bundle-library",tiny,"src/index.ts",xo+"/tinyspy.mjs"]], ".", [esm(tiny+"/src/index.ts","tinyspy.mjs")], [tiny]),
      "stuff-dashboard-transpile": ([["transpile","--script",dash,xo,*d_files]],dash,[bc(d_files)],[dash]),
      "stuff-worker-transpile": ([["transpile","--rewriteRelativeImportExtensions",worker,xo,*w_files]],worker,[bc(w_files)],[worker]),
      "voxl-bundles": ([["bundle-library","--iife",vox,e,xo+"/"+n] for e,n in zip(entries,names)],vox,
                       [[e,"--format=iife","--target=browser","--outfile",bo+"/"+n] for e,n in zip(entries,names)],[vox]),
    }


def expected_regular(prov,row):
    w=Path(prov["runner_work"])
    out=w/"empty-output"
    if row.startswith("scaling/"):
        _,curve,n=row.split("/")
        if curve=="parse_calls_transpile":
            src=w/"input"/f"scale-parse-{n}"
            out=w/"input"/f"scale-parse-{n}-out"
            return [["transpile","--script",str(src),str(out),"input.ts"]],src,out,False,False,0
        suffix={"check_body_spans":"check-body","check_multi_module":"check-mods","emit_sourcemap":"emit"}[curve]
        src=w/"input"/f"scale-{suffix}-{n}"
        use=curve=="check_multi_module"
        return ([["emit",str(src)]] if curve=="emit_sourcemap" else [["check","--json",str(src)]]),src,out,use,use,0
    _,name=row.split("/")
    if "check" in name:
        src=w/"input"/name
        return [["check","--json",str(src)]],src,out,True,True,1 if name in FAIL_EXIT else 0
    out=w/"consumer-output"
    base=Path(prov["arm_paths"]["main-a"])
    stuff=Path(prov["external_paths"]["stuff"])
    voxl=Path(prov["external_paths"]["voxl"])
    if name=="stuff-worker-transpile":
        src=base/"tests/external/stuff"
        a=["transpile","--rewriteRelativeImportExtensions",str(src),str(out),"entry.ts","src/coordinator.ts","src/gateway.ts","src/runtime-types.ts","src/s3.ts","src/sigv4.ts","src/telemetry.ts"]
    elif name=="stuff-dashboard-transpile":
        src=stuff/"repomod/dependencies/assets"
        a=["transpile","--script",str(src),str(out),"app.ts","atlas.ts","lines.ts","search.ts","stack.ts","weight.ts"]
    elif name=="stuff-catalog-bundle":
        src=stuff/"crates/stuff-catalog/web"
        a=["bundle-library","--iife",str(src),"entry.ts",str(out/"catalog.js")]
    elif name=="voxl-bundle-client":
        src=voxl/"web/src"
        a=["bundle-library","--iife",str(src),"client/main.ts",str(out/"client.js")]
    else:
        raise RuntimeError("unknown regular row "+row)
    return [a],src,out,False,True,0

def expected_regular_proc(prov,row,ordinal,role,mode,index):
    steps,src,out,use_env,use_lib,exit=expected_regular(prov,row)
    w=Path(prov["runner_work"])
    where=Path(prov["evidence_root"])/"samples"/row.replace("/","--")/f"{ordinal:02d}-{role}"/mode
    tools=prov["tool_paths"]
    env={"PATH":f"{Path(tools['xsh']).parent}:/usr/bin:/bin","XSH_MODULE_PATH":".",
         "TMPDIR":str(w),"XSH_PREPARED_CACHE":str(w/"prepared"/role),
         "XTS_ENV_CACHE":str(w/"env-cache"/role) if use_env else "",
         "XTS_LIB_DIR":prov["external_paths"]["lib"] if use_lib else ""}
    if mode=="stats":
        argv=[tools["xsht"],"runtime-stats","--json",str(where/f"stats-{index}.json"),"src/xts.xsh","--",*steps[index]]
    else:
        argv=[tools["xsh"],"src/xts.xsh",*steps[index]]
        if mode=="direct":
            env["XSH_PREPARED_CACHE_RECEIPT"]=str(where/f"prepared-{index}.jsonl")
    return argv,prov["arm_paths"][role],env

def expected_canonical_proc(prov,row,role,mode,index):
    tools=prov["tool_paths"]
    cwd=prov["arm_paths"][role]
    root=Path(cwd)/".work/tmp/xsh-bun-equivalent"
    if row=="startup":
        return [tools["bun"],"build","--no-bundle",str(root/"startup/empty.ts"),"--outdir",str(root/"startup/out")],cwd,{}
    scratch=Path(prov["runner_work"])
    steps,bcwd,bsteps,pins=bun_specs(SimpleNamespace(work=scratch,main=Path(prov["arm_paths"]["main-a"])))[row]
    def expand(step):
        return [v.replace(str(scratch/"bun-active/xts"),str(root/"xts"/row)).replace(str(scratch/"bun-active/bun"),str(root/"bun"/row)).replace(str(scratch/"bun-stage"),str(root/"stage")) for v in step]
    if mode=="bun":
        return [tools["bun"],"build",*expand(bsteps[index])],f"{cwd}/{bcwd}",{}
    env=["/usr/bin/env","-i",f"PATH={Path(tools['xsh']).parent}:/usr/bin:/bin","TMPDIR=.work/tmp","XSH_MODULE_PATH=.",f"XSH_PREPARED_CACHE={root/'prepared'/row}"]
    if mode=="direct":
        env += [f"XSH_PREPARED_CACHE_RECEIPT={root/'evidence'/row/'warm-0'/f'{index}.prepared.jsonl'}"]
    if mode=="stats":
        argv=env+[tools["xsht"],"runtime-stats","--json",str(root/"stats"/f"{row}-{index}.json"),"src/xts.xsh","--",*expand(steps[index])]
    else:
        argv=env+[tools["xsh"],"src/xts.xsh","--",*expand(steps[index])]
    return argv,cwd,{}

def bind_proc(record,expected):
    argv,cwd,env=expected
    need(record["argv"]==argv and record["cwd"]==cwd and record["env"]==env,
         f"actual child invocation differs from frozen row: {record} vs {expected}")

def record_expected_inputs(where,source,snapshot):
    # Shared per-row content evidence, no untrusted path reconstruction.
    observed=manifest(source)
    if not snapshot.exists():
        snapshot.parent.mkdir(parents=True,exist_ok=True)
        shutil.copytree(source,snapshot)
    need(manifest(snapshot)==observed,"independent input snapshot drift")
    return observed

def record_from_canonical(trace, target, expected_steps, trusted=False):
    """Independently reconstruct raw child evidence, not aggregate labels."""
    need({p.name for p in trace.glob("*.json")}=={"round.json",*(f"{i}.json" for i in range(expected_steps))} or
         {p.name for p in trace.glob("*.json")}=={f"{i}.json" for i in range(expected_steps)},f"canonical step inventory mismatch: {trace}")
    target.mkdir(parents=True)
    records=[]
    for i in range(expected_steps):
        r=read_json(trace/f"{i}.json")
        need(type(r["exit"]) is int and r["exit"]==0,"canonical step failed")
        need(all(type(r[k]) is int and r[k]>=0 for k in ("wall_ns","user_ns","sys_ns","cpu_ns","max_rss_bytes")),"canonical clocks invalid")
        need(r["cpu_ns"]==r["user_ns"]+r["sys_ns"],"canonical CPU reconciliation")
        out=target/str(i)
        out.mkdir()
        p={"argv":r["argv"],"cwd":r["cwd"],"env":{},"exit":r["exit"],"timed_out":False,
           "wall_ns":r["wall_ns"],"user_ns":r["user_ns"],"sys_ns":r["sys_ns"],"max_rss_kib":r["max_rss_bytes"]//1024}
        for stream in ("stdout","stderr"):
            raw=bytes.fromhex(r[stream+"_hex"])
            need(raw.hex()==r[stream+"_hex"],"noncanonical raw hex")
            (out/stream).write_bytes(raw)
            p[stream]=digest(out/stream)
            need(p[stream]=={"sha256":r[stream+"_sha256"],"bytes":r[stream+"_bytes"]},"canonical stream digest mismatch")
        if trusted:
            prepared_receipts(trace/f"{i}.prepared.jsonl",1)
            need(len([v for v in r["argv"] if v.startswith("XSH_PREPARED_CACHE_RECEIPT=")])==1,"receipt path not tied to canonical child")
            shutil.copyfile(trace/f"{i}.prepared.jsonl",target/f"prepared-{i}.jsonl")
        write_json(out/"process.json",p)
        records.append(p)
    need(len(list(trace.glob("*.prepared.jsonl")))==(expected_steps if trusted else 0),"unexpected canonical receipt file")
    if (trace/"round.json").exists():
        q=read_json(trace/"round.json")
        for stream in ("stdout","stderr"):
            raw=b"".join((target/str(i)/stream).read_bytes() for i in range(expected_steps))
            need(q[stream+"_sha256"]==hashlib.sha256(raw).hexdigest() and q[stream+"_bytes"]==len(raw) and q["exit"]==0,"canonical chain vs steps mismatch")
    return records

def artifact_pins(rows):
    need(len(rows)==len({v["name"] for v in rows}),"duplicate artifact")
    return {v["name"]:{"sha256":v["sha256"],"bytes":v["bytes"]} for v in rows}

def canonical_run(args,cwd,where,mode,row=None):
    where.mkdir(parents=True)
    runtime_work=cwd/".work/tmp/xsh-bun-equivalent"
    # No preexisting unrelated file: main() requires all fresh disposable
    # worktrees. Driver owns this one scratch folder for successive invocations.
    cmd=[args.xsh,args.canonical_driver,"--","--driver-path",args.canonical_driver,
         "--xsh",args.xsh,"--xsht",args.xsht,"--bun",args.bun,"--only",mode,
         "--rounds","1","--warmups","2","--rev",provenance(cwd)["head"],"--json",where/"report.json"]
    if row is not None:
        cmd+=["--rows",row]
    p=proc(cmd,cwd,{"PATH":f"{args.xsh.parent}:/usr/bin:/bin","XSH_MODULE_PATH":".","TMPDIR":str(args.work)},where/"driver",timeout=1200)
    # Preserve failure traces before rejecting; never turn failure into skip.
    for member in ("evidence","stats","xts","bun","startup"):
        source=runtime_work/member
        if source.exists():
            shutil.copytree(source,where/("canonical-"+member))
    need(p["exit"]==0 and not p["timed_out"],f"canonical driver failed {where}")
    d=read_json(where/"report.json")
    need(d["version"]==2 and d["tool"]=="xsh-bun-equivalent" and d["rounds"]==1 and d["warmups"]==2 and d["xts_rev"]==provenance(cwd)["head"],"canonical driver/report identity")
    pins={v["name"]:{"sha256":v["sha256"],"bytes":v["bytes"]} for v in d["pins"]}
    for k in ("xsh","xsht","bun"):
        need(pins["tool:"+k]==digest(getattr(args,k)),f"canonical {k} identity")
    need(pins["driver:"+str(args.canonical_driver)]==digest(args.canonical_driver),"canonical source identity")
    return d

def bun_sample(args,cwd,row,ordinal,role,spec):
    where=args.out/"samples"/("bun--"+row)/f"{ordinal:02d}-{role}"
    steps, _, bunsteps, pins=spec
    def inputs():
        return {p:manifest((cwd/p).resolve()) for p in pins}
    inp=inputs()
    for n,rel in enumerate(pins):
        observed=record_expected_inputs(where,(cwd/rel).resolve(),args.out/"input-snapshots"/("bun--"+row)/str(n))
        need(observed==inp[rel],"canonical input snapshot differs")
    report=canonical_run(args,cwd,where,"warm",row)
    need(len(report["rows"])==1 and report["rows"][0]["row"]==row,"canonical selected row mismatch")
    q=report["rows"][0]
    need(not q["skipped"] and q["xts_exit"]==q["bun_exit"]==0 and q["xts_warm_hit"] is True,"canonical row not qualified")
    need(q["inputs"]==args.historical_bun_inputs[row],f"canonical archived row input pin drift {row}")
    need(inputs()==inp,"Bun input mutation")
    write_json(where/"inputs.json",{"full":inp,"canonical":q["inputs"]})
    trace=where/"canonical-evidence"/row
    direct=record_from_canonical(trace/"warm-0",where/"direct",len(steps),trusted=True)
    for n in range(2):
        warm=record_from_canonical(trace/f"warmup-{n}",where/f"warm-{n}",len(steps))
        for i,p in enumerate(warm):bind_proc(p,expected_canonical_proc(args.prov,row,role,f"warm-{n}",i))
    prof=record_from_canonical(trace/"runtime-stats",where/"stats",len(steps))
    for i,p in enumerate(prof):
        sp=where/"canonical-stats"/f"{row}-{i}.json"
        d=read_json(sp)
        need(d["status"]==0 and d["tracking_active"] is True,"canonical allocation status")
        p["stats_file"]=digest(sp)
        p["execution"]=d["execution"]
        p["execution_exclusive_ns"]=d["wall_time_ns"]["execution_exclusive"]
        shutil.copyfile(sp,where/"stats"/f"stats-{i}.json")
    need([sample_semantic(p) for p in direct]==[sample_semantic(p) for p in prof],"canonical stats raw output parity")
    bun=record_from_canonical(trace/"bun-0",where/"bun",len(bunsteps))
    for mode,runs in (("direct",direct),("stats",prof),("bun",bun)):
        for i,p in enumerate(runs):bind_proc(p,expected_canonical_proc(args.prov,row,role,mode,i))
    arts=artifact_pins(q["xts_artifacts"])
    ba=artifact_pins(q["bun_artifacts"])
    shutil.copytree(where/"canonical-xts"/row,where/"artifacts")
    shutil.copytree(where/"canonical-bun"/row,where/"bun-artifacts")
    need(manifest(where/"artifacts")==arts==artifact_pins(read_json(trace/"warm-0"/"round.json")["artifacts"]),"canonical XTS measured artifact mismatch")
    need(manifest(where/"bun-artifacts")==ba==artifact_pins(read_json(trace/"bun-0"/"round.json")["artifacts"]),"canonical Bun measured artifact mismatch")
    for kind,steps_r in (("xts",direct),("bun",bun)):
        for stream in ("stdout","stderr"):
            folder=where/("direct" if kind=="xts" else "bun")
            raw=b"".join((folder/str(i)/stream).read_bytes() for i in range(len(steps_r)))
            need(q[kind+"_"+stream+"_sha256"]==hashlib.sha256(raw).hexdigest() and q[kind+"_"+stream+"_bytes"]==len(raw),"canonical row streams mismatch")
    r={"row":"bun/"+row,"ordinal":ordinal,"role":role,"identity":provenance(cwd),"canonical":True,
       "input_manifest":digest(where/"inputs.json"),"direct":direct,"stats":prof,
       "artifacts":arts,"metrics":metrics(direct),"bun":bun,"bun_metrics":metrics(bun),"bun_artifacts":ba,"bun_stdout_normalized":[normalized_bun_stdout((where/"bun"/str(i)/"stdout").read_bytes()) for i in range(len(bun))],
       "allocations":{"alloc_count":sum(p["execution"]["alloc_count"] for p in prof),
                      "alloc_bytes":sum(p["execution"]["alloc_bytes"] for p in prof),
                      "peak_bytes":max(p["execution"]["peak_bytes"] for p in prof),
                      "live_bytes_by_step":[p["execution"]["live_bytes"] for p in prof],
                      "execution_exclusive_ns":sum(p["execution_exclusive_ns"] for p in prof)}}
    need(r["allocations"]["alloc_count"]==q["xts_exec_allocs"] and r["allocations"]["alloc_bytes"]==q["xts_exec_bytes"],"canonical allocation summary mismatch")
    write_json(where/"sample.json",r)
    return r

def verify_block(row, records):
    need(len(records)==5 and {p["role"] for p in records}=={"main-a","main-b","252-a","252-b","gen2"},f"wrong roles {row}")
    # All XTS arm output bytes (including stderr) and file manifests.
    ref=records[0]
    for r in records:
        need(r["row"]==row and r["ordinal"]==ref["ordinal"],"receipt geometry")
        need(r["input_manifest"]==ref["input_manifest"],f"inputs differ {row}")
        need([sample_semantic(p) for p in r["direct"]]==[sample_semantic(p) for p in ref["direct"]] and r["artifacts"]==ref["artifacts"],
             f"XTS semantic mismatch {row} {r['role']}")
        if row.startswith("bun/"):
            # Bun summary can contain variable timings; retain raw status and
            # streams, compare incumbent artifacts, never Bun vs XTS bytes.
            need(r["bun_artifacts"]==ref["bun_artifacts"],f"Bun artifact mismatch {row}")
            need(r["bun_stdout_normalized"]==ref["bun_stdout_normalized"] and [p["stderr"] for p in r["bun"]]==[p["stderr"] for p in ref["bun"]],f"Bun non-timing output mismatch {row}")
            need(all(p["exit"]==0 and not p["timed_out"] for p in r["bun"]), f"Bun failure {row}")
    by={r["role"]:r for r in records}
    noise={}
    allocation_deltas={}
    for family in ("main","252"):
        a,b=by[family+"-a"],by[family+"-b"]
        for key in ("wall_ns","cpu_ns"):
            def value(r):
                m=r["metrics"]
                return m["user_ns"]+m["sys_ns"] if key=="cpu_ns" else m[key]
            lo,hi=sorted((value(a), value(b)))
            noise[family+"/"+key]=hi/lo if lo>0 else None
        for key in ("alloc_count","alloc_bytes"):
            allocation_deltas[family+"/"+key]=b["allocations"][key]-a["allocations"][key]
    # Predeclared quality screen: no performance inference from a block if
    # A/A differs >10% in wall or CPU. This is a noise bound, not a widening
    # of any performance or semantic acceptance threshold.
    if row.startswith("bun/"):
        for family in ("main","252"):
            a,b=by[family+"-a"],by[family+"-b"]
            for key in ("wall_ns","cpu_ns"):
                def bv(r):
                    m=r["bun_metrics"]
                    return m["user_ns"]+m["sys_ns"] if key=="cpu_ns" else m[key]
                lo,hi=sorted((bv(a),bv(b)))
                noise["bun/"+family+"/"+key]=hi/lo if lo>0 else None
    clean=all(n is not None and n<=1.10 for k,n in noise.items() if not k.startswith("bun/"))
    bun_clean=all(n is not None and n<=1.10 for k,n in noise.items() if k.startswith("bun/"))
    allocation_clean=all(delta==0 for delta in allocation_deltas.values())
    eligible=allocation_clean and clean and bun_clean
    return {"aa_ratio":noise,"timing_clean":clean,"bun_timing_clean":bun_clean if row.startswith("bun/") else None,
            "aa_allocation_delta":allocation_deltas,"allocation_clean":allocation_clean,
            "classification":"eligible" if eligible else "inconclusive"}

def summary(row, blocks):
    results=[verify_block(row,b) for b in blocks]
    # No ineligible block is dropped or averaged into a performance claim.
    clock_aa_clean=all(v["timing_clean"] for v in results)
    allocation_aa_exact=all(v["allocation_clean"] for v in results)
    bun_clock_aa_clean=all(v["bun_timing_clean"] for v in results) if row.startswith("bun/") else None
    clean=all(v["classification"]=="eligible" for v in results)
    def med(role, key):
        return statistics.median(next(r for r in b if r["role"]==role)["metrics"][key] for b in blocks)
    def aa_mid(family,key):
        return statistics.median((next(r for r in b if r["role"]==family+"-a")["metrics"][key]+next(r for r in b if r["role"]==family+"-b")["metrics"][key])/2 for b in blocks)
    ratios={family:statistics.median((next(r for r in b if r["role"]==family+"-a")["metrics"]["wall_ns"]+next(r for r in b if r["role"]==family+"-b")["metrics"]["wall_ns"])/(2*next(r for r in b if r["role"]=="gen2")["metrics"]["wall_ns"]) for b in blocks) for family in ("main","252")} if clean else None
    # Non-regression requires candidate at or below both observed A samples
    # in every block, rather than accepting a regression as noise. Otherwise
    # report not established (or definite regression if slower than both).
    states={}
    for family in ("main","252"):
        relations=[]
        for b in blocks:
            by={r["role"]:r for r in b}
            c=by["gen2"]["metrics"]["wall_ns"]
            av=[by[family+"-"+i]["metrics"]["wall_ns"] for i in ("a","b")]
            relations.append("nonregression" if c<=min(av) else "regression" if c>max(av) else "inconclusive")
        states[family]="inconclusive" if not clean else relations[0] if len(set(relations))==1 else "inconclusive"
    alloc={}
    for family in ("main","252"):
        alloc[family]={k:(all(next(r for r in b if r["role"]=="gen2")["allocations"][k]<=next(r for r in b if r["role"]==family+"-a")["allocations"][k] for b in blocks) if clean else None) for k in ("alloc_count","alloc_bytes")}
    # Independently expose every original quality gate, plus the original
    # small-workload non-regression requirement. Eligible comparison evidence
    # does not imply that a measured candidate regression passed the ratchet.
    small=any(name in row for name in ("mitt","tinyspy","voxl-worker","stuff-worker"))
    small_nonregression=(all(v=="nonregression" for v in states.values()) and all(all(v.values()) for v in alloc.values())) if small else None
    original_row_gate=clean and (small_nonregression if small else True)
    observed={}
    for role in ("main-a","main-b","252-a","252-b","gen2"):
        records=[next(r for r in b if r["role"]==role) for b in blocks]
        observed[role]={k:[min(r["allocations"][k] for r in records),max(r["allocations"][k] for r in records)] for k in ("alloc_count","alloc_bytes","peak_bytes")}
    return {"semantic_parity":True,"clock_aa_clean_all":clock_aa_clean,"allocation_aa_exact_all":allocation_aa_exact,
            "bun_clock_aa_clean_all":bun_clock_aa_clean,"combined_aa_eligibility":clean,
            "original_small_nonregression_gate":small_nonregression,"full_original_row_gate":original_row_gate,
            "classification":"eligible" if clean else "inconclusive","descriptive_only":not clean,
            "observed_execution_allocation_ranges":observed,"allocation_ranges_descriptive":True,
            "noise":results,"wall_speedup":ratios,"wall_nonregression":states,"alloc_nonregression":alloc,
            "gen2_wall_ns_median":med("gen2","wall_ns"), "gen2_cpu_ns_median":statistics.median(next(r for r in b if r["role"]=="gen2")["metrics"]["user_ns"]+next(r for r in b if r["role"]=="gen2")["metrics"]["sys_ns"] for b in blocks), "gen2_peak_rss_kib_median":med("gen2","max_rss_kib"),
            "bun_wall_ns_median":statistics.median(next(r for r in b if r["role"]=="gen2")["bun_metrics"]["wall_ns"] for b in blocks) if row.startswith("bun/") else None,
            "bun_over_xts_warm":statistics.median(next(r for r in b if r["role"]=="gen2")["bun_metrics"]["wall_ns"]/next(r for r in b if r["role"]=="gen2")["metrics"]["wall_ns"] for b in blocks) if clean and all(v["bun_timing_clean"] for v in results) and row.startswith("bun/") else None,
            "warm_ladder_target_ms":LADDER.get(row[4:]) if row.startswith("bun/") else None,
            "warm_ladder_met":(med("gen2","wall_ns")<=LADDER[row[4:]]*1_000_000 if clean and row.startswith("bun/") and LADDER[row[4:]] is not None else None)}

def cache_artifacts(path):
    """Content-only cache inventory plus physical identity for warm checks."""
    if not path.exists():
        return {}
    return {k:v | {"inode":(path/k).stat().st_ino,
                   "mtime_ns":(path/k).stat().st_mtime_ns,
                   "mode":(path/k).stat().st_mode & 0o777}
            for k,v in manifest(path).items()}

def verify_v8_headers(path):
    if not path.exists():
        return
    for p in path.glob("stdlib-*.json"):
        m=re.fullmatch(r"stdlib-(env|types|select)-([0-9a-f]{64})\.json",p.name)
        need(m is not None,f"unexpected cache file {p}")
        kind,key=m.groups()
        with p.open("rb") as f:
            header=json.loads(f.readline())
        need(header["key"]==key and header["format"]==(1 if kind=="select" else 8),f"cache header mismatch {p}")
        if kind=="env":
            need(header["kind"]=="env",f"wrong env kind {p}")
        if kind=="types":
            need(header["kind"] in ("types-index","types"),f"wrong types kind {p}")

def selected_key(cache,lib):
    sel=list(cache.glob("stdlib-select-*.json"))
    need(len(sel)==1,"expected exactly one library selection")
    record=read_json(sel[0])
    names=record["selected"]
    need(type(names) is list and len(names)>0 and len(set(names))==len(names),"invalid selected set")
    need("lib.dom.d.ts" in names and "lib.es5.d.ts" in names,"fixture did not select both targeted lib inputs")
    text="xts-stdlib-env-v8\n"
    for name in names:
        need(Path(name).name==name,"nonlocal lib selection")
        text += name+":"+digest(lib/name)["sha256"]+"\n"
    key=hashlib.sha256(text.encode()).hexdigest()
    for kind in ("env","types"):
        need((cache/f"stdlib-{kind}-{key}.json").is_file(),f"missing exact selected key {kind} {key}")
    return key,names

def bytes_only(inventory):
    return {k:{f:v[f] for f in ("bytes","sha256")} for k,v in inventory.items()}

def cache_v8(args):
    root=args.work/"cache-v8"
    root.mkdir()
    # All arms see one byte-identical absolute lib path (selection key includes
    # directory plus file mtimes). Mutations occur in a disposable copy only.
    lib=root/"lib"
    shutil.copytree(args.lib,lib,copy_function=shutil.copy2)
    proj=old.stage_stuff_worker(args.main,root/"project")
    expected=manifest(proj)
    arms={"main":args.main,"donor252":args.donor252,"gen2":args.gen2}
    receipt_dir=args.out/"cache-v8"
    receipt_dir.mkdir()
    shutil.copytree(proj,receipt_dir/"project")
    ledger={}
    tiny=root/"tiny-prep"
    tiny.mkdir()
    (tiny/"main.ts").write_text("export const x: number = 1;\n")
    (tiny/"tsconfig.json").write_text('{"compilerOptions":{"moduleResolution":"bundler","target":"es2022","lib":[]}}\n')
    for arm,cwd in arms.items():
        prep=root/("prep-"+arm)
        env=env_for(args,prep,"",False)
        for n in range(2):
            warm=proc([args.xsh,"src/xts.xsh","check","--json",tiny],cwd,env,receipt_dir/"prepared-warmups"/arm/str(n))
            need(warm["exit"]==0 and not warm["timed_out"],"v8 prepared warmup failed")
    for phase in ("disabled","miss","first-hit","trusted-warm","lib-dom","dependency","dependency-content","corrupt-cache","cache-unwritable","missing-dependency"):
        if phase=="lib-dom":
            p=lib/"lib.dom.d.ts"
            p.write_bytes(p.read_bytes()+b"\ndeclare const __gen2DominvalidationSentinel: number;\n")
            snapshot=receipt_dir/"mutation-lib-dom"
            snapshot.mkdir()
            shutil.copyfile(p,snapshot/p.name)
        elif phase=="dependency":
            p=lib/"lib.es5.d.ts"
            p.write_bytes(b'/// <reference lib="webworker.importscripts" />\n'+p.read_bytes())
            snapshot=receipt_dir/"mutation-dependency"
            snapshot.mkdir()
            shutil.copyfile(p,snapshot/p.name)
        elif phase=="dependency-content":
            p=lib/"lib.webworker.importscripts.d.ts"
            p.write_bytes(p.read_bytes()+b"\ndeclare const __gen2DependencySentinel: number;\n")
            snapshot=receipt_dir/"mutation-dependency-content"
            snapshot.mkdir()
            shutil.copyfile(p,snapshot/p.name)
        elif phase=="missing-dependency":
            (lib/"lib.webworker.importscripts.d.ts").unlink()
        all_phases={}
        for arm,cwd in arms.items():
            cache=root/("env-"+arm)
            prep=root/("prep-"+arm)
            before=cache_artifacts(cache)
            prior_ident=before
            if phase=="corrupt-cache":
                key,_=selected_key(cache,lib)
                for kind in ("env","types"):
                    (cache/f"stdlib-{kind}-{key}.json").write_text("{broken")
                before=cache_artifacts(cache)
            env=env_for(args,prep,cache,True)
            env["XTS_LIB_DIR"]=str(lib)
            if phase=="disabled":
                env["XTS_ENV_CACHE"]=""
            elif phase=="cache-unwritable":
                blocker=root/"not-a-cache-directory"
                blocker.write_text("must stay a regular file\n")
                env["XTS_ENV_CACHE"]=str(blocker/"nested")
                before_blocker=digest(blocker)
            out=receipt_dir/phase/arm
            out.mkdir(parents=True)
            argv=[args.xsh,"src/xts.xsh","check","--json",str(proj)]
            rp=out/"prepared.jsonl"
            env["XSH_PREPARED_CACHE_RECEIPT"]=str(rp)
            p=proc(argv,cwd,env,out/"process")
            prepared_receipts(rp,1)
            need(p["exit"]==(2 if phase=="missing-dependency" else 0) and not p["timed_out"],
                 f"cache {phase} exit mismatch: {p}")
            after=cache_artifacts(cache)
            verify_v8_headers(cache)
            if phase=="disabled":
                need(not before and not after,"disabled cache was used")
            elif phase=="miss":
                need(not before and after,"fresh miss did not write")
                for kind in ("env","types"):
                    need(any(kind in name for name in after),f"missing {kind} cache artifact")
            elif phase in ("first-hit","trusted-warm","cache-unwritable","missing-dependency"):
                need(after==before,f"stable cache was rewritten: {phase}")
                if phase=="cache-unwritable":
                    need(digest(blocker)==before_blocker,"unwritable cache sentinel changed")
                    shutil.copyfile(blocker,out/"blocked-cache-sentinel")
            elif phase=="corrupt-cache":
                need(bytes_only(after)==bytes_only(prior_ident),"corrupt v8 cache failed to heal exactly")
                need(bytes_only(before)!=bytes_only(after),"mutation did not occur")
            elif phase in ("lib-dom","dependency","dependency-content"):
                new=set(after)-set(before)
                need(new and any("types" in n for n in new) and any("env" in n for n in new),f"missing invalidation keys: {phase}")
            selected=None
            if phase not in ("disabled","cache-unwritable","missing-dependency"):
                key,names=selected_key(cache,lib)
                selected={"key":key,"names":names}
                if phase in ("dependency","dependency-content"):
                    need("lib.webworker.importscripts.d.ts" in names,"new referenced known lib not selected")
                if phase in ("miss","first-hit","trusted-warm","lib-dom"):
                    need("lib.webworker.importscripts.d.ts" not in names,"dependency was already selected")
            need(manifest(proj)==expected,"cache fixture mutated")
            if phase!="missing-dependency":
                doc=read_json(out/"process"/"stdout")
                need(type(doc.get("unresolved")) is int and doc["unresolved"]==0,"unresolved cache check")
            # Record complete cache bytes, including v8 headers and selection
            # records; physical path/inode/before-after mtime are distinct.
            if cache.exists():
                shutil.copytree(cache,out/"cache")
            r={"phase":phase,"arm":arm,"process":p,"prepared_receipt":digest(rp),"before":before,"after":after,"before_corruption":prior_ident if phase=="corrupt-cache" else None,"blocked_cache_sentinel":before_blocker if phase=="cache-unwritable" else None,"selected":selected,"library":manifest(lib),"project":expected}
            write_json(out/"receipt.json",r)
            all_phases[arm]=r
        ref=all_phases["main"]
        for arm,r in all_phases.items():
            need(sample_semantic(r["process"])==sample_semantic(ref["process"]),f"cache cross-arm output mismatch {phase} {arm}")
            need(bytes_only(r["after"])==bytes_only(ref["after"]),f"cache cross-arm artifact mismatch {phase} {arm}")
            if phase!="missing-dependency":
                need(sample_semantic(r["process"])==sample_semantic(ledger["disabled"][arm]["process"] if phase!="disabled" else r["process"]),f"cache output differs from disabled {phase} {arm}")
        ledger[phase]=all_phases
    write_json(receipt_dir/"ledger.json",ledger)
    return ledger

def main():
    ap=argparse.ArgumentParser()
    for k in ("main","donor252","gen2","xsh","xsht","bun","lib","stuff","voxl","out","identities"):
        ap.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    ap.add_argument("--rounds",type=int,default=5)
    ap.add_argument("--only",choices=("all","consumers","scaling","bun"),default="all")
    ap.add_argument("--row",action="append",default=[])
    ap.add_argument("--cache-v8",action="store_true")
    ap.add_argument("--cache-only",action="store_true")
    ap.add_argument("--canonical-driver",type=Path,required=True)
    args=ap.parse_args()
    args.canonical_driver=args.canonical_driver.resolve()
    need(digest(args.canonical_driver)["sha256"]=="8419916d9201e3485bbfdf670b59e4aa35b3ec3a9c01a3d15272b81cdd4a02b5","canonical v3 driver mismatch")
    for key in ("main","donor252","gen2","xsh","xsht","bun","lib","stuff","voxl","out","identities"):
        setattr(args,key,getattr(args,key).resolve())
    need(3<=args.rounds<=10,"need 3–10 complete interleaved blocks")
    need(platform.system()=="Linux","Linux wait4 RSS units required")
    identities=read_json(args.identities)
    roles={"main-a":args.main,"main-b":args.main,"252-a":args.donor252,"252-b":args.donor252,"gen2":args.gen2}
    identities_seen={k:provenance(v) for k,v in (("main",args.main),("donor252",args.donor252),("gen2",args.gen2),("stuff",args.stuff),("voxl",args.voxl))}
    need(identities_seen==identities["repos"],"source identity mismatch")
    need(set(identities["bun_inputs"])==set(BUN_ROWS) and hashlib.sha256(json.dumps(identities["bun_inputs"],sort_keys=True,separators=(",",":")).encode()).hexdigest()=="e833c45b151ab023b7c3a70eea701f6707803ad20a07395de06828f13268102b","historical Bun input denominator or digest")
    need(identities_seen["main"]["head"]==BASE_REV and identities_seen["main"]["tree"]=="72891b940c2c2c6a0a85e13d4d1d701394c52ffc","wrong frozen baseline")
    need(identities_seen["donor252"]["tree"]=="734ec240381899814ddf3d724475494c5d868862","wrong reconstructed donor252 tree")
    need(identities_seen["stuff"]["head"]=="cb1fbe765cdc752431bc6ddb38ac365ca6854d7b","wrong historical #252 Stuff source (doc names a different pin)")
    need(identities_seen["voxl"]["head"]=="58215336325085092f826e8ab132e35c474731e0","wrong historical #252 Voxl source")
    target={"x86_64":"x86_64-linux-musl","aarch64":"aarch64-linux-musl"}[platform.machine()]
    t=tomllib.loads((args.main/"tools.toml").read_text())
    need(t["revision"]==XSH_REV and all((v/"tools.toml").read_bytes()==(args.main/"tools.toml").read_bytes() for v in roles.values()),"XSH lock drift")
    for k,expected in (("xsh",t["targets"][target]),("xsht",t["xsht"][target])):
        need(digest(getattr(args,k))=={"bytes":expected["size"],"sha256":expected["sha256"]},f"{k} lock mismatch")
    need(digest(args.bun)==identities["bun"],"Bun identity mismatch")
    if platform.machine()=="x86_64":
        need(identities["bun"]["sha256"]=="323303f7f3d43ff465f76d452a6a3a4a95c1493f76a4441b3f819f9a4e197f63","historical Bun x64 digest mismatch")
    else:
        need(identities["bun"]["sha256"]=="7f88e16aa5cf5a683d25b6896d10f1c9bd3d3c060055f668c309904da4d04a29","canonical Bun arm64 digest mismatch")
    need(subprocess.check_output([args.bun,"--version"],text=True).strip()=="1.5.0","wrong Bun version")
    lib=manifest(args.lib)
    need(lib==identities["lib"],"library corpus mismatch")
    closures={"dom":lib_closure(args.lib,["es2022","dom","dom.iterable"]),"webworker":lib_closure(args.lib,["es2022","webworker"])}
    need(closures=={"dom":{"files":59,"sha256":"e386a0cbffce5eba1f2c914635ebe65898a3f9061ca8dc01caf3cc5926019edc"},"webworker":{"files":58,"sha256":"b3ec77a13c2f901519906339d20853f6890394c386830a74b92eb9dd54c6b605"}},"historical declaration closure mismatch")
    need(digest(Path(old.__file__))["sha256"]=="9b7f42767d2c575df6b506ce7c15571bb856e40ac17998ff3ba6ffce4ad96bb4","frozen staging script mismatch")
    strict_ref=Path(__file__).with_name("gen2_matrix.py")
    need(digest(strict_ref)["sha256"]=="ee06fb9ad65dfa054e416082b030138bd28da80ead508b99765da1457107ddf4","original strict matrix source changed")
    for root in set(roles.values()):
        need(not (root/".work/tmp/xsh-bun-equivalent").exists(),"canonical runner requires new disposable worktrees with no prior output")
        need((root.parent/"stuff").resolve()==args.stuff and (root.parent/"voxl").resolve()==args.voxl,"Bun relative sibling inputs must be shared exact pins")
        for rel in ("tests/project","tests/external/mitt","tests/external/tinyspy","tests/external/stuff"):
            need(manifest(root/rel)==manifest(args.main/rel),f"fixture drift {root}/{rel}")
    args.out.mkdir(parents=True,exist_ok=False)
    args.work=args.out/"work"
    args.work.mkdir()
    args.prov={"source_identities":identities_seen,"tools":{k:digest(getattr(args,k)) for k in ("xsh","xsht","bun")},"tool_paths":{k:str(getattr(args,k)) for k in ("xsh","xsht","bun")},"arm_paths":{k:str(v) for k,v in roles.items()},
               "lib":lib,"lib_closures":closures,"authority":"Linux arm64" if platform.machine()=="aarch64" else "Linux x86_64 informational",
               "host":platform.uname()._asdict(),"affinity":sorted(os.sched_getaffinity(0)),"rounds":args.rounds,"driver":digest(Path(__file__)),
               "stage_driver":digest(Path(old.__file__)),"canonical_driver":digest(args.canonical_driver),"assessment_policy":"strict-aa-collect-v1","strict_reference_driver":digest(strict_ref),"canonical_driver_path":str(args.canonical_driver),"historical_bun_inputs":identities["bun_inputs"],"runner_work":str(args.work),"evidence_root":str(args.out),"external_paths":{k:str(getattr(args,k)) for k in ("stuff","voxl","lib")}}
    write_json(args.out/"provenance.json",args.prov)
    (args.out/"input-snapshots").mkdir()
    shutil.copytree(args.lib,args.out/"input-snapshots/library")
    args.historical_bun_inputs=identities["bun_inputs"]
    if args.cache_only:
        cache_v8(args)
        print("CACHE MATRIX RECORDED; offline verifier required")
        return
    specs=common_input(args.main,args)
    bs=bun_specs(args)
    need(tuple(bs)==BUN_ROWS,"Bun row geometry")
    (args.work/"bun-active").mkdir()
    (args.work/"prepared").mkdir()
    (args.work/"env-cache").mkdir()
    names=list(specs)+["bun/"+b for b in BUN_ROWS]
    if args.only!="all":
        prefix={"consumers":"consumer/","scaling":"scaling/","bun":"bun/"}[args.only]
        names=[n for n in names if n.startswith(prefix)]
    if args.row:
        need(set(args.row)<=set(names),"unknown selected row")
        names=[n for n in names if n in args.row]
    results={}
    for row in names:
        blocks=[]
        for r,order in enumerate(orders(args.rounds)):
            load_before=old.read_loadavg()
            b=[]
            for role in order:
                cwd=roles[role]
                b.append(bun_sample(args,cwd,row[4:],r,role,bs[row[4:]]) if row.startswith("bun/") else sample(args,cwd,row,r,role,*specs[row]))
            raw={"order":order,"load_before":load_before,"load_after":old.read_loadavg(),"records":b}
            block_file=args.out/("block-"+row.replace("/","--")+f"-{r:02d}.json")
            try:
                raw["assessment"]=verify_block(row,b)
            except RuntimeError as exc:
                raw["assessment"]={"classification":"correctness-failure","error":str(exc)}
                write_json(block_file,raw)
                raise
            write_json(block_file,raw)
            blocks.append(b)
        results[row]=summary(row,blocks)
        write_json(args.out/"summary.json",results)
        print(row,results[row]["classification"],results[row]["wall_speedup"],flush=True)
    need(manifest(args.lib)==lib,"lib corpus changed during measurement")
    need(all(provenance(v)==identities_seen[k] for k,v in (("main",args.main),("donor252",args.donor252),("gen2",args.gen2),("stuff",args.stuff),("voxl",args.voxl))),"source drift after measurement")
    # Startup runs use the exact Bun empty-file command, with stable paths and
    # per-process raw output; not a semantic or timing claim about XTS.
    if args.only in ("all","bun") and not args.row:
        for i,order in enumerate(orders(args.rounds)):
            for role in order:
                where=args.out/"startup"/f"{i:02d}-{role}"
                d=canonical_run(args,roles[role],where,"startup")
                need(not d["rows"] and d["startup"]["rounds"]==1,"canonical startup geometry")
                r=record_from_canonical(where/"canonical-evidence/startup/0",where/"bun",1)
                bind_proc(r[0],expected_canonical_proc(args.prov,"startup",role,"bun",0))
                need(manifest(where/"canonical-startup/out")==artifact_pins(read_json(where/"canonical-evidence/startup/0/round.json")["artifacts"]),"startup artifact inventory")
    if args.cache_v8:
        cache_v8(args)
    print("MEASUREMENTS RECORDED; separate offline verifier and cache/conformance gates required")

if __name__ == "__main__":
    main()
