#!/usr/bin/env python3
"""Current-revision XTS (2a38f87) census, default/hybrid parity, and dispatch witness.

Strictly separates:
  1. Unresolved-ops & diagnostic census via `xts check --json` across all 6 core projects
     (Stuff Worker clean + entry/module controls, Mitt, Tinyspy, Voxl page/worker/worklet).
  2. Byte-identical parity (exit code, stdout, stderr, emitted files) across
     ordinary xsh@0a7fcdc9, native-default, and native-hybrid on core + Stuff cohort workloads.
  3. Separate non-timed native dispatch & boundary-crossing witness passes
     (`XSH_NATIVE_TEST_DISPATCH=1`, `XSH_NATIVE_BOUNDARY_STATS=1`) for default vs hybrid.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import selectors
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def hash_tree(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not root.exists():
        return out
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[str(p.relative_to(root))] = sha256_file(p)
    return out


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
        "stdout_bytes": len(stdout),
        "stderr_bytes": len(stderr),
        "stdout_sha256": sha256_bytes(stdout),
        "stderr_sha256": sha256_bytes(stderr),
        "stdout_text": stdout.decode("utf-8", errors="replace"),
        "stderr_preview": stderr[:400].decode("utf-8", errors="replace"),
        "wall_ns": t1 - t0,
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
    stubs_src = (xts_root / "dev" / "external" / "tinyspy-types.xsh").read_text(encoding="utf-8")
    m_start = stubs_src.find('const stubs_text = """')
    assert m_start >= 0
    m_start += len('const stubs_text = """')
    m_end = stubs_src.find('\n"""', m_start)
    (dest / "stubs.d.ts").write_text(stubs_src[m_start:m_end] + "\n", encoding="utf-8")
    return dest


def stage_voxl_project(voxl_dir: Path, dest: Path, label: str) -> Path:
    web = voxl_dir / "web"
    src_root = web / "src"
    dest.mkdir(parents=True, exist_ok=True)
    for p in src_root.rglob("*.ts"):
        rel = p.relative_to(web)
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(p.read_bytes())
    roots = ["main.ts"]
    if label == "page":
        lib = ["ES2022", "DOM", "DOM.Iterable"]
        (dest / "dom-extra.d.ts").write_bytes((src_root / "types" / "dom-extra.d.ts").read_bytes())
        roots.append("dom-extra.d.ts")
        (dest / "main.ts").write_text('import {} from "./src/client/main";\n', encoding="utf-8")
    elif label == "worker":
        lib = ["ES2022", "WebWorker"]
        (dest / "main.ts").write_text('import {} from "./src/worker";\n', encoding="utf-8")
    elif label == "worklet":
        lib = ["ES2022", "WebWorker"]
        (dest / "worklet.d.ts").write_bytes((src_root / "types" / "worklet.d.ts").read_bytes())
        roots.append("worklet.d.ts")
        (dest / "main.ts").write_text('import {} from "./src/worklets/audio";\nimport {} from "./src/worklets/mic";\n', encoding="utf-8")
    else:
        raise ValueError(label)
    (dest / "tsconfig.json").write_text(
        json.dumps({"compilerOptions": {"moduleResolution": "bundler", "target": "es2022", "lib": lib}, "files": roots}) + "\n",
        encoding="utf-8",
    )
    return dest


def parse_witness(stderr_text: str) -> tuple[list[str], str]:
    dispatched: list[str] = []
    boundary = ""
    for line in stderr_text.splitlines():
        if line.startswith("xsh-native-dispatch\t"):
            parts = line.split("\t", 2)
            if len(parts) == 3:
                dispatched.append(parts[2])
        elif line.startswith("xsh-native-boundary "):
            boundary = line
    return sorted(set(dispatched)), boundary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--xts-root", type=Path, required=True)
    ap.add_argument("--xsh-bin", type=Path, required=True)
    ap.add_argument("--native-default", type=Path, required=True)
    ap.add_argument("--native-hybrid", type=Path, required=True)
    ap.add_argument("--lib-dir", type=Path, required=True)
    ap.add_argument("--voxl-dir", type=Path, required=True)
    ap.add_argument("--stuff-dir", type=Path, required=True)
    ap.add_argument("--env-cache-dir", type=Path, required=True)
    ap.add_argument("--workloads", type=str, default=None, help="Optional comma-separated workload IDs")
    ap.add_argument("--tag", type=str, default="all", help="Output receipt filename tag")
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()

    args.env_cache_dir.mkdir(parents=True, exist_ok=True)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    work_tmp = args.xts_root / ".work" / "tmp"

    with tempfile.TemporaryDirectory(prefix="xts-2a38f87-qual-", dir=work_tmp) as td:
        tmp = Path(td)
        prep_cache = tmp / "xsh-prep"
        prep_cache.mkdir(mode=0o700)
        os.chmod(prep_cache, 0o700)

        stuff_clean = stage_stuff_worker(args.xts_root, tmp / "stuff-clean")
        stuff_entry = stage_stuff_worker(args.xts_root, tmp / "stuff-entry", entry_tail='export const stuffTypeControl: number = "x";\n')
        stuff_coord = stage_stuff_worker(args.xts_root, tmp / "stuff-coord", coord_tail='export const stuffModuleControl: number = "y";\n')
        mitt_clean = stage_mitt(args.xts_root, tmp / "mitt-clean")
        tinyspy_clean = stage_tinyspy(args.xts_root, tmp / "tinyspy-clean")
        voxl_page = stage_voxl_project(args.voxl_dir, tmp / "voxl-page", "page")
        voxl_worker = stage_voxl_project(args.voxl_dir, tmp / "voxl-worker", "worker")
        voxl_worklet = stage_voxl_project(args.voxl_dir, tmp / "voxl-worklet", "worklet")

        stuff_src = args.xts_root / "tests" / "external" / "stuff"
        stuff_worker_files = [
            "entry.ts", "src/coordinator.ts", "src/gateway.ts", "src/runtime-types.ts",
            "src/s3.ts", "src/sigv4.ts", "src/telemetry.ts",
        ]
        stuff_dash_dir = args.stuff_dir / "repomod" / "dependencies" / "assets"
        stuff_dash_files = ["app.ts", "atlas.ts", "lines.ts", "search.ts", "stack.ts", "weight.ts"]
        stuff_catalog_dir = args.stuff_dir / "crates" / "stuff-catalog" / "web"

        workloads: list[dict[str, Any]] = [
            {"id": "stuff-check-clean", "args": ["check", "--json", str(stuff_clean)], "expected_exit": 0, "env_cache": True, "is_check": True},
            {"id": "stuff-check-entry-control", "args": ["check", "--json", str(stuff_entry)], "expected_exit": 1, "env_cache": True, "is_check": True},
            {"id": "stuff-check-module-control", "args": ["check", "--json", str(stuff_coord)], "expected_exit": 1, "env_cache": True, "is_check": True},
            {"id": "mitt-check-clean", "args": ["check", "--json", str(mitt_clean)], "expected_exit": 0, "env_cache": True, "is_check": True},
            {"id": "tinyspy-check-clean", "args": ["check", "--json", str(tinyspy_clean)], "expected_exit": 0, "env_cache": True, "is_check": True},
            {"id": "voxl-page-check-clean", "args": ["check", "--json", str(voxl_page)], "expected_exit": 0, "env_cache": True, "is_check": True},
            {"id": "voxl-worker-check-clean", "args": ["check", "--json", str(voxl_worker)], "expected_exit": 0, "env_cache": True, "is_check": True},
            {"id": "voxl-worklet-check-clean", "args": ["check", "--json", str(voxl_worklet)], "expected_exit": 0, "env_cache": True, "is_check": True},
            {
                "id": "stuff-worker-transpile",
                "args_fn": lambda out: ["transpile", "--rewriteRelativeImportExtensions", str(stuff_src), str(out), *stuff_worker_files],
                "expected_exit": 0,
                "env_cache": False,
                "is_check": False,
            },
            {
                "id": "stuff-dashboard-transpile",
                "args_fn": lambda out: ["transpile", "--script", str(stuff_dash_dir), str(out), *stuff_dash_files],
                "expected_exit": 0,
                "env_cache": False,
                "is_check": False,
            },
            {
                "id": "stuff-catalog-bundle",
                "args_fn": lambda out: ["bundle-library", "--iife", str(stuff_catalog_dir), "entry.ts", str(out / "catalog.js")],
                "expected_exit": 0,
                "env_cache": False,
                "is_check": False,
            },
            {
                "id": "voxl-bundle-client",
                "args_fn": lambda out: ["bundle-library", "--iife", str(args.voxl_dir / "web" / "src"), "client/main.ts", str(out / "client.js")],
                "expected_exit": 0,
                "env_cache": False,
                "is_check": False,
            },
        ]

        if args.workloads:
            wanted = {x.strip() for x in args.workloads.split(",") if x.strip()}
            workloads = [w for w in workloads if w["id"] in wanted]

        base_env = {
            "PATH": f"{args.xsh_bin.parent}:/usr/bin:/bin",
            "XSH_MODULE_PATH": ".",
            "TMPDIR": str(work_tmp),
            "XTS_LIB_DIR": str(args.lib_dir),
        }

        # Pre-warm XSH prepared cache for `check` and WebWorker Cache v7 if missing
        warm_env = dict(base_env, XSH_PREPARED_CACHE=str(prep_cache), XTS_ENV_CACHE=str(args.env_cache_dir))
        if len(list(args.env_cache_dir.glob("stdlib-env-*.json"))) < 3:
            for pre in (mitt_clean, stuff_clean, voxl_worker):
                subprocess.run([str(args.native_hybrid), "check", "--json", str(pre)], cwd=args.xts_root, env=warm_env, capture_output=True)
        for _ in range(3):
            subprocess.run([str(args.xsh_bin), "src/xts.xsh", "check", "--json", str(mitt_clean)], cwd=args.xts_root, env=warm_env, capture_output=True)

        results: dict[str, Any] = {}
        census: dict[str, Any] = {}
        dispatch_default_all: set[str] = set()
        dispatch_hybrid_all: set[str] = set()

        for w in workloads:
            wid = w["id"]
            env_i = dict(base_env, XSH_PREPARED_CACHE=str(prep_cache))
            env_n = dict(base_env, XSH_PREPARED_CACHE="off")
            if w["env_cache"]:
                env_i["XTS_ENV_CACHE"] = str(args.env_cache_dir)
                env_n["XTS_ENV_CACHE"] = str(args.env_cache_dir)

            arm_out: dict[str, Any] = {}
            arm_trees: dict[str, dict[str, str]] = {}
            for arm, cmd_prefix, env_a in [
                ("ordinary", [str(args.xsh_bin), "src/xts.xsh"], env_i),
                ("native_default", [str(args.native_default)], env_n),
                ("native_hybrid", [str(args.native_hybrid)], env_n),
            ]:
                out_d = tmp / f"{wid}-{arm}"
                out_d.mkdir(exist_ok=True)
                w_args = w["args_fn"](out_d) if "args_fn" in w else w["args"]
                res = run_child([*cmd_prefix, *w_args], args.xts_root, env_a)
                arm_out[arm] = {k: v for k, v in res.items() if k != "stdout_text"}
                arm_out[arm]["stdout_preview"] = res["stdout_text"][:300]
                arm_trees[arm] = hash_tree(out_d)
                if arm == "ordinary" and w["is_check"]:
                    parsed = json.loads(res["stdout_text"]) if res["stdout_text"].strip().startswith("{") else None
                    census[wid] = {"exit_code": res["exit_code"], "raw_stdout": res["stdout_text"].strip(), "parsed": parsed}

            # Separate non-timed dispatch & boundary witness passes for default & hybrid
            witness: dict[str, Any] = {}
            for mode, nbin, agg_set in [
                ("default", args.native_default, dispatch_default_all),
                ("hybrid", args.native_hybrid, dispatch_hybrid_all),
            ]:
                out_w = tmp / f"{wid}-witness-{mode}"
                out_w.mkdir(exist_ok=True)
                w_args = w["args_fn"](out_w) if "args_fn" in w else w["args"]
                env_w = dict(env_n, XSH_NATIVE_TEST_DISPATCH="1", XSH_NATIVE_BOUNDARY_STATS="1")
                pw = subprocess.run([str(nbin), *w_args], cwd=args.xts_root, env=env_w, capture_output=True)
                fns, bstats = parse_witness(pw.stderr.decode("utf-8", errors="replace"))
                agg_set.update(fns)
                witness[mode] = {"dispatched_count": len(fns), "boundary_stats": bstats, "sample": fns[:20]}

            parity_default = (
                arm_out["ordinary"]["exit_code"] == w["expected_exit"]
                and arm_out["native_default"]["exit_code"] == w["expected_exit"]
                and arm_out["ordinary"]["stdout_sha256"] == arm_out["native_default"]["stdout_sha256"]
                and arm_out["ordinary"]["stderr_sha256"] == arm_out["native_default"]["stderr_sha256"]
                and arm_trees["ordinary"] == arm_trees["native_default"]
                and witness["default"]["dispatched_count"] > 0
            )
            parity_hybrid = (
                arm_out["ordinary"]["exit_code"] == w["expected_exit"]
                and arm_out["native_hybrid"]["exit_code"] == w["expected_exit"]
                and arm_out["ordinary"]["stdout_sha256"] == arm_out["native_hybrid"]["stdout_sha256"]
                and arm_out["ordinary"]["stderr_sha256"] == arm_out["native_hybrid"]["stderr_sha256"]
                and arm_trees["ordinary"] == arm_trees["native_hybrid"]
                and witness["hybrid"]["dispatched_count"] > 0
            )
            results[wid] = {
                "expected_exit": w["expected_exit"],
                "parity_default_ok": parity_default,
                "parity_hybrid_ok": parity_hybrid,
                "arms": arm_out,
                "artifacts_sha256": arm_trees["ordinary"],
                "witness": witness,
            }
            print(
                f"{wid:28s}: def_ok={parity_default} hyb_ok={parity_hybrid} "
                f"disp={witness['default']['dispatched_count']}/{witness['hybrid']['dispatched_count']} "
                f"hyb_bound=[{witness['hybrid']['boundary_stats']}]",
                flush=True,
            )

        summary = {
            "xts_rev": "2a38f87",
            "xsh_rev": "0a7fcdc9",
            "tag": args.tag,
            "xsh_bin_sha256": sha256_file(args.xsh_bin),
            "native_default_sha256": sha256_file(args.native_default),
            "native_hybrid_sha256": sha256_file(args.native_hybrid),
            "all_default_parity_ok": all(v["parity_default_ok"] for v in results.values()),
            "all_hybrid_parity_ok": all(v["parity_hybrid_ok"] for v in results.values()),
            "unique_dispatched_default": len(dispatch_default_all),
            "unique_dispatched_hybrid": len(dispatch_hybrid_all),
            "workloads": results,
        }
        suf = "" if args.tag == "all" else f"-{args.tag}"
        (args.out_dir / f"census-2a38f87{suf}.json").write_text(json.dumps(census, indent=2) + "\n", encoding="utf-8")
        (args.out_dir / f"parity-2a38f87-default-hybrid{suf}.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        (args.out_dir / f"dispatch-2a38f87-default{suf}.txt").write_text("\n".join(sorted(dispatch_default_all)) + "\n", encoding="utf-8")
        (args.out_dir / f"dispatch-2a38f87-hybrid{suf}.txt").write_text("\n".join(sorted(dispatch_hybrid_all)) + "\n", encoding="utf-8")
        print(
            f"SUMMARY[{args.tag}]: default_ok={summary['all_default_parity_ok']} ({summary['unique_dispatched_default']} fns) "
            f"hybrid_ok={summary['all_hybrid_parity_ok']} ({summary['unique_dispatched_hybrid']} fns)"
        )
        if not (summary["all_default_parity_ok"] and summary["all_hybrid_parity_ok"]):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
