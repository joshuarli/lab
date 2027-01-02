#!/usr/bin/env python3
"""Verify byte-for-byte parity across all receipts, qualify XTS_ENV_CACHE v8
(disabled/cold/warm/cross-revision-identity/mutation), and benchmark pinned tsc 7.1.2
on matched check workloads.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

EXP_DIR = Path("/home/antigravity/w/lab/experiments/singularity/xts-algorithmic-performance")
RECEIPTS = EXP_DIR / "receipts"
BASE_XTS = Path("/home/antigravity/w/xts")
OPT_XTS = Path("/home/antigravity/w/xts/.work/wt/perf-opt")
VOXL_DIR = Path("/home/antigravity/w/voxl")
XSH_BIN = Path("/home/antigravity/w/xts/.work/tools/xsh")
LIB_DIR = Path("/home/antigravity/w/xts/.work/tmp/climb/package/lib")
TSC_BIN = LIB_DIR / "tsc"

sys.path.insert(0, str(EXP_DIR))
import xts_scaling_and_perf as h  # noqa: E402


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_receipt_parity() -> dict[str, Any]:
    # 1. Consumers (12/12)
    base_cons: dict[str, Any] = {}
    for fn in ["baseline-30a7cf8-consumers-a.json", "baseline-30a7cf8-consumers-b.json"]:
        base_cons.update(json.loads((RECEIPTS / fn).read_text())["consumers"])

    opt_cons: dict[str, Any] = {}
    for fn in [
        "optimized-733fe13-consumers-a.json",
        "optimized-733fe13-consumers-a-repeat.json",
        "optimized-733fe13-consumers-b.json",
    ]:
        opt_cons.update(json.loads((RECEIPTS / fn).read_text())["consumers"])

    cons_checks = {}
    assert set(base_cons.keys()) == set(opt_cons.keys()), f"consumer keys differ: {set(base_cons)^set(opt_cons)}"
    for name in sorted(base_cons.keys()):
        b, o = base_cons[name], opt_cons[name]
        bt, ot = b["timing"], o["timing"]
        assert bt["exit_code"] == ot["exit_code"], f"{name} exit mismatch"
        assert bt["stdout_sha256"] == ot["stdout_sha256"], f"{name} stdout mismatch"
        assert b["artifacts_sha256"] == o["artifacts_sha256"], f"{name} artifacts mismatch"
        cons_checks[name] = {
            "exit_code": ot["exit_code"],
            "stdout_sha256": ot["stdout_sha256"],
            "artifact_count": len(o["artifacts_sha256"]),
            "exact_match": True,
        }

    # Also verify original noisy Batch A rows match repeat byte-for-byte
    orig_a = json.loads((RECEIPTS / "optimized-733fe13-consumers-a.json").read_text())["consumers"]
    rep_a = json.loads((RECEIPTS / "optimized-733fe13-consumers-a-repeat.json").read_text())["consumers"]
    for k in rep_a:
        assert orig_a[k]["timing"]["stdout_sha256"] == rep_a[k]["timing"]["stdout_sha256"]
        assert orig_a[k]["timing"]["exit_code"] == rep_a[k]["timing"]["exit_code"]

    # 2. Scaling (15/15)
    base_scale = json.loads((RECEIPTS / "baseline-30a7cf8-scaling.json").read_text())["scaling"]
    opt_scale = json.loads((RECEIPTS / "optimized-733fe13-scaling.json").read_text())["scaling"]
    scale_checks = {}
    total_pts = 0
    for curve in sorted(base_scale.keys()):
        b_pts = base_scale[curve]["points"]
        o_pts = opt_scale[curve]["points"]
        assert len(b_pts) == len(o_pts)
        curve_ok = []
        for bp, op in zip(b_pts, o_pts):
            assert bp["n"] == op["n"]
            assert bp["timing"]["exit_code"] == op["timing"]["exit_code"]
            assert bp["timing"]["stdout_sha256"] == op["timing"]["stdout_sha256"]
            total_pts += 1
            curve_ok.append({"n": op["n"], "exit_code": op["timing"]["exit_code"], "stdout_sha256": op["timing"]["stdout_sha256"], "exact_match": True})
        scale_checks[curve] = curve_ok

    # 3. XTS #91 Bun-equivalent (10/10)
    base_bun = json.loads((RECEIPTS / "bun-equiv-baseline-30a7cf8.json").read_text())
    opt_bun = json.loads((RECEIPTS / "bun-equiv-optimized-733fe13.json").read_text())
    b_rows = {w["row"]: w for w in base_bun["rows"]}
    o_rows = {w["row"]: w for w in opt_bun["rows"]}
    assert set(b_rows.keys()) == set(o_rows.keys())
    bun_checks = {}
    for name in sorted(b_rows.keys()):
        bw, ow = b_rows[name], o_rows[name]
        assert bw.get("xts_artifacts") == ow.get("xts_artifacts"), f"bun-equiv {name} artifacts mismatch"
        assert bw.get("xts_stdout_sha256") == ow.get("xts_stdout_sha256"), f"bun-equiv {name} stdout mismatch"
        bun_checks[name] = {
            "exact_match": True,
            "artifact_count": len(ow.get("xts_artifacts") or []),
            "base_warm_ms": bw["xts_warm_ms"],
            "opt_warm_ms": ow["xts_warm_ms"],
            "base_exec_ms": bw["xts_exec_ms"],
            "opt_exec_ms": ow["xts_exec_ms"],
            "base_exec_bytes": bw["xts_exec_bytes"],
            "opt_exec_bytes": ow["xts_exec_bytes"],
            "bun_ms": ow["bun_ms"],
        }

    return {
        "consumers_matched": len(cons_checks),
        "consumers_total": 12,
        "consumers": cons_checks,
        "scaling_points_matched": total_pts,
        "scaling_points_total": 15,
        "scaling": scale_checks,
        "bun_equiv_matched": len(bun_checks),
        "bun_equiv_total": 10,
        "bun_equiv": bun_checks,
    }


def qualify_env_cache_v8(tmp: Path) -> dict[str, Any]:
    """Qualify XTS_ENV_CACHE v8 disabled, cold, warm, cross-revision identity, and mutation invalidation."""
    stuff_proj = h.stage_stuff_worker(BASE_XTS, tmp / "stuff-cache-v8")
    base_prep = tmp / "prep-base"
    opt_prep = tmp / "prep-opt"

    def make_env(prep: Path, env_cache: str, lib_dir: Path) -> dict[str, str]:
        return {
            "PATH": f"{XSH_BIN.parent}:/usr/bin:/bin",
            "XSH_MODULE_PATH": ".",
            "TMPDIR": str(tmp),
            "XSH_PREPARED_CACHE": str(prep),
            "XTS_LIB_DIR": str(lib_dir),
            "XTS_ENV_CACHE": env_cache,
        }

    # Warm XSH prepared caches on tiny project
    tiny = tmp / "tiny-v8"
    tiny.mkdir()
    (tiny / "tsconfig.json").write_text('{"compilerOptions":{"moduleResolution":"bundler","target":"es2022","lib":[]}}\n')
    (tiny / "main.ts").write_text("export const x: number = 1;\n")
    h.warm_prepared_cache(XSH_BIN, BASE_XTS, base_prep, make_env(base_prep, "", LIB_DIR), ["check", "--json", str(tiny)])
    h.warm_prepared_cache(XSH_BIN, OPT_XTS, opt_prep, make_env(opt_prep, "", LIB_DIR), ["check", "--json", str(tiny)])

    def snapshot_dir(d: Path) -> dict[str, dict[str, Any]]:
        if not d.exists():
            return {}
        return {
            p.relative_to(d).as_posix(): {"size": p.stat().st_size, "sha256": sha256_file(p)}
            for p in sorted(d.rglob("*"))
            if p.is_file()
        }

    def run_check(xts_root: Path, env: dict[str, str]) -> dict[str, Any]:
        r = h.run_child_rusage([str(XSH_BIN), "src/xts.xsh", "check", "--json", str(stuff_proj)], xts_root, env)
        return {
            "exit_code": r["exit_code"],
            "wall_ms": round(r["wall_ns"] / 1e6, 2),
            "cpu_ms": round(r["cpu_ns"] / 1e6, 2),
            "max_rss_kib": r["max_rss_kib"],
            "stdout_sha256": r["stdout_sha256"],
            "stdout_preview": r["stdout_preview"],
        }

    # 1. Disabled on optimized
    disabled_opt = run_check(OPT_XTS, make_env(opt_prep, "", LIB_DIR))
    assert disabled_opt["exit_code"] == 0

    # 2. Cold miss on baseline vs optimized (separate fresh dirs)
    cache_base = tmp / "env-cache-base"
    cache_opt = tmp / "env-cache-opt"
    cold_base = run_check(BASE_XTS, make_env(base_prep, str(cache_base), LIB_DIR))
    cold_opt = run_check(OPT_XTS, make_env(opt_prep, str(cache_opt), LIB_DIR))
    assert cold_base["exit_code"] == 0 and cold_opt["exit_code"] == 0
    assert cold_base["stdout_sha256"] == cold_opt["stdout_sha256"] == disabled_opt["stdout_sha256"]

    snap_base = snapshot_dir(cache_base)
    snap_opt = snapshot_dir(cache_opt)
    assert len(snap_opt) >= 1, "expected v8 cache artifact written"
    assert snap_base == snap_opt, f"v8 cache artifact differs across revisions!\nbase={snap_base}\nopt={snap_opt}"

    # 3. Warm hit on optimized
    warm_opt = run_check(OPT_XTS, make_env(opt_prep, str(cache_opt), LIB_DIR))
    assert warm_opt["exit_code"] == 0
    assert warm_opt["stdout_sha256"] == cold_opt["stdout_sha256"]
    snap_opt_after_warm = snapshot_dir(cache_opt)
    assert snap_opt_after_warm == snap_opt, "warm hit unexpectedly mutated cache dir"

    # 4. Declaration mutation invalidation test (disposable copy of LIB_DIR)
    mut_lib = tmp / "mut-lib"
    shutil.copytree(LIB_DIR, mut_lib)
    dom_file = mut_lib / "lib.dom.d.ts"
    dom_file.write_text(dom_file.read_text(encoding="utf-8") + "\ndeclare const __xtsCacheV8InvalidationSentinel: number;\n", encoding="utf-8")
    mut_opt = run_check(OPT_XTS, make_env(opt_prep, str(cache_opt), mut_lib))
    assert mut_opt["exit_code"] == 0
    snap_opt_after_mut = snapshot_dir(cache_opt)
    new_keys = sorted(set(snap_opt_after_mut.keys()) - set(snap_opt.keys()))
    assert len(new_keys) >= 1, "mutating lib.dom.d.ts did not produce a new v8 cache key!"

    return {
        "workload": "stuff-check-clean",
        "disabled_opt": disabled_opt,
        "cold_base": cold_base,
        "cold_opt": cold_opt,
        "warm_opt": warm_opt,
        "mutated_lib_opt": mut_opt,
        "cross_revision_cache_artifacts_identical": True,
        "cache_artifacts_base_and_opt": snap_opt,
        "mutation_new_cache_keys": new_keys,
    }


def benchmark_tsc_incumbent(tmp: Path, rounds: int = 3) -> dict[str, Any]:
    """Benchmark pinned tsc 7.1.2 on matched real consumer check workloads."""
    tsc_ver = subprocess.check_output([str(TSC_BIN), "--version"], text=True).strip()
    tsc_sha = sha256_file(TSC_BIN)

    stuff_clean = h.stage_stuff_worker(BASE_XTS, tmp / "tsc-stuff-clean")
    stuff_entry = h.stage_stuff_worker(BASE_XTS, tmp / "tsc-stuff-entry", entry_tail='export const stuffTypeControl: number = "x";\n')
    stuff_coord = h.stage_stuff_worker(BASE_XTS, tmp / "tsc-stuff-coord", coord_tail='export const stuffModuleControl: number = "y";\n')
    mitt_dir = h.stage_mitt(BASE_XTS, tmp / "tsc-mitt")
    tinyspy_dir = h.stage_tinyspy(BASE_XTS, tmp / "tsc-tinyspy")
    voxl_page = h.stage_voxl_real_entry(VOXL_DIR, tmp / "tsc-voxl-page", "page")
    voxl_worker = h.stage_voxl_real_entry(VOXL_DIR, tmp / "tsc-voxl-worker", "worker")
    voxl_worklet = h.stage_voxl_real_entry(VOXL_DIR, tmp / "tsc-voxl-worklet", "worklet")

    # Configure tsc-compatible tsconfigs (explicit noEmit + files where needed so tsc checks exact same closure)
    for d in [stuff_clean, stuff_entry, stuff_coord]:
        (d / "tsconfig.tsc.json").write_text(
            json.dumps({
                "compilerOptions": {"noEmit": True, "moduleResolution": "bundler", "target": "es2022", "lib": ["ES2022", "DOM", "DOM.Iterable"], "strict": False, "skipLibCheck": True},
                "files": ["main.ts", "globals.d.ts", "ambient.d.ts", "build/wasm/stuff_worker.d.ts", "build/wasm/stuff_worker_bg.wasm.d.ts"],
            }) + "\n",
            encoding="utf-8",
        )
    (mitt_dir / "tsconfig.tsc.json").write_text(
        json.dumps({"compilerOptions": {"noEmit": True, "moduleResolution": "bundler", "target": "esnext", "skipLibCheck": True}, "files": ["main.ts", "ambient.d.ts"]}) + "\n",
        encoding="utf-8",
    )
    (tinyspy_dir / "tsconfig.tsc.json").write_text(
        json.dumps({"compilerOptions": {"noEmit": True, "moduleResolution": "bundler", "target": "esnext", "strict": True, "skipLibCheck": True}, "files": ["main.ts", "ambient.d.ts", "stubs.d.ts"]}) + "\n",
        encoding="utf-8",
    )
    for d in [voxl_page, voxl_worker, voxl_worklet]:
        tc = json.loads((d / "tsconfig.json").read_text())
        tc["compilerOptions"]["noEmit"] = True
        tc["compilerOptions"]["skipLibCheck"] = True
        (d / "tsconfig.tsc.json").write_text(json.dumps(tc) + "\n", encoding="utf-8")

    specs = [
        ("mitt-check-clean", mitt_dir, 0),
        ("tinyspy-check-clean", tinyspy_dir, 2),
        ("voxl-page-real-check", voxl_page, 0),
        ("voxl-worker-real-check", voxl_worker, 0),
        ("voxl-worklet-real-check", voxl_worklet, 0),
        ("stuff-check-clean", stuff_clean, 0),
        ("stuff-check-entry-ctrl", stuff_entry, 2),
        ("stuff-check-coord-ctrl", stuff_coord, 2),
    ]

    env = {"PATH": "/usr/bin:/bin", "TMPDIR": str(tmp)}
    results = {}
    for name, proj_dir, exp_exit in specs:
        argv = [str(TSC_BIN), "-p", str(proj_dir / "tsconfig.tsc.json")]
        # Warm OS page cache once
        w = h.run_child_rusage(argv, proj_dir, env)
        n_r = 1 if name.endswith("-ctrl") else rounds
        samples = [h.run_child_rusage(argv, proj_dir, env) for _ in range(n_r)]
        sm = h.summarize(samples)
        # Re-run once capturing full stdout to extract TS error codes
        full_out = subprocess.run(argv, cwd=proj_dir, env=env, capture_output=True, text=True)
        import re
        codes = re.findall(r"error (TS\d+):", full_out.stdout)
        results[name] = {
            "expected_exit": exp_exit,
            "actual_exit": sm["exit_code"],
            "exit_match": sm["exit_code"] == exp_exit,
            "diagnostic_codes": codes,
            "wall_ms_median": sm["wall_ms_median"],
            "wall_ms_all": sm["wall_ms_all"],
            "wall_spread_pct": sm["wall_spread_pct"],
            "cpu_ms_median": sm["cpu_ms_median"],
            "max_rss_kib_median": sm["max_rss_kib_median"],
        }
        print(f"tsc   {name:26s}: wall={sm['wall_ms_median']:6.1f}ms ({sm['wall_spread_pct']:4.1f}%) rss={sm['max_rss_kib_median']}KiB exit={sm['exit_code']} codes={codes}", flush=True)

    return {
        "tsc_version": tsc_ver,
        "tsc_bin_path": str(TSC_BIN),
        "tsc_bin_sha256": tsc_sha,
        "corpus_readme_linux_x64_sha256": "0adaee78a80a98212ef25e0d85ebcb73ab94e18384decb7a57a79608006d2502",
        "sha256_differs_from_corpus_readme": tsc_sha != "0adaee78a80a98212ef25e0d85ebcb73ab94e18384decb7a57a79608006d2502",
        "workloads": results,
    }


def main() -> None:
    print("== 1. Verifying receipt byte-parity ==", flush=True)
    parity = verify_receipt_parity()
    print(f"PARITY PASS: consumers={parity['consumers_matched']}/12 scaling={parity['scaling_points_matched']}/15 bun_equiv={parity['bun_equiv_matched']}/10", flush=True)

    with tempfile.TemporaryDirectory(prefix="xts-v8-tsc-", dir=BASE_XTS / ".work/tmp") as td:
        tmp = Path(td)
        print("== 2. Qualifying XTS_ENV_CACHE v8 ==", flush=True)
        cache_v8 = qualify_env_cache_v8(tmp)
        print(
            f"CACHE V8 PASS: disabled={cache_v8['disabled_opt']['wall_ms']}ms cold_base={cache_v8['cold_base']['wall_ms']}ms "
            f"cold_opt={cache_v8['cold_opt']['wall_ms']}ms warm_opt={cache_v8['warm_opt']['wall_ms']}ms "
            f"mut={cache_v8['mutated_lib_opt']['wall_ms']}ms keys={list(cache_v8['cache_artifacts_base_and_opt'].keys())}",
            flush=True,
        )

        print("== 3. Benchmarking pinned tsc 7.1.2 ==", flush=True)
        tsc = benchmark_tsc_incumbent(tmp, rounds=3)

    out_doc = {
        "tool": "xts-parity-cache-v8-and-tsc",
        "baseline_xts_rev": subprocess.check_output(["git", "-C", str(BASE_XTS), "rev-parse", "HEAD"], text=True).strip(),
        "optimized_xts_rev": subprocess.check_output(["git", "-C", str(OPT_XTS), "rev-parse", "HEAD"], text=True).strip(),
        "parity": parity,
        "env_cache_v8": cache_v8,
        "tsc_incumbent": tsc,
    }
    out_path = RECEIPTS / "parity-cache-v8-and-tsc-733fe13.json"
    out_path.write_text(json.dumps(out_doc, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}", flush=True)


if __name__ == "__main__":
    main()
