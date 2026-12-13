"""Hard multi-module Rust coding runs (shck) against the local oMLX server, with external grading.

    python3 lab/shck_coding.py prepare
    python3 lab/shck_coding.py run RUN_ID --model Qwen4-35B-A3B-oQ4e-mtp --thinking high --context 49152 --max-tokens 16384
    python3 lab/shck_coding.py grade RUN_ID
    python3 lab/shck_coding.py summary RUN_ID [RUN_ID ...]
"""

import argparse
import concurrent.futures
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

from coding import agent_dir, overlap, parse_events, role_prompt, sample_memory, task_env

LAB = Path(__file__).resolve().parent
REPO_ROOT = LAB.parent
WORK = REPO_ROOT / ".work" / "shck-coding"
SPEC = json.loads((LAB / "coding" / "shck-tasks.json").read_text(encoding="utf-8"))
SOURCE = Path(SPEC["repo"]).expanduser()
STOP = threading.Event()
RECEIVED: list[int] = []
Task = dict[str, Any]


def git(*args: str, cwd: Path = SOURCE) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, text=True, stdout=subprocess.PIPE).stdout


def cargo_env(tree: Path) -> dict[str, str]:
    env = task_env()
    target = tree / ".target"
    target.mkdir(parents=True, exist_ok=True)
    env["CARGO_TARGET_DIR"] = str(target)
    return env


def snapshot(rev: str, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    archive = subprocess.run(["git", "archive", rev], cwd=SOURCE, check=True, stdout=subprocess.PIPE).stdout
    subprocess.run(["tar", "-xm", "-C", str(dest)], input=archive, check=True)
    for args in (
        ["init", "-q"],
        ["add", "-A"],
        ["-c", "user.name=snapshot", "-c", "user.email=snapshot@localhost", "commit", "-q", "-m", "snapshot"],
    ):
        git(*args, cwd=dest)
    exclude = dest / ".git" / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    with exclude.open("a", encoding="utf-8") as handle:
        handle.write("\n.target/\n")


def cargo_run(tree: Path, cmd: list[str], log: Path, timeout: int = 300) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd, check=False, cwd=tree, env=cargo_env(tree), text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout,
        )
        out, code = proc.stdout, proc.returncode
    except subprocess.TimeoutExpired as exc:
        partial = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else exc.stdout or ""
        out, code = f"{partial}\nTIMEOUT", -1
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(out, encoding="utf-8")
    return code, out


def extract_hidden_test(task: Task) -> dict[str, bytes]:
    return {
        path: subprocess.run(["git", "show", f"{task['reference']}:{path}"], cwd=SOURCE, check=True, stdout=subprocess.PIPE).stdout
        for path in task["hidden_files"]
    }


def apply_hidden_test_only(task: Task, tree: Path) -> None:
    """Append the reference commit's hidden test additions onto the candidate tree without overwriting src fixes."""
    if task["id"] == "shck-1-transitive-cache":
        diff = subprocess.run(
            ["git", "show", task["reference"], "--", "crates/shuck-cli/src/commands/check/cache.rs"],
            cwd=SOURCE, check=True, text=True, stdout=subprocess.PIPE,
        ).stdout
        lines = []
        capturing = False
        for line in diff.splitlines():
            if line.startswith("+    #[test]"):
                capturing = True
            if capturing:
                if line.startswith("+"):
                    lines.append(line[1:])
                elif line.startswith(" ") and lines and lines[-1] == "    }":
                    break
        snippet = "\n".join(lines) + "\n"
        target = tree / "crates/shuck-cli/src/commands/check/cache.rs"
        text = target.read_text(encoding="utf-8")
        if "fn source_closure_changes_invalidate_cached_diagnostics" not in text:
            anchor = "    #[test]\n    fn cached_diagnostics_retain_source_for_full_output()"
            if anchor in text:
                target.write_text(text.replace(anchor, snippet + "\n" + anchor, 1), encoding="utf-8")
            else:
                target.write_text(text + "\n" + snippet, encoding="utf-8")
        return
    for path, content in extract_hidden_test(task).items():
        (tree / path).parent.mkdir(parents=True, exist_ok=True)
        (tree / path).write_bytes(content)


def cmd_prepare(_args: argparse.Namespace) -> int:
    for task in SPEC["tasks"]:
        pristine = WORK / "pristine" / task["id"]
        snapshot(task["base"], pristine)
        base_stage = WORK / "prepare" / task["id"] / "base-with-hidden"
        shutil.rmtree(base_stage, ignore_errors=True)
        shutil.copytree(pristine, base_stage, symlinks=True, ignore=shutil.ignore_patterns(".git"))
        apply_hidden_test_only(task, base_stage)
        base_code, _ = cargo_run(base_stage, task["hidden_cmd"], WORK / "prepare" / task["id"] / "hidden-on-base.log")

        ref_stage = WORK / "prepare" / task["id"] / "reference"
        snapshot(task["reference"], ref_stage)
        ref_code, _ = cargo_run(ref_stage, task["hidden_cmd"], WORK / "prepare" / task["id"] / "hidden-on-ref.log")
        print(f"{task['id']}: hidden fails on base={base_code != 0} (rc={base_code}), passes on reference={ref_code == 0} (rc={ref_code})")
        if base_code == 0 or ref_code != 0:
            return 1
    return 0


def run_pi_stage(
    tree: Path, out: Path, stage_name: str, role_file: str, thinking: str, tools: str,
    prompt: str, args: argparse.Namespace, agent: Path, origin: float, budget_s: float,
) -> dict:
    stage_dir = out / stage_name
    stage_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        "pi", "-p", "--mode", "json", "--model", f"omlx/{args.model}", "--thinking", thinking,
        "--tools", tools,
        "--append-system-prompt", role_prompt(role_file),
        "--session-dir", str(stage_dir / "session"), prompt,
    ]
    env = dict(cargo_env(tree), PI_CODING_AGENT_DIR=str(agent))
    start = time.monotonic()
    timed_out = False
    with (stage_dir / "pi.jsonl").open("w", encoding="utf-8") as events, (stage_dir / "pi.stderr").open("w", encoding="utf-8") as err:
        proc = subprocess.Popen(
            cmd, cwd=tree, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=err,
            text=True, start_new_session=True,
        )

        def drain():
            assert proc.stdout is not None
            for line in proc.stdout:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    events.write(line)
                    continue
                if isinstance(event, dict):
                    event["_t"] = round(time.monotonic() - origin, 3)
                events.write(json.dumps(event, ensure_ascii=False) + "\n")
                events.flush()

        try:
            reader = threading.Thread(target=drain, daemon=True)
            reader.start()
            while proc.poll() is None:
                if STOP.wait(0.5):
                    break
                if time.monotonic() - start > budget_s:
                    timed_out = True
                    break
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
        reader.join(5)
    result = parse_events(stage_dir / "pi.jsonl")
    result.update(
        stage=stage_name, role=role_file, thinking=thinking, returncode=proc.returncode,
        timed_out=timed_out, cancelled=STOP.is_set(),
        start_t=round(start - origin, 3), end_t=round(time.monotonic() - origin, 3),
    )
    (stage_dir / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"  [{stage_name}] {result['end_t'] - result['start_t']:.0f}s turns={result['turns']} "
          f"out={result['usage']['output']} timeout={timed_out} rc={proc.returncode}", flush=True)
    return result


def run_task_decomposed(task: Task, args: argparse.Namespace, run_dir: Path, agent: Path, origin: float) -> dict | None:
    if STOP.is_set():
        return None
    out = run_dir / task["id"]
    tree = out / "tree"
    shutil.copytree(WORK / "pristine" / task["id"], tree, symlinks=True)
    start = time.monotonic()
    deadline = start + args.timeout
    stages: list[dict] = []

    def remaining() -> float:
        return max(0.0, deadline - time.monotonic())

    scout_prompt = (
        f"You are investigating a bug in the shck (shuck) Rust repository. Do not edit files. "
        f"Locate the exact root cause, every file/function/line that must change, and the relevant existing tests "
        f"(focused tests run with: {task['agent_test_hint']}). Be concrete and concise.\n\n{task['prompt']}"
    )
    s1 = run_pi_stage(tree, out, "01-scout-diagnose", "scout", "low", "read,grep,find,ls",
                      scout_prompt, args, agent, origin, min(240.0, remaining()))
    stages.append(s1)

    if not STOP.is_set() and remaining() > 60:
        worker_prompt = (
            f"You are working in a checkout of the shck (shuck) Rust repository. "
            f"Run focused tests from the repository root with: {task['agent_test_hint']}.\n\n"
            f"Task:\n{task['prompt']}\n\n"
            f"Scout diagnosis (verify before editing):\n{s1.get('final_text', '')[:6000]}\n\n"
            f"Design and implement a precisely scoped fix and verify it passes the focused tests."
        )
        s2 = run_pi_stage(tree, out, "02-worker-fix", "worker", "high", "read,grep,find,ls,bash,edit,write",
                          worker_prompt, args, agent, origin, min(540.0, remaining()))
        stages.append(s2)

    if not STOP.is_set() and remaining() > 60:
        diff_stat = git("diff", "--stat", cwd=tree).strip()
        mech_prompt = (
            f"You are working in a checkout of the shck (shuck) Rust repository. "
            f"A worker has implemented a fix for the bug below. "
            f"Review the changed files and existing tests, add or tighten regression tests covering every requirement "
            f"in the bug report (so the tests fail on the old behavior and pass now), and run: {task['agent_test_hint']}.\n\n"
            f"Task:\n{task['prompt']}\n\n"
            f"Current diff summary:\n{diff_stat or '(no diff yet)'}"
        )
        s3 = run_pi_stage(tree, out, "03-mechanic-tests", "mechanic", "low", "read,grep,find,ls,bash,edit,write",
                          mech_prompt, args, agent, origin, min(240.0, remaining()))
        stages.append(s3)

    if not STOP.is_set() and remaining() > 45:
        full_diff = git("diff", cwd=tree)[:12000]
        review_prompt = (
            f"Perform an independent read-only review of this git diff against the bug report. "
            f"Check for missed requirements, edge cases, or subtle bugs. "
            f"If the fix and tests look complete and sound, start your reply with `LGTM`. "
            f"Otherwise list only concrete defects with file:line references.\n\n"
            f"Bug report:\n{task['prompt']}\n\nDiff:\n```diff\n{full_diff}\n```"
        )
        s4 = run_pi_stage(tree, out, "04-scout-review", "scout", "low", "read,grep,find,ls",
                          review_prompt, args, agent, origin, min(120.0, remaining()))
        stages.append(s4)

        review_text = (s4.get("final_text") or "").strip()
        if not STOP.is_set() and not review_text.startswith("LGTM") and remaining() > 60:
            fix2_prompt = (
                f"Address any concrete defects from this independent review in the shck repository, "
                f"then re-run: {task['agent_test_hint']}.\n\n"
                f"Bug report:\n{task['prompt']}\n\n"
                f"Review findings:\n{review_text[:4000]}"
            )
            s5 = run_pi_stage(tree, out, "05-worker-remediate", "worker", "high", "read,grep,find,ls,bash,edit,write",
                              fix2_prompt, args, agent, origin, remaining())
            stages.append(s5)

    usage = {k: sum(s["usage"][k] for s in stages) for k in ("input", "output", "cacheRead", "cacheWrite")}
    worker_timed_out = any(s["stage"] == "02-worker-fix" and s["timed_out"] for s in stages)
    result = {
        "task": task["id"],
        "role": "decomposed",
        "returncode": 0 if not worker_timed_out else -15,
        "timed_out": worker_timed_out and not git("status", "--porcelain", cwd=tree).strip(),
        "cancelled": STOP.is_set(),
        "start_t": round(start - origin, 3),
        "end_t": round(time.monotonic() - origin, 3),
        "turns": sum(s["turns"] for s in stages),
        "compactions": sum(s["compactions"] for s in stages),
        "tool_errors": sum(s["tool_errors"] for s in stages),
        "usage": usage,
        "requests": [req for s in stages for req in s["requests"]],
        "stop_reasons": [sr for s in stages for sr in s["stop_reasons"]],
        "first_tool_s": None,
        "stages": [
            {
                "stage": s["stage"], "role": s["role"], "thinking": s["thinking"],
                "wall_s": round(s["end_t"] - s["start_t"], 1), "turns": s["turns"],
                "output_tokens": s["usage"]["output"], "cache_read_tokens": s["usage"]["cacheRead"],
                "compactions": s["compactions"], "tool_errors": s["tool_errors"],
                "timed_out": s["timed_out"], "returncode": s["returncode"],
            }
            for s in stages
        ],
    }
    (out / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"{task['id']} [decomposed]: {result['end_t'] - result['start_t']:.0f}s turns={result['turns']} "
          f"out={result['usage']['output']} compactions={result['compactions']} stages={len(stages)}", flush=True)
    return result


def run_task(task: Task, args: argparse.Namespace, run_dir: Path, agent: Path, origin: float) -> dict | None:
    if args.decomposed:
        return run_task_decomposed(task, args, run_dir, agent, origin)
    if STOP.is_set():
        return None
    out = run_dir / task["id"]
    tree = out / "tree"
    shutil.copytree(WORK / "pristine" / task["id"], tree, symlinks=True)
    prompt = (
        f"You are working in a checkout of the shck (shuck) Rust repository. "
        f"Run focused tests from the repository root with: {task['agent_test_hint']}. "
        f"{task['prompt']}"
    )
    role_file = "worker" if (REPO_ROOT / "pi" / "agents" / "worker.md").exists() else "mechanic"
    cmd = [
        "pi", "-p", "--mode", "json", "--model", f"omlx/{args.model}", "--thinking", args.thinking,
        "--tools", "read,grep,find,ls,bash,edit,write",
        "--append-system-prompt", role_prompt(role_file),
        "--session-dir", str(out / "session"), prompt,
    ]
    env = dict(cargo_env(tree), PI_CODING_AGENT_DIR=str(agent))
    start = time.monotonic()
    timed_out = False
    with (out / "pi.jsonl").open("w", encoding="utf-8") as events, (out / "pi.stderr").open("w", encoding="utf-8") as err:
        proc = subprocess.Popen(
            cmd, cwd=tree, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=err,
            text=True, start_new_session=True,
        )

        def drain():
            assert proc.stdout is not None
            for line in proc.stdout:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    events.write(line)
                    continue
                if isinstance(event, dict):
                    event["_t"] = round(time.monotonic() - origin, 3)
                events.write(json.dumps(event, ensure_ascii=False) + "\n")
                events.flush()

        try:
            reader = threading.Thread(target=drain, daemon=True)
            reader.start()
            while proc.poll() is None:
                if STOP.wait(0.5):
                    break
                if time.monotonic() - start > args.timeout:
                    timed_out = True
                    break
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
        reader.join(5)
    result = parse_events(out / "pi.jsonl")
    result.update(
        task=task["id"], role=task["role"], returncode=proc.returncode, timed_out=timed_out,
        cancelled=STOP.is_set(), start_t=round(start - origin, 3), end_t=round(time.monotonic() - origin, 3),
    )
    result["first_tool_s"] = None if result["first_tool_t"] is None else round(result["first_tool_t"] - result["start_t"], 1)
    (out / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"{task['id']}: {result['end_t'] - result['start_t']:.0f}s turns={result['turns']} "
          f"out={result['usage']['output']} compactions={result['compactions']} timeout={timed_out} rc={proc.returncode}", flush=True)
    return result


def stop_on(signum: int, _frame: object) -> None:
    RECEIVED.append(signum)
    STOP.set()


def cmd_run(args: argparse.Namespace) -> int:
    run_dir = WORK / "runs" / args.run_id
    if run_dir.exists():
        print(f"{run_dir} exists; use a new run id", file=sys.stderr)
        return 2
    run_dir.mkdir(parents=True)
    tasks = [task for task in SPEC["tasks"] if not args.tasks or task["id"] in args.tasks]
    if args.reverse:
        tasks.reverse()
    signal.signal(signal.SIGINT, stop_on)
    signal.signal(signal.SIGTERM, stop_on)
    agent = agent_dir(run_dir, args.model, args.context, args.max_tokens)
    (run_dir / "run.json").write_text(
        json.dumps(vars(args) | {"started": time.time(), "tasks": [t["id"] for t in tasks]}, indent=2),
        encoding="utf-8",
    )
    stop_sampler = threading.Event()
    sampler = threading.Thread(target=sample_memory, args=(stop_sampler, run_dir / "memory.jsonl"), daemon=True)
    sampler.start()
    origin = time.monotonic()
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.lanes) as pool:
            results = [r for r in pool.map(lambda task: run_task(task, args, run_dir, agent, origin), tasks) if r]
    finally:
        STOP.set()
        stop_sampler.set()
        sampler.join(10)
    (run_dir / "agents.json").write_text(
        json.dumps({"agent_wall_s": round(time.monotonic() - origin, 1), "results": results}, indent=2),
        encoding="utf-8",
    )
    return 0


def cmd_grade(args: argparse.Namespace) -> int:
    run_dir = WORK / "runs" / args.run_id
    tasks = {task["id"]: task for task in SPEC["tasks"]}
    started = time.monotonic()
    grades = {}
    for result_path in sorted(run_dir.glob("*/result.json")):
        result = json.loads(result_path.read_text(encoding="utf-8"))
        task = tasks[result["task"]]
        if result["timed_out"] or result["cancelled"]:
            grades[task["id"]] = {"accepted": False, "reason": "timed out" if result["timed_out"] else "cancelled"}
            print(task["id"], json.dumps(grades[task["id"]]))
            continue
        tree = result_path.parent / "tree"
        logs = result_path.parent / "grade"
        shutil.rmtree(logs, ignore_errors=True)
        changed = [line[3:] for line in git("status", "--porcelain", "--untracked-files=all", cwd=tree).splitlines()]
        checks = {"changed_src": any(p.startswith("crates/") for p in changed)}
        stage = logs / "hidden"
        shutil.copytree(tree, stage, symlinks=True, ignore=shutil.ignore_patterns(".git", "target", ".target"))
        apply_hidden_test_only(task, stage)
        hidden_rc, _ = cargo_run(stage, task["hidden_cmd"], logs / "hidden.log")
        checks["hidden_tests_pass"] = hidden_rc == 0
        suite_rc, _ = cargo_run(tree, task["suite_cmd"], logs / "suite.log")
        checks["suite_passes"] = suite_rc == 0
        grades[task["id"]] = {"accepted": all(checks.values()), "checks": checks, "changed": changed}
        print(task["id"], json.dumps(grades[task["id"]]))
    (run_dir / "grades.json").write_text(
        json.dumps({"grade_wall_s": round(time.monotonic() - started, 1), "grades": grades}, indent=2),
        encoding="utf-8",
    )
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    for run_id in args.run_ids:
        run_dir = WORK / "runs" / run_id
        meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        agents = json.loads((run_dir / "agents.json").read_text(encoding="utf-8"))
        graded = json.loads((run_dir / "grades.json").read_text(encoding="utf-8"))
        grades = graded["grades"]
        results = agents["results"]
        memory = [json.loads(line) for line in (run_dir / "memory.jsonl").read_text(encoding="utf-8").splitlines()]
        batch = agents["agent_wall_s"] + graded["grade_wall_s"]
        done = sum(1 for g in grades.values() if g.get("accepted"))
        print(json.dumps({
            "run": run_id, "model": meta["model"], "thinking": meta["thinking"], "lanes": meta["lanes"],
            "context": meta["context"], "max_tokens": meta["max_tokens"],
            "accepted": done, "attempts": len(results),
            "agent_wall_s": agents["agent_wall_s"], "grade_wall_s": graded["grade_wall_s"],
            "accepted_per_hour": round(done * 3600 / batch, 1) if batch > 0 else 0,
            "per_task_s": {r["task"]: round(r["end_t"] - r["start_t"]) for r in results},
            "per_task_accepted": {k: v.get("accepted") for k, v in grades.items()},
            "output_tokens": sum(r["usage"]["output"] for r in results),
            "input_tokens": sum(r["usage"]["input"] for r in results),
            "cache_read_tokens": sum(r["usage"]["cacheRead"] for r in results),
            "turns": sum(r["turns"] for r in results),
            "compactions": sum(r["compactions"] for r in results),
            "timeouts": sum(r["timed_out"] for r in results),
            "tool_errors": sum(r["tool_errors"] for r in results),
            "stop_reasons": {r["task"]: r["stop_reasons"] for r in results},
            "seconds_with_n_requests": overlap([req for r in results for req in r["requests"]]),
            "max_pressure_level": max(int(m["pressure"] or 0) for m in memory) if memory else None,
            "last_footprint": next((m["server_footprint"] for m in reversed(memory) if m.get("server_footprint")), None),
        }, indent=1))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("prepare")
    run = sub.add_parser("run")
    run.add_argument("run_id")
    run.add_argument("--model", required=True)
    run.add_argument("--thinking", default="high")
    run.add_argument("--lanes", type=int, default=1)
    run.add_argument("--context", type=int, default=49152)
    run.add_argument("--max-tokens", type=int, default=16384)
    run.add_argument("--timeout", type=int, default=1800)
    run.add_argument("--tasks", nargs="*")
    run.add_argument("--reverse", action="store_true")
    run.add_argument("--decomposed", action="store_true",
                     help="Run decomposed scout(low)->worker(high)->mechanic(low)->scout(low) workflow")
    grade = sub.add_parser("grade")
    grade.add_argument("run_id")
    summary = sub.add_parser("summary")
    summary.add_argument("run_ids", nargs="+")
    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        return 0
    return {"prepare": cmd_prepare, "run": cmd_run, "grade": cmd_grade, "summary": cmd_summary}[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
