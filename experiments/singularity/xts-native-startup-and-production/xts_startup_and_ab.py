#!/usr/bin/env python3
"""Sections 1 & 2: Startup phase/column attribution + quiet alternating A/B (cold, warm-prep, default, hybrid)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import selectors
import shutil
import statistics
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from xts_census_and_parity import stage_mitt, stage_stuff_worker, stage_tinyspy


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def loadavg() -> str:
    try:
        return Path("/proc/loadavg").read_text(encoding="utf-8").strip()
    except Exception:
        return "unknown"


def run_child(argv: list[str], cwd: Path, env: dict[str, str]) -> dict[str, Any]:
    t0 = time.monotonic_ns()
    p = subprocess.Popen(argv, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert p.stdout is not None and p.stderr is not None
    sel = selectors.DefaultSelector()
    sel.register(p.stdout, selectors.EVENT_READ)
    sel.register(p.stderr, selectors.EVENT_READ)
    out_chunks: list[bytes] = []
    err_chunks: list[bytes] = []
    while sel.get_map():
        for key, _ in sel.select():
            data = os.read(key.fd, 65536)
            if not data:
                sel.unregister(key.fileobj)
                continue
            if key.fileobj is p.stdout:
                out_chunks.append(data)
            else:
                err_chunks.append(data)
    p.stdout.close()
    p.stderr.close()
    _, status, rusage = os.wait4(p.pid, 0)
    t1 = time.monotonic_ns()
    rc = os.waitstatus_to_exitcode(status)
    stdout = b"".join(out_chunks)
    stderr = b"".join(err_chunks)
    return {
        "exit_code": rc,
        "stdout_sha256": hashlib.sha256(stdout).hexdigest(),
        "stderr_sha256": hashlib.sha256(stderr).hexdigest(),
        "wall_ns": t1 - t0,
        "user_ns": int(rusage.ru_utime * 1e9),
        "sys_ns": int(rusage.ru_stime * 1e9),
        "cpu_ns": int((rusage.ru_utime + rusage.ru_stime) * 1e9),
        "max_rss_kib": int(rusage.ru_maxrss),
    }


def summarize_samples(rows: list[dict[str, Any]]) -> dict[str, Any]:
    walls = [x["wall_ns"] / 1e6 for x in rows]
    cpus = [x["cpu_ns"] / 1e6 for x in rows]
    rss = [x["max_rss_kib"] for x in rows]
    med = statistics.median(walls)
    spread = 100.0 * (max(walls) - min(walls)) / med if med > 0 else 0.0
    return {
        "wall_ms_median": round(med, 2),
        "wall_ms_all": [round(v, 2) for v in walls],
        "wall_spread_pct": round(spread, 2),
        "cpu_ms_median": round(statistics.median(cpus), 2),
        "max_rss_kib_median": int(statistics.median(rss)),
    }


def cmd_attr(args: argparse.Namespace) -> None:
    """Run instrumented phase & column attribution across xsh warm-prep, native-default, native-hybrid."""
    work_tmp = args.xts_root / ".work" / "tmp"
    args.out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="xts-attr-", dir=work_tmp) as td:
        tmp = Path(td)
        prep_cache = tmp / "prep-cache"
        prep_cache.mkdir(mode=0o700)
        os.chmod(prep_cache, 0o700)
        mitt = stage_mitt(args.xts_root, tmp / "mitt")
        stuff = stage_stuff_worker(args.xts_root, tmp / "stuff")
        voxl_src = args.voxl_dir / "web" / "src"

        base_env = {
            "PATH": f"{args.xsh_attr.parent}:/usr/bin:/bin",
            "XSH_MODULE_PATH": ".",
            "TMPDIR": str(work_tmp),
            "XTS_LIB_DIR": str(args.lib_dir),
            "XTS_ENV_CACHE": str(args.env_cache_dir),
        }
        # Warm XSH prepared cache for --help, check, bundle-library (3x so proof=trusted)
        warm_env = dict(base_env, XSH_PREPARED_CACHE=str(prep_cache))
        for wargs in [
            ["--help"],
            ["check", "--json", str(mitt)],
            ["bundle-library", "--iife", str(voxl_src), "client/main.ts", str(tmp / "warm-client.js")],
        ]:
            for _ in range(3):
                p = subprocess.run([str(args.xsh_attr), "src/xts.xsh", *wargs], cwd=args.xts_root, env=warm_env, capture_output=True)
                assert p.returncode == 0, f"warmup failed for {wargs}: {p.stderr.decode()}"

        summary: dict[str, Any] = {"load": loadavg(), "runs": {}}
        cases = [
            ("help", ["--help"]),
            ("mitt-check", ["check", "--json", str(mitt)]),
            ("stuff-check", ["check", "--json", str(stuff)]),
            ("voxl-bundle-client", ["bundle-library", "--iife", str(voxl_src), "client/main.ts", str(tmp / "out-client.js")]),
        ]
        engines = [
            ("xsh_warm_prep", [str(args.xsh_attr), "src/xts.xsh"], warm_env),
            ("native_default", [str(args.native_default_attr)], dict(base_env, XSH_PREPARED_CACHE="off")),
            ("native_hybrid", [str(args.native_hybrid_attr)], dict(base_env, XSH_PREPARED_CACHE="off")),
        ]
        for cname, cargs in cases:
            summary["runs"][cname] = {}
            for ename, prefix, eenv in engines:
                attr_file = args.out_dir / f"startup-attr-{ename}-{cname}.json"
                rec_file = tmp / f"prep-rec-{ename}-{cname}.json"
                env_run = dict(eenv, XSH_STARTUP_ATTR_OUT=str(attr_file))
                if ename == "xsh_warm_prep":
                    env_run["XSH_PREPARED_CACHE_RECEIPT"] = str(rec_file)
                res = run_child([*prefix, *cargs], args.xts_root, env_run)
                assert res["exit_code"] == 0, f"{ename} {cname} failed: {res}"
                data = json.loads(attr_file.read_text(encoding="utf-8"))
                prep_rec = json.loads(rec_file.read_text(encoding="utf-8")) if rec_file.exists() else None
                # Attach outer wait4 + prep receipt
                data["outer_wait4"] = res
                if prep_rec is not None:
                    data["prepared_cache_receipt"] = prep_rec
                attr_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

                # Print concise summary line
                phases = {p["name"]: p["wall_ns"] / 1e6 for p in data["phases"]}
                run_ms = phases.get("entry_dispatch_run", 0.0)
                setup_ms = (data["total_wall_ns"] / 1e6) - run_ms
                summary["runs"][cname][ename] = {
                    "outer_wall_ms": round(res["wall_ns"] / 1e6, 2),
                    "total_wall_ms": round(data["total_wall_ns"] / 1e6, 2),
                    "setup_wall_ms": round(setup_ms, 2),
                    "exec_wall_ms": round(run_ms, 2),
                    "vm_hwm_kib": data["vm_hwm_kib_end"],
                    "total_alloc_bytes": data["total_alloc_bytes"],
                    "total_peak_bytes": data["total_peak_bytes"],
                    "phases_ms": {k: round(v, 2) for k, v in phases.items()},
                }
                print(
                    f"attr {cname:18s} {ename:15s}: outer={res['wall_ns']/1e6:7.1f}ms "
                    f"setup={setup_ms:6.1f}ms exec={run_ms:7.1f}ms "
                    f"decode={phases.get('decode_image',0):5.1f}ms "
                    f"struct={phases.get('verify_structure',0):5.1f}ms "
                    f"full={phases.get('verify_full_semantic',0):5.1f}ms "
                    f"proof={phases.get('verify_proof_install',0):5.1f}ms "
                    f"hwm={data['vm_hwm_kib_end']}KiB",
                    flush=True,
                )
        (args.out_dir / "startup-attr-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


def cmd_ab(args: argparse.Namespace) -> None:
    """Run uninstrumented quiet alternating A/B benchmarks across cold, warm-prep, default, hybrid."""
    work_tmp = args.xts_root / ".work" / "tmp"
    with tempfile.TemporaryDirectory(prefix="xts-ab-", dir=work_tmp) as td:
        tmp = Path(td)
        prep_cache = tmp / "prep-cache"
        prep_cache.mkdir(mode=0o700)
        os.chmod(prep_cache, 0o700)

        stuff = stage_stuff_worker(args.xts_root, tmp / "stuff")
        mitt = stage_mitt(args.xts_root, tmp / "mitt")
        tinyspy = stage_tinyspy(args.xts_root, tmp / "tinyspy")
        stuff_src = args.xts_root / "tests" / "external" / "stuff"
        stuff_worker_files = [
            "entry.ts", "src/coordinator.ts", "src/gateway.ts", "src/runtime-types.ts",
            "src/s3.ts", "src/sigv4.ts", "src/telemetry.ts",
        ]
        stuff_dash_dir = args.stuff_dir / "repomod" / "dependencies" / "assets"
        stuff_dash_files = ["app.ts", "atlas.ts", "lines.ts", "search.ts", "stack.ts", "weight.ts"]
        stuff_cat_dir = args.stuff_dir / "crates" / "stuff-catalog" / "web"

        all_workloads: dict[str, dict[str, Any]] = {
            "help": {"args": ["--help"], "env_cache": False},
            "stuff-check-clean": {"args": ["check", "--json", str(stuff)], "env_cache": True},
            "mitt-check-clean": {"args": ["check", "--json", str(mitt)], "env_cache": True},
            "tinyspy-check-clean": {"args": ["check", "--json", str(tinyspy)], "env_cache": True, "expected_exit": 1},
            "stuff-worker-transpile": {
                "args_fn": lambda out: ["transpile", "--rewriteRelativeImportExtensions", str(stuff_src), str(out), *stuff_worker_files],
                "env_cache": False,
            },
            "stuff-dashboard-transpile": {
                "args_fn": lambda out: ["transpile", "--script", str(stuff_dash_dir), str(out), *stuff_dash_files],
                "env_cache": False,
            },
            "stuff-catalog-bundle": {
                "args_fn": lambda out: ["bundle-library", "--iife", str(stuff_cat_dir), "entry.ts", str(out / "catalog.js")],
                "env_cache": False,
            },
            "voxl-bundle-client": {
                "args_fn": lambda out: ["bundle-library", "--iife", str(args.voxl_dir / "web" / "src"), "client/main.ts", str(out / "client.js")],
                "env_cache": False,
            },
        }
        selected = [w.strip() for w in args.workloads.split(",") if w.strip()]
        base_env = {
            "PATH": f"{args.xsh_bin.parent}:/usr/bin:/bin",
            "XSH_MODULE_PATH": ".",
            "TMPDIR": str(work_tmp),
            "XTS_LIB_DIR": str(args.lib_dir),
        }
        warm_env = dict(base_env, XSH_PREPARED_CACHE=str(prep_cache), XTS_ENV_CACHE=str(args.env_cache_dir))

        # Warm each distinct subcommand 3x and assert proof=trusted
        prep_receipts: dict[str, Any] = {}
        seen_cmds: set[str] = set()
        for wid in selected:
            w = all_workloads[wid]
            out_w = tmp / f"warm-{wid}"
            out_w.mkdir(exist_ok=True)
            wargs = w["args_fn"](out_w) if "args_fn" in w else w["args"]
            cmd_key = wargs[0]
            if cmd_key in seen_cmds:
                continue
            seen_cmds.add(cmd_key)
            warm_args = ["check", "--json", str(mitt)] if cmd_key == "check" else wargs
            recs = []
            for idx in (1, 2, 3):
                rf = tmp / f"rec-{cmd_key}-{idx}.json"
                p = run_child([str(args.xsh_bin), "src/xts.xsh", *warm_args], args.xts_root, dict(warm_env, XSH_PREPARED_CACHE_RECEIPT=str(rf)))
                assert p["exit_code"] == 0, f"warmup failed for {cmd_key}"
                recs.append(json.loads(rf.read_text(encoding="utf-8"))["entry"])
            assert recs[2]["lookup"] in ("hit", "hit_checked") and recs[2]["proof"] == "trusted", f"expected trusted hit for {cmd_key}: {recs}"
            prep_receipts[cmd_key] = {"r1": recs[0], "r2": recs[1], "r3": recs[2]}
            print(f"prep-cache[{cmd_key}] verified: r3={recs[2]}", flush=True)

        load_before = loadavg()
        arms_list = [a.strip() for a in args.arms.split(",") if a.strip()]
        benchmarks: dict[str, Any] = {}
        for wid in selected:
            w = all_workloads[wid]
            samples: dict[str, list[dict[str, Any]]] = {a: [] for a in arms_list}
            for r in range(1, args.rounds + 1):
                order = list(arms_list) if r % 2 == 1 else list(reversed(arms_list))
                for arm in order:
                    out_d = tmp / f"ab-{wid}-{arm}-{r}"
                    out_d.mkdir(exist_ok=True)
                    wargs = w["args_fn"](out_d) if "args_fn" in w else w["args"]
                    if arm == "interp_cold":
                        env_r = dict(base_env, XSH_PREPARED_CACHE="off")
                        argv = [str(args.xsh_bin), "src/xts.xsh", *wargs]
                    elif arm == "interp_warm_prep":
                        env_r = dict(base_env, XSH_PREPARED_CACHE=str(prep_cache))
                        argv = [str(args.xsh_bin), "src/xts.xsh", *wargs]
                    elif arm == "native_default":
                        env_r = dict(base_env, XSH_PREPARED_CACHE="off")
                        argv = [str(args.native_default), *wargs]
                    elif arm == "native_hybrid":
                        env_r = dict(base_env, XSH_PREPARED_CACHE="off")
                        argv = [str(args.native_hybrid), *wargs]
                    elif arm == "native_hybrid_proof":
                        env_r = dict(base_env, XSH_PREPARED_CACHE="off")
                        argv = [str(args.native_hybrid_proof), *wargs]
                    elif arm == "native_hybrid_proof_aa":
                        env_r = dict(base_env, XSH_PREPARED_CACHE="off")
                        argv = [str(args.native_hybrid_proof), *wargs]
                    elif arm == "native_hybrid_aa":
                        env_r = dict(base_env, XSH_PREPARED_CACHE="off")
                        argv = [str(args.native_hybrid), *wargs]
                    else:
                        raise ValueError(arm)
                    if w["env_cache"]:
                        env_r["XTS_ENV_CACHE"] = str(args.env_cache_dir)
                    res = run_child(argv, args.xts_root, env_r)
                    expected_rc = w.get("expected_exit", 0)
                    assert res["exit_code"] == expected_rc, f"{wid} {arm} r={r} failed (want {expected_rc}): {res}"
                    samples[arm].append(res)

            summary = {arm: summarize_samples(rows) for arm, rows in samples.items()}
            ratios: dict[str, Any] = {}
            if "interp_warm_prep" in summary and "native_default" in summary:
                ratios["default_vs_warm_prep"] = round(summary["interp_warm_prep"]["wall_ms_median"] / summary["native_default"]["wall_ms_median"], 2)
            if "interp_warm_prep" in summary and "native_hybrid" in summary:
                ratios["hybrid_vs_warm_prep"] = round(summary["interp_warm_prep"]["wall_ms_median"] / summary["native_hybrid"]["wall_ms_median"], 2)
            if "interp_warm_prep" in summary and "native_hybrid_proof" in summary:
                ratios["hybrid_proof_vs_warm_prep"] = round(summary["interp_warm_prep"]["wall_ms_median"] / summary["native_hybrid_proof"]["wall_ms_median"], 2)
            if "native_hybrid" in summary and "native_hybrid_proof" in summary:
                ratios["hybrid_proof_vs_hybrid"] = round(summary["native_hybrid"]["wall_ms_median"] / summary["native_hybrid_proof"]["wall_ms_median"], 2)
            if "native_default" in summary and "native_hybrid" in summary:
                ratios["hybrid_vs_default"] = round(summary["native_default"]["wall_ms_median"] / summary["native_hybrid"]["wall_ms_median"], 2)
            if "interp_cold" in summary and "native_hybrid_proof" in summary:
                ratios["hybrid_proof_vs_cold"] = round(summary["interp_cold"]["wall_ms_median"] / summary["native_hybrid_proof"]["wall_ms_median"], 2)
            if "native_hybrid_proof" in summary and "native_hybrid_proof_aa" in summary:
                ratios["aa_ratio"] = round(summary["native_hybrid_proof"]["wall_ms_median"] / summary["native_hybrid_proof_aa"]["wall_ms_median"], 3)
            benchmarks[wid] = {"summary": summary, "ratios": ratios, "raw_samples": samples}
            parts = " ".join(f"{a}={summary[a]['wall_ms_median']}ms({summary[a]['wall_spread_pct']}%)" for a in arms_list)
            print(f"ab {wid:25s}: {parts} | {ratios}", flush=True)

        report = {
            "tool": "xts-startup-and-ab",
            "xsh_bin_sha256": sha256_file(args.xsh_bin),
            "native_default_sha256": sha256_file(args.native_default),
            "native_hybrid_sha256": sha256_file(args.native_hybrid),
            "native_hybrid_proof_sha256": sha256_file(args.native_hybrid_proof) if args.native_hybrid_proof else None,
            "rounds": args.rounds,
            "arms": arms_list,
            "load_before": load_before,
            "load_after": loadavg(),
            "prepared_cache_warmup_receipts": prep_receipts,
            "benchmarks": benchmarks,
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("attr")
    p1.add_argument("--xts-root", type=Path, required=True)
    p1.add_argument("--xsh-attr", type=Path, required=True)
    p1.add_argument("--native-default-attr", type=Path, required=True)
    p1.add_argument("--native-hybrid-attr", type=Path, required=True)
    p1.add_argument("--lib-dir", type=Path, required=True)
    p1.add_argument("--voxl-dir", type=Path, required=True)
    p1.add_argument("--env-cache-dir", type=Path, required=True)
    p1.add_argument("--out-dir", type=Path, required=True)

    p2 = sub.add_parser("ab")
    p2.add_argument("--xts-root", type=Path, required=True)
    p2.add_argument("--xsh-bin", type=Path, required=True)
    p2.add_argument("--native-default", type=Path, required=True)
    p2.add_argument("--native-hybrid", type=Path, required=True)
    p2.add_argument("--native-hybrid-proof", type=Path, default=None)
    p2.add_argument("--lib-dir", type=Path, required=True)
    p2.add_argument("--voxl-dir", type=Path, required=True)
    p2.add_argument("--stuff-dir", type=Path, required=True)
    p2.add_argument("--env-cache-dir", type=Path, required=True)
    p2.add_argument("--workloads", type=str, required=True)
    p2.add_argument("--arms", type=str, default="interp_warm_prep,native_default,native_hybrid")
    p2.add_argument("--rounds", type=int, default=3)
    p2.add_argument("--out", type=Path, required=True)

    args = ap.parse_args()
    if args.cmd == "attr":
        cmd_attr(args)
    else:
        cmd_ab(args)


if __name__ == "__main__":
    main()
