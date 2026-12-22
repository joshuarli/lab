"""Matched coding runs of FX against the local oMLX server, with external grading.

Tasks (lab/coding/tasks.json) are historical pytest-parallel bugs. Each agent works in a fresh checkout of the
bug's parent commit whose Git history holds only that snapshot; reference fixes and hidden tests stay in the
source repository and are read only by the grader.

    python3 lab/coding.py prepare
    Host execution of historical agents and generated patches is disabled.
    python3 lab/coding.py summary RUN_ID [RUN_ID ...]
"""

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

LAB = Path(__file__).resolve().parent
REPO_ROOT = LAB.parent
WORK = REPO_ROOT / ".work" / "coding"
TASK_PY = REPO_ROOT / ".work" / "venv-task" / "bin" / "python"
SPEC = json.loads((LAB / "coding" / "tasks.json").read_text(encoding="utf-8"))
SOURCE = Path(SPEC["repo"]).expanduser()
AGENT_DIR = REPO_ROOT / "fx"
PINS = json.loads((LAB / "config" / "pins.json").read_text(encoding="utf-8"))
FX = Path.home() / ".local" / "share" / "qwen4" / "fx" / "releases" / PINS["fx_commit"] / "bin" / "fx"
PYTEST = ("-p", "no:parallel", "-p", "no:cacheprovider", "-q", "-o", "addopts=")
CITATION = re.compile(r"((?:src|tests)/[\w./-]*?\.py):(\d+)")
STOP = threading.Event()
RECEIVED: list[int] = []
Task = dict[str, Any]


def git(*args: str, cwd: Path = SOURCE) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, text=True, stdout=subprocess.PIPE).stdout


def task_env() -> dict[str, str]:
    env = {key: value for key, value in os.environ.items()
           if not key.endswith(("API_KEY", "AUTH_TOKEN", "OAUTH_TOKEN"))
           and not key.startswith(("ANTHROPIC_", "OPENAI_", "AZURE_", "GEMINI_", "OPENCODE", "PYTEST_"))}
    scratch = WORK / "tmp"
    scratch.mkdir(parents=True, exist_ok=True)
    env.update(TMPDIR=str(scratch), FX_MAX_CONCURRENT_SUBAGENTS="2")
    return env


def snapshot(task: Task, dest: Path) -> None:
    """A checkout of the task's base commit with a one-commit history, so later fixes are unreachable."""
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    archive = subprocess.run(["git", "archive", task["base"]], cwd=SOURCE, check=True, stdout=subprocess.PIPE).stdout
    subprocess.run(["tar", "-x", "-C", str(dest)], input=archive, check=True)
    for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=snapshot", "-c", "user.email=snapshot@localhost",
                                                  "commit", "-q", "-m", "snapshot"]):
        git(*args, cwd=dest)


def register_plugin() -> None:
    purelib = subprocess.run([str(TASK_PY), "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"],
                             check=True, text=True, stdout=subprocess.PIPE).stdout.strip()
    metadata = Path(purelib) / "pytest_parallel-0.0.0.dist-info"
    metadata.mkdir(exist_ok=True)
    (metadata / "METADATA").write_text("Metadata-Version: 2.1\nName: pytest-parallel\nVersion: 0.0.0\n", encoding="utf-8")
    (metadata / "entry_points.txt").write_text("[pytest11]\nparallel = pytest_parallel.plugin\n", encoding="utf-8")


def pytest_run(tree: Path, args: list[str], log: Path, timeout: int = 900) -> tuple[int, str]:
    env = dict(task_env(), PYTHONPATH=str(tree / "src"))
    try:
        proc = subprocess.run([str(TASK_PY), "-m", "pytest", *PYTEST, *args], check=False, cwd=tree, env=env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
        out, code = proc.stdout, proc.returncode
    except subprocess.TimeoutExpired as exc:
        partial = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else exc.stdout or ""
        out, code = f"{partial}\nTIMEOUT", -1
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(out, encoding="utf-8")
    return code, out


def failed_ids(output: str) -> set[str]:
    return {line.split(" ", 2)[1] for line in output.splitlines() if line.startswith(("FAILED ", "ERROR ")) and " " in line}


def collected_ids(tree: Path, log: Path) -> set[str]:
    _, out = pytest_run(tree, ["--collect-only", "tests"], log)
    return {line.strip() for line in out.splitlines() if "::" in line and not line.startswith(("ERROR", "FAILED"))}


def overlay(tree: Path, files: dict[str, bytes]) -> None:
    for path, content in files.items():
        (tree / path).parent.mkdir(parents=True, exist_ok=True)
        (tree / path).write_bytes(content)


def tests_at(revision: str) -> dict[str, bytes]:
    names = git("ls-tree", "-r", "--name-only", revision, "tests").split()
    return {name: subprocess.run(["git", "show", f"{revision}:{name}"], cwd=SOURCE, check=True,
                                 stdout=subprocess.PIPE).stdout for name in names}


def cmd_prepare(args: argparse.Namespace) -> int:
    register_plugin()
    for task in SPEC["tasks"]:
        tree = WORK / "pristine" / task["id"]
        snapshot(task, tree)
        if task["role"] != "mechanic":
            print(f"{task['id']}: snapshot {git('rev-parse', '--short', task['base']).strip()}")
            continue
        base_stage = WORK / "prepare" / task["id"] / "base-with-reference-tests"
        shutil.rmtree(base_stage, ignore_errors=True)
        shutil.copytree(tree, base_stage, ignore=shutil.ignore_patterns(".git"))
        overlay(base_stage, tests_at(task["reference"]))
        base_code, _ = pytest_run(base_stage, task["hidden"], WORK / "prepare" / task["id"] / "hidden-on-base.log")
        reference = WORK / "prepare" / task["id"] / "reference"
        shutil.rmtree(reference, ignore_errors=True)
        reference.mkdir(parents=True)
        archive = subprocess.run(["git", "archive", task["reference"]], cwd=SOURCE, check=True, stdout=subprocess.PIPE).stdout
        subprocess.run(["tar", "-x", "-C", str(reference)], input=archive, check=True)
        ref_code, _ = pytest_run(reference, task["hidden"], WORK / "prepare" / task["id"] / "hidden-on-reference.log")
        suite_code, suite_out = pytest_run(tree, ["tests"], WORK / "prepare" / task["id"] / "suite-on-base.log")
        print(f"{task['id']}: hidden tests fail on base={base_code != 0} pass on reference={ref_code == 0}; "
              f"base suite exit {suite_code}, failing {sorted(failed_ids(suite_out))}")
    return 0


def last_session_usage(agent: Path, session_id: str | None) -> dict[str, int | None]:
    if not isinstance(session_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", session_id):
        return {}
    path = agent / "sessions" / "v2" / session_id / "log.jsonl"
    latest = {}
    try:
        with path.open(encoding="utf-8", errors="replace") as log:
            for line in log:
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(entry, dict) or entry.get("kind") != "set" or entry.get("key") != "usage":
                    continue
                value = entry.get("value")
                if not isinstance(value, dict) or value.get("output_tokens") is None:
                    continue
                counts = {k: value.get(k) for k in (
                    "input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens"
                )}
                if all(n is None or (type(n) is int and n >= 0) for n in counts.values()):
                    latest = counts
    except FileNotFoundError:
        return {}
    return latest


def parse_events(path: Path, agent: Path) -> dict:
    final_text, turns, compactions, retries, first_tool, malformed = "", 0, 0, 0, None, 0
    usage = {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0}
    requests, tool_errors, stops = [], 0, []
    open_request = None
    session_id = None
    receipts = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            malformed += 1
            continue
        kind, at = event.get("type"), event.get("_t")
        if kind == "turn_start":
            open_request = at
            session_id = event.get("session_id")
        elif kind == "result":
            if open_request is not None:
                requests.append([open_request, at])
                open_request = None
            turns = int(event.get("steps") or 0)
            final_text = event.get("final_output") or event.get("output") or final_text
            if event.get("usage"):
                receipts.append(event["usage"])
            stops.append(event.get("error") or "completed")
        elif kind == "tool_start" and first_tool is None:
            first_tool = at
        elif kind == "tool_end" and event.get("status") not in (None, "completed"):
            tool_errors += 1
    partial = not receipts or receipts[-1].get("output_tokens") is None
    if partial:
        saved = last_session_usage(agent, session_id)
        if saved:
            receipts = [saved]
    for receipt in receipts:
        usage["input"] += int(receipt.get("input_tokens") or 0)
        usage["output"] += int(receipt.get("output_tokens") or 0)
        usage["cacheRead"] += int(receipt.get("cache_read_tokens") or 0)
        usage["cacheWrite"] += int(receipt.get("cache_write_tokens") or 0)
    return {"final_text": final_text, "turns": turns, "usage": usage, "usage_partial": partial,
            "compactions": compactions, "retries": retries,
            "first_tool_t": first_tool, "requests": requests, "tool_errors": tool_errors, "stop_reasons": stops,
            "malformed_lines": malformed}


def agent_dir(run_dir: Path, model: str, context: int, max_tokens: int) -> Path:
    """The shipped FX config with this run's model and limits, so lanes measure exactly the everyday setup."""
    target = run_dir / "agent"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(AGENT_DIR, target, ignore=shutil.ignore_patterns("sessions", "worktrees", "worktree-diffs", "auth.json"))
    settings = json.loads((target / "settings.json").read_text(encoding="utf-8"))
    metadata = settings["providers"]["omlx"]["model_metadata"]
    template = next(iter(metadata.values()))
    metadata.clear()
    metadata[model] = dict(template, context_window=context, max_output_tokens=max_tokens)
    settings["models"] = {"omlx": model}
    (target / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
    return target


def role_prompt(role: str) -> str:
    return (AGENT_DIR / "agents" / role / "prompt.md").read_text(encoding="utf-8").strip()


def run_task(task: Task, args: argparse.Namespace, run_dir: Path, agent: Path, origin: float) -> dict | None:
    if STOP.is_set():
        return None
    out = run_dir / task["id"]
    tree = out / "tree"
    shutil.copytree(WORK / "pristine" / task["id"], tree)
    check = SPEC["check"].format(python=TASK_PY)
    prompt = (f"You are working in a checkout of the pytest-parallel repository. Run Python tests from the repository "
              f"root with: {check} TESTS. {task['prompt']}")
    cmd = [str(FX), "--profile", task["role"], "ask", "--no-color", "--json", "--stream-events", "--provider", "omlx",
           "--model", args.model, "--effort", args.thinking, prompt]
    env = dict(task_env(), FX_HOME=str(agent))
    start = time.monotonic()
    timed_out = False
    with (out / "fx.jsonl").open("w", encoding="utf-8") as events, (out / "fx.stderr").open("w", encoding="utf-8") as err:
        proc = subprocess.Popen(cmd, cwd=tree, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=err,
                                text=True, start_new_session=True)
        def drain():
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
    result = parse_events(out / "fx.jsonl", agent)
    result.update(task=task["id"], role=task["role"], returncode=proc.returncode, timed_out=timed_out,
                  cancelled=STOP.is_set(), start_t=round(start - origin, 3), end_t=round(time.monotonic() - origin, 3))
    result["first_tool_s"] = None if result["first_tool_t"] is None else round(result["first_tool_t"] - result["start_t"], 1)
    (out / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"{task['id']}: {result['end_t'] - result['start_t']:.0f}s turns={result['turns']} "
          f"timeout={timed_out} rc={proc.returncode}", flush=True)
    return result


def sample_memory(stop: threading.Event, path: Path) -> None:
    with path.open("w", encoding="utf-8") as stream:
        while not stop.is_set():
            record = {"time": time.time()}
            for name, cmd in {"swap": ["/usr/sbin/sysctl", "-n", "vm.swapusage"],
                              "pressure": ["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"],
                              "load": ["/usr/sbin/sysctl", "-n", "vm.loadavg"], "battery": ["pmset", "-g", "batt"]}.items():
                record[name] = subprocess.run(cmd, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()
            pid = subprocess.run(["/usr/sbin/lsof", "-t", "-sTCP:LISTEN", "-iTCP:8000"], check=False, text=True, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL).stdout.split()
            if pid:
                footprint = subprocess.run(["/usr/bin/footprint", pid[0]], check=False, text=True, stdout=subprocess.PIPE,
                                           stderr=subprocess.DEVNULL).stdout
                match = re.search(r"Footprint:\s+([\d.]+\s+\w+)", footprint)
                record["server_footprint"] = match.group(1) if match else None
            stream.write(json.dumps(record) + "\n")
            stream.flush()
            stop.wait(5)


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
    agent = agent_dir(run_dir, args.model, args.context, args.max_tokens)
    (run_dir / "run.json").write_text(json.dumps(vars(args) | {"started": time.time(), "tasks": [t["id"] for t in tasks]},
                                                 indent=2), encoding="utf-8")
    stop_sampler = threading.Event()
    sampler = threading.Thread(target=sample_memory, args=(stop_sampler, run_dir / "memory.jsonl"), daemon=True)
    sampler.start()
    origin = time.monotonic()
    handlers = {sig: signal.signal(sig, stop_on) for sig in (signal.SIGINT, signal.SIGTERM)}
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.lanes) as pool:
            results = [r for r in pool.map(lambda task: run_task(task, args, run_dir, agent, origin), tasks) if r]
    finally:
        STOP.set()
        stop_sampler.set()
        sampler.join(10)
        for sig, handler in handlers.items():
            signal.signal(sig, handler)
    (run_dir / "agents.json").write_text(json.dumps({"agent_wall_s": round(time.monotonic() - origin, 1),
                                                     "results": results}, indent=2), encoding="utf-8")
    if RECEIVED:
        signal.signal(RECEIVED[0], signal.SIG_DFL)
        os.kill(os.getpid(), RECEIVED[0])
    return cmd_grade(args) if args.require_all else 0


def grade_mechanic(task: Task, attempt: Path) -> dict:
    tree, pristine, logs = attempt / "tree", WORK / "pristine" / task["id"], attempt / "grade"
    shutil.rmtree(logs, ignore_errors=True)
    changed = [line[3:] for line in git("status", "--porcelain", "--untracked-files=all", cwd=tree).splitlines()]
    changed = [path for path in changed if "__pycache__" not in path and not path.startswith(".pytest_cache")]
    checks = {"changed_src": any(path.startswith("src/") for path in changed)}
    stage = logs / "hidden"
    shutil.copytree(tree, stage, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    overlay(stage, tests_at(task["reference"]))
    checks["hidden_tests_pass"] = pytest_run(stage, task["hidden"], logs / "hidden.log")[0] == 0
    _, base_out = pytest_run(pristine, ["tests"], logs / "suite-base.log")
    _, agent_out = pytest_run(tree, ["tests"], logs / "suite-agent.log")
    new_failures = sorted(failed_ids(agent_out) - failed_ids(base_out))
    checks["suite_no_new_failures"] = not new_failures and " passed" in agent_out
    base_ids = collected_ids(pristine, logs / "collect-base.log")
    agent_ids = collected_ids(tree, logs / "collect-agent.log")
    added = sorted(agent_ids - base_ids)
    checks["no_tests_removed"] = not (base_ids - agent_ids)
    test_files = [path for path in changed if path.startswith("tests/") and (tree / path).is_file()]
    checks["tests_changed"] = bool(test_files)
    on_base = logs / "agent-tests-on-base"
    shutil.copytree(pristine, on_base, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    overlay(on_base, {path: (tree / path).read_bytes() for path in test_files})
    code = pytest_run(on_base, test_files, logs / "agent-tests-on-base.log")[0] if test_files else 0
    checks["agent_tests_fail_on_base"] = code == 1
    return {"accepted": all(checks.values()), "checks": checks, "changed": changed, "added_tests": added,
            "new_failures": new_failures}


def grade_scout(task: Task, answer: str) -> dict:
    pristine = WORK / "pristine" / task["id"]
    citations = sorted(set(CITATION.findall(answer)))
    invalid = [f"{path}:{line}" for path, line in citations
               if not (pristine / path).is_file()
               or int(line) > len((pristine / path).read_text(encoding="utf-8").splitlines())]
    return {"accepted": None, "words": len(answer.split()), "line_citations": len(citations),
            "invalid_citations": invalid, "rubric": task["rubric"],
            "note": "accepted is set by hand against the rubric in grades-manual.json"}


def decisions(run_dir: Path, grades: dict) -> dict[str, bool | None]:
    manual_path = run_dir / "grades-manual.json"
    manual = json.loads(manual_path.read_text()) if manual_path.exists() else {}
    scouts = {task["id"] for task in SPEC["tasks"] if task["role"] == "scout"}
    accepted = {}
    for key, grade in grades.items():
        value = grade["accepted"]
        if value is None and key in scouts:
            value = manual.get(key, {}).get("accepted")
        accepted[key] = value if value is None else value is True
    return accepted


def cmd_grade(args: argparse.Namespace) -> int:
    run_dir = WORK / "runs" / args.run_id
    if not any(run_dir.glob("*/result.json")):
        raise RunError(f"no task results in {run_dir}")
    tasks = {task["id"]: task for task in SPEC["tasks"]}
    started = time.monotonic()
    grades = {}
    for result_path in sorted(run_dir.glob("*/result.json")):
        result = json.loads(result_path.read_text(encoding="utf-8"))
        task = tasks[result["task"]]
        if result["timed_out"] or result["cancelled"]:
            grades[task["id"]] = {"accepted": False, "reason": "timed out" if result["timed_out"] else "cancelled"}
        elif result["returncode"] != 0:
            grades[task["id"]] = {"accepted": False, "reason": "FX failed"}
        elif task["role"] == "mechanic":
            grades[task["id"]] = grade_mechanic(task, result_path.parent)
        else:
            grades[task["id"]] = grade_scout(task, result["final_text"])
        print(task["id"], json.dumps({k: v for k, v in grades[task["id"]].items() if k not in ("rubric", "note")}))
    (run_dir / "grades.json").write_text(json.dumps({"grade_wall_s": round(time.monotonic() - started, 1),
                                                     "grades": grades}, indent=2), encoding="utf-8")
    if args.require_all:
        accepted = decisions(run_dir, grades)
        pending = [key for key in tasks if accepted.get(key) is not True]
        if pending:
            print("Missing, rejected or awaiting review:", *pending, file=sys.stderr)
            return 1
    return 0


def overlap(requests: list[list[float]]) -> dict[int, float]:
    edges = sorted([(start, 1) for start, _ in requests] + [(end, -1) for _, end in requests])
    seconds: dict[int, float] = {}
    level, last = 0, None
    for at, delta in edges:
        if last is not None and level:
            seconds[level] = seconds.get(level, 0.0) + at - last
        level, last = level + delta, at
    return {key: round(value, 1) for key, value in sorted(seconds.items())}


def cmd_summary(args: argparse.Namespace) -> int:
    for run_id in args.run_ids:
        run_dir = WORK / "runs" / run_id
        meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        agents = json.loads((run_dir / "agents.json").read_text(encoding="utf-8"))
        graded = json.loads((run_dir / "grades.json").read_text(encoding="utf-8"))
        grades = graded["grades"]
        accepted = decisions(run_dir, grades)
        results = agents["results"]
        memory = [json.loads(line) for line in (run_dir / "memory.jsonl").read_text(encoding="utf-8").splitlines()]
        batch = agents["agent_wall_s"] + graded["grade_wall_s"]
        done = sum(1 for value in accepted.values() if value)
        print(json.dumps({
            "run": run_id, "model": meta["model"], "thinking": meta["thinking"], "lanes": meta["lanes"],
            "context": meta["context"], "accepted": done, "attempts": len(results),
            "ungraded": sorted(key for key, value in accepted.items() if value is None),
            "agent_wall_s": agents["agent_wall_s"], "grade_wall_s": graded["grade_wall_s"],
            "accepted_per_hour": round(done * 3600 / batch, 1),
            "per_task_s": {r["task"]: round(r["end_t"] - r["start_t"]) for r in results},
            "first_tool_s": {r["task"]: r["first_tool_s"] for r in results},
            "output_tokens": sum(r["usage"]["output"] for r in results),
            "partial_usage_tasks": [r["task"] for r in results if r.get("usage_partial", not r["stop_reasons"])],
            "input_tokens": sum(r["usage"]["input"] for r in results),
            "cache_read_tokens": sum(r["usage"]["cacheRead"] for r in results),
            "turns": sum(r["turns"] for r in results), "compactions": sum(r["compactions"] for r in results),
            "retries": sum(r["retries"] for r in results), "timeouts": sum(r["timed_out"] for r in results),
            "tool_errors": sum(r["tool_errors"] for r in results),
            "seconds_with_n_requests": overlap([req for r in results for req in r["requests"]]),
            "max_pressure_level": max(int(m["pressure"] or 0) for m in memory) if memory else None,
            "last_footprint": next((m["server_footprint"] for m in reversed(memory) if m.get("server_footprint")), None),
            "swap_start_end": [memory[0]["swap"], memory[-1]["swap"]] if memory else None,
        }, indent=1))
    return 0


class RunError(Exception):
    pass


def lanes_arg(value: str) -> int:
    lanes = int(value)
    if lanes < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return lanes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("prepare", help="snapshot each task's base commit and check the hidden tests fail there",
                   description="Snapshot each task's base commit and check the hidden tests fail on it and pass on the fix.")
    run = sub.add_parser("run", help="run every task through FX against the local server",
                         description="Run the tasks through FX against the local oMLX server, two at a time by default.")
    run.add_argument("run_id", help="new directory name under .work/coding/runs")
    run.add_argument("--model", required=True, help="oMLX model id, such as Muse-Glimmer-1.5-30B-oQ4e")
    run.add_argument("--thinking", default="low", help="FX reasoning effort (default: low)")
    run.add_argument("--lanes", type=lanes_arg, default=2, help="agents running at once (default: 2)")
    run.add_argument("--context", type=int, default=131072, help="context window given to FX (default: 131072)")
    run.add_argument("--max-tokens", type=int, default=16384, help="reply limit given to FX (default: 16384)")
    run.add_argument("--timeout", type=int, default=1200, help="seconds before a task is stopped (default: 1200)")
    run.add_argument("--tasks", nargs="*", help="task ids to run (default: all)")
    run.add_argument("--reverse", action="store_true", help="start from the last task")
    grade = sub.add_parser("grade", help="grade a finished run",
                           description="Grade mechanics by hidden tests; record scout citation checks for hand grading.")
    grade.add_argument("run_id", help="run directory name under .work/coding/runs")
    for command in (run, grade):
        command.add_argument("--require-all", action="store_true",
                             help="grade and require acceptance of every frozen task, including manual scout grades")
    summary = sub.add_parser("summary", help="print one JSON summary per run",
                             description="Print accepted tasks, timings, tokens and memory for each graded run.")
    summary.add_argument("run_ids", nargs="+", help="run directory names under .work/coding/runs")
    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        return 0
    known = {task["id"] for task in SPEC["tasks"]}
    if args.command == "run" and args.tasks and set(args.tasks) - known:
        parser.error(f"unknown task ids: {', '.join(sorted(set(args.tasks) - known))}; known: {', '.join(sorted(known))}")
    if args.command in ("run", "grade"):
        parser.error("historical evaluator lacks containment for agents and patches. Use summary for saved results")
    try:
        return {"prepare": cmd_prepare, "run": cmd_run, "grade": cmd_grade, "summary": cmd_summary}[args.command](args)
    except (RunError, OSError, subprocess.CalledProcessError) as exc:
        print(f"coding.py {args.command}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
