#!/usr/bin/env python3
"""Dump full `xts check --json` diagnostics and `unresolved_ops` census across real external projects."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import xts_native_qual as q


def stage_voxl_project(voxl_dir: Path, dest: Path, imports: list[str], lib: list[str], root_decl: str, root_decl_src: str) -> Path:
    web = voxl_dir / "web"
    shutil.copytree(web, dest)
    main_text = "".join(f'import {{}} from "{p}";\n' for p in imports)
    (dest / "main.ts").write_text(main_text, encoding="utf-8")
    roots = ["main.ts"]
    if root_decl:
        shutil.copy2(web / root_decl_src, dest / root_decl)
        roots.append(root_decl)
    (dest / "tsconfig.json").write_text(
        json.dumps({"compilerOptions": {"moduleResolution": "bundler", "target": "es2022", "lib": lib}, "files": roots}) + "\n",
        encoding="utf-8",
    )
    return dest


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--xts-root", type=Path, required=True)
    ap.add_argument("--xsh-bin", type=Path, required=True)
    ap.add_argument("--lib-dir", type=Path, required=True)
    ap.add_argument("--voxl-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    work_parent = args.xts_root / ".work" / "tmp"
    work_parent.mkdir(parents=True, exist_ok=True)
    env_cache = work_parent / "audit-envcache"
    prep_cache = work_parent / "audit-prepcache"
    prep_cache.mkdir(exist_ok=True)

    env = {
        "PATH": f"{args.xsh_bin.parent}:/usr/bin:/bin",
        "XSH_MODULE_PATH": ".",
        "TMPDIR": str(work_parent),
        "XTS_LIB_DIR": str(args.lib_dir),
        "XTS_ENV_CACHE": str(env_cache),
        "XSH_PREPARED_CACHE": str(prep_cache),
    }

    with tempfile.TemporaryDirectory(prefix="xts-unresolved-audit-", dir=work_parent) as td:
        tmp = Path(td)
        projects = {
            "stuff-worker-clean": q.stage_stuff_worker(args.xts_root, tmp / "stuff-clean"),
            "mitt-clean": q.stage_mitt(args.xts_root, tmp / "mitt-clean"),
            "tinyspy-clean": q.stage_tinyspy(args.xts_root, tmp / "tinyspy-clean"),
            "voxl-page-clean": stage_voxl_project(
                args.voxl_dir,
                tmp / "voxl-page",
                ["./src/client/main"],
                ["ES2022", "DOM", "DOM.Iterable"],
                "dom-extra.d.ts",
                "src/types/dom-extra.d.ts",
            ),
            "voxl-worker-clean": stage_voxl_project(
                args.voxl_dir,
                tmp / "voxl-worker",
                ["./src/worker"],
                ["ES2022", "WebWorker"],
                "",
                "",
            ),
            "voxl-worklet-clean": stage_voxl_project(
                args.voxl_dir,
                tmp / "voxl-worklet",
                ["./src/worklets/audio", "./src/worklets/mic"],
                ["ES2022", "WebWorker"],
                "worklet.d.ts",
                "src/types/worklet.d.ts",
            ),
        }

        census: dict[str, Any] = {}
        for name, pdir in projects.items():
            proc = subprocess.run(
                [str(args.xsh_bin), "src/xts.xsh", "check", "--json", str(pdir)],
                cwd=args.xts_root,
                env=env,
                capture_output=True,
                text=True,
            )
            payload = None
            try:
                payload = json.loads(proc.stdout.strip())
            except Exception as exc:
                payload = {"parse_error": str(exc), "raw_stdout": proc.stdout[:500]}
            census[name] = {
                "exit_code": proc.returncode,
                "stderr": proc.stderr,
                "report": payload,
            }
            unres = payload.get("unresolved") if isinstance(payload, dict) else "?"
            diags = len(payload.get("diagnostics", [])) if isinstance(payload, dict) else "?"
            print(f"{name:22s} exit={proc.returncode} diagnostics={diags} unresolved={unres}", flush=True)
            if isinstance(payload, dict) and payload.get("unresolved_ops"):
                for op in payload["unresolved_ops"]:
                    print(f"    {op['file']}:{op['line']}:{op['column']} [{op['kind']}] {op['detail']}", flush=True)

        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(census, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
