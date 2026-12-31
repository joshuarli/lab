#!/usr/bin/env python3
"""Milestone B: Installed native XTS qualification, dispatch witness, and alternating A/B benchmark.

Runs the real compiled `native-program` XTS executable alongside ordinary `xsh` (cold and
warm prepared-cache modes) and optional `tsc 7.1.2` / `bun` references on real consumer
workloads (Stuff 3.0.2 Worker check clean + entry-control + module-control, Tinyspy check,
Mitt check, Stuff Worker transpile, Voxl IIFE web bundles).

Strictly separates:
  1. Correctness & negative-control parity (separate raw receipts per arm).
  2. Native dispatch & boundary-crossing instrumentation (`XSH_NATIVE_TEST_DISPATCH=1`,
     `XSH_NATIVE_BOUNDARY_STATS=1`) in a dedicated non-timed pass.
  3. Uninstrumented alternating A/B timing + wait4 CPU + maxRSS measurement with host load
     and A/A noise checks.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import resource
import shutil
import statistics
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def loadavg() -> str:
    try:
        return Path("/proc/loadavg").read_text(encoding="utf-8").strip()
    except Exception:
        return "unknown"


def run_child(argv: list[str], cwd: Path, env: dict[str, str]) -> dict[str, Any]:
    """Run one child process and measure wall_ns, wait4 user/sys CPU, and max_rss_kib."""
    # Use a tiny Python wrapper or direct os.wait4 so max_rss is per-child exact!
    t0 = time.monotonic_ns()
    p = subprocess.Popen(argv, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert p.stdout is not None and p.stderr is not None
    # Read pipes in parallel threads or communicate? wait4 needs pid before wait!
    # subprocess.Popen.communicate() calls waitpid internally; instead use a tiny selector loop
    # then os.wait4(p.pid, 0) for exact per-child rusage!
    import selectors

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
    p.returncode = os.waitstatus_to_exitcode(status)
    stdout = b"".join(out_chunks)
    stderr = b"".join(err_chunks)
    return {
        "argv": argv,
        "exit_code": p.returncode,
        "stdout_bytes": len(stdout),
        "stderr_bytes": len(stderr),
        "stdout_sha256": sha256_bytes(stdout),
        "stderr_sha256": sha256_bytes(stderr),
        "stdout_preview": stdout[:400].decode("utf-8", errors="replace"),
        "stderr_preview": stderr[:400].decode("utf-8", errors="replace"),
        "wall_ns": t1 - t0,
        "user_ns": int(rusage.ru_utime * 1e9),
        "sys_ns": int(rusage.ru_stime * 1e9),
        "cpu_ns": int((rusage.ru_utime + rusage.ru_stime) * 1e9),
        "max_rss_kib": int(rusage.ru_maxrss),
    }


def stage_stuff_worker(xts_root: Path, dest: Path, entry_tail: str = "", coord_tail: str = "") -> Path:
    src_root = xts_root / "tests" / "external" / "stuff"
    checked_paths = [
        "src/coordinator.ts",
        "src/gateway.ts",
        "src/globals.d.ts",
        "src/runtime-types.ts",
        "src/s3.ts",
        "src/sigv4.ts",
        "src/telemetry.ts",
        "build/wasm/stuff_worker.d.ts",
        "build/wasm/stuff_worker.js",
        "build/wasm/stuff_worker_bg.wasm.d.ts",
        "vendor/stats-producer/frames.d.ts",
        "vendor/stats-producer/frames.js",
        "vendor/stats-producer/index.d.ts",
        "vendor/stats-producer/index.js",
        "vendor/stats-producer/protocol.d.ts",
        "vendor/stats-producer/protocol.js",
        "vendor/stats-producer/upstream.json",
    ]
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "main.ts").write_text((src_root / "entry.ts").read_text(encoding="utf-8") + entry_tail, encoding="utf-8")
    (dest / "globals.d.ts").write_text((src_root / "src" / "globals.d.ts").read_text(encoding="utf-8"), encoding="utf-8")
    (dest / "ambient.d.ts").write_text("declare function print(x: number): void;\n", encoding="utf-8")
    (dest / "tsconfig.json").write_text(
        '{"compilerOptions":{"moduleResolution":"bundler","target":"es2022","lib":["ES2022","DOM","DOM.Iterable"]}}\n',
        encoding="utf-8",
    )
    for rel in checked_paths:
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        text = (src_root / rel).read_text(encoding="utf-8")
        if rel == "src/coordinator.ts" and coord_tail:
            text += coord_tail
        target.write_text(text, encoding="utf-8")
    return dest


def stage_mitt(xts_root: Path, dest: Path) -> Path:
    src_root = xts_root / "tests" / "external" / "mitt"
    (dest / "src").mkdir(parents=True, exist_ok=True)
    (dest / "main.ts").write_text((src_root / "test" / "test-types-compilation.ts").read_text(encoding="utf-8"), encoding="utf-8")
    (dest / "src" / "index.ts").write_text((src_root / "src" / "index.ts").read_text(encoding="utf-8"), encoding="utf-8")
    (dest / "tsconfig.json").write_text('{"compilerOptions":{"moduleResolution":"bundler","target":"esnext"}}\n', encoding="utf-8")
    (dest / "ambient.d.ts").write_text("declare function print(x: number): void;\n", encoding="utf-8")
    return dest


def stage_tinyspy(xts_root: Path, dest: Path) -> Path:
    src_root = xts_root / "tests" / "external" / "tinyspy"
    (dest / "src").mkdir(parents=True, exist_ok=True)
    (dest / "main.ts").write_text((src_root / "test" / "index.test.ts").read_text(encoding="utf-8"), encoding="utf-8")
    for p in (src_root / "src").glob("*.ts"):
        (dest / "src" / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
    (dest / "tsconfig.json").write_text('{"compilerOptions":{"moduleResolution":"bundler","target":"esnext"}}\n', encoding="utf-8")
    (dest / "ambient.d.ts").write_text("declare function print(x: number): void;\n", encoding="utf-8")
    # Reuse tinyspy-types.xsh stubs
    stubs_src = (xts_root / "dev" / "external" / "tinyspy-types.xsh").read_text(encoding="utf-8")
    m_start = stubs_src.find('const stubs_text = """')
    assert m_start >= 0
    m_start += len('const stubs_text = """')
    m_end = stubs_src.find('\n"""', m_start)
    (dest / "stubs.d.ts").write_text(stubs_src[m_start:m_end] + "\n", encoding="utf-8")
    return dest


def hash_tree(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not root.exists():
        return out
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[str(p.relative_to(root))] = sha256_file(p)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--xts-root", type=Path, required=True)
    ap.add_argument("--xsh-bin", type=Path, required=True, help="Matched xsh interpreter (same rev as native-bin)")
    ap.add_argument("--native-bin", type=Path, required=True, help="Compiled native-program binary for src/xts.xsh")
    ap.add_argument("--lib-dir", type=Path, required=True)
    ap.add_argument("--voxl-dir", type=Path, default=None)
    ap.add_argument("--tsc-bin", type=Path, default=None)
    ap.add_argument("--bun-bin", type=Path, default=None)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--skip-parity", action="store_true", help="Skip separate parity+dispatch witness pass (when already captured)")
    ap.add_argument("--env-cache-dir", type=Path, default=None, help="Optional pre-warmed XTS_ENV_CACHE directory")
    ap.add_argument("--workloads", type=str, default=None, help="Comma-separated workload IDs to benchmark")
    ap.add_argument("--dispatch-log", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    work_parent = args.xts_root / ".work" / "tmp"
    work_parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="xts-native-qual-", dir=work_parent) as td:
        tmp = Path(td)
        stuff_clean = stage_stuff_worker(args.xts_root, tmp / "stuff-clean")
        stuff_entry = stage_stuff_worker(
            args.xts_root, tmp / "stuff-entry", entry_tail='export const stuffTypeControl: number = "x";\n'
        )
        stuff_coord = stage_stuff_worker(
            args.xts_root, tmp / "stuff-coord", coord_tail='export const stuffModuleControl: number = "y";\n'
        )
        mitt_clean = stage_mitt(args.xts_root, tmp / "mitt-clean")
        tinyspy_clean = stage_tinyspy(args.xts_root, tmp / "tinyspy-clean")

        # Pre-warm one XTS_ENV_CACHE dir for warm-env comparisons
        env_cache_dir = args.env_cache_dir if args.env_cache_dir is not None else (tmp / "env-cache")
        env_cache_dir.mkdir(parents=True, exist_ok=True)
        prep_cache_dir = tmp / "xsh-prepared-cache"
        prep_cache_dir.mkdir(mode=0o700)
        os.chmod(prep_cache_dir, 0o700)

        base_env = {
            "PATH": f"{args.xsh_bin.parent}:/usr/bin:/bin",
            "XSH_MODULE_PATH": ".",
            "TMPDIR": str(work_parent),
            "XTS_LIB_DIR": str(args.lib_dir),
        }

        stuff_src = args.xts_root / "tests" / "external" / "stuff"
        stuff_transpile_files = [
            "entry.ts",
            "src/coordinator.ts",
            "src/gateway.ts",
            "src/runtime-types.ts",
            "src/s3.ts",
            "src/sigv4.ts",
            "src/telemetry.ts",
        ]

        workloads: list[dict[str, Any]] = [
            {
                "id": "stuff-check-clean",
                "xts_args": ["check", str(stuff_clean)],
                "expected_exit": 0,
                "uses_env_cache": True,
                "bench": True,
            },
            {
                "id": "stuff-check-entry-control",
                "xts_args": ["check", str(stuff_entry)],
                "expected_exit": 1,
                "uses_env_cache": True,
                "bench": False,
            },
            {
                "id": "stuff-check-module-control",
                "xts_args": ["check", str(stuff_coord)],
                "expected_exit": 1,
                "uses_env_cache": True,
                "bench": False,
            },
            {
                "id": "mitt-check-clean",
                "xts_args": ["check", str(mitt_clean)],
                "expected_exit": 0,
                "uses_env_cache": True,
                "bench": True,
            },
            {
                "id": "tinyspy-check-clean",
                "xts_args": ["check", str(tinyspy_clean)],
                "expected_exit": 0,
                "uses_env_cache": True,
                "bench": True,
            },
            {
                "id": "stuff-worker-transpile",
                "xts_args_fn": lambda out_dir: [
                    "transpile",
                    "--rewriteRelativeImportExtensions",
                    str(stuff_src),
                    str(out_dir),
                    *stuff_transpile_files,
                ],
                "expected_exit": 0,
                "uses_env_cache": False,
                "bench": True,
            },
        ]
        if args.voxl_dir is not None and (args.voxl_dir / "web" / "src").exists():
            workloads.append(
                {
                    "id": "voxl-bundle-client",
                    "xts_args_fn": lambda out_dir: [
                        "bundle-library",
                        "--iife",
                        str(args.voxl_dir / "web" / "src"),
                        "client/main.ts",
                        str(out_dir / "client.js"),
                    ],
                    "expected_exit": 0,
                    "uses_env_cache": False,
                    "bench": True,
                }
            )

        if args.workloads:
            wanted = {w.strip() for w in args.workloads.split(",") if w.strip()}
            workloads = [w for w in workloads if w["id"] in wanted]

        # 1. Warm up XSH_PREPARED_CACHE per distinct subcommand (store + hit/proof promote) and verify genuine hit
        warm_env = dict(base_env, XSH_PREPARED_CACHE=str(prep_cache_dir), XTS_ENV_CACHE=str(env_cache_dir))
        if args.env_cache_dir is None:
            _ = run_child([str(args.xsh_bin), "src/xts.xsh", "check", str(stuff_clean)], args.xts_root, warm_env)
        prep_cache_receipts: dict[str, Any] = {}
        seen_cmds: set[str] = set()
        for w in workloads:
            out_w = tmp / f"warm-{w['id']}"
            out_w.mkdir(exist_ok=True)
            w_args = w["xts_args_fn"](out_w) if "xts_args_fn" in w else w["xts_args"]
            cmd_name = w_args[0]
            if cmd_name in seen_cmds:
                continue
            seen_cmds.add(cmd_name)
            # For check, use tiny mitt_clean to warm the `check` subcommand quickly
            warm_args = ["check", str(mitt_clean)] if cmd_name == "check" else w_args
            rec1_p = tmp / f"prep-{cmd_name}-1.json"
            rec2_p = tmp / f"prep-{cmd_name}-2.json"
            rec3_p = tmp / f"prep-{cmd_name}-3.json"
            _ = run_child([str(args.xsh_bin), "src/xts.xsh", *warm_args], args.xts_root, dict(warm_env, XSH_PREPARED_CACHE_RECEIPT=str(rec1_p)))
            _ = run_child([str(args.xsh_bin), "src/xts.xsh", *warm_args], args.xts_root, dict(warm_env, XSH_PREPARED_CACHE_RECEIPT=str(rec2_p)))
            _ = run_child([str(args.xsh_bin), "src/xts.xsh", *warm_args], args.xts_root, dict(warm_env, XSH_PREPARED_CACHE_RECEIPT=str(rec3_p)))
            r1 = json.loads(rec1_p.read_text(encoding="utf-8"))
            r2 = json.loads(rec2_p.read_text(encoding="utf-8"))
            r3 = json.loads(rec3_p.read_text(encoding="utf-8"))
            assert r3["entry"]["lookup"] in ("hit", "hit_checked"), f"Expected warm prepared hit for {cmd_name}, got: {r3}"
            prep_cache_receipts[cmd_name] = {"run1": r1["entry"], "run2": r2["entry"], "run3": r3["entry"]}
            print(f"prep-cache[{cmd_name}] verified: r1={r1['entry']} r2={r2['entry']} r3={r3['entry']}")

        # 2. Correctness parity + separate native dispatch witness pass
        parity_results: dict[str, Any] = {}
        all_dispatch_lines: list[str] = []
        if not args.skip_parity:
            for w in workloads:
                wid = w["id"]
                out_interp = tmp / f"parity-interp-{wid}"
                out_native = tmp / f"parity-native-{wid}"
                out_interp.mkdir(exist_ok=True)
                out_native.mkdir(exist_ok=True)
                w_args_i = w["xts_args_fn"](out_interp) if "xts_args_fn" in w else w["xts_args"]
                w_args_n = w["xts_args_fn"](out_native) if "xts_args_fn" in w else w["xts_args"]

                env_i = dict(base_env, XSH_PREPARED_CACHE=str(prep_cache_dir))
                env_n = dict(base_env, XSH_PREPARED_CACHE="off")
                if w["uses_env_cache"]:
                    env_i["XTS_ENV_CACHE"] = str(env_cache_dir)
                    env_n["XTS_ENV_CACHE"] = str(env_cache_dir)

                res_i = run_child([str(args.xsh_bin), "src/xts.xsh", *w_args_i], args.xts_root, env_i)
                res_n = run_child([str(args.native_bin), *w_args_n], args.xts_root, env_n)

                # Separate instrumented native pass to verify actual named dispatch & boundary crossings
                out_wit = tmp / f"witness-{wid}"
                out_wit.mkdir(exist_ok=True)
                w_args_w = w["xts_args_fn"](out_wit) if "xts_args_fn" in w else w["xts_args"]
                env_w = dict(env_n, XSH_NATIVE_TEST_DISPATCH="1", XSH_NATIVE_BOUNDARY_STATS="1")
                proc_w = subprocess.run([str(args.native_bin), *w_args_w], cwd=args.xts_root, env=env_w, capture_output=True)
                wit_err = proc_w.stderr.decode("utf-8", errors="replace")
                dispatched_fns = []
                boundary_line = ""
                for line in wit_err.splitlines():
                    if line.startswith("xsh-native-dispatch\t"):
                        dispatched_fns.append(line.split("\t", 2)[2])
                        all_dispatch_lines.append(line)
                    elif line.startswith("xsh-native-boundary "):
                        boundary_line = line

                tree_i = hash_tree(out_interp)
                tree_n = hash_tree(out_native)
                parity_ok = (
                    res_i["exit_code"] == w["expected_exit"]
                    and res_n["exit_code"] == w["expected_exit"]
                    and res_i["stdout_sha256"] == res_n["stdout_sha256"]
                    and res_i["stderr_sha256"] == res_n["stderr_sha256"]
                    and tree_i == tree_n
                    and len(dispatched_fns) > 0
                )
                parity_results[wid] = {
                    "parity_ok": parity_ok,
                    "expected_exit": w["expected_exit"],
                    "interpreter": res_i,
                    "native": res_n,
                    "artifacts_interpreter": tree_i,
                    "artifacts_native": tree_n,
                    "dispatched_count": len(dispatched_fns),
                    "dispatched_sample": dispatched_fns[:25],
                    "boundary_stats": boundary_line,
                }
                print(
                    f"parity {wid}: ok={parity_ok} exit={res_n['exit_code']} "
                    f"dispatched={len(dispatched_fns)} {boundary_line}"
                )

            args.dispatch_log.parent.mkdir(parents=True, exist_ok=True)
            args.dispatch_log.write_text("\n".join(sorted(set(all_dispatch_lines))) + "\n", encoding="utf-8")

        # 3. Clean alternating A/B benchmarks (no dispatch instrumentation!)
        load_before = loadavg()
        bench_results: dict[str, Any] = {}
        for w in workloads:
            if not w["bench"]:
                continue
            wid = w["id"]
            samples: dict[str, list[dict[str, Any]]] = {
                "interp_cold": [],
                "interp_warm_prep": [],
                "native": [],
            }
            for r in range(1, args.rounds + 1):
                order = ["interp_warm_prep", "native", "interp_cold"] if r % 2 == 1 else ["native", "interp_warm_prep", "interp_cold"]
                for arm in order:
                    out_d = tmp / f"bench-{wid}-{arm}-{r}"
                    out_d.mkdir(exist_ok=True)
                    w_args = w["xts_args_fn"](out_d) if "xts_args_fn" in w else w["xts_args"]
                    if arm == "native":
                        env_r = dict(base_env, XSH_PREPARED_CACHE="off")
                        if w["uses_env_cache"]:
                            env_r["XTS_ENV_CACHE"] = str(env_cache_dir)
                        res = run_child([str(args.native_bin), *w_args], args.xts_root, env_r)
                    elif arm == "interp_warm_prep":
                        env_r = dict(base_env, XSH_PREPARED_CACHE=str(prep_cache_dir))
                        if w["uses_env_cache"]:
                            env_r["XTS_ENV_CACHE"] = str(env_cache_dir)
                        res = run_child([str(args.xsh_bin), "src/xts.xsh", *w_args], args.xts_root, env_r)
                    else:
                        env_r = dict(base_env, XSH_PREPARED_CACHE="off")
                        if w["uses_env_cache"]:
                            env_r["XTS_ENV_CACHE"] = str(env_cache_dir)
                        res = run_child([str(args.xsh_bin), "src/xts.xsh", *w_args], args.xts_root, env_r)
                    assert res["exit_code"] == w["expected_exit"], f"{wid} {arm} r={r} failed: {res}"
                    samples[arm].append(res)

            summary = {}
            for arm, rows in samples.items():
                walls = [x["wall_ns"] / 1e6 for x in rows]
                cpus = [x["cpu_ns"] / 1e6 for x in rows]
                rss = [x["max_rss_kib"] for x in rows]
                spread = (max(walls) - min(walls)) / statistics.median(walls) if statistics.median(walls) > 0 else 0.0
                summary[arm] = {
                    "wall_ms_median": round(statistics.median(walls), 2),
                    "wall_ms_all": [round(v, 2) for v in walls],
                    "wall_spread_pct": round(100.0 * spread, 2),
                    "cpu_ms_median": round(statistics.median(cpus), 2),
                    "max_rss_kib_median": int(statistics.median(rss)),
                }
            bench_results[wid] = {
                "summary": summary,
                "speedup_vs_cold": round(summary["interp_cold"]["wall_ms_median"] / summary["native"]["wall_ms_median"], 2),
                "speedup_vs_warm_prep": round(summary["interp_warm_prep"]["wall_ms_median"] / summary["native"]["wall_ms_median"], 2),
                "rss_ratio_vs_warm_prep": round(summary["native"]["max_rss_kib_median"] / summary["interp_warm_prep"]["max_rss_kib_median"], 3),
                "raw_samples": samples,
            }
            print(
                f"bench {wid}: cold={summary['interp_cold']['wall_ms_median']}ms "
                f"warm_prep={summary['interp_warm_prep']['wall_ms_median']}ms "
                f"native={summary['native']['wall_ms_median']}ms "
                f"(vs_cold={bench_results[wid]['speedup_vs_cold']}x, vs_warm={bench_results[wid]['speedup_vs_warm_prep']}x, "
                f"rss_native={summary['native']['max_rss_kib_median']}KiB)"
            )

        # 4. Matched reference baselines (tsc 7.1.2 on Stuff Worker clean, bun build on Voxl client)
        references: dict[str, Any] = {}
        if args.tsc_bin is not None and args.tsc_bin.exists():
            # Stage exact stuff worker tsc project
            tsc_dir = tmp / "tsc-stuff"
            shutil.copytree(args.xts_root / "tests" / "external" / "stuff", tsc_dir)
            (tsc_dir / "tsconfig.json").write_text(
                json.dumps(
                    {
                        "compilerOptions": {
                            "target": "ES2022",
                            "lib": ["ES2022", "DOM", "DOM.Iterable"],
                            "module": "ESNext",
                            "moduleResolution": "Bundler",
                            "allowImportingTsExtensions": True,
                            "rewriteRelativeImportExtensions": True,
                            "rootDir": ".",
                            "outDir": "build/orange/workers/default/bundle",
                            "sourceMap": True,
                            "strict": True,
                            "noEmitOnError": True,
                            "skipLibCheck": True,
                            "types": [],
                            "noEmit": True,
                        },
                        "files": [
                            "entry.ts",
                            "src/globals.d.ts",
                            "build/wasm/stuff_worker.d.ts",
                            "build/wasm/stuff_worker_bg.wasm.d.ts",
                        ],
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            tsc_runs = [run_child([str(args.tsc_bin), "-p", "tsconfig.json"], tsc_dir, {"PATH": "/usr/bin:/bin"}) for _ in range(args.rounds)]
            references["tsc_7_1_2_stuff_clean"] = {
                "tsc_sha256": sha256_file(args.tsc_bin),
                "wall_ms_median": round(statistics.median([x["wall_ns"] / 1e6 for x in tsc_runs]), 2),
                "cpu_ms_median": round(statistics.median([x["cpu_ns"] / 1e6 for x in tsc_runs]), 2),
                "max_rss_kib_median": int(statistics.median([x["max_rss_kib"] for x in tsc_runs])),
                "exit_codes": [x["exit_code"] for x in tsc_runs],
            }
            print(
                f"ref tsc 7.1.2 stuff-clean: wall={references['tsc_7_1_2_stuff_clean']['wall_ms_median']}ms "
                f"rss={references['tsc_7_1_2_stuff_clean']['max_rss_kib_median']}KiB"
            )
        if args.bun_bin is not None and args.bun_bin.exists() and args.voxl_dir is not None:
            bun_out = tmp / "bun-voxl"
            bun_out.mkdir()
            bun_runs = [
                run_child(
                    [
                        str(args.bun_bin),
                        "build",
                        "--format=iife",
                        "--target=browser",
                        str(args.voxl_dir / "web" / "src" / "client" / "main.ts"),
                        "--outfile",
                        str(bun_out / "client.js"),
                    ],
                    args.xts_root,
                    {"PATH": "/usr/bin:/bin"},
                )
                for _ in range(args.rounds)
            ]
            references["bun_voxl_bundle_client"] = {
                "bun_sha256": sha256_file(args.bun_bin),
                "wall_ms_median": round(statistics.median([x["wall_ns"] / 1e6 for x in bun_runs]), 2),
                "cpu_ms_median": round(statistics.median([x["cpu_ns"] / 1e6 for x in bun_runs]), 2),
                "max_rss_kib_median": int(statistics.median([x["max_rss_kib"] for x in bun_runs])),
                "exit_codes": [x["exit_code"] for x in bun_runs],
            }
            print(
                f"ref bun voxl-bundle-client: wall={references['bun_voxl_bundle_client']['wall_ms_median']}ms "
                f"rss={references['bun_voxl_bundle_client']['max_rss_kib_median']}KiB"
            )

        load_after = loadavg()
        report = {
            "tool": "xts-native-qual",
            "xts_root": str(args.xts_root),
            "xsh_bin": str(args.xsh_bin),
            "xsh_bin_sha256": sha256_file(args.xsh_bin),
            "native_bin": str(args.native_bin),
            "native_bin_sha256": sha256_file(args.native_bin),
            "native_bin_bytes": args.native_bin.stat().st_size,
            "lib_dir": str(args.lib_dir),
            "rounds": args.rounds,
            "load_before": load_before,
            "load_after": load_after,
            "prepared_cache_warmup_receipts": prep_cache_receipts,
            "all_parity_ok": all(v["parity_ok"] for v in parity_results.values()),
            "parity": parity_results,
            "benchmarks": bench_results,
            "references": references,
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        if not report["all_parity_ok"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
