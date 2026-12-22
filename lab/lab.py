#!/usr/bin/env python3
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import queue
import re
import shutil
import signal
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Literal

from grading import Grader, git, patch_text, snapshot
from telemetry import battery_percent, inference_intervals, memory_summary, overlap_seconds, request_rates

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
WORK = REPO / ".work"
OMLX_STATE = Path.home() / ".omlx"
OMLX = OMLX_STATE / "current" / "bin" / "omlx"
TASK_PY = WORK / "venv-task" / "bin" / "python"
PORT = 18123
BASE_URL = f"http://127.0.0.1:{PORT}/v1"
MODEL_ID = "Qwen4-35B-A3B-oQ4e-mtp"
MODEL_DIR = OMLX_STATE / "models" / MODEL_ID
DRAFT_DIR = OMLX_STATE / "models" / "Qwen4-35B-A3B-Dflash2"
PROVIDER = "omlx"
RUN = ROOT / "run"
SOURCE_REPO = Path.home() / "repos" / "pytest-parallel"
SOURCE_REV = "e978e89"
BASE_FIXTURE = ROOT / "tasks" / "base" / "pytest-parallel"
RESULTS = ROOT / "results"
DEFAULT_CONTEXT = 131072
WORKSPACES = WORK / "workspaces"
CORPUS = OMLX_STATE / "current" / "lib" / "python3.11" / "site-packages" / "omlx"
LONGCTX_CHARS = 104_000
MIN_BATTERY_PERCENT = 20
SSD_CACHE_GB = 12
MIN_FREE_GB_BEYOND_CACHE = 16
PINS = json.loads((ROOT / "config" / "pins.json").read_text(encoding="utf-8"))
FX = Path.home() / ".local" / "share" / "qwen4" / "fx" / "releases" / PINS["fx_commit"] / "bin" / "fx"


@dataclass(frozen=True)
class Profile:
    effort: Literal["template-default", "low"] = "template-default"
    scout_thinking: bool = True
    mtp: bool = False
    context: int = DEFAULT_CONTEXT
    activation_fp16: bool = True
    dflash: bool = True
    ple_ssd_offload: bool = True
    chunked_prefill: bool = False
    concurrent_priority: Literal["balanced", "decode"] = "balanced"


PROFILES = {
    "baseline": Profile(),
    "low": Profile(effort="low"),
    "low-scout-nothink": Profile(effort="low", scout_thinking=False),
    "low-bf16": Profile(effort="low", activation_fp16=False),
    "low-ple-resident": Profile(effort="low", ple_ssd_offload=False),
    "low-mtp": Profile(effort="low", mtp=True),
    "low-chunked-prefill": Profile(effort="low", chunked_prefill=True),
    "low-decode-priority": Profile(effort="low", concurrent_priority="decode"),
}


CANCEL = threading.Event()


class Cancelled(Exception):
    pass


class UsageError(ValueError):
    pass


def interrupt(signum: int, frame: object) -> None:
    if CANCEL.is_set():
        die_by(signum)
    CANCEL.set()
    raise KeyboardInterrupt(signum)


def die_by(signum: int) -> None:
    signal.signal(signum, signal.SIG_DFL)
    os.kill(os.getpid(), signum)


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}")
    try:
        partial.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(partial, path)
    finally:
        partial.unlink(missing_ok=True)


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def url_json(path: str, timeout=10, method="GET", body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE_URL + path, data=data, method=method, headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode())


def pid_alive(pid: int) -> bool:
    try:
        if os.waitpid(pid, os.WNOHANG)[0] == pid:
            return False
    except ChildProcessError:
        pass
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def server_pid() -> int | None:
    path = RUN / "server.pid"
    if not path.exists():
        return None
    try:
        pid = int(path.read_text().strip())
    except ValueError:
        return None
    return pid if pid_alive(pid) else None


def resolve_profile(args) -> Profile:
    profile = PROFILES[args.profile]
    context = getattr(args, "context", None)
    return replace(profile, context=context) if context else profile


def serving_profile() -> tuple[str, Profile]:
    if not server_pid():
        raise UsageError("server is not running; run: lab/bin/lab start --wait 600")
    try:
        record = read_json(RUN / "server-command.json")
        return record["profile_name"], Profile(**record["profile"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise UsageError(f"the running server has no readable profile ({exc}); restart it: lab/bin/lab stop && lab/bin/lab start") from exc


def verify_stack() -> None:
    try:
        reported = subprocess.run([str(FX), "--version"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.strip()
    except OSError as exc:
        raise UsageError(f"cannot run pinned FX {FX}: {exc}") from exc
    if reported != PINS["fx_version"]:
        raise UsageError(f"{FX} reports {reported!r}; config/pins.json pins FX {PINS['fx_version']}")
    if not OMLX.exists():
        raise UsageError(f"missing oMLX executable {OMLX}; run ./setup.sh")
    try:
        attestation = read_json(OMLX.resolve().parent.parent / "attestation.json")
        version = subprocess.run([str(OMLX), "--version"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.strip()
    except (OSError, ValueError, KeyError) as exc:
        raise UsageError(f"cannot verify installed oMLX {OMLX}: {exc}") from exc
    if attestation.get("omlx_commit") != PINS["omlx_revision"] or version != PINS["omlx_version"]:
        raise UsageError(f"{OMLX} reports {version!r} from {attestation.get('omlx_commit')}; config/pins.json pins oMLX {PINS['omlx_version']} {PINS['omlx_revision']}")


def configure_omlx(profile: Profile) -> None:
    state = ROOT / "omlx-state"
    state.mkdir(parents=True, exist_ok=True)
    write_json(state / "settings.json", {
        "version": "1.0",
        "server": {"host": "127.0.0.1", "port": PORT, "log_level": "info"},
        "memory": {"prefill_memory_guard": True, "memory_guard_tier": "custom", "memory_guard_custom_ceiling_gb": 48.0},
        "scheduler": {"max_concurrent_requests": 4, "concurrent_priority": profile.concurrent_priority,
                      "chunked_prefill": profile.chunked_prefill},
        "cache": {"enabled": True, "ssd_cache_dir": str(state / "cache"), "ssd_cache_max_size": f"{SSD_CACHE_GB}GB", "hot_cache_max_size": "2GB", "initial_cache_blocks": 256},
        "huggingface": {"hf_cache_enabled": False},
        "usage": {"usage_history": True},
    })
    write_json(state / "model_settings.json", {
        "version": 4,
        "models": {MODEL_ID: {
            "is_pinned": True, "is_default": True, "trust_remote_code": False,
            "qwen4_ple_ssd_offload": profile.ple_ssd_offload, "mtp_enabled": profile.mtp,
            "activation_fp16_enabled": profile.activation_fp16,
            "dflash_enabled": profile.dflash, "dflash_draft_model": str(DRAFT_DIR),
            "qwen35_ane_prefill_enabled": False,
            "max_context_window": profile.context, "max_tokens": 16384,
            "temperature": 1.0, "top_p": 0.95, "top_k": 20,
            "ttl_seconds": None,
        }},
    })


def cmd_setup(args) -> int:
    ROOT.joinpath("evidence").mkdir(parents=True, exist_ok=True)
    cmd_host(args)
    cmd_prepare_tasks(args)
    write_fx_agents(PROFILES["baseline"], workers=4)
    configure_omlx(PROFILES["baseline"])
    print("setup complete")
    return 0


def cmd_start(args) -> int:
    if server_pid():
        print(f"server already running pid {server_pid()}")
        return 1
    if not OMLX.exists():
        print(f"missing omlx executable: {OMLX}", file=sys.stderr)
        return 2
    required = ["config.json", "tokenizer_config.json", "model.safetensors.index.json"] + [f"model-0000{i}-of-00007.safetensors" for i in range(1, 8)]
    missing = [name for name in required if not (MODEL_DIR / name).exists()]
    if missing:
        print("model download incomplete; missing: " + ", ".join(missing), file=sys.stderr)
        return 2
    verify_stack()
    profile = resolve_profile(args)
    configure_omlx(profile)
    RUN.mkdir(parents=True, exist_ok=True)
    log = open(RUN / "server.log", "ab", buffering=0)
    env = os.environ.copy()
    env["OMLX_BASE_PATH"] = str(ROOT / "omlx-state")
    env["HF_HUB_OFFLINE"] = "1"
    cmd = [str(OMLX), "serve", "--model-dir", str(OMLX_STATE / "models"), "--host", "127.0.0.1", "--port", str(PORT),
           "--max-concurrent-requests", "4", "--memory-guard-gb", "48", "--paged-ssd-cache-dir", str(ROOT / "omlx-state" / "cache"),
           "--paged-ssd-cache-max-size", f"{SSD_CACHE_GB}GB", "--hot-cache-max-size", "2GB", "--initial-cache-blocks", "256",
           "--log-level", "info", "--headless", "--no-hf-cache"]
    proc = subprocess.Popen(cmd, cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    (RUN / "server.pid").write_text(str(proc.pid) + "\n")
    write_json(RUN / "server-command.json", {"cmd": cmd, "env": {"OMLX_BASE_PATH": env["OMLX_BASE_PATH"], "HF_HUB_OFFLINE": "1"}, "pid": proc.pid,
                                              "profile_name": args.profile, "profile": asdict(profile), "pins": PINS})
    deadline = time.time() + args.wait
    while time.time() < deadline:
        if proc.poll() is not None:
            print(f"server exited with {proc.returncode}; see {RUN / 'server.log'}", file=sys.stderr)
            return 1
        try:
            models = url_json("/models", timeout=2)
            print(json.dumps({"pid": proc.pid, "models": models}, indent=2))
            return 0
        except Exception:
            time.sleep(1)
    print(f"server did not answer within {args.wait}s; pid {proc.pid}; see log", file=sys.stderr)
    return 1


def cmd_status(args) -> int:
    pid = server_pid()
    print(json.dumps({"pid": pid, "running": bool(pid), "models": url_json("/models", timeout=3) if pid else None}, indent=2))
    return 0 if pid else 1


def cmd_stop(args) -> int:
    pid = server_pid()
    if not pid:
        print("server not running")
        return 0
    os.killpg(pid, signal.SIGTERM)
    deadline = time.time() + 20
    while time.time() < deadline and pid_alive(pid):
        time.sleep(0.2)
    if pid_alive(pid):
        os.killpg(pid, signal.SIGKILL)
    (RUN / "server.pid").unlink(missing_ok=True)
    print(f"stopped {pid}")
    return 0


def fx_reasoning(profile: Profile) -> tuple[dict, dict]:
    base = {"enable_thinking": True, "preserve_thinking": True}
    high = {"chat_template_kwargs": {**base, "reasoning_effort": "high"}}
    if profile.effort == "template-default":
        return base, {"high": high}
    if profile.scout_thinking:
        low = {"chat_template_kwargs": {**base, "reasoning_effort": "low"}}
    else:
        low = {"chat_template_kwargs": {"enable_thinking": False, "preserve_thinking": True}}
    return base, {"low": low, "high": high}


def fx_agent_config(model_id: str, profile: Profile) -> dict:
    base_kwargs, efforts = fx_reasoning(profile)
    metadata = {
        "context_window": profile.context,
        "max_output_tokens": 16384,
        "supports_tool_use": True,
        "supports_vision": False,
        "output_limit_field": "max_tokens",
        "request": {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "chat_template_kwargs": base_kwargs},
    }
    metadata["reasoning_efforts"] = efforts
    settings = {
        "provider": "omlx",
        "models": {"omlx": model_id},
        "effort": None if profile.effort == "template-default" else "low",
        "permission_mode": "full-access",
        "yolo_acknowledged": True,
        "auto_upgrade": False,
        "session_titles": False,
        "cache_warming": False,
        "auto_compact_percent": 80,
        "context": True,
        "providers": {"omlx": {
            "protocol": "openai-chat-completions",
            "base_url": BASE_URL,
            "auth": {"type": "none"},
            "timeouts": {"connect_ms": 5000, "first_response_ms": 900000, "stall_ms": 900000},
            "model_metadata": {model_id: metadata},
        }},
    }
    return settings


def write_fx_agent(directory: Path, profile: Profile) -> None:
    write_json(directory / "settings.json", fx_agent_config(MODEL_ID, profile))
    effort = None if profile.effort == "template-default" else "low"
    roles = {
        "scout": ["read_file", "glob_files", "grep_files"],
        "mechanic": ["read_file", "glob_files", "grep_files", "shell", "edit_file", "write_file"],
        "worker": ["read_file", "glob_files", "grep_files", "shell", "edit_file", "write_file"],
    }
    for role, tools in roles.items():
        prompt = role_text(role)
        meta = {"description": prompt.splitlines()[0], "permission_mode": "full-access", "tools": tools, "prompt": "append"}
        profile_effort = "high" if role == "worker" else effort
        if profile_effort is not None:
            meta["effort"] = profile_effort
        write_json(directory / "agents" / role / "profile.json", meta)
        (directory / "agents" / role / "prompt.md").write_text(prompt + "\n", encoding="utf-8")


def write_fx_agents(profile: Profile, workers: int = 4) -> None:
    for index in range(workers):
        write_fx_agent(ROOT / "fx-agents" / f"w{index + 1}", profile)


def clean_env() -> dict[str, str]:
    env = dict(os.environ)
    for key in list(env):
        if key.endswith(("API_KEY", "AUTH_TOKEN", "OAUTH_TOKEN")) or key.startswith(("ANTHROPIC_", "OPENAI_", "AZURE_", "GEMINI_", "OPENCODE", "QWEN_")):
            env.pop(key, None)
    scratch = WORK / "tmp" / "agent"
    scratch.mkdir(parents=True, exist_ok=True)
    env["TMPDIR"] = str(scratch)
    env["FX_MAX_CONCURRENT_SUBAGENTS"] = "2"
    return env


def role_text(role: str) -> str:
    return (REPO / "fx" / "agents" / role / "prompt.md").read_text(encoding="utf-8").strip()


def fx_command(role: str, profile: Profile, prompt: str, turn_limit: int | None = None, json_events: bool = True) -> list[str]:
    cmd = [str(FX), "--profile", role, "ask", "--no-color", "--provider", PROVIDER, "--model", MODEL_ID]
    if json_events:
        cmd += ["--json", "--stream-events"]
    if turn_limit is not None:
        cmd += ["--config", f"max_agent_steps={turn_limit}"]
    cmd += [prompt]
    return cmd


def parse_fx_jsonl(path: Path) -> dict:
    events = []
    malformed_lines = 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            malformed_lines += 1
            continue
        if isinstance(event, dict):
            events.append(event)
    final_text = ""
    totals = {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0, "reasoning": 0}
    first_generated = None
    first_tool = None
    tool_start = {}
    tool_seconds = 0.0
    assistant_turns = 0
    turn_starts = 0
    tool_errors = 0
    usage_responses = 0
    finish_reasons = []
    result = {}
    for event in events:
        typ = event.get("type")
        if typ == "turn_start":
            turn_starts += 1
        elif typ == "tool_start":
            if first_tool is None:
                first_tool = event.get("_elapsed")
            tool_start[event.get("call_id", "")] = float(event.get("_elapsed") or 0.0)
        elif typ == "tool_end":
            start = tool_start.pop(event.get("call_id", ""), None)
            if start is not None:
                tool_seconds += max(0.0, float(event.get("_elapsed") or 0.0) - start)
            if event.get("status") not in (None, "completed"):
                tool_errors += 1
        elif typ == "result":
            result = event
            final_text = event.get("final_output") or event.get("output") or ""
            usage = event.get("usage") or {}
            if usage:
                usage_responses = 1
                totals["input"] += int(usage.get("input_tokens") or 0)
                totals["output"] += int(usage.get("output_tokens") or 0)
                totals["cacheRead"] += int(usage.get("cache_read_tokens") or 0)
                totals["cacheWrite"] += int(usage.get("cache_write_tokens") or 0)
            assistant_turns = int(event.get("steps") or 0)
            finish_reasons.append(event.get("error") or "completed")
    return {"events": len(events), "final_text": final_text, "usage": totals, "usage_responses": usage_responses,
            "assistant_turns": assistant_turns, "turn_starts": turn_starts, "first_generated_elapsed": first_generated,
            "first_tool_elapsed": first_tool, "tool_seconds": round(tool_seconds, 3), "retries": 0, "compactions": 0,
            "tool_errors": tool_errors, "finish_reasons": finish_reasons, "malformed_events": malformed_lines,
            "steps": assistant_turns, "exit_code": result.get("exit_code"), "session_id": result.get("session_id"),
            "error": result.get("error")}


def stop_process_group(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        proc.wait(5)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()


def run_fx(role: str, worker: int, profile: Profile, cwd: Path, prompt: str, outdir: Path, timeout_s: int = 480, turn_limit: int = 20) -> dict:
    if CANCEL.is_set():
        raise Cancelled
    outdir.mkdir(parents=True, exist_ok=True)
    cmd = fx_command(role, profile, prompt, turn_limit=turn_limit)
    write_json(outdir / "command.json", {"cmd": cmd, "cwd": str(cwd), "role": role, "worker": worker})
    stdout_path = outdir / "fx.jsonl"
    stderr_path = outdir / "fx.stderr"
    start = time.monotonic()
    timed_out = turn_exceeded = False
    with stdout_path.open("w", encoding="utf-8") as stdout, stderr_path.open("w", encoding="utf-8") as stderr:
        env = clean_env()
        env["FX_HOME"] = str(ROOT / "fx-agents" / f"w{worker}")
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=stderr, text=True, bufsize=1, start_new_session=True)
        assert proc.stdout is not None
        def drain():
            for line in proc.stdout:
                try:
                    event = json.loads(line) if line.strip().startswith("{") else {}
                except json.JSONDecodeError:
                    event = {"type": "malformed_stdout", "raw": line.rstrip("\n")}
                elapsed = time.monotonic() - start
                if isinstance(event, dict) and event:
                    event["_elapsed"] = round(elapsed, 3)
                    line = json.dumps(event, ensure_ascii=False) + "\n"
                stdout.write(line)
                stdout.flush()
        reader = threading.Thread(target=drain, daemon=True)
        reader.start()
        try:
            while proc.poll() is None and not CANCEL.is_set():
                if time.monotonic() - start > timeout_s:
                    timed_out = True
                    break
                parsed = parse_fx_jsonl(stdout_path)
                if max(parsed["assistant_turns"], parsed["turn_starts"]) > turn_limit:
                    turn_exceeded = True
                    break
                CANCEL.wait(0.5)
        finally:
            stop_process_group(proc)
            reader.join(5)
    if CANCEL.is_set():
        raise Cancelled
    elapsed = time.monotonic() - start
    parsed = parse_fx_jsonl(stdout_path)
    if parsed["assistant_turns"] > turn_limit:
        turn_exceeded = True
    parsed.update({"returncode": proc.returncode, "elapsed": elapsed, "timed_out": timed_out, "turn_exceeded": turn_exceeded})
    write_json(outdir / "fx-result.json", parsed)
    return parsed


def register_task_plugin() -> None:
    purelib = subprocess.run([str(TASK_PY), "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"],
                             check=True, text=True, stdout=subprocess.PIPE).stdout.strip()
    metadata = Path(purelib) / "pytest_parallel-0.0.0.dist-info"
    metadata.mkdir(exist_ok=True)
    (metadata / "METADATA").write_text("Metadata-Version: 2.1\nName: pytest-parallel\nVersion: 0.0.0\n", encoding="utf-8")
    (metadata / "entry_points.txt").write_text("[pytest11]\nparallel = pytest_parallel.plugin\n", encoding="utf-8")


def prepare_fixture() -> None:
    if BASE_FIXTURE.exists():
        return
    BASE_FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    archive = subprocess.run(["git", "-C", str(SOURCE_REPO), "archive", SOURCE_REV], check=True, stdout=subprocess.PIPE).stdout
    import tarfile, io
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
        tar.extractall(BASE_FIXTURE, filter="data")


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise RuntimeError(f"injection target absent in {path}: {old[:80]}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def inject_defect(task_id: str, cwd: Path) -> None:
    scheduling = cwd / "src" / "pytest_parallel" / "scheduling.py"
    if task_id == "m1-weight-zero":
        replace_once(scheduling, "weight <= 0.0", "weight < 0.0")
    elif task_id == "m2-lpt-order":
        replace_once(scheduling, "key=lambda unit: (-unit.weight, unit.ordinal)", "key=lambda unit: (unit.weight, unit.ordinal)")
    elif task_id == "m3-group-merge":
        replace_once(scheduling, "union(first_for_group[name], idx)", "first_for_group[name] = idx")
    elif task_id == "m4-group-whitespace":
        replace_once(scheduling, "not raw.strip()", "not raw")


def tasks_manifest() -> list[dict]:
    check = f'PYTHONPATH="$PWD/src" {TASK_PY} -m pytest -p no:parallel'
    common = ("This is a frozen snapshot of the pytest-parallel repository. Do not commit. Use exact repository evidence. "
              f"For Python checks use `{check} ...` from the repository root.")
    return [
      {"id":"s1-entry-scheduling","role":"scout","prompt":common+" Trace how `pytest -j 2` goes from CLI option registration through planning to worker assignment. Name exact files, symbols, and the most relevant regression tests. End with a concise FINAL ANSWER section.", "required":["src/pytest_parallel/plugin.py","pytest_addoption","pytest_runtestloop","src/pytest_parallel/coordinator.py","Coordinator","assign_units","tests/test_campaign.py"]},
      {"id":"s2-lpt-groups","role":"scout","prompt":common+" Locate the implementation and tests for count-balanced LPT scheduling and transitive file-group merging. Explain ordering and tie-breaking precisely, with exact files/symbols. End with a concise FINAL ANSWER section.", "required":["src/pytest_parallel/scheduling.py","merge_units","assign_units","weight","ordinal","tests/test_partition.py"]},
      {"id":"s3-network","role":"scout","prompt":common+" Explain how network isolation is restricted to parallel workers, how loopback and local exceptions work, and which tests prove it. Use exact files/symbols. End with a concise FINAL ANSWER section.", "required":["src/pytest_parallel/network.py","network_blocked","enable_network","loopback","tests/test_integration.py"]},
      {"id":"s4-worker-reconcile","role":"scout","prompt":common+" Identify how malformed or truncated worker JSONL and premature worker exits are reconciled so they cannot produce false-green test runs. Cite exact implementation and regression tests. End with a concise FINAL ANSWER section.", "required":["src/pytest_parallel/coordinator.py","_reconcile_worker","protocol_errors","tests/test_p0_correctness.py"]},
      {"id":"m1-weight-zero","role":"mechanic","defect":True,"prompt":common+" Fix this input-validation defect and add a regression test in the appropriate existing test file: `pytest_parallel_file_weight` returning zero must be rejected with `pytest.UsageError`, just like negative, NaN, and infinite values. Currently zero is incorrectly accepted. Run a focused test and report proof."},
      {"id":"m2-lpt-order","role":"mechanic","defect":True,"prompt":common+" Fix deterministic scheduling and add a regression test in the appropriate existing test file: count-balanced assignment must use LPT, sorting unpinned units by descending weight with collection ordinal as the tie-breaker, then restore ordinal order inside each worker. Currently ascending weight is used. Run a focused test and report proof."},
      {"id":"m3-group-merge","role":"mechanic","defect":True,"prompt":common+" Fix duplicate/group handling and add a regression test in the appropriate existing test file: files sharing a group name must merge into one transitive scheduling unit, including a chain a+b and b+c. Currently group merging is broken. Run a focused test and report proof."},
      {"id":"m4-group-whitespace","role":"mechanic","defect":True,"prompt":common+" Fix this input-validation defect and add a regression test in the appropriate existing test file: whitespace-only group names returned by `pytest_parallel_file_groups` must be rejected with `pytest.UsageError`; valid names are stripped before use. Currently whitespace-only names are accepted. Run a focused test and report proof."},
    ]


def cmd_prepare_tasks(args) -> int:
    register_task_plugin()
    prepare_fixture()
    write_json(ROOT / "tasks" / "manifest.json", {"source": str(SOURCE_REPO), "revision": SOURCE_REV, "planted": True, "tasks": tasks_manifest()})
    print(f"prepared {len(tasks_manifest())} tasks at {BASE_FIXTURE}")
    return 0


def copy_fixture(dest: Path, task_id: str) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(BASE_FIXTURE, dest, symlinks=False)
    if task_id.startswith("m"):
        inject_defect(task_id, dest)
    snapshot(dest)


def grader() -> Grader:
    return Grader(task_python=TASK_PY, mechanic_check=ROOT / "mechanic_check.py", pristine=BASE_FIXTURE, scratch=WORK / "tmp")


def evaluate_task(task: dict, cwd: Path, fx_result: dict, outdir: Path) -> dict:
    if fx_result.get("timed_out") or fx_result.get("turn_exceeded"):
        return {"accepted": False, "error": "timeout or turn limit"}
    if task["role"] == "scout":
        return grader().scout(task["required"], fx_result.get("final_text", ""))
    defective = outdir / "defective"
    if defective.exists():
        shutil.rmtree(defective)
    copy_fixture(defective, task["id"])
    return grader().mechanic(task["id"], cwd, defective, outdir)


def server_log_size() -> int:
    log = RUN / "server.log"
    return log.stat().st_size if log.exists() else 0


def save_server_log(outdir: Path, offset: int) -> None:
    with (RUN / "server.log").open("rb") as stream:
        stream.seek(offset)
        (outdir / "server.log").write_bytes(stream.read())


def monitor_system(stop: threading.Event, path: Path, interval: float = 5.0) -> None:
    with path.open("w", encoding="utf-8") as stream:
        while not stop.is_set():
            record = {"time": time.time()}
            for name, cmd in {
                "vm_stat": ["vm_stat"], "swap": ["/usr/sbin/sysctl", "vm.swapusage"],
                "pressure_level": ["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"],
                "load": ["/usr/sbin/sysctl", "-n", "vm.loadavg"], "thermal": ["pmset", "-g", "therm"],
                "battery": ["pmset", "-g", "batt"],
            }.items():
                try:
                    record[name] = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=3).stdout.strip()
                except Exception as exc:
                    record[name] = f"unavailable: {type(exc).__name__}"
            pid = server_pid()
            if pid:
                try:
                    record["server_rss_kb"] = int(subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], text=True, stdout=subprocess.PIPE).stdout.strip())
                    record["server_footprint"] = subprocess.run(["/usr/bin/footprint", str(pid)], text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10).stdout[:600]
                except Exception:
                    pass
            stream.write(json.dumps(record) + "\n")
            stream.flush()
            stop.wait(interval)


def run_condition(concurrency: int, repetition: int, run_id: str, profile: Profile, require_server: bool = True) -> dict:
    prepare_fixture()
    condition_dir = RESULTS / run_id / f"rep{repetition}" / f"c{concurrency}"
    condition_dir.mkdir(parents=True, exist_ok=True)
    tasks = tasks_manifest()
    scouts, mechanics = tasks[:4], tasks[4:]
    order = [task for pair in zip(scouts, mechanics) for task in pair]
    if repetition == 2:
        order.reverse()
    attempts = []
    for task in order:
        key = task["id"]
        cwd = WORKSPACES / run_id / f"rep{repetition}-c{concurrency}" / key
        copy_fixture(cwd, key)
        attempts.append({"task": task, "cwd": cwd, "outdir": condition_dir / "attempts" / key})
    write_json(condition_dir / "attempt-plan.json", [{"task": a["task"], "cwd": str(a["cwd"])} for a in attempts])
    stop_monitor = threading.Event()
    monitor_thread = threading.Thread(target=monitor_system, args=(stop_monitor, condition_dir / "monitor.jsonl"), daemon=True)
    monitor_thread.start()
    start_batch = time.monotonic()
    wall_start = time.time()
    work = queue.Queue()
    for attempt in attempts:
        work.put(attempt)
    results = {}
    results_lock = threading.Lock()
    failures: list[Exception] = []
    def worker(index: int):
        try:
            drain_queue(index)
        except Exception as exc:
            failures.append(exc)
    def drain_queue(index: int):
        while not failures:
            try:
                attempt = work.get_nowait()
            except queue.Empty:
                return
            task = attempt["task"]
            if require_server and not server_pid():
                raise RuntimeError("serving process died; condition is incomplete")
            dispatched = time.monotonic() - first_dispatch
            result = run_fx(task["role"], index, profile, attempt["cwd"], task["prompt"], attempt["outdir"], timeout_s=480, turn_limit=20)
            result["dispatch_offset"] = dispatched
            (attempt["outdir"] / "patch.diff").write_text(patch_text(attempt["cwd"]), encoding="utf-8")
            with results_lock:
                results[task["id"]] = {"task": task, "fx": result, "cwd": str(attempt["cwd"]), "outdir": str(attempt["outdir"])}
            work.task_done()
    threads = [threading.Thread(target=worker, args=(i + 1,), daemon=True) for i in range(concurrency)]
    first_dispatch = time.monotonic()
    try:
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        if failures:
            raise RuntimeError(f"condition is incomplete: {failures[0]}") from failures[0]
        agent_end = time.monotonic()
        evaluations = {}
        for attempt in attempts:
            task = attempt["task"]
            result = results[task["id"]]
            evaluations[task["id"]] = evaluate_task(task, attempt["cwd"], result["fx"], attempt["outdir"] / "evaluation")
        end_batch = time.monotonic()
    finally:
        for thread in threads:
            if thread.ident is not None:
                thread.join(15)
        stop_monitor.set()
        monitor_thread.join(15)
    accepted = sum(1 for value in evaluations.values() if value.get("accepted"))
    elapsed = end_batch - first_dispatch
    summary = {"run_id": run_id, "repetition": repetition, "concurrency": concurrency, "wall_start": wall_start,
               "profile": asdict(profile), "pins": PINS,
               "batch_elapsed_seconds": elapsed, "agent_loop_elapsed_seconds": agent_end - first_dispatch,
               "accepted": accepted, "tasks": len(attempts), "verified_tasks_per_hour": accepted / (elapsed / 3600),
               "attempts": results, "evaluations": evaluations}
    write_json(condition_dir / "results.json", summary)
    return summary


def warm_server(timeout: int = 600) -> dict:
    return chat_request([{"role": "user", "content": "Reply with exactly: ready"}], "warmup", timeout=timeout)


def restart_with_empty_cache(profile_name: str, context: int | None = None) -> int:
    cmd_stop(argparse.Namespace())
    shutil.rmtree(ROOT / "omlx-state" / "cache", ignore_errors=True)
    return cmd_start(argparse.Namespace(profile=profile_name, context=context, wait=600))


def measurement_preflight() -> dict:
    result = {"server_pid": server_pid(), "checks": {}}
    try:
        power = subprocess.run(["pmset", "-g", "batt"], text=True, stdout=subprocess.PIPE, timeout=5).stdout
        result["checks"]["ac_power"] = "AC Power" in power or "AC attached" in power
        result["power"] = power.strip()
        result["adapter"] = subprocess.run(["pmset", "-g", "ac"], text=True, stdout=subprocess.PIPE, timeout=5).stdout.strip()
        percent = battery_percent(power)
        result["checks"]["battery_reserve"] = percent is None or percent >= MIN_BATTERY_PERCENT
    except Exception as exc:
        result["checks"]["ac_power"] = False
        result["power_error"] = str(exc)
    try:
        swap = subprocess.run(["/usr/sbin/sysctl", "vm.swapusage"], text=True, stdout=subprocess.PIPE, timeout=5).stdout
        result["swap"] = swap.strip()
    except Exception as exc:
        result["swap_error"] = str(exc)
    result["loadavg"] = os.getloadavg()
    free_gb = shutil.disk_usage(REPO).free / (1024 ** 3)
    result["free_gb"] = free_gb
    result["checks"]["disk_covers_cache"] = free_gb > SSD_CACHE_GB + MIN_FREE_GB_BEYOND_CACHE
    result["checks"]["server_running"] = server_pid() is not None
    result["ok"] = all(result["checks"].values())
    return result


def cmd_benchmark(args) -> int:
    profile = resolve_profile(args)
    write_fx_agents(profile, workers=4)
    register_task_plugin()
    log_offset = server_log_size()
    status = restart_with_empty_cache(args.profile)
    if status:
        return status
    preflight = measurement_preflight()
    label = f"{args.run_id}-c{args.concurrency}-r{args.repetition}"
    write_json(ROOT / "evidence" / f"preflight-{label}.json", preflight)
    if not preflight["ok"]:
        print(json.dumps(preflight, indent=2), file=sys.stderr)
        return 2
    warm = warm_server()
    write_json(ROOT / "evidence" / f"warm-{label}.json", warm)
    if not warm.get("ok"):
        print(json.dumps(warm, indent=2), file=sys.stderr)
        return 2
    summary = run_condition(args.concurrency, args.repetition, args.run_id, profile)
    save_server_log(RESULTS / args.run_id / f"rep{args.repetition}" / f"c{args.concurrency}", log_offset)
    print(json.dumps({k: summary[k] for k in ("accepted", "tasks", "verified_tasks_per_hour", "batch_elapsed_seconds", "agent_loop_elapsed_seconds")}, indent=2))
    return 0


def read_jobs(path: Path) -> list[tuple[str, Path, str]]:
    jobs = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise UsageError(f"cannot read jobs file {path}: {exc}") from exc
    for number, line in enumerate(lines, 1):
        if not line.strip() or line.startswith("#"):
            continue
        fields = line.split("\t", 2)
        if len(fields) != 3 or fields[0] not in ("scout", "mechanic") or not Path(fields[1]).is_dir():
            raise UsageError(f"{path}:{number}: expected role<TAB>existing directory<TAB>prompt, role scout or mechanic")
        jobs.append((fields[0], Path(fields[1]).resolve(), fields[2]))
    return jobs


def cmd_pool(args) -> int:
    jobs = read_jobs(Path(args.jobs))
    _, profile = serving_profile()
    write_fx_agents(profile, workers=args.concurrency)
    outdir = ROOT / "sessions" / f"pool-{int(time.time())}"
    free = queue.Queue()
    for worker in range(1, args.concurrency + 1):
        free.put(worker)

    def run(numbered: tuple[int, tuple[str, Path, str]]) -> bool:
        number, (role, cwd, prompt) = numbered
        worker = free.get()
        try:
            result = run_fx(role, worker, profile, cwd, prompt, outdir / f"job{number}-{role}", timeout_s=args.timeout)
        finally:
            free.put(worker)
        done = result["returncode"] == 0 and not result["timed_out"] and not result["turn_exceeded"]
        print(f"== job {number} {role} {cwd}: {'finished' if done else 'FAILED'} in {result['elapsed']:.0f}s\n{result['final_text']}", flush=True)
        return done

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        finished = list(pool.map(run, enumerate(jobs, 1)))
    print(f"{sum(finished)}/{len(finished)} finished (unverified); logs in {outdir}")
    return 0 if all(finished) else 1


def cmd_lane(args) -> int:
    _, profile = serving_profile()
    agent_dir = ROOT / "fx-agents" / f"manual-{args.role}"
    write_fx_agent(agent_dir, profile)
    env = clean_env()
    env["FX_HOME"] = str(agent_dir)
    cmd = fx_command(args.role, profile, " ".join(args.prompt), json_events=False)
    status = subprocess.run(cmd, env=env).returncode
    if status < 0:
        die_by(-status)
    return status


def cmd_probe(args) -> int:
    _, profile = serving_profile()
    write_fx_agents(profile, workers=1)
    warm = warm_server()
    if not warm.get("ok"):
        print(json.dumps({"warmup": warm}, indent=2), file=sys.stderr)
        return 2
    outdir = ROOT / "evidence" / f"integration-probe-{int(time.time())}"
    write_json(outdir / "warmup.json", warm)
    prepare_fixture()
    probe = WORK / "tmp" / "fx-probe"
    if probe.exists():
        shutil.rmtree(probe)
    probe.mkdir(parents=True)
    (probe / "one.txt").write_text("alpha fact\n", encoding="utf-8")
    (probe / "two.txt").write_text("beta fact\n", encoding="utf-8")
    scout = run_fx("scout", 1, profile, probe, "Read both text files and state the two facts with exact file paths. FINAL ANSWER concise.", outdir / "scout", timeout_s=240)
    mechdir = probe / "mech"
    shutil.copytree(probe, mechdir, dirs_exist_ok=True)
    mechanic = run_fx("mechanic", 1, profile, mechdir, f"Change one.txt so it contains exactly `alpha integrated`. Then run `{TASK_PY} -c \"from pathlib import Path; assert Path('one.txt').read_text() == 'alpha integrated'\"` and report proof.", outdir / "mechanic", timeout_s=300)
    return 0 if scout["final_text"] and mechanic["returncode"] == 0 else 1


def cmd_models_probe(args) -> int:
    print(json.dumps(url_json("/models", timeout=5), indent=2))
    return 0


def median(values: list[float]) -> float | None:
    return statistics.median(values) if values else None


def summarize_conditions(summaries: list[dict], rows: list[dict]) -> dict:
    by_condition = {}
    for summary in summaries:
        key = summary["concurrency"]
        by_condition.setdefault(key, []).append(summary)
    conditions = {}
    serial_throughputs = [x["verified_tasks_per_hour"] for x in by_condition.get(1, [])]
    serial_mean = sum(serial_throughputs) / len(serial_throughputs) if serial_throughputs else None
    for concurrency, items in sorted(by_condition.items()):
        condition_rows = [row for row in rows if row["concurrency"] == concurrency]
        throughputs = [x["verified_tasks_per_hour"] for x in items]
        mean_throughput = sum(throughputs) / len(throughputs)
        accepted = sum(1 for row in condition_rows if row["accepted"])
        role_counts = {}
        for role in ("scout", "mechanic"):
            role_rows = [row for row in condition_rows if row["role"] == role]
            role_counts[role] = {
                "accepted": sum(1 for row in role_rows if row["accepted"]), "total": len(role_rows),
                "median_seconds": median([row["elapsed"] for row in role_rows]),
                "worst_seconds": max((row["elapsed"] for row in role_rows), default=None),
                "median_success_seconds": median([row["elapsed"] for row in role_rows if row["accepted"]]),
            }
        conditions[str(concurrency)] = {
            "repetitions": len(items), "accepted": accepted, "total": len(condition_rows),
            "mean_verified_tasks_per_hour": mean_throughput,
            "speedup_vs_serial": mean_throughput / serial_mean if serial_mean else None,
            "roles": role_counts,
            "agent_loop_seconds": [x["agent_loop_elapsed_seconds"] for x in items],
            "inference_overlap_seconds": [x["inference_overlap_seconds"] for x in items],
            "memory": [x["memory"] for x in items],
            "serving": [x["serving"] for x in items],
            "timeouts": sum(1 for row in condition_rows if row["timed_out"]),
            "turn_exceeded": sum(1 for row in condition_rows if row["turn_exceeded"]),
            "retries": sum(int(row["retries"] or 0) for row in condition_rows),
            "compactions": sum(int(row["compactions"] or 0) for row in condition_rows),
        }
    return conditions


def pilot_gates(conditions: dict) -> dict:
    gates = {}
    for concurrency, condition in conditions.items():
        c = int(concurrency)
        gates[concurrency] = {
            "at_least_14_of_16_accepted": condition["accepted"] >= 14,
            "at_least_6_of_8_each_role": all(condition["roles"][role]["accepted"] >= 6 for role in ("scout", "mechanic")),
            "median_scout_le_120s": (condition["roles"]["scout"]["median_seconds"] or 999999) <= 120,
            "median_mechanic_le_300s": (condition["roles"]["mechanic"]["median_seconds"] or 999999) <= 300,
            "throughput_target": True if c == 1 else (condition["speedup_vs_serial"] or 0) >= (1.25 if c == 2 else 1.5),
        }
        if "1" in conditions:
            serial = conditions["1"]
            gates[concurrency]["at_most_one_more_failure_than_serial"] = (
                condition["total"] - condition["accepted"] <= serial["total"] - serial["accepted"] + 1)
        if c == 4 and "2" in conditions and conditions["2"]["mean_verified_tasks_per_hour"]:
            gates[concurrency]["at_least_1_15x_c2"] = condition["mean_verified_tasks_per_hour"] / conditions["2"]["mean_verified_tasks_per_hour"] >= 1.15
    return gates


def cmd_regrade(args) -> int:
    paths = sorted((RESULTS / args.run_id).glob("rep*/c*/results.json"))
    if not paths:
        raise UsageError(f"no results for run id {args.run_id!r} under {RESULTS}")
    for path in paths:
        summary = read_json(path)
        for task_id, attempt in sorted(summary["attempts"].items()):
            outdir = path.parent / "attempts" / task_id
            cwd = WORK / "regrade" / args.run_id / path.parent.parent.name / path.parent.name / task_id
            copy_fixture(cwd, task_id)
            patch = outdir / "patch.diff"
            if patch.read_text(encoding="utf-8"):
                try:
                    git(cwd, "apply", str(patch.resolve()))
                except subprocess.CalledProcessError as exc:
                    raise RuntimeError(f"{patch} does not apply to the {task_id} fixture") from exc
            summary["evaluations"][task_id] = evaluate_task(attempt["task"], cwd, attempt["fx"], outdir / "evaluation")
        summary["accepted"] = sum(1 for value in summary["evaluations"].values() if value.get("accepted"))
        summary["verified_tasks_per_hour"] = summary["accepted"] / (summary["batch_elapsed_seconds"] / 3600)
        write_json(path, summary)
        print(f"{path.relative_to(RESULTS)}: {summary['accepted']}/{summary['tasks']} accepted")
    return 0


def cmd_analyze(args) -> int:
    rows = []
    summaries = []
    for path in sorted(RESULTS.glob("*/rep*/c*/results.json")):
        summary = read_json(path)
        summaries.append(summary)
        intervals = [i for task_id, a in summary["attempts"].items()
                     for i in inference_intervals(path.parent / "attempts" / task_id / "fx.jsonl", a["fx"]["dispatch_offset"])]
        summary["inference_overlap_seconds"] = overlap_seconds(intervals)
        summary["memory"] = memory_summary(path.parent / "monitor.jsonl")
        summary["serving"] = request_rates(path.parent / "server.log", summary["wall_start"], summary["agent_loop_elapsed_seconds"])
        for task_id, attempt in sorted(summary["attempts"].items()):
            fx = attempt["fx"]
            evaluation = summary["evaluations"].get(task_id, {})
            rows.append({
                "run_id": summary["run_id"], "repetition": summary["repetition"], "concurrency": summary["concurrency"],
                "task": task_id, "role": attempt["task"]["role"], "accepted": evaluation.get("accepted", False),
                "queue_wait": fx.get("dispatch_offset"), "first_generated": fx.get("first_generated_elapsed"),
                "first_tool": fx.get("first_tool_elapsed"), "tool_seconds": fx.get("tool_seconds"),
                "reasoning_tokens": fx.get("usage", {}).get("reasoning"),
                "elapsed": fx.get("elapsed"), "timed_out": fx.get("timed_out"), "turn_exceeded": fx.get("turn_exceeded"),
                "assistant_turns": fx.get("assistant_turns"), "input_tokens": fx.get("usage", {}).get("input"),
                "output_tokens": fx.get("usage", {}).get("output"), "cache_read_tokens": fx.get("usage", {}).get("cacheRead"),
                "retries": fx.get("retries"), "compactions": fx.get("compactions"), "returncode": fx.get("returncode"),
                "verified_tasks_per_hour": summary["verified_tasks_per_hour"], "batch_elapsed_seconds": summary["batch_elapsed_seconds"],
            })
    runs = {}
    for run_id in sorted({summary["run_id"] for summary in summaries}):
        conditions = summarize_conditions([x for x in summaries if x["run_id"] == run_id],
                                          [row for row in rows if row["run_id"] == run_id])
        runs[run_id] = {"conditions": conditions, "pilot_gates": pilot_gates(conditions)}
    outdir = ROOT / "analysis"
    outdir.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0]) if rows else []
    import csv
    with (outdir / "results.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    result = {"runs": runs}
    write_json(outdir / "summary.json", result)
    print(json.dumps(result, indent=2))
    return 0


def longctx_inputs(lanes: int = 4) -> list[str]:
    corpus = "".join(f"\n\n### {path.relative_to(CORPUS)}\n" + path.read_text(encoding="utf-8")
                     for path in sorted(CORPUS.glob("*.py")))
    if len(corpus) < lanes * LONGCTX_CHARS:
        raise RuntimeError(f"corpus too small for {lanes} distinct lanes: {len(corpus)} characters")
    return [corpus[i * LONGCTX_CHARS:(i + 1) * LONGCTX_CHARS] for i in range(lanes)]


def chat_request(messages: list[dict], label: str, timeout: int = 600) -> dict:
    body = {"model": MODEL_ID, "messages": messages, "max_tokens": 1024, "temperature": 1.0, "top_p": 0.95, "top_k": 20,
            "chat_template_kwargs": {"enable_thinking": False}}
    start = time.monotonic()
    try:
        response = url_json("/chat/completions", timeout=timeout, method="POST", body=body)
        choice = (response.get("choices") or [{}])[0]
        return {"label": label, "ok": True, "elapsed": time.monotonic() - start, "usage": response.get("usage"),
                "finish_reason": choice.get("finish_reason"), "text": (choice.get("message") or {}).get("content") or ""}
    except Exception as exc:
        return {"label": label, "ok": False, "elapsed": time.monotonic() - start, "error": f"{type(exc).__name__}: {exc}"}


def longctx_lane(context: str, index: int) -> list[dict]:
    if CANCEL.is_set():
        raise Cancelled
    messages = [{"role": "system", "content": "You are a precise coding assistant."},
                {"role": "user", "content": "Read this source. Name its three most central functions or classes in at most 100 words.\n" + context}]
    first = chat_request(messages, f"lane{index + 1}-fresh")
    if not first["ok"] or CANCEL.is_set():
        return [first]
    messages += [{"role": "assistant", "content": first["text"]},
                 {"role": "user", "content": "For the first symbol you named, describe one failure it handles, in at most 80 words."}]
    return [first, chat_request(messages, f"lane{index + 1}-followup")]


SPEED_SIZES = {"8k": 28_000, "28k": 96_000}


def speed_corpus() -> str:
    return "".join(f"\n\n### {path.relative_to(BASE_FIXTURE)}\n" + path.read_text(encoding="utf-8")
                   for path in sorted(BASE_FIXTURE.rglob("*.py")))


def stream_chat(messages: list[dict], max_tokens: int) -> dict:
    body = {"model": MODEL_ID, "messages": messages, "max_tokens": max_tokens, "temperature": 1.0, "top_p": 0.95, "top_k": 20,
            "stream": True, "stream_options": {"include_usage": True}, "chat_template_kwargs": {"enable_thinking": False}}
    request = urllib.request.Request(BASE_URL + "/chat/completions", data=json.dumps(body).encode(), method="POST",
                                     headers={"content-type": "application/json"})
    start = time.monotonic()
    first = None
    text, usage = [], {}
    with urllib.request.urlopen(request, timeout=900) as response:
        for raw in response:
            line = raw.decode().strip()
            if not line.startswith("data: ") or line == "data: [DONE]":
                continue
            chunk = json.loads(line[6:])
            usage = chunk.get("usage") or usage
            for choice in chunk.get("choices") or ():
                content = (choice.get("delta") or {}).get("content")
                if content:
                    first = first if first is not None else time.monotonic()
                    text.append(content)
    end = time.monotonic()
    if first is None or not usage:
        raise RuntimeError(f"stream returned no content or usage: {usage}")
    generated = usage["completion_tokens"]
    return {"prompt_tokens": usage["prompt_tokens"], "generated_tokens": generated, "ttft_seconds": first - start,
            "prefill_tok_s": usage["prompt_tokens"] / (first - start),
            "decode_tok_s": (generated - 1) / (end - first) if end > first else None, "text": "".join(text)}


def speed_lane(context: str, request: str) -> list[dict]:
    messages = [{"role": "user", "content": f"Request {request}. Read this source, then explain in about 300 words how its main parts fit together.\n" + context}]
    fresh = stream_chat(messages, 320)
    messages += [{"role": "assistant", "content": fresh.pop("text")},
                 {"role": "user", "content": "Now propose five concrete improvements to that code, about 200 words."}]
    followup = stream_chat(messages, 256)
    followup.pop("text")
    size = request.split("/")[0]
    return [dict(fresh, request=f"{size}-fresh"), dict(followup, request=f"{size}-cached-followup")]


def cmd_speed(args) -> int:
    log_offset = server_log_size()
    status = restart_with_empty_cache(args.profile)
    if status:
        return status
    warm_server()
    corpus = speed_corpus()
    outdir = RESULTS / f"speed-{args.profile}-{int(time.time())}"
    outdir.mkdir(parents=True, exist_ok=True)
    rows = []
    for lanes in (1, 2):
        for size, chars in SPEED_SIZES.items():
            contexts = [corpus[i * chars:(i + 1) * chars] for i in range(lanes)]
            requests = [f"{size}/{lanes}-lanes/{i + 1}" for i in range(lanes)]
            with concurrent.futures.ThreadPoolExecutor(max_workers=lanes) as pool:
                for lane, results in enumerate(pool.map(speed_lane, contexts, requests)):
                    rows += [dict(result, lanes=lanes, lane=lane + 1) for result in results]
    save_server_log(outdir, log_offset)
    write_json(outdir / "results.json", {"kind": "serving speed probe", "profile_name": args.profile,
                                         "profile": asdict(PROFILES[args.profile]), "pins": PINS, "rows": rows})
    print(f"profile {args.profile}  ->  {outdir.relative_to(ROOT)}")
    print("lanes request              prompt  ttft_s  prefill_tok/s  decode_tok/s")
    for row in rows:
        print(f"{row['lanes']:>5} {row['request']:<20} {row['prompt_tokens']:>6} {row['ttft_seconds']:>7.2f} "
              f"{row['prefill_tok_s']:>14.0f} {row['decode_tok_s'] or 0:>13.1f}")
    return 0


def cmd_longctx(args) -> int:
    log_offset = server_log_size()
    status = restart_with_empty_cache(args.profile, args.context)
    if status:
        return status
    warm_server()
    contexts = longctx_inputs(4)
    outdir = RESULTS / f"longctx-c{args.concurrency}-{int(time.time())}"
    outdir.mkdir(parents=True, exist_ok=True)
    stop_monitor = threading.Event()
    monitor_thread = threading.Thread(target=monitor_system, args=(stop_monitor, outdir / "monitor.jsonl", 2.0), daemon=True)
    monitor_thread.start()
    start = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        lanes = list(pool.map(longctx_lane, contexts, range(len(contexts))))
    elapsed = time.monotonic() - start
    stop_monitor.set()
    monitor_thread.join(15)
    results = [r for lane in lanes for r in lane]
    ok = all(r["ok"] for r in results)
    save_server_log(outdir, log_offset)
    write_json(outdir / "results.json", {"kind": "serving stress probe", "profile_name": args.profile, "profile": asdict(resolve_profile(args)), "pins": PINS, "context_ceiling": args.context, "concurrency": args.concurrency, "elapsed": elapsed, "ok": ok, "results": results})
    print(json.dumps({"concurrency": args.concurrency, "elapsed": elapsed, "ok": ok, "outdir": str(outdir)}, indent=2))
    return 0 if ok else 1


def cmd_host(args) -> int:
    commands = {"uname": ["uname", "-a"], "sw_vers": ["sw_vers"], "power": ["pmset", "-g", "batt"], "disk": ["df", "-h", "/System/Volumes/Data"], "swap": ["/usr/sbin/sysctl", "vm.swapusage"]}
    data = {}
    for name, cmd in commands.items():
        try:
            data[name] = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=10).stdout
        except Exception as exc:
            data[name] = f"{type(exc).__name__}: {exc}"
    write_json(ROOT / "evidence" / "host.json", data)
    print(json.dumps(data, indent=2))
    return 0


@dataclass(frozen=True)
class Command:
    name: str
    run: Callable[[argparse.Namespace], int]
    help: str
    example: str
    options: tuple[tuple[str, dict], ...] = ()


def option(flag: str, **settings: object) -> tuple[str, dict]:
    return flag, settings


CONCURRENCY = option("--concurrency", type=int, choices=[1, 2, 4], required=True, help="parallel lanes")
PROFILE = option("--profile", choices=sorted(PROFILES), default="baseline", help="serving and lane settings (default: baseline)")


def context_option(default: int | None) -> tuple[str, dict]:
    return option("--context", type=int, default=default, help=f"tokens per request (default: {default or 'from the profile'})")


COMMANDS = (
    Command("setup", cmd_setup, "record the host, prepare tasks and write configs", "lab setup"),
    Command("start", cmd_start, "start the shared oMLX server", "lab start --wait 600",
            (PROFILE, option("--wait", type=int, default=120, help="seconds to wait for readiness (default: 120)"), context_option(None))),
    Command("status", cmd_status, "show the server process and models", "lab status"),
    Command("stop", cmd_stop, "stop the server", "lab stop"),
    Command("models", cmd_models_probe, "list models from the running server", "lab models"),
    Command("host", cmd_host, "record host facts", "lab host"),
    Command("prepare-tasks", cmd_prepare_tasks, "write the task manifest and base snapshot", "lab prepare-tasks"),
    Command("probe", cmd_probe, "check scout and mechanic tool calls end to end", "lab probe"),
    Command("benchmark", cmd_benchmark, "run the eight frozen tasks at one concurrency",
            "lab benchmark --concurrency 2 --repetition 1 --run-id mine --profile low",
            (CONCURRENCY, option("--repetition", type=int, choices=[1, 2], required=True, help="task order"),
             option("--run-id", required=True, help="results directory name; use a new one per profile"), PROFILE)),
    Command("speed", cmd_speed, "restart with an empty cache and measure prefill, cached follow-up and decode speed at one and two lanes",
            "lab speed --profile low", (PROFILE,)),
    Command("longctx", cmd_longctx, "long-context serving stress probe", "lab longctx --concurrency 2",
            (CONCURRENCY, PROFILE, context_option(49152))),
    Command("regrade", cmd_regrade, "regrade a run's recorded patches with the current grader and rewrite its results",
            "lab regrade primary", (option("run_id", help="results directory name"),)),
    Command("analyze", cmd_analyze, "summarize results, one section per run id", "lab analyze"),
    Command("lane", cmd_lane, "run one scout or mechanic in the current directory with the serving profile",
            "lab lane scout Where is X configured? Cite files and lines.",
            (option("role", choices=["scout", "mechanic"], help="scout reads only; mechanic edits the directory"), option("prompt", nargs="+", help="task text"))),
    Command("pool", cmd_pool, "run scout and mechanic jobs; mechanics edit their directory in place", "lab pool jobs.tsv --concurrency 2",
            (option("jobs", help="file of role<TAB>directory<TAB>prompt lines"),
             option("--concurrency", type=int, choices=[1, 2, 4], default=2, help="parallel lanes (default: 2)"),
             option("--timeout", type=int, default=480, help="seconds per job (default: 480)"))),
)


def build_parser() -> argparse.ArgumentParser:
    examples = "\n".join(f"  {command.example}" for command in COMMANDS)
    parser = argparse.ArgumentParser(
        prog="lab", description="Local Qwen4 scout and mechanic lanes", formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"examples:\n{examples}\n\nCtrl-C stops running agents and keeps finished results; a second Ctrl-C forces exit.\n"
               "The server keeps running until `lab stop`. Exit status: 0 success, 1 failure, 2 usage error.")
    sub = parser.add_subparsers(dest="command")
    for command in COMMANDS:
        child = sub.add_parser(command.name, help=command.help, description=command.help,
                               formatter_class=argparse.RawDescriptionHelpFormatter, epilog=f"example:\n  {command.example}")
        for flag, settings in command.options:
            child.add_argument(flag, **settings)
        child.set_defaults(fn=command.run)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        return 0
    if args.command in ("benchmark", "regrade", "probe"):
        parser.error("historical evaluator lacks containment for agents and patches. Use analyze for saved results")
    signal.signal(signal.SIGINT, interrupt)
    signal.signal(signal.SIGTERM, interrupt)
    try:
        return args.fn(args)
    except UsageError as exc:
        parser.error(f"{args.command}: {exc} (see lab {args.command} -h)")
    except KeyboardInterrupt as stop:
        print("lab: interrupted; finished results are kept and the server is left running (lab stop)", file=sys.stderr, flush=True)
        die_by(stop.args[0] if stop.args else signal.SIGINT)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
