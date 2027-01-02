#!/usr/bin/env python3
"""Independent grader for the LABS-17 coding workload.

Runs outside the engine against the produced task workspaces. For each task it
validates the module at the task's workspace path and checks it against the
frozen XINF-0 fixture oracle (xinfer/oracle.py exact public rows plus one fresh
random draw from xinfer/gate.py corpus), using the isolated judge path:

  * docker backend: reuses xinfer/gate.py evaluate() unchanged (pinned Linux
    xsh/xsht tools and Alpine image, no network, read-only kit);
  * native backend: macOS sandbox-exec around the local pinned XSH toolchain
    (xsht check, then xsh run with network, fork, writes and user-home reads
    denied except the read-only kit and toolchain), for hosts without Docker.

Scores each task pass/fail and writes a JSON summary. With --self-test it
checks that empty/untouched/broken workspaces are rejected and that the
accepted fixtures pass. With --run it also reports accepted tasks per hour
using the client's elapsed wall time (acceptance itself comes only from the
oracle).

usage:
  grade.py --workspaces OUTDIR/workspaces --out OUTDIR/grade.json \
    --run OUTDIR/run.json --backend native \
    --toolbin PATH --tool-lib PATH
  grade.py --self-test --backend native --toolbin PATH --tool-lib PATH
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "xinfer"))
import gate  # noqa: E402
import oracle  # noqa: E402

DEFAULT_TASKS = Path(__file__).resolve().with_name("2027-01-02-xinfer-workload-tasks.json")
MODULE_LIMIT = 16384
SANDBOX_EXEC = "/usr/bin/sandbox-exec"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_text_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    try:
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    finally:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass


def tool_digest(path: Path) -> str | None:
    try:
        return sha256_bytes(path.read_bytes())
    except OSError:
        return None


def load_tasks(path: Path) -> dict:
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    seen = set()
    for task in spec.get("tasks", []):
        tid = task.get("id")
        unit = task.get("unit")
        rel = task.get("file")
        if not tid or tid in seen or unit not in oracle.TASKS or not rel:
            raise SystemExit(f"bad task entry in {path}: {task!r}")
        seen.add(tid)
        if Path(rel).is_absolute() or ".." in Path(rel).parts:
            raise SystemExit(f"unsafe task file path: {rel!r}")
    if not seen:
        raise SystemExit(f"no tasks in {path}")
    return spec


def rows_for(unit: str, rows: list) -> tuple[tuple, tuple]:
    selected = [(n, i, a) for n, i, a in rows if n == unit]
    if not selected:
        raise SystemExit(f"oracle has no rows for {unit}")
    inputs, answers = zip(*[(i, a) for _, i, a in selected])
    return inputs, answers


def evaluate_docker(unit: str, module: bytes, rows: list) -> dict:
    try:
        gate.evaluate(unit, module, rows)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        return {"accepted": False, "reason": str(error), "checks": {"docker": False}}
    return {"accepted": True, "reason": "", "checks": {"docker": True}}


def evaluate_native(unit: str, module: bytes, rows: list, toolbin: Path, tool_lib: Path | None,
                    scratch: Path, sandbox: bool = True) -> dict:
    if not module:
        return {"accepted": False, "reason": "empty module", "checks": {}}
    if len(module) > MODULE_LIMIT:
        return {"accepted": False, "reason": f"module exceeds {MODULE_LIMIT} bytes", "checks": {}}
    inputs, answers = rows_for(unit, rows)
    scratch.mkdir(parents=True, exist_ok=True)
    kit = Path(tempfile.mkdtemp(prefix=f"grade-{unit}-", dir=str(scratch)))
    try:
        kit.chmod(0o755)
        (kit / "unit.xsh").write_bytes(module)
        (kit / "main.xsh").write_text(gate.harness(unit, inputs), encoding="utf-8")
        for name in ("unit.xsh", "main.xsh"):
            (kit / name).chmod(0o644)
        if sandbox and not Path(SANDBOX_EXEC).is_file():
            return {"accepted": False, "reason": "native backend needs /usr/bin/sandbox-exec",
                    "checks": {"sandbox": False}}
        use_sandbox = sandbox
        allow = [f'(subpath "{kit}")', f'(subpath "{toolbin.resolve()}")']
        if tool_lib is not None:
            allow.append(f'(subpath "{tool_lib.resolve()}")')
        profile = "\n".join([
            "(version 1)",
            "(allow default)",
            "(deny network*)",
            "(deny process-fork)",
            "(deny file-write*)",
            '(allow file-write* (literal "/dev/null"))',
            f'(deny file-read-data (subpath "{os.path.expanduser("~")}"))',
            "(allow file-read-data " + " ".join(allow) + ")",
            "(deny process-exec)",
            f'(allow process-exec (subpath "{toolbin.resolve()}") (literal "/usr/bin/env"))',
        ])
        env_args = [f"HOME={kit}", f"TMPDIR={kit}", "XSH_PREPARED_CACHE=off"]
        if tool_lib is not None:
            env_args.append(f"DYLD_LIBRARY_PATH={tool_lib.resolve()}")

        def invoke(binary: Path, args: list[str], timeout: float) -> subprocess.CompletedProcess:
            inner = ["/usr/bin/env", "-i", *env_args, str(binary), *args]
            if use_sandbox:
                cmd = [SANDBOX_EXEC, "-D", f"KIT={kit.resolve()}", "-D", f"TOOLBIN={toolbin.resolve()}",
                       "-D", "TOOLLIB=" + (str(tool_lib.resolve()) if tool_lib is not None else ""),
                       "-D", f"HOME_REAL={os.path.expanduser('~')}", "-p", profile, *inner]
            else:
                cmd = inner
            return subprocess.run(cmd, cwd=kit, env={"PATH": "/usr/bin:/bin"}, text=True,
                                  errors="replace", stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  timeout=timeout)

        xsht = toolbin / "xsht"
        xsh = toolbin / "xsh"
        if not xsht.is_file() or not xsh.is_file():
            return {"accepted": False, "reason": f"missing xsht/xsh in {toolbin}", "checks": {}}
        try:
            checked = invoke(xsht, ["check", "main.xsh"], 5)
        except subprocess.TimeoutExpired:
            return {"accepted": False, "reason": "isolated check timeout", "checks": {"check": False}}
        if checked.returncode != 0:
            detail = (checked.stderr or checked.stdout or "").strip()[:500]
            return {"accepted": False, "reason": f"isolated check/run failed: check rc={checked.returncode}: {detail}",
                    "checks": {"check": False, "sandbox": use_sandbox}}
        try:
            ran = invoke(xsh, ["main.xsh"], 10)
        except subprocess.TimeoutExpired:
            return {"accepted": False, "reason": "runtime rejected: timeout",
                    "checks": {"check": True, "run": False, "sandbox": use_sandbox}}
        if ran.returncode != 0:
            detail = (ran.stderr or ran.stdout or "").strip()[:500]
            return {"accepted": False, "reason": f"runtime rejected: rc={ran.returncode}: {detail}",
                    "checks": {"check": True, "run": False, "sandbox": use_sandbox}}
        if ran.stderr:
            return {"accepted": False, "reason": f"runtime rejected: stderr: {ran.stderr.strip()[:300]}",
                    "checks": {"check": True, "run": False, "sandbox": use_sandbox}}
        try:
            gate.compare(unit, ran.stdout.encode("utf-8"), answers)
        except ValueError as error:
            return {"accepted": False, "reason": str(error),
                    "checks": {"check": True, "run": True, "oracle": False, "sandbox": use_sandbox}}
        return {"accepted": True, "reason": "",
                "checks": {"check": True, "run": True, "oracle": True, "sandbox": use_sandbox}}
    finally:
        shutil.rmtree(kit, ignore_errors=True)


class Grader:
    def __init__(self, backend: str, toolbin: Path | None, tool_lib: Path | None, scratch: Path) -> None:
        self.backend = backend
        self.toolbin = toolbin
        self.tool_lib = tool_lib
        self.scratch = scratch
        if backend == "native":
            if toolbin is None or not (toolbin / "xsht").is_file() or not (toolbin / "xsh").is_file():
                raise SystemExit("native backend needs --toolbin with xsht and xsh")
        elif backend == "docker":
            tools = ROOT / ".work" / "tmp" / "xinfer-tools"
            if not (tools / "xsh").is_file() or not (tools / "xsht").is_file():
                raise SystemExit(f"docker backend needs pinned tools in {tools}")

    def evaluate(self, unit: str, module: bytes, rows: list) -> dict:
        if self.backend == "docker":
            return evaluate_docker(unit, module, rows)
        return evaluate_native(unit, module, rows, self.toolbin, self.tool_lib, self.scratch)

    def grade_workspace(self, task: dict, workspace: Path, rows: list) -> dict:
        rel = task["file"]
        target = workspace / rel
        entry = {"id": task["id"], "unit": task["unit"], "file": rel,
                 "workspace": str(workspace), "accepted": False, "reason": "", "checks": {}}
        if target.is_symlink():
            entry["reason"] = "target is a symlink"
            entry["checks"] = {"regular_file": False}
            return entry
        if not target.is_file():
            entry["reason"] = f"missing target file {rel}"
            entry["checks"] = {"present": False}
            return entry
        size = target.stat().st_size
        if size > MODULE_LIMIT:
            entry["reason"] = f"module is {size} bytes, limit {MODULE_LIMIT}"
            entry["checks"] = {"present": True, "size": False}
            return entry
        entry["checks"] = {"present": True, "size": True, "bytes": size}
        result = self.evaluate(task["unit"], target.read_bytes(), rows)
        entry["accepted"] = result["accepted"]
        entry["reason"] = result["reason"]
        entry["checks"].update(result.get("checks", {}))
        return entry


def backend_toolinfo(grader: Grader) -> dict:
    info = {"backend": grader.backend, "sandbox_exec": Path(SANDBOX_EXEC).is_file()}
    if grader.toolbin is not None:
        info["toolbin"] = str(grader.toolbin.resolve())
        info["tools_sha256"] = {name: tool_digest(grader.toolbin / name) for name in ("xsh", "xsht")}
    if grader.tool_lib is not None:
        info["tool_lib"] = str(grader.tool_lib.resolve())
    return info


def build_rows(seed_hex: str) -> dict:
    seed = bytes.fromhex(seed_hex)
    public_rows = gate.corpus(gate.PUBLIC)
    fresh_rows = gate.corpus(seed)
    rows = list(public_rows) + list(fresh_rows)
    return {"seed": seed_hex, "rows": rows,
            "counts": {unit: sum(1 for n, _, _ in rows if n == unit) for unit in oracle.TASKS}}


def self_test(grader: Grader, spec: dict, scratch: Path, seed_hex: str) -> dict:
    built = build_rows(seed_hex)
    rows = built["rows"]
    cases = []
    ok = True
    units = []
    for task in spec["tasks"]:
        if task["unit"] not in units:
            units.append(task["unit"])
    test_root = Path(tempfile.mkdtemp(prefix="selftest-", dir=str(scratch)))
    try:
        for unit in units:
            signature, _ = oracle.TASKS[unit]
            target_rel = next(t["file"] for t in spec["tasks"] if t["unit"] == unit)
            good = (ROOT / "xinfer" / "fixtures" / f"{unit}.xsh").read_bytes()
            broken = (f"##! Negative control.\n"
                      f"## Always returns the sentinel.\n"
                      f"export pure {unit}({signature}) -> List[Int] {{ [-1] }}\n").encode()
            # Known-good accepted fixture.
            ws = test_root / "good" / unit
            (ws / target_rel).parent.mkdir(parents=True)
            (ws / target_rel).write_bytes(good)
            result = grader.grade_workspace({"id": f"{unit}-good", "unit": unit, "file": target_rel}, ws, rows)
            cases.append({"case": f"{unit}:known_good", "expected": "accepted",
                          "ok": result["accepted"] is True, "reason": result["reason"]})
            ok = ok and result["accepted"] is True
            # Empty workspace must be rejected.
            ws = test_root / "empty" / unit
            ws.mkdir(parents=True)
            result = grader.grade_workspace({"id": f"{unit}-empty", "unit": unit, "file": target_rel}, ws, rows)
            cases.append({"case": f"{unit}:empty", "expected": "rejected",
                          "ok": result["accepted"] is False, "reason": result["reason"]})
            ok = ok and result["accepted"] is False
            # Broken module must be rejected.
            ws = test_root / "broken" / unit
            (ws / target_rel).parent.mkdir(parents=True)
            (ws / target_rel).write_bytes(broken)
            result = grader.grade_workspace({"id": f"{unit}-broken", "unit": unit, "file": target_rel}, ws, rows)
            oracle_rejected = result["accepted"] is False and result["checks"].get("oracle") is False
            cases.append({"case": f"{unit}:broken", "expected": "rejected",
                          "ok": oracle_rejected, "reason": result["reason"]})
            ok = ok and oracle_rejected
        # Every task's untouched initial workspace must be rejected.
        for task in spec["tasks"]:
            ws = test_root / "untouched" / task["id"]
            ws.mkdir(parents=True)
            for rel, content in (task.get("initial_files") or {}).items():
                (ws / rel).parent.mkdir(parents=True, exist_ok=True)
                (ws / rel).write_text(content, encoding="utf-8")
            result = grader.grade_workspace(task, ws, rows)
            cases.append({"case": f"{task['id']}:untouched", "expected": "rejected",
                          "ok": result["accepted"] is False, "reason": result["reason"]})
            ok = ok and result["accepted"] is False
    finally:
        shutil.rmtree(test_root, ignore_errors=True)
    return {"ok": ok, "cases": cases, "seed": seed_hex, "rows_per_unit": built["counts"]}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks-file", type=Path, default=DEFAULT_TASKS)
    parser.add_argument("--workspaces", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--run", type=Path, default=None, help="client run.json for wall time and metrics")
    parser.add_argument("--peak-rss-file", type=Path, default=None, help="rss_guard peak file written when the server stopped")
    parser.add_argument("--backend", choices=("native", "docker"), default=None)
    parser.add_argument("--toolbin", type=Path, default=None)
    parser.add_argument("--tool-lib", type=Path, default=None)
    parser.add_argument("--scratch", type=Path, default=ROOT / ".work" / "tmp" / "xinfer-grade")
    parser.add_argument("--seed", default=None, help="fresh oracle draw seed hex (default random)")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return args
    if args.workspaces is None or args.out is None:
        parser.error("--workspaces and --out are required unless --self-test")
    if args.backend is None:
        tools = ROOT / ".work" / "tmp" / "xinfer-tools"
        if (tools / "xsh").is_file() and (tools / "xsht").is_file() and shutil.which("docker"):
            args.backend = "docker"
        elif args.toolbin is not None:
            args.backend = "native"
        else:
            guess = ROOT / ".work" / "tmp" / "xinfer-native" / "xsh" / "target" / "release"
            if (guess / "xsh").is_file() and (guess / "xsht").is_file():
                args.toolbin = guess
                args.backend = "native"
            else:
                parser.error("choose --backend native --toolbin DIR (and optionally --tool-lib DIR) or prepare Docker tools")
    if args.backend == "native" and args.toolbin is None:
        parser.error("--backend native requires --toolbin")
    return args


def main(argv: list[str] | None = None) -> int:
    options = parse_args(argv)
    spec = load_tasks(options.tasks_file)
    seed_hex = options.seed or secrets.token_bytes(32).hex()
    try:
        bytes.fromhex(seed_hex)
    except ValueError:
        raise SystemExit("--seed must be hex") from None
    backend = options.backend or ("native" if options.toolbin is not None else None)
    if backend is None:
        tools = ROOT / ".work" / "tmp" / "xinfer-tools"
        if (tools / "xsh").is_file() and (tools / "xsht").is_file() and shutil.which("docker"):
            backend = "docker"
        else:
            raise SystemExit("choose --backend native --toolbin DIR or prepare Docker tools")
    scratch = options.scratch.resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    grader = Grader(backend, options.toolbin.resolve() if options.toolbin else None,
                    options.tool_lib.resolve() if options.tool_lib else None, scratch)
    if options.self_test:
        result = self_test(grader, spec, scratch, seed_hex)
        result["tools"] = backend_toolinfo(grader)
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return 0 if result["ok"] else 1
    built = build_rows(seed_hex)
    rows = built["rows"]
    entries = []
    for task in spec["tasks"]:
        ws = options.workspaces / task["id"]
        if not ws.is_dir():
            entries.append({"id": task["id"], "unit": task["unit"], "file": task["file"],
                            "workspace": str(ws), "accepted": False,
                            "reason": "missing workspace directory", "checks": {}})
            continue
        entries.append(grader.grade_workspace(task, ws, rows))
    accepted = sum(1 for entry in entries if entry["accepted"])
    total = len(entries)
    grade_doc = {
        "schema": 1,
        "kind": "labs17-workload-grade",
        "tasks_file": str(options.tasks_file),
        "workspaces": str(options.workspaces),
        "backend": backend,
        "tools": backend_toolinfo(grader),
        "oracle": {"public_and_fresh_rows": built["counts"], "fresh_seed": seed_hex},
        "tasks": entries,
        "accepted": accepted,
        "total": total,
        "accepted_rate": round(accepted / total, 4) if total else None,
    }
    if options.run is not None:
        try:
            run_doc = json.loads(options.run.read_text(encoding="utf-8"))
            elapsed = float(run_doc.get("elapsed_s") or 0.0)
            peaks = [(run_doc.get("metrics") or {}).get("peak_rss_kb"),
                     (run_doc.get("server") or {}).get("peak_rss_kb"),
                     (run_doc.get("server") or {}).get("peak_rss_file_kb")]
            if options.peak_rss_file is not None:
                try:
                    peaks.append(int(options.peak_rss_file.read_text(encoding="utf-8").split()[0]))
                except (OSError, ValueError, IndexError):
                    peaks.append(None)
            numeric = [value for value in peaks if isinstance(value, int) and value > 0]
            peak_kb = max(numeric) if numeric else None
            grade_doc["run"] = {
                "label": run_doc.get("label"),
                "base_url": run_doc.get("base_url"),
                "model": run_doc.get("model"),
                "elapsed_s": elapsed,
                "budget_exhausted": run_doc.get("budget_exhausted"),
                "metrics": run_doc.get("metrics"),
                "reliability_events": run_doc.get("reliability_events"),
                "task_states": {tid: entry.get("state") for tid, entry in (run_doc.get("tasks") or {}).items()},
                "peak_rss_kb": peak_kb,
                "peak_rss_mb": round(peak_kb / 1024.0, 1) if peak_kb else None,
            }
            grade_doc["accepted_per_hour"] = round(accepted * 3600.0 / elapsed, 2) if elapsed > 0 else None
        except (OSError, ValueError) as error:
            grade_doc["run_error"] = f"{type(error).__name__}: {error}"
    if options.out is not None:
        write_text_atomic(options.out, json.dumps(grade_doc, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({"accepted": accepted, "total": total,
                      "accepted_per_hour": grade_doc.get("accepted_per_hour"),
                      "out": str(options.out)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
