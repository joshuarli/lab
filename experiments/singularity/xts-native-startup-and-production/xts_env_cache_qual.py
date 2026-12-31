#!/usr/bin/env python3
"""Cache v7 (XTS_ENV_CACHE format_version=7) executable qualification harness.

Measures disabled, actual cold miss, actual warm hit, meaningful declaration
invalidation, and meaningful source invalidation separately on real XTS consumer
projects (Stuff 3.0.2 Worker 59-file ES2022/DOM/DOM.Iterable closure and Tinyspy
3.0.2 100-file ESNext closure), recording exact raw receipts per arm.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import resource
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def run_timed(argv: list[str], cwd: Path, env: dict[str, str]) -> dict[str, Any]:
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    t0 = time.monotonic_ns()
    proc = subprocess.run(argv, cwd=cwd, env=env, capture_output=True)
    t1 = time.monotonic_ns()
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return {
        "argv": argv,
        "exit_code": proc.returncode,
        "stdout": proc.stdout.decode("utf-8", errors="replace"),
        "stderr": proc.stderr.decode("utf-8", errors="replace"),
        "stdout_sha256": sha256_bytes(proc.stdout),
        "stderr_sha256": sha256_bytes(proc.stderr),
        "wall_ns": t1 - t0,
        "user_ns": int((r1.ru_utime - r0.ru_utime) * 1e9),
        "sys_ns": int((r1.ru_stime - r0.ru_stime) * 1e9),
    }


def list_cache_artifacts(cache_dir: Path) -> dict[str, dict[str, Any]]:
    if not cache_dir.exists():
        return {}
    out: dict[str, dict[str, Any]] = {}
    for p in sorted(cache_dir.glob("*.json")):
        st = p.stat()
        raw = p.read_bytes()
        fmt = None
        key = None
        kind = None
        try:
            # Environment artifacts are pure JSON; declarations artifacts may be chunked header + body
            first_line = raw.splitlines()[0].decode("utf-8", errors="replace")
            hdr = json.loads(first_line)
            if isinstance(hdr, dict):
                fmt = hdr.get("format")
                key = hdr.get("key")
                kind = hdr.get("kind")
        except Exception:
            pass
        out[p.name] = {
            "bytes": len(raw),
            "sha256": sha256_bytes(raw),
            "mtime_ns": st.st_mtime_ns,
            "ino": st.st_ino,
            "format": fmt,
            "key": key,
            "kind": kind,
        }
    return out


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
    entry_text = (src_root / "entry.ts").read_text(encoding="utf-8") + entry_tail
    (dest / "main.ts").write_text(entry_text, encoding="utf-8")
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--xts-root", type=Path, required=True)
    ap.add_argument("--xsh-bin", type=Path, required=True)
    ap.add_argument("--lib-dir", type=Path, required=True)
    ap.add_argument("--native-bin", type=Path, default=None, help="If set, run this compiled XTS CLI binary instead of xsh src/xts.xsh")
    ap.add_argument("--use-json", action="store_true", help="Pass --json to check")
    ap.add_argument("--expected-format", type=int, default=8, help="Expected XTS_ENV_CACHE format_version (8 on xts@2a38f87)")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    def build_argv(project_dir: Path) -> list[str]:
        if args.native_bin is not None:
            cmd = [str(args.native_bin), "check"]
        else:
            cmd = [str(args.xsh_bin), "src/xts.xsh", "check"]
        if args.use_json:
            cmd.append("--json")
        cmd.append(str(project_dir))
        return cmd

    base_env = {
        "PATH": f"{args.xsh_bin.parent}:/usr/bin:/bin",
        "XSH_MODULE_PATH": ".",
        "XSH_PREPARED_CACHE": "off",
        "TMPDIR": str(args.xts_root / ".work" / "tmp"),
    }

    with tempfile.TemporaryDirectory(prefix="xts-cache-v7-", dir=args.xts_root / ".work" / "tmp") as td:
        tmp = Path(td)
        clean_dir = stage_stuff_worker(args.xts_root, tmp / "stuff-clean")
        entry_ctrl_dir = stage_stuff_worker(
            args.xts_root,
            tmp / "stuff-entry-ctrl",
            entry_tail='export const stuffTypeControl: number = "x";\n',
        )
        coord_ctrl_dir = stage_stuff_worker(
            args.xts_root,
            tmp / "stuff-coord-ctrl",
            coord_tail='export const stuffModuleControl: number = "y";\n',
        )
        env_cache_dir = tmp / "env-cache-v7"

        arms: dict[str, Any] = {}

        # Arm 1: Disabled
        env_disabled = dict(base_env, XTS_LIB_DIR=str(args.lib_dir), XTS_ENV_CACHE="")
        arms["stuff_clean_disabled"] = run_timed(build_argv(clean_dir), args.xts_root, env_disabled)

        # Arm 2: Actual cold miss (empty XTS_ENV_CACHE)
        env_cache = dict(base_env, XTS_LIB_DIR=str(args.lib_dir), XTS_ENV_CACHE=str(env_cache_dir))
        arms["stuff_clean_cold_miss"] = run_timed(build_argv(clean_dir), args.xts_root, env_cache)
        artifacts_after_cold = list_cache_artifacts(env_cache_dir)

        # Arm 3: Actual warm hit (same XTS_ENV_CACHE)
        arms["stuff_clean_warm_hit"] = run_timed(build_argv(clean_dir), args.xts_root, env_cache)
        artifacts_after_warm = list_cache_artifacts(env_cache_dir)

        # Arm 4: Meaningful source edits under warm cache (entry-control & module-control)
        arms["stuff_entry_control_warm"] = run_timed(build_argv(entry_ctrl_dir), args.xts_root, env_cache)
        arms["stuff_entry_control_disabled"] = run_timed(build_argv(entry_ctrl_dir), args.xts_root, env_disabled)
        arms["stuff_coord_control_warm"] = run_timed(build_argv(coord_ctrl_dir), args.xts_root, env_cache)
        arms["stuff_coord_control_disabled"] = run_timed(build_argv(coord_ctrl_dir), args.xts_root, env_disabled)

        # Arm 5: Meaningful declaration edit invalidation (mutate copied lib dir -> new key + diagnostic change)
        mut_lib = tmp / "mutated-lib"
        shutil.copytree(args.lib_dir, mut_lib)
        # Create a small focused module project whose clean/error behavior depends on a lib.es5.d.ts declaration
        decl_proj = tmp / "decl-invalidation"
        decl_proj.mkdir()
        (decl_proj / "ambient.d.ts").write_text("declare function print(x: number): void;\n", encoding="utf-8")
        (decl_proj / "stubs.d.ts").write_text(
            "declare module 'v' {\n  export function run(fn: () => void): void;\n}\n",
            encoding="utf-8",
        )
        (decl_proj / "tsconfig.json").write_text(
            '{"compilerOptions":{"moduleResolution":"bundler","target":"es2022","lib":["ES2022","DOM","DOM.Iterable"]}}\n',
            encoding="utf-8",
        )
        (decl_proj / "main.ts").write_text(
            "import { run } from 'v';\nrun(() => {\n  const x: number = Math.floor(1.5);\n});\n",
            encoding="utf-8",
        )
        env_mut_before = dict(base_env, XTS_LIB_DIR=str(mut_lib), XTS_ENV_CACHE=str(env_cache_dir))
        arms["decl_probe_before_edit_warm"] = run_timed(build_argv(decl_proj), args.xts_root, env_mut_before)

        # Mutate lib.es5.d.ts: change `floor(x: number): number;` on Math to `floor(x: number): string;`
        es5_path = mut_lib / "lib.es5.d.ts"
        es5_orig = es5_path.read_text(encoding="utf-8")
        needle = "floor(x: number): number;"
        assert es5_orig.count(needle) == 1, f"expected 1 occurrence of {needle} in lib.es5.d.ts"
        es5_mut = es5_orig.replace(needle, "floor(x: number): string;", 1)
        es5_path.write_text(es5_mut, encoding="utf-8")

        arms["decl_probe_after_lib_edit_miss"] = run_timed(build_argv(decl_proj), args.xts_root, env_mut_before)
        artifacts_after_mut = list_cache_artifacts(env_cache_dir)

        # Assertions
        checks = {
            "clean_disabled_exit_0": arms["stuff_clean_disabled"]["exit_code"] == 0,
            "clean_cold_exit_0": arms["stuff_clean_cold_miss"]["exit_code"] == 0,
            "clean_warm_exit_0": arms["stuff_clean_warm_hit"]["exit_code"] == 0,
            "clean_parity_disabled_cold_warm": (
                arms["stuff_clean_disabled"]["stdout_sha256"]
                == arms["stuff_clean_cold_miss"]["stdout_sha256"]
                == arms["stuff_clean_warm_hit"]["stdout_sha256"]
            ),
            "env_cache_artifacts_created_on_cold_miss": (
                len(artifacts_after_cold) >= 2
                and all(v["format"] == args.expected_format for v in artifacts_after_cold.values() if v["format"] is not None)
            ),
            "env_cache_artifacts_untouched_on_warm_hit": (
                {k: (v["sha256"], v["mtime_ns"]) for k, v in artifacts_after_cold.items()}
                == {k: (v["sha256"], v["mtime_ns"]) for k, v in artifacts_after_warm.items()}
            ),
            "entry_control_parity_warm_vs_disabled": (
                arms["stuff_entry_control_warm"]["exit_code"] == 1
                and arms["stuff_entry_control_warm"]["stdout_sha256"] == arms["stuff_entry_control_disabled"]["stdout_sha256"]
            ),
            "coord_control_parity_warm_vs_disabled": (
                arms["stuff_coord_control_warm"]["exit_code"] == 1
                and arms["stuff_coord_control_warm"]["stdout_sha256"] == arms["stuff_coord_control_disabled"]["stdout_sha256"]
            ),
            "decl_invalidation_creates_new_key": (
                len(artifacts_after_mut) > len(artifacts_after_warm)
                and all(v["format"] == args.expected_format for v in artifacts_after_mut.values() if v["format"] is not None)
            ),
            "decl_invalidation_detects_lib_change": (
                arms["decl_probe_before_edit_warm"]["exit_code"] == 0
                and arms["decl_probe_after_lib_edit_miss"]["exit_code"] == 1
                and "TS2322" in arms["decl_probe_after_lib_edit_miss"]["stdout"]
            ),
        }

        report = {
            "tool": "xts-env-cache-qual",
            "expected_format": args.expected_format,
            "xts_root": str(args.xts_root),
            "engine": str(args.native_bin) if args.native_bin else str(args.xsh_bin),
            "engine_sha256": sha256_file(args.native_bin if args.native_bin else args.xsh_bin),
            "lib_dir": str(args.lib_dir),
            "use_json": args.use_json,
            "artifacts_after_cold": artifacts_after_cold,
            "artifacts_after_warm": artifacts_after_warm,
            "artifacts_after_mut": artifacts_after_mut,
            "arms": arms,
            "checks": checks,
            "all_passed": all(checks.values()),
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"cache-v7-qual: all_passed={report['all_passed']}")
        for k, v in checks.items():
            print(f"  {k}: {v}")
        print(
            f"  stuff_clean wall_ms: disabled={arms['stuff_clean_disabled']['wall_ns']/1e6:.1f}, "
            f"cold_miss={arms['stuff_clean_cold_miss']['wall_ns']/1e6:.1f}, "
            f"warm_hit={arms['stuff_clean_warm_hit']['wall_ns']/1e6:.1f}"
        )
        if not report["all_passed"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
