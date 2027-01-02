#!/usr/bin/env python3
"""Bounded increasing-size scaling + real-consumer performance/allocation harness for XTS.

Measures:
1. Bounded scaling curves (separating O(N) vs O(N^2) algorithmic work from constant startup/prep):
   - parse_calls_transpile: N = 50, 100, 200, 400 calls/const decls in one function (`transpile`, checking=false)
   - check_body_spans:      N = 25, 50, 100, 200 statements in one function (`check --json`, no-lib clean project)
   - check_multi_module:    N = 1, 2, 4, 8 linked .ts modules using String/Array methods (`check --json`, warm v8 cache)
   - emit_sourcemap:        N = 100, 200, 400 statements (`emit`, exercises locations.locate + names.xsh)
2. Real-consumer workloads on pinned xts (including XTS #89 real-entry Voxl page/worker/worklet,
   Stuff Worker clean + entry/module controls, Mitt, Tinyspy strict exit=1, Stuff Dashboard 134 KiB,
   Stuff Catalog bundle, Stuff Worker transpile, Voxl client bundle):
   - Warm `XSH_PREPARED_CACHE` verified (`lookup=hit, proof=trusted`)
   - Separate `XTS_ENV_CACHE` v8 (pre-warmed for check workloads)
   - Exact `wall_ms` (median of `--rounds`), `cpu_ms`, `max_rss_kib`, `xsht runtime-stats`
     (`exec_alloc_count`, `exec_alloc_bytes`, `exec_exclusive_ms`), `exit_code`, `stdout_sha256`,
     and emitted artifact SHA-256s.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import resource
import shutil
import statistics
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def read_loadavg() -> str:
    return Path("/proc/loadavg").read_text(encoding="utf-8").strip()


def run_child(argv: list[str], cwd: Path, env: dict[str, str]) -> dict[str, Any]:
    t0 = time.monotonic_ns()
    proc = subprocess.Popen(argv, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout_b, stderr_b = proc.communicate()
    _, status, rusage = os.wait4(proc.pid, 0) if proc.returncode is None else (proc.pid, 0, None)
    # Wait4 cannot reap after communicate; measure via Python helper or /usr/bin/time? Better: use wait4 properly!
    t1 = time.monotonic_ns()
    return {
        "exit_code": proc.returncode,
        "stdout_bytes": stdout_b,
        "stderr_bytes": stderr_b,
        "stdout_sha256": sha256_bytes(stdout_b),
        "stderr_sha256": sha256_bytes(stderr_b),
        "wall_ns": t1 - t0,
    }


def run_child_rusage(argv: list[str], cwd: Path, env: dict[str, str]) -> dict[str, Any]:
    """Run subprocess and capture exact per-child wall_ns, cpu_ns, max_rss_kib via os.wait4."""
    with tempfile.TemporaryFile() as out_f, tempfile.TemporaryFile() as err_f:
        t0 = time.monotonic_ns()
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdout=out_f, stderr=err_f)
        _, status, ru = os.wait4(proc.pid, 0)
        t1 = time.monotonic_ns()
        proc.returncode = os.waitstatus_to_exitcode(status)
        out_f.seek(0)
        err_f.seek(0)
        stdout_b = out_f.read()
        stderr_b = err_f.read()
    return {
        "exit_code": proc.returncode,
        "stdout_sha256": sha256_bytes(stdout_b),
        "stderr_sha256": sha256_bytes(stderr_b),
        "stdout_preview": stdout_b[:240].decode("utf-8", errors="replace"),
        "stderr_preview": stderr_b[:240].decode("utf-8", errors="replace"),
        "wall_ns": t1 - t0,
        "user_ns": int(ru.ru_utime * 1e9),
        "sys_ns": int(ru.ru_stime * 1e9),
        "cpu_ns": int((ru.ru_utime + ru.ru_stime) * 1e9),
        "max_rss_kib": int(ru.ru_maxrss),
    }


def run_runtime_stats(xsht_bin: Path, xts_root: Path, xts_args: list[str], env: dict[str, str]) -> dict[str, Any]:
    with tempfile.NamedTemporaryFile(prefix="xts-rstats-", suffix=".json", dir=xts_root / ".work/tmp", delete=False) as tf:
        stats_path = Path(tf.name)
    try:
        argv = [str(xsht_bin), "runtime-stats", "--json", str(stats_path), "src/xts.xsh", "--", *xts_args]
        res = run_child_rusage(argv, xts_root, env)
        if not stats_path.exists() or stats_path.stat().st_size == 0:
            return {"ok": False, "exit_code": res["exit_code"], "stderr": res["stderr_preview"]}
        doc = json.loads(stats_path.read_text(encoding="utf-8"))
        ex = doc.get("execution", {})
        wt = doc.get("wall_time_ns", {})
        return {
            "ok": True,
            "exit_code": res["exit_code"],
            "exec_alloc_count": ex.get("alloc_count"),
            "exec_alloc_bytes": ex.get("alloc_bytes"),
            "exec_peak_bytes": ex.get("peak_bytes"),
            "exec_live_bytes": ex.get("live_bytes"),
            "exec_wall_ms": round(wt.get("execution_exclusive", 0) / 1e6, 2),
            "prep_wall_ms": round(wt.get("preparation", 0) / 1e6, 2),
            "max_rss_kib": res["max_rss_kib"],
        }
    finally:
        stats_path.unlink(missing_ok=True)


def warm_prepared_cache(xsh_bin: Path, xts_root: Path, prep_cache: Path, base_env: dict[str, str], sample_args: list[str]) -> dict[str, Any]:
    receipt_path = prep_cache.parent / f"prep-receipt-{sample_args[0].lstrip('-')}.jsonl"
    receipt_path.unlink(missing_ok=True)
    env = dict(base_env, XSH_PREPARED_CACHE=str(prep_cache), XSH_PREPARED_CACHE_RECEIPT=str(receipt_path))
    rows = []
    for _ in range(3):
        r = run_child_rusage([str(xsh_bin), "src/xts.xsh", *sample_args], xts_root, env)
        assert r["exit_code"] in (0, 1), f"warmup failed: {sample_args} -> {r}"
    for line in receipt_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            d = json.loads(line)
            ent = d.get("entry") if isinstance(d.get("entry"), dict) else d
            rows.append({"lookup": ent.get("lookup"), "store": ent.get("store"), "proof": ent.get("proof")})
    assert rows and rows[-1]["lookup"] == "hit" and rows[-1]["proof"] == "trusted", f"warm cache not trusted: {rows}"
    return {"r1": rows[0], "r2": rows[1] if len(rows) > 1 else None, "r3": rows[-1]}


def summarize(samples: list[dict[str, Any]]) -> dict[str, Any]:
    walls = [s["wall_ns"] / 1e6 for s in samples]
    cpus = [s["cpu_ns"] / 1e6 for s in samples]
    rss = [s["max_rss_kib"] for s in samples]
    med = statistics.median(walls)
    spread = (max(walls) - min(walls)) / med * 100.0 if med > 0 else 0.0
    return {
        "wall_ms_median": round(med, 2),
        "wall_ms_all": [round(w, 2) for w in walls],
        "wall_spread_pct": round(spread, 2),
        "cpu_ms_median": round(statistics.median(cpus), 2),
        "max_rss_kib_median": int(statistics.median(rss)),
        "exit_code": samples[0]["exit_code"],
        "stdout_sha256": samples[0]["stdout_sha256"],
        "stderr_sha256": samples[0]["stderr_sha256"],
        "stdout_preview": samples[0]["stdout_preview"],
    }


def rooted_specifier(entry: str, spec: str) -> str:
    parts = entry.split("/")[:-1]
    for seg in spec.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if parts:
                parts.pop()
        else:
            parts.append(seg)
    return "./" + "/".join(parts)


def relocated_entry(text: str, entry: str) -> str:
    out = []
    rest = text
    needles = ["from '", 'from "', "import '", 'import "']
    while True:
        hit_at = -1
        quote = "'"
        start = 0
        for nd in needles:
            at = rest.find(nd)
            if at >= 0 and (hit_at < 0 or at < hit_at):
                hit_at = at
                quote = nd[-1]
                start = at + len(nd)
        if hit_at < 0:
            break
        if start >= len(rest) or rest[start] != ".":
            out.append(rest[:start])
            rest = rest[start:]
            continue
        close = rest.find(quote, start + 1)
        if close <= start:
            break
        spec = rest[start:close]
        out.append(rest[:start] + rooted_specifier(entry, spec))
        rest = rest[close:]
    out.append(rest)
    return "".join(out)


def stage_voxl_real_entry(voxl_dir: Path, dest: Path, kind: str) -> Path:
    """Exact #89 real-entry staging matching dev/external/voxl-types.xsh."""
    shutil.copytree(voxl_dir / "web", dest)
    specs = {
        "page": {
            "entry": "src/client/main.ts",
            "imports": [],
            "root_decl": "dom-extra.d.ts",
            "root_decl_source": "src/types/dom-extra.d.ts",
            "lib": ["ES2022", "DOM", "DOM.Iterable"],
        },
        "worker": {
            "entry": "src/worker.ts",
            "imports": [],
            "root_decl": "",
            "root_decl_source": "",
            "lib": ["ES2022", "WebWorker"],
        },
        "worklet": {
            "entry": "src/worklets/audio.ts",
            "imports": ["./src/worklets/mic"],
            "root_decl": "worklet.d.ts",
            "root_decl_source": "src/types/worklet.d.ts",
            "lib": ["ES2022", "WebWorker"],
        },
    }[kind]
    main_text = relocated_entry((dest / specs["entry"]).read_text(encoding="utf-8"), specs["entry"])
    for imp in specs["imports"]:
        main_text += f'import {{}} from "{imp}";\n'
    (dest / "main.ts").write_text(main_text, encoding="utf-8")
    roots = ["main.ts"]
    if specs["root_decl"]:
        shutil.copy2(voxl_dir / "web" / specs["root_decl_source"], dest / specs["root_decl"])
        roots.append(specs["root_decl"])
    (dest / "tsconfig.json").write_text(
        json.dumps({"compilerOptions": {"moduleResolution": "bundler", "target": "es2022", "lib": specs["lib"]}, "files": roots}) + "\n",
        encoding="utf-8",
    )
    return dest


def stage_stuff_worker(xts_root: Path, dest: Path, entry_tail: str = "", coord_tail: str = "") -> Path:
    src_root = xts_root / "tests" / "external" / "stuff"
    checked_paths = [
        "src/coordinator.ts", "src/gateway.ts", "src/globals.d.ts", "src/runtime-types.ts",
        "src/s3.ts", "src/sigv4.ts", "src/telemetry.ts",
        "build/wasm/stuff_worker.d.ts", "build/wasm/stuff_worker.js", "build/wasm/stuff_worker_bg.wasm.d.ts",
        "vendor/stats-producer/frames.d.ts", "vendor/stats-producer/frames.js",
        "vendor/stats-producer/index.d.ts", "vendor/stats-producer/index.js",
        "vendor/stats-producer/protocol.d.ts", "vendor/stats-producer/protocol.js",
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


def build_scaling_fixtures(root: Path) -> dict[str, list[tuple[int, list[str], bool]]]:
    """Generate deterministic increasing-size valid TypeScript fixtures."""
    curves: dict[str, list[tuple[int, list[str], bool]]] = {
        "parse_calls_transpile": [],
        "check_body_spans": [],
        "check_multi_module": [],
        "emit_sourcemap": [],
    }
    # Curve 1: single function with N calls + const decls (transpile --script)
    for n in [50, 100, 200, 400]:
        d = root / f"scale-parse-{n}"
        out = root / f"scale-parse-{n}-out"
        d.mkdir()
        out.mkdir()
        lines = ["function helper(a: number, b: number): number { return a + b; }", "function run(x: number): number {"]
        for i in range(n):
            prev = "x" if i == 0 else f"v{i - 1}"
            lines.append(f"  const v{i}: number = helper({prev}, {i});")
        lines.append(f"  return v{n - 1};")
        lines.append("}")
        (d / "input.ts").write_text("\n".join(lines) + "\n", encoding="utf-8")
        curves["parse_calls_transpile"].append((n, ["transpile", "--script", str(d), str(out), "input.ts"], False))

    # Curve 2: single function with N typed statements (check --json, no-lib)
    for n in [25, 50, 100, 200]:
        d = root / f"scale-check-body-{n}"
        d.mkdir()
        (d / "tsconfig.json").write_text('{"compilerOptions":{"moduleResolution":"bundler","target":"es2022","lib":[]}}\n', encoding="utf-8")
        lines = ["function add(a: number, b: number): number { return a + b; }", "export function compute(seed: number): number {"]
        for i in range(n):
            prev = "seed" if i == 0 else f"acc_{i - 1}"
            lines.append(f"  const acc_{i}: number = add({prev}, {i + 1});")
        lines.append(f"  return acc_{n - 1};")
        lines.append("}")
        (d / "main.ts").write_text("\n".join(lines) + "\n", encoding="utf-8")
        curves["check_body_spans"].append((n, ["check", "--json", str(d)], False))

    # Curve 3: N linked .ts modules using String/Array stdlib methods (check --json, warm v8 cache)
    for n in [1, 2, 4, 8]:
        d = root / f"scale-check-mods-{n}"
        d.mkdir()
        (d / "tsconfig.json").write_text('{"compilerOptions":{"moduleResolution":"bundler","target":"es2022","lib":["ES2022"]}}\n', encoding="utf-8")
        (d / "ambient.d.ts").write_text("\n", encoding="utf-8")
        imports = []
        calls = []
        for i in range(n):
            (d / f"mod{i}.ts").write_text(
                f"export function fmt_{i}(name: string, items: string[]): string {{\n"
                f"  const clean: string = name.trim().toLowerCase();\n"
                f"  const joined: string = items.join(\",\");\n"
                f"  return clean + \":\" + joined;\n"
                f"}}\n",
                encoding="utf-8",
            )
            imports.append(f'import {{ fmt_{i} }} from "./mod{i}";')
            calls.append(f'  const r{i}: string = fmt_{i}(input.trim(), list.slice(0, 2));')
        main_lines = imports + ["export function run(input: string, list: string[]): string {"] + calls + [f"  return r{n - 1}.toUpperCase();", "}"]
        (d / "main.ts").write_text("\n".join(main_lines) + "\n", encoding="utf-8")
        curves["check_multi_module"].append((n, ["check", "--json", str(d)], True))

    # Curve 4: emit + source map scaling (N = 100, 200, 400 statements)
    for n in [100, 200, 400]:
        d = root / f"scale-emit-{n}"
        d.mkdir()
        lines = ["export function big(x: number): number {", "  let acc: number = x;"]
        for i in range(n):
            lines.append(f"  acc = acc + {i};")
        lines.append("  return acc;")
        lines.append("}")
        (d / "main.ts").write_text("\n".join(lines) + "\n", encoding="utf-8")
        curves["emit_sourcemap"].append((n, ["emit", str(d)], False))

    return curves


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--xts-root", type=Path, required=True)
    ap.add_argument("--xsh-bin", type=Path, required=True)
    ap.add_argument("--xsht-bin", type=Path, required=True)
    ap.add_argument("--lib-dir", type=Path, required=True)
    ap.add_argument("--voxl-dir", type=Path, required=True)
    ap.add_argument("--stuff-dir", type=Path, required=True)
    ap.add_argument("--env-cache-dir", type=Path, required=True)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--only", default="scaling,consumers", help="Comma-separated: scaling,consumers")
    ap.add_argument("--workloads", default="", help="Optional comma-separated consumer workload names")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    only = {x.strip() for x in args.only.split(",") if x.strip()}
    work_tmp = args.xts_root / ".work" / "tmp"
    work_tmp.mkdir(parents=True, exist_ok=True)
    xts_rev = subprocess.check_output(["git", "-C", str(args.xts_root), "rev-parse", "HEAD"], text=True).strip()

    with tempfile.TemporaryDirectory(prefix="xts-scale-", dir=work_tmp) as td:
        tmp = Path(td)
        prep_cache = tmp / "prep-cache"
        base_env = {
            "PATH": f"{args.xsh_bin.parent}:/usr/bin:/bin",
            "XSH_MODULE_PATH": ".",
            "TMPDIR": str(work_tmp),
            "XTS_LIB_DIR": str(args.lib_dir),
            "XTS_ENV_CACHE": str(args.env_cache_dir),
        }
        warm_env = dict(base_env, XSH_PREPARED_CACHE=str(prep_cache))

        # Warm XSH prepared cache for all 4 entry subcommands (3x so proof=trusted)
        tiny_proj = tmp / "tiny-warm"
        tiny_proj.mkdir()
        (tiny_proj / "tsconfig.json").write_text('{"compilerOptions":{"moduleResolution":"bundler","target":"es2022","lib":[]}}\n')
        (tiny_proj / "main.ts").write_text("export const x: number = 1;\n")
        (tiny_proj / "script.ts").write_text("const x: number = 1;\n")
        tiny_out = tmp / "tiny-out"
        tiny_out.mkdir()
        prep_receipts = {
            "check": warm_prepared_cache(args.xsh_bin, args.xts_root, prep_cache, base_env, ["check", "--json", str(tiny_proj)]),
            "transpile": warm_prepared_cache(args.xsh_bin, args.xts_root, prep_cache, base_env, ["transpile", "--script", str(tiny_proj), str(tiny_out), "script.ts"]),
            "emit": warm_prepared_cache(args.xsh_bin, args.xts_root, prep_cache, base_env, ["emit", str(tiny_proj)]),
            "bundle-library": warm_prepared_cache(args.xsh_bin, args.xts_root, prep_cache, base_env, ["bundle-library", "--iife", str(tiny_proj), "script.ts", str(tiny_out / "b.js")]),
        }

        report: dict[str, Any] = {
            "tool": "xts-scaling-and-perf",
            "tag": args.tag,
            "xts_rev": xts_rev,
            "xsh_bin_sha256": sha256_file(args.xsh_bin),
            "xsht_bin_sha256": sha256_file(args.xsht_bin),
            "rounds": args.rounds,
            "load_before": read_loadavg(),
            "prepared_cache_warmup_receipts": prep_receipts,
            "scaling": {},
            "consumers": {},
        }

        if "scaling" in only:
            curves = build_scaling_fixtures(tmp)
            for cname, pts in curves.items():
                rows = []
                for n, xts_args, uses_env in pts:
                    env = warm_env if uses_env else dict(warm_env, XTS_ENV_CACHE="", XTS_LIB_DIR="")
                    if uses_env:
                        # Ensure v8 cache populated before timed rounds
                        w = run_child_rusage([str(args.xsh_bin), "src/xts.xsh", *xts_args], args.xts_root, env)
                        assert w["exit_code"] == 0, f"scaling warmup failed {cname} N={n}: {w}"
                    samples = [run_child_rusage([str(args.xsh_bin), "src/xts.xsh", *xts_args], args.xts_root, env) for _ in range(args.rounds)]
                    assert all(s["exit_code"] == 0 for s in samples), f"scaling failed {cname} N={n}: {samples[0]}"
                    rstats = run_runtime_stats(args.xsht_bin, args.xts_root, xts_args, env)
                    sm = summarize(samples)
                    rows.append({"n": n, "timing": sm, "runtime_stats": rstats})
                    print(
                        f"scale {cname:22s} N={n:3d}: wall={sm['wall_ms_median']:7.1f}ms ({sm['wall_spread_pct']:4.1f}%) "
                        f"exec={rstats.get('exec_wall_ms')}ms allocs={rstats.get('exec_alloc_count')} "
                        f"bytes={rstats.get('exec_alloc_bytes')} rss={sm['max_rss_kib_median']}KiB",
                        flush=True,
                    )
                # Compute doubling ratios on exec_wall_ms and exec_alloc_bytes
                slopes = []
                for i in range(1, len(rows)):
                    e0 = rows[i - 1]["runtime_stats"].get("exec_wall_ms") or 0
                    e1 = rows[i]["runtime_stats"].get("exec_wall_ms") or 0
                    b0 = rows[i - 1]["runtime_stats"].get("exec_alloc_bytes") or 0
                    b1 = rows[i]["runtime_stats"].get("exec_alloc_bytes") or 0
                    slopes.append({
                        "from_n": rows[i - 1]["n"],
                        "to_n": rows[i]["n"],
                        "exec_ratio": round(e1 / e0, 2) if e0 > 0 else None,
                        "alloc_bytes_ratio": round(b1 / b0, 2) if b0 > 0 else None,
                    })
                report["scaling"][cname] = {"points": rows, "doubling_ratios": slopes}

        if "consumers" in only:
            stuff_clean = stage_stuff_worker(args.xts_root, tmp / "stuff-clean")
            stuff_entry_ctrl = stage_stuff_worker(args.xts_root, tmp / "stuff-entry-ctrl", entry_tail='export const stuffTypeControl: number = "x";\n')
            stuff_coord_ctrl = stage_stuff_worker(args.xts_root, tmp / "stuff-coord-ctrl", coord_tail='export const stuffModuleControl: number = "y";\n')
            mitt_dir = stage_mitt(args.xts_root, tmp / "mitt")
            tinyspy_dir = stage_tinyspy(args.xts_root, tmp / "tinyspy")
            voxl_page = stage_voxl_real_entry(args.voxl_dir, tmp / "voxl-page", "page")
            voxl_worker = stage_voxl_real_entry(args.voxl_dir, tmp / "voxl-worker", "worker")
            voxl_worklet = stage_voxl_real_entry(args.voxl_dir, tmp / "voxl-worklet", "worklet")

            stuff_src = args.xts_root / "tests" / "external" / "stuff"
            stuff_worker_files = [
                "entry.ts", "src/coordinator.ts", "src/gateway.ts", "src/runtime-types.ts",
                "src/s3.ts", "src/sigv4.ts", "src/telemetry.ts",
            ]
            stuff_dash_dir = args.stuff_dir / "repomod" / "dependencies" / "assets"
            stuff_dash_files = ["app.ts", "atlas.ts", "lines.ts", "search.ts", "stack.ts", "weight.ts"]
            stuff_cat_dir = args.stuff_dir / "crates" / "stuff-catalog" / "web"

            consumer_specs: list[tuple[str, Any, int, bool]] = [
                ("mitt-check-clean", lambda out: ["check", "--json", str(mitt_dir)], 0, True),
                ("tinyspy-check-clean", lambda out: ["check", "--json", str(tinyspy_dir)], 1, True),
                ("voxl-page-real-check", lambda out: ["check", "--json", str(voxl_page)], 0, True),
                ("voxl-worker-real-check", lambda out: ["check", "--json", str(voxl_worker)], 0, True),
                ("voxl-worklet-real-check", lambda out: ["check", "--json", str(voxl_worklet)], 0, True),
                ("stuff-check-clean", lambda out: ["check", "--json", str(stuff_clean)], 0, True),
                ("stuff-check-entry-ctrl", lambda out: ["check", "--json", str(stuff_entry_ctrl)], 1, True),
                ("stuff-check-coord-ctrl", lambda out: ["check", "--json", str(stuff_coord_ctrl)], 1, True),
                ("stuff-worker-transpile", lambda out: ["transpile", "--rewriteRelativeImportExtensions", str(stuff_src), str(out), *stuff_worker_files], 0, False),
                ("stuff-dashboard-transpile", lambda out: ["transpile", "--script", str(stuff_dash_dir), str(out), *stuff_dash_files], 0, False),
                ("stuff-catalog-bundle", lambda out: ["bundle-library", "--iife", str(stuff_cat_dir), "entry.ts", str(out / "catalog.js")], 0, False),
                ("voxl-bundle-client", lambda out: ["bundle-library", "--iife", str(args.voxl_dir / "web/src"), "client/main.ts", str(out / "client.js")], 0, False),
            ]
            selected_w = {x.strip() for x in args.workloads.split(",") if x.strip()}
            for name, args_fn, exp_exit, uses_env in consumer_specs:
                if selected_w and name not in selected_w:
                    continue
                env = warm_env if uses_env else dict(warm_env, XTS_ENV_CACHE="")
                out_dir = tmp / f"out-{name}"
                out_dir.mkdir(exist_ok=True)
                xts_args = args_fn(out_dir)
                # Ensure env cache is populated for check workloads before timing
                if uses_env:
                    w = run_child_rusage([str(args.xsh_bin), "src/xts.xsh", *xts_args], args.xts_root, env)
                    assert w["exit_code"] == exp_exit, f"consumer warmup mismatch {name}: exp={exp_exit} got={w}"
                n_rounds = 1 if name.endswith("-ctrl") else args.rounds
                samples = []
                for r_i in range(n_rounds):
                    ro = tmp / f"out-{name}-r{r_i}"
                    ro.mkdir(exist_ok=True)
                    ra = args_fn(ro)
                    s = run_child_rusage([str(args.xsh_bin), "src/xts.xsh", *ra], args.xts_root, env)
                    assert s["exit_code"] == exp_exit, f"consumer {name} exit mismatch: exp={exp_exit} got={s}"
                    samples.append(s)
                    if r_i == 0:
                        artifacts = {
                            p.relative_to(ro).as_posix(): sha256_file(p)
                            for p in sorted(ro.rglob("*"))
                            if p.is_file()
                        }
                rstats_out = tmp / f"out-{name}-rstats"
                rstats_out.mkdir(exist_ok=True)
                rstats = run_runtime_stats(args.xsht_bin, args.xts_root, args_fn(rstats_out), env)
                sm = summarize(samples)
                report["consumers"][name] = {
                    "expected_exit": exp_exit,
                    "timing": sm,
                    "runtime_stats": rstats,
                    "artifacts_sha256": artifacts,
                }
                print(
                    f"cons  {name:26s}: wall={sm['wall_ms_median']:8.1f}ms ({sm['wall_spread_pct']:4.1f}%) "
                    f"exec={rstats.get('exec_wall_ms')}ms allocs={rstats.get('exec_alloc_count')} "
                    f"bytes={rstats.get('exec_alloc_bytes')} rss={sm['max_rss_kib_median']}KiB exit={sm['exit_code']}",
                    flush=True,
                )

        report["load_after"] = read_loadavg()
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
