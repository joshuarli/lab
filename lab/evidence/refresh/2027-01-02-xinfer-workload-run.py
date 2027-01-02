#!/usr/bin/env python3
"""LABS-17 sustained multi-agent coding workload client.

Drives N concurrent multi-turn coding sessions over an OpenAI-compatible
streaming chat completions endpoint (xinfer serve_glimmer or oMLX 0.8.8).
Each task runs in its own fixture workspace; the model edits and checks files
through read_file / write_file / run tool calls. The client records per-turn
timings and token usage from SSE usage chunks (falling back to streamed delta
counts), executes tool calls inside the workspace, enforces the per-task turn
cap and the wall-clock budget, and writes a per-run JSON log.

usage:
  run.py --base-url http://127.0.0.1:8077 --model Muse-Glimmer-1.5-30B-oQ4e \
    --out OUTDIR [--label xinfer-hot4096] [--server-pid PID] \
    [--toolbin PATH --tool-lib PATH]

The same invocation is used for both engines; only --base-url, --label and the
server-side launch differ.
"""

from __future__ import annotations

import argparse
import datetime
import http.client
import json
import math
import os
import re
import signal
import socket
import statistics
import subprocess
import sys
import threading
import time
import urllib.parse
from enum import StrEnum
from pathlib import Path

DEFAULT_TASKS = Path(__file__).resolve().with_name("2027-01-02-xinfer-workload-tasks.json")
SANDBOX_EXEC = "/usr/bin/sandbox-exec"


class TaskState(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    MAX_TURNS = "max_turns"
    FAILED = "failed"
    CANCELLED = "cancelled"
    NOT_STARTED = "not_started"


class EventKind(StrEnum):
    REQUEST_ERROR = "request_error"
    TOOL_ERROR = "tool_error"
    INVALID_TOOL_ARGUMENTS = "invalid_tool_arguments"
    INVALID_TOOL_NAME = "invalid_tool_name"
    TOO_MANY_TOOL_CALLS = "too_many_tool_calls"
    SYNTHESIZED_TOOL_CALL_ID = "synthesized_tool_call_id"
    MISSING_DONE_MARKER = "missing_done_marker"
    MALFORMED_SSE_CHUNK = "malformed_sse_chunk"
    BUDGET_ABORT = "budget_abort"
    INTERRUPTED = "interrupted"
    REQUEST_ABORTED_BUDGET = "request_aborted_budget"
    REQUEST_ABORTED_INTERRUPT = "request_aborted_interrupt"
    MAX_TURNS_REACHED = "max_turns_reached"
    SESSION_EXCEPTION = "session_exception"


def iso_utc(epoch: float | None = None) -> str:
    value = datetime.datetime.now(datetime.timezone.utc) if epoch is None else datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc)
    return value.isoformat(timespec="milliseconds").replace("+00:00", "Z")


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


def load_tasks(path: Path) -> dict:
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    if spec.get("schema") != 1:
        raise SystemExit(f"unsupported tasks schema in {path}")
    for key in ("system", "tools", "sampling", "limits", "tasks"):
        if key not in spec:
            raise SystemExit(f"missing {key} in {path}")
    if not spec["tasks"]:
        raise SystemExit("no tasks")
    seen = set()
    for task in spec["tasks"]:
        tid = task.get("id", "")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", tid) or tid in seen:
            raise SystemExit(f"bad or duplicate task id {tid!r}")
        seen.add(tid)
        if not isinstance(task.get("prompt"), str) or not task["prompt"].strip():
            raise SystemExit(f"task {tid} has no prompt")
        for rel in (task.get("initial_files") or {}):
            check_relative(rel)
    return spec


def check_relative(rel: str) -> None:
    if not isinstance(rel, str) or not rel or rel.startswith("/") or "\x00" in rel:
        raise SystemExit(f"bad relative path {rel!r}")
    parts = Path(rel).parts
    if any(part == ".." for part in parts):
        raise SystemExit(f"path escapes workspace: {rel!r}")


def prepare_workspaces(out: Path, tasks: list[dict]) -> Path:
    root = out / "workspaces"
    if root.exists() and any(root.iterdir()):
        raise SystemExit(f"refusing existing non-empty {root}")
    root.mkdir(parents=True, exist_ok=True)
    for task in tasks:
        ws = root / task["id"]
        ws.mkdir(parents=True, exist_ok=True)
        for rel, content in (task.get("initial_files") or {}).items():
            target = ws / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, bytes):
                target.write_bytes(content)
            else:
                target.write_text(content, encoding="utf-8")
    return root


class ToolError(Exception):
    pass


def workspace_path(ws: Path, raw: object) -> Path:
    if not isinstance(raw, str) or not raw or "\x00" in raw:
        raise ToolError("path must be a non-empty string")
    if raw.startswith("/"):
        candidate = Path(raw)
    else:
        candidate = ws / raw
    base = ws.resolve()
    try:
        resolved = candidate.resolve(strict=False)
        resolved.relative_to(base)
    except (OSError, ValueError):
        raise ToolError(f"path escapes workspace: {raw}") from None
    return resolved


def clip_text(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    head = max(0, limit - 64)
    return text[:head] + f"\n...[truncated {len(text) - head} chars]"


class ToolRuntime:
    """Workspace tools plus an optional sandbox profile for run()."""

    def __init__(self, toolbin: Path | None, tool_lib: Path | None, output_chars: int,
                 run_timeout_ms: int, max_write_bytes: int) -> None:
        self.toolbin = toolbin.resolve() if toolbin else None
        self.tool_lib = tool_lib.resolve() if tool_lib else None
        self.output_chars = output_chars
        self.run_timeout_ms = run_timeout_ms
        self.max_write_bytes = max_write_bytes
        self.sandbox = Path(SANDBOX_EXEC).is_file()
        self.home_real = os.path.expanduser("~")
        self.path_bin: Path | None = None

    def make_wrappers(self, directory: Path) -> None:
        """Wrappers so a shell command finds xsht/xsh with DYLD_LIBRARY_PATH set
        (macOS shells strip DYLD_* from the environment before exec)."""
        if self.toolbin is None:
            return
        directory.mkdir(parents=True, exist_ok=True)
        for name in ("xsht", "xsh"):
            source = self.toolbin / name
            if not source.is_file():
                continue
            lines = ["#!/bin/sh"]
            if self.tool_lib:
                lines.append(f'DYLD_LIBRARY_PATH="{self.tool_lib}" exec "{source}" "$@"')
            else:
                lines.append(f'exec "{source}" "$@"')
            wrapper = directory / name
            wrapper.write_text("\n".join(lines) + "\n", encoding="utf-8")
            wrapper.chmod(0o755)
        self.path_bin = directory.resolve()

    def read_file(self, ws: Path, args: dict) -> tuple[bool, str]:
        try:
            path = workspace_path(ws, args.get("path"))
            if not path.is_file():
                return False, f"error: not a file: {args.get('path')}"
            text = path.read_text(encoding="utf-8", errors="replace")
            try:
                start = int(args.get("start_line", 1) or 1)
                count = int(args.get("line_count", 200) or 200)
            except (TypeError, ValueError):
                raise ToolError("start_line and line_count must be integers") from None
            start = max(1, start)
            count = max(1, min(count, 400))
            lines = text.splitlines()
            selected = lines[start - 1:start - 1 + count]
            out = "\n".join(f"{start + i}\t{line}" for i, line in enumerate(selected))
            if len(selected) < len(lines[start - 1:]):
                out += f"\n... ({len(lines)} lines total)"
            return True, clip_text(out, self.output_chars)
        except (ToolError, OSError) as error:
            return False, f"error: {error}"

    def write_file(self, ws: Path, args: dict) -> tuple[bool, str]:
        try:
            path = workspace_path(ws, args.get("path"))
            content = args.get("content")
            if not isinstance(content, str):
                return False, "error: content must be a string"
            data = content.encode("utf-8")
            if len(data) > self.max_write_bytes:
                return False, f"error: content is {len(data)} bytes, limit {self.max_write_bytes}"
            if path.exists() and not path.is_file():
                return False, f"error: target is not a regular file: {args.get('path')}"
            path.parent.mkdir(parents=True, exist_ok=True)
            # Re-check the parent after mkdir in case a symlink appeared.
            workspace_path(ws, args.get("path"))
            path.write_bytes(data)
            return True, f"wrote {args.get('path')} ({len(data)} bytes)"
        except (ToolError, OSError) as error:
            return False, f"error: {error}"

    def _profile(self, ws: Path) -> str:
        ws_s = str(ws.resolve())
        allow = [f'(subpath "{ws_s}")']
        if self.path_bin:
            allow.append(f'(subpath "{self.path_bin}")')
        if self.toolbin:
            allow.append(f'(subpath "{self.toolbin}")')
        if self.tool_lib:
            allow.append(f'(subpath "{self.tool_lib}")')
        return "\n".join([
            "(version 1)",
            "(allow default)",
            "(deny network*)",
            "(deny file-write*)",
            f'(allow file-write* (subpath "{ws_s}") (literal "/dev/null"))',
            f'(deny file-read-data (subpath "{self.home_real}"))',
            "(allow file-read-data " + " ".join(allow) + ")",
        ])

    def run(self, ws: Path, args: dict) -> tuple[bool, str]:
        if not self.sandbox:
            return False, "error: run tool disabled: /usr/bin/sandbox-exec is unavailable"
        command = args.get("command")
        if not isinstance(command, str) or not command.strip():
            return False, "error: command must be a non-empty string"
        timeout_ms = args.get("timeout_ms", self.run_timeout_ms)
        try:
            timeout_ms = int(timeout_ms or self.run_timeout_ms)
        except (TypeError, ValueError):
            return False, "error: timeout_ms must be an integer"
        timeout_ms = max(100, min(timeout_ms, 30000))
        if self.path_bin:
            path_env = f"{self.path_bin}:{self.toolbin}:/usr/bin:/bin:/usr/sbin:/sbin"
        elif self.toolbin:
            path_env = f"{self.toolbin}:/usr/bin:/bin:/usr/sbin:/sbin"
        else:
            path_env = "/usr/bin:/bin:/usr/sbin:/sbin"
        env_args = ["PATH=" + path_env, "HOME=" + str(ws), "TMPDIR=" + str(ws),
                    "LANG=C", "XSH_PREPARED_CACHE=off"]
        if self.tool_lib:
            env_args.append("DYLD_LIBRARY_PATH=" + str(self.tool_lib))
        cmd = [SANDBOX_EXEC, "-p", self._profile(ws), "/usr/bin/env", "-i", *env_args,
               "/bin/sh", "-c", command]
        try:
            proc = subprocess.run(cmd, cwd=str(ws), text=True, errors="replace",
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  timeout=timeout_ms / 1000.0)
        except subprocess.TimeoutExpired as exc:
            out = (exc.stdout or "") if isinstance(exc.stdout, str) else (exc.stdout or b"").decode("utf-8", "replace")
            err = (exc.stderr or "") if isinstance(exc.stderr, str) else (exc.stderr or b"").decode("utf-8", "replace")
            combined = _combine(out, err)
            return False, json.dumps({"state": "timeout", "exit_code": None, "time_limit_ms": timeout_ms,
                                      "output_delta": clip_text(combined, self.output_chars)})
        except OSError as error:
            return False, f"error: could not start command: {error}"
        combined = _combine(proc.stdout or "", proc.stderr or "")
        payload = {"state": "completed", "exit_code": proc.returncode,
                   "output_delta": clip_text(combined, self.output_chars)}
        return True, json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

    def execute(self, ws: Path, name: str, args: dict) -> tuple[bool, str]:
        if name == "read_file":
            return self.read_file(ws, args)
        if name == "write_file":
            return self.write_file(ws, args)
        if name == "run":
            return self.run(ws, args)
        return False, f"error: unknown tool {name!r}"


def _combine(stdout: str, stderr: str) -> str:
    if stdout and stderr:
        return stdout + ("\n" if not stdout.endswith("\n") else "") + "[stderr]\n" + stderr
    return stdout or stderr


def stream_chat(base_url: str, body: dict, timeout_s: float, deadline_mono: float,
                cancel_event: threading.Event | None = None) -> dict:
    """One streaming chat completion; returns the parsed assistant turn and timings."""
    parsed = urllib.parse.urlsplit(base_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    path = parsed.path.rstrip("/") + "/v1/chat/completions"
    data = json.dumps(body, separators=(",", ":")).encode("utf-8")
    started = time.monotonic()
    result = {
        "ok": False, "http_status": None, "error": None, "aborted_budget": False,
        "aborted_interrupt": False,
        "content": "", "reasoning": "", "tool_calls": [], "finish_reason": None,
        "usage": None, "deltas": {"content": 0, "reasoning": 0, "tool_calls": 0},
        "chunks": 0, "malformed_chunks": 0, "saw_done": False,
        "started_mono": started, "first_delta_mono": None, "last_delta_mono": None,
        "ended_mono": None, "prompt_tokens": None, "completion_tokens": 0,
        "tokens_source": None,
    }
    first_delta = None
    last_delta = None

    def note_delta(now: float) -> None:
        nonlocal first_delta, last_delta
        if first_delta is None:
            first_delta = now
        last_delta = now

    conn = None
    try:
        if cancel_event is not None and cancel_event.is_set():
            result["aborted_interrupt"] = True
            result["ended_mono"] = time.monotonic()
            return _finish_stream(result, first_delta, last_delta, started)
        remaining = deadline_mono - time.monotonic()
        if remaining <= 0:
            result["aborted_budget"] = True
            result["ended_mono"] = time.monotonic()
            return _finish_stream(result, first_delta, last_delta, started)
        conn_timeout = min(timeout_s, max(0.5, remaining))
        conn = (http.client.HTTPSConnection(host, port, timeout=conn_timeout)
                if parsed.scheme == "https" else http.client.HTTPConnection(host, port, timeout=conn_timeout))
        conn.connect()
        conn.request("POST", path, body=data, headers={
            "Content-Type": "application/json", "Accept": "text/event-stream",
            "Connection": "close"})
        resp = conn.getresponse()
        result["http_status"] = resp.status
        if resp.status != 200:
            raw = resp.read(65536).decode("utf-8", "replace")
            result["error"] = f"HTTP {resp.status}: {raw[:500]}"
            return _finish_stream(result, first_delta, last_delta, started)
        sock = conn.sock
        tool_acc: dict[int, dict] = {}
        last_activity = time.monotonic()
        while True:
            if cancel_event is not None and cancel_event.is_set():
                result["aborted_interrupt"] = True
                break
            remaining = deadline_mono - time.monotonic()
            if remaining <= 0:
                result["aborted_budget"] = True
                break
            if sock is not None:
                try:
                    sock.settimeout(min(0.5, timeout_s, max(0.05, remaining)))
                except OSError:
                    pass
            try:
                raw = resp.readline()
            except (socket.timeout, TimeoutError):
                now = time.monotonic()
                if cancel_event is not None and cancel_event.is_set():
                    result["aborted_interrupt"] = True
                    break
                if now >= deadline_mono:
                    result["aborted_budget"] = True
                    break
                if now - last_activity > timeout_s:
                    result["error"] = "socket timeout: read timed out"
                    break
                continue
            if not raw:
                break
            last_activity = time.monotonic()
            now = last_activity
            line = raw.decode("utf-8", "replace").strip()
            if not line or not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                result["saw_done"] = True
                break
            try:
                chunk = json.loads(payload)
            except json.JSONDecodeError:
                result["malformed_chunks"] += 1
                continue
            if not isinstance(chunk, dict):
                result["malformed_chunks"] += 1
                continue
            result["chunks"] += 1
            if isinstance(chunk.get("usage"), dict):
                result["usage"] = chunk["usage"]
            for choice in chunk.get("choices") or []:
                if not isinstance(choice, dict):
                    continue
                if choice.get("finish_reason") is not None:
                    result["finish_reason"] = choice["finish_reason"]
                delta = choice.get("delta")
                if not isinstance(delta, dict):
                    continue
                content = delta.get("content")
                if isinstance(content, str) and content:
                    result["content"] += content
                    result["deltas"]["content"] += 1
                    note_delta(now)
                reasoning = delta.get("reasoning_content")
                if not (isinstance(reasoning, str) and reasoning):
                    fallback = delta.get("reasoning")
                    reasoning = fallback if isinstance(fallback, str) else ""
                if reasoning:
                    result["reasoning"] += reasoning
                    result["deltas"]["reasoning"] += 1
                    note_delta(now)
                for tc in delta.get("tool_calls") or []:
                    if not isinstance(tc, dict):
                        continue
                    idx = tc.get("index")
                    if not isinstance(idx, int):
                        idx = len(tool_acc)
                    acc = tool_acc.setdefault(idx, {"id": "", "type": "function",
                                                    "function": {"name": "", "arguments": ""}})
                    if isinstance(tc.get("id"), str) and tc["id"]:
                        acc["id"] = tc["id"]
                    if isinstance(tc.get("type"), str) and tc["type"]:
                        acc["type"] = tc["type"]
                    fn = tc.get("function") if isinstance(tc.get("function"), dict) else {}
                    name = fn.get("name") if isinstance(fn.get("name"), str) else tc.get("name")
                    if isinstance(name, str) and name:
                        acc["function"]["name"] += name
                    arguments = fn.get("arguments") if "arguments" in fn else tc.get("arguments")
                    if isinstance(arguments, str):
                        acc["function"]["arguments"] += arguments
                    elif arguments is not None:
                        acc["function"]["arguments"] += json.dumps(arguments, separators=(",", ":"))
                    result["deltas"]["tool_calls"] += 1
                    note_delta(now)
        result["tool_calls"] = [tool_acc[k] for k in sorted(tool_acc)]
    except socket.timeout as error:
        if time.monotonic() >= deadline_mono - 0.05:
            result["aborted_budget"] = True
        else:
            result["error"] = f"socket timeout: {error}"
    except (OSError, http.client.HTTPException) as error:
        if time.monotonic() >= deadline_mono - 0.05 and deadline_mono < float("inf"):
            result["aborted_budget"] = True
        else:
            result["error"] = f"{type(error).__name__}: {error}"
    finally:
        if conn is not None:
            try:
                conn.close()
            except OSError:
                pass
        result["ended_mono"] = time.monotonic()
    return _finish_stream(result, first_delta, last_delta, started)


def _finish_stream(result: dict, first_delta: float | None, last_delta: float | None,
                   started: float) -> dict:
    ended = result["ended_mono"] if result["ended_mono"] is not None else time.monotonic()
    result["first_delta_mono"] = first_delta
    result["last_delta_mono"] = last_delta
    result["ttft_ms"] = round((first_delta - started) * 1000.0, 1) if first_delta else None
    result["total_ms"] = round((ended - started) * 1000.0, 1)
    result["decode_ms"] = (round((last_delta - first_delta) * 1000.0, 1)
                           if first_delta is not None and last_delta is not None else None)
    usage = result.get("usage")
    if isinstance(usage, dict) and isinstance(usage.get("completion_tokens"), int):
        result["completion_tokens"] = usage["completion_tokens"]
        result["tokens_source"] = "usage"
        if isinstance(usage.get("prompt_tokens"), int):
            result["prompt_tokens"] = usage["prompt_tokens"]
    else:
        result["completion_tokens"] = sum(result["deltas"].values())
        result["tokens_source"] = "deltas"
        if isinstance(usage, dict) and isinstance(usage.get("prompt_tokens"), int):
            result["prompt_tokens"] = usage["prompt_tokens"]
    result["ok"] = (result["error"] is None and not result["aborted_budget"]
                    and not result["aborted_interrupt"] and result["http_status"] == 200)
    return result


class RssSampler(threading.Thread):
    def __init__(self, pid: int, interval: float = 0.5) -> None:
        super().__init__(daemon=True)
        self.pid = pid
        self.interval = interval
        self.stop = threading.Event()
        self.peak_kb = 0
        self.samples = 0
        self.kind = "footprint"

    def _sample(self) -> None:
        pid = str(self.pid)
        out = ""
        try:
            proc = subprocess.run(["footprint", "-p", pid], capture_output=True, text=True, timeout=10)
            out = proc.stdout
        except (OSError, subprocess.SubprocessError):
            out = ""
        kb = parse_footprint_kb(out)
        if kb is None:
            self.kind = "ps"
            try:
                proc = subprocess.run(["ps", "-o", "rss=", "-p", pid], capture_output=True, text=True, timeout=5)
                value = proc.stdout.strip()
                kb = int(value) if value.isdigit() else None
            except (OSError, subprocess.SubprocessError, ValueError):
                kb = None
        if kb is not None:
            self.samples += 1
            if kb > self.peak_kb:
                self.peak_kb = kb

    def run(self) -> None:
        while not self.stop.is_set():
            self._sample()
            self.stop.wait(self.interval)


def parse_footprint_kb(text: str) -> int | None:
    match = re.search(r"phys_footprint:\s+([\d.,]+)\s*(KB|MB|GB|bytes)", text or "")
    if not match:
        return None
    try:
        value = float(match.group(1).replace(",", ""))
    except ValueError:
        return None
    unit = match.group(2)
    if unit == "GB":
        value *= 1024 * 1024
    elif unit == "MB":
        value *= 1024
    elif unit == "bytes":
        value /= 1024
    return int(value)


def read_peak_file(path: Path | None) -> int | None:
    if path is None:
        return None
    try:
        raw = path.read_text(encoding="utf-8").strip().split()
        return int(raw[0]) if raw else None
    except (OSError, ValueError):
        return None


class Workload:
    def __init__(self, options: argparse.Namespace, spec: dict, spec_path: Path, out: Path,
                 runtime: ToolRuntime) -> None:
        self.options = options
        self.spec = spec
        self.spec_path = spec_path
        self.out = out
        self.runtime = runtime
        limits = spec["limits"]
        self.n_sessions = int(options.n)
        self.wall_seconds = float(options.wall_seconds)
        self.max_turns = int(options.max_turns)
        self.max_tokens = int(options.max_tokens)
        self.request_timeout = float(options.request_timeout)
        self.sampling = spec["sampling"]
        self.system = spec["system"]
        self.tools = spec["tools"]
        self.tasks = list(spec["tasks"])
        self.task_by_id = {task["id"]: task for task in self.tasks}
        self.queue = list(self.tasks)
        self.queue_lock = threading.Lock()
        self.log_lock = threading.Lock()
        self.event_lock = threading.Lock()
        self.counter_lock = threading.Lock()
        self.turns: list[dict] = []
        self.events: list[dict] = []
        self.transcript_lock = threading.Lock()
        self.stop_event = threading.Event()
        self.interrupt_signal: int | None = None
        self.task_states: dict[str, dict] = {
            task["id"]: {"id": task["id"], "state": str(TaskState.PENDING), "turns": 0,
                         "prompt_tokens": 0, "completion_tokens": 0, "tool_calls": 0,
                         "ttft_ms": [], "final_finish_reason": None, "error": None}
            for task in self.tasks
        }
        self.run_start_mono = 0.0
        self.run_start_wall = 0.0
        self.deadline_mono = 0.0
        self.request_counter = 0
        self.turns_file = self.out / "turns.jsonl"
        self.transcripts = self.out / "transcripts"
        self.transcripts.mkdir(parents=True, exist_ok=True)
        self.turns_file.write_text("", encoding="utf-8")
        self.workspaces = self.out / "workspaces"
        self.runtime.make_wrappers(self.out / ".toolbin")
        self.sampler: RssSampler | None = None
        if options.server_pid and options.server_pid > 0:
            self.sampler = RssSampler(options.server_pid)

    def add_event(self, kind: EventKind | str, session: int, task: str, detail: str = "") -> None:
        event = {"kind": EventKind(kind).value, "session": session, "task": task, "detail": detail,
                 "t_ms": round((time.monotonic() - self.run_start_mono) * 1000.0, 1)
                 if self.run_start_mono else None, "at": iso_utc()}
        with self.event_lock:
            self.events.append(event)

    def next_request_id(self) -> int:
        with self.counter_lock:
            self.request_counter += 1
            return self.request_counter

    def record_turn(self, record: dict) -> None:
        line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        with self.log_lock:
            self.turns.append(record)
            with self.turns_file.open("a", encoding="utf-8") as stream:
                stream.write(line + "\n")

    def abort_kind(self) -> str | None:
        if self.stop_event.is_set():
            return "interrupt"
        if time.monotonic() >= self.deadline_mono:
            return "budget"
        return None

    def claim_task(self) -> dict | None:
        with self.queue_lock:
            if not self.queue or self.abort_kind() is not None:
                return None
            return self.queue.pop(0)

    def build_body(self, messages: list[dict]) -> dict:
        body = {
            "model": self.options.model,
            "messages": messages,
            "stream": True,
            "max_tokens": self.max_tokens,
            "temperature": self.sampling.get("temperature", 0.0),
            "seed": self.sampling.get("seed", 1),
            "stream_options": self.sampling.get("stream_options", {"include_usage": True}),
            "chat_template_kwargs": self.sampling.get("chat_template_kwargs", {}),
            "tools": self.tools,
        }
        return body

    def run_task(self, session: int, task: dict) -> str:
        tid = task["id"]
        ws = self.workspaces / tid
        messages: list[dict] = [{"role": "system", "content": self.system},
                                {"role": "user", "content": task["prompt"]}]
        state: dict = {"state": str(TaskState.PENDING), "turns": 0}
        first_abort = self.abort_kind()
        if first_abort is not None:
            kind = EventKind.INTERRUPTED if first_abort == "interrupt" else EventKind.BUDGET_ABORT
            self.add_event(kind, session, tid, "abort before first turn")
            return str(TaskState.CANCELLED)
        for turn in range(1, self.max_turns + 1):
            abort = self.abort_kind()
            if abort is not None:
                kind = EventKind.INTERRUPTED if abort == "interrupt" else EventKind.BUDGET_ABORT
                self.add_event(kind, session, tid, f"{abort} before turn {turn}")
                state = {"state": str(TaskState.CANCELLED), "turns": turn - 1}
                break
            body = self.build_body(messages)
            req_id = self.next_request_id()
            started_wall = time.time()
            result = stream_chat(self.options.base_url, body, self.request_timeout, self.deadline_mono,
                                 self.stop_event)
            ended_wall = time.time()
            tokens = result["completion_tokens"]
            prompt_tokens = result["prompt_tokens"]
            record: dict = {
                "request_id": req_id, "session": session, "task": tid, "turn": turn,
                "started_at": iso_utc(started_wall), "started_ms": round((result["started_mono"] - self.run_start_mono) * 1000.0, 3),
                "ended_ms": round((result["ended_mono"] - self.run_start_mono) * 1000.0, 3),
                "first_delta_ms": round((result["first_delta_mono"] - self.run_start_mono) * 1000.0, 3) if result["first_delta_mono"] is not None else None,
                "ttft_ms": result["ttft_ms"], "total_ms": result["total_ms"], "decode_ms": result["decode_ms"],
                "http_status": result["http_status"], "error": result["error"],
                "aborted_budget": result["aborted_budget"], "aborted_interrupt": result["aborted_interrupt"],
                "finish_reason": result["finish_reason"],
                "usage": result["usage"], "prompt_tokens": prompt_tokens,
                "completion_tokens": tokens, "tokens_source": result["tokens_source"],
                "deltas": result["deltas"], "chunks": result["chunks"],
                "malformed_chunks": result["malformed_chunks"], "saw_done": result["saw_done"],
                "content_chars": len(result["content"]), "reasoning_chars": len(result["reasoning"]),
                "tool_calls": [{"id": c.get("id", ""), "name": (c.get("function") or {}).get("name", ""),
                                "arguments_chars": len((c.get("function") or {}).get("arguments", ""))}
                               for c in result["tool_calls"]],
                "tool_results": [],
            }
            state = {"state": str(TaskState.RUNNING), "turns": turn}
            if result["aborted_interrupt"]:
                record["tool_results"] = []
                self.record_turn(record)
                self.add_event(EventKind.REQUEST_ABORTED_INTERRUPT, session, tid, f"request {req_id}")
                state = {"state": str(TaskState.CANCELLED), "turns": turn}
                break
            if result["aborted_budget"]:
                self.add_event(EventKind.BUDGET_ABORT, session, tid, f"aborted during turn {turn}")
                record["tool_results"] = []
                self.record_turn(record)
                self.add_event(EventKind.REQUEST_ABORTED_BUDGET, session, tid, f"request {req_id}")
                state = {"state": str(TaskState.CANCELLED), "turns": turn}
                break
            if result["error"] is not None or not result["ok"]:
                self.add_event(EventKind.REQUEST_ERROR, session, tid,
                               f"turn {turn}: {result['error'] or 'bad HTTP status'}")
                self.record_turn(record)
                state = {"state": str(TaskState.FAILED), "turns": turn, "error": result["error"] or "request failed"}
                break
            if result["http_status"] == 200 and not result["saw_done"]:
                self.add_event(EventKind.MISSING_DONE_MARKER, session, tid, f"request {req_id}")
            if result["malformed_chunks"]:
                self.add_event(EventKind.MALFORMED_SSE_CHUNK, session, tid,
                               f"request {req_id}: {result['malformed_chunks']} chunks")
            calls = result["tool_calls"]
            if not calls:
                state = {"state": str(TaskState.DONE), "turns": turn,
                         "final_finish_reason": result["finish_reason"]}
                assistant: dict = {"role": "assistant", "content": result["content"]}
                if result["reasoning"]:
                    assistant["reasoning_content"] = result["reasoning"]
                messages.append(assistant)
                self.record_turn(record)
                break
            echoed_calls: list[dict] = []
            prepared: list[dict] = []
            for index, call in enumerate(calls):
                fn = call.get("function") if isinstance(call.get("function"), dict) else {}
                name = fn.get("name", "") if isinstance(fn.get("name"), str) else ""
                raw_args = fn.get("arguments", "") if isinstance(fn.get("arguments"), str) else ""
                call_id = call.get("id") if isinstance(call.get("id"), str) and call.get("id") else ""
                if not call_id:
                    call_id = f"call_{session}_{tid}_{turn}_{index}"
                    self.add_event(EventKind.SYNTHESIZED_TOOL_CALL_ID, session, tid, f"turn {turn} index {index}")
                parsed: dict | None = None
                arg_error = None
                if raw_args.strip() == "":
                    arg_error = "empty arguments"
                else:
                    try:
                        value = json.loads(raw_args)
                    except json.JSONDecodeError as error:
                        arg_error = f"invalid JSON arguments: {error}"
                        value = None
                    if arg_error is None:
                        if isinstance(value, dict):
                            parsed = value
                        else:
                            arg_error = "arguments must be a JSON object"
                if arg_error is not None:
                    self.add_event(EventKind.INVALID_TOOL_ARGUMENTS, session, tid,
                                   f"turn {turn} {name!r}: {arg_error}")
                    echoed_args = "{}"
                else:
                    echoed_args = json.dumps(parsed, ensure_ascii=False, separators=(",", ":"))
                if not re.fullmatch(r"[A-Za-z0-9_.:-]+", name or ""):
                    self.add_event(EventKind.INVALID_TOOL_NAME, session, tid, f"turn {turn}: {name!r}")
                    safe_name = "unknown"
                else:
                    safe_name = name or "unknown"
                echoed_calls.append({"id": call_id, "type": "function",
                                     "function": {"name": safe_name, "arguments": echoed_args}})
                prepared.append({"id": call_id, "name": safe_name, "args": parsed,
                                 "arg_error": arg_error})
            assistant = {"role": "assistant", "content": result["content"]}
            if result["reasoning"]:
                assistant["reasoning_content"] = result["reasoning"]
            assistant["tool_calls"] = echoed_calls
            messages.append(assistant)
            max_calls = int(self.spec["limits"].get("max_tool_calls_per_turn", 8))
            for index, call in enumerate(prepared):
                if index >= max_calls:
                    ok, text = False, f"error: more than {max_calls} tool calls in one turn"
                    self.add_event(EventKind.TOO_MANY_TOOL_CALLS, session, tid, f"turn {turn} index {index}")
                elif call["arg_error"] is not None:
                    ok, text = False, f"error: {call['arg_error']}"
                else:
                    tool_started = time.monotonic()
                    ok, text = self.runtime.execute(ws, call["name"], call["args"])
                    call["ms"] = round((time.monotonic() - tool_started) * 1000.0, 1)
                if "ms" not in call:
                    call["ms"] = 0.0
                if not ok:
                    self.add_event(EventKind.TOOL_ERROR, session, tid,
                                   f"turn {turn} {call['name']}: {text[:200]}")
                record["tool_results"].append({"id": call["id"], "name": call["name"],
                                               "ok": ok, "ms": call["ms"],
                                               "error": None if ok else text[:300]})
                messages.append({"role": "tool", "name": call["name"],
                                 "tool_call_id": call["id"], "content": text})
            self.record_turn(record)
            if turn == self.max_turns:
                self.add_event(EventKind.MAX_TURNS_REACHED, session, tid, f"{self.max_turns} turns")
                state = {"state": str(TaskState.MAX_TURNS), "turns": turn,
                         "final_finish_reason": result["finish_reason"]}
                break
            if self.stop_event.is_set():
                self.add_event(EventKind.INTERRUPTED, session, tid, f"after turn {turn}")
                state = {"state": str(TaskState.CANCELLED), "turns": turn}
                break
        else:
            state = {"state": str(TaskState.MAX_TURNS), "turns": self.max_turns}
        self.save_transcript(tid, messages)
        return state["state"]

    def save_transcript(self, tid: str, messages: list[dict]) -> None:
        path = self.transcripts / f"{tid}.json"
        with self.transcript_lock:
            write_text_atomic(path, json.dumps(messages, ensure_ascii=False, indent=1) + "\n")

    def session_loop(self, session: int, barrier: threading.Barrier) -> None:
        barrier.wait()
        while True:
            task = self.claim_task()
            if task is None:
                break
            tid = task["id"]
            with self.event_lock:
                self.task_states[tid]["state"] = str(TaskState.RUNNING)
            try:
                final_state = self.run_task(session, task)
            except Exception as error:  # keep the run alive and record the failure
                self.add_event(EventKind.SESSION_EXCEPTION, session, tid, f"{type(error).__name__}: {error}")
                final_state = str(TaskState.FAILED)
            with self.log_lock:
                mine = [t for t in self.turns if t["task"] == tid]
            with self.event_lock:
                entry = self.task_states[tid]
                entry["state"] = final_state
                entry["turns"] = len(mine)
                entry["prompt_tokens"] = sum(t["prompt_tokens"] or 0 for t in mine)
                entry["completion_tokens"] = sum(t["completion_tokens"] or 0 for t in mine)
                entry["tool_calls"] = sum(len(t["tool_calls"]) for t in mine)
                entry["ttft_ms"] = [t["ttft_ms"] for t in mine if t["ttft_ms"] is not None]
                if mine:
                    entry["final_finish_reason"] = mine[-1].get("finish_reason")
            if self.stop_event.is_set() or time.monotonic() >= self.deadline_mono:
                break

    def run(self) -> dict:
        if self.sampler is not None:
            self.sampler.start()
        barrier = threading.Barrier(self.n_sessions + 1)
        workers = [threading.Thread(target=self.session_loop, args=(sid, barrier), name=f"session-{sid}")
                   for sid in range(self.n_sessions)]
        for worker in workers:
            worker.start()
        self.run_start_wall = time.time()
        self.run_start_mono = time.monotonic()
        self.deadline_mono = self.run_start_mono + self.wall_seconds
        barrier.wait()
        for worker in workers:
            worker.join()
        end_mono = time.monotonic()
        if self.sampler is not None:
            self.sampler.stop.set()
            self.sampler.join(timeout=2.0)
        elapsed_s = max(0.0, end_mono - self.run_start_mono)
        with self.event_lock:
            events = list(self.events)
            states = {tid: dict(entry) for tid, entry in self.task_states.items()}
            turns = list(self.turns)
        for tid, entry in states.items():
            if entry["state"] == str(TaskState.PENDING):
                entry["state"] = str(TaskState.NOT_STARTED)
        budget_exhausted = (any(e["kind"] == str(EventKind.BUDGET_ABORT) for e in events)
                            or (elapsed_s >= self.wall_seconds - 0.05 and not self.stop_event.is_set()))
        metrics = summarize(turns, elapsed_s, states, events,
                            self.sampler.peak_kb if self.sampler is not None else None,
                            read_peak_file(Path(self.options.peak_rss_file)) if self.options.peak_rss_file else None,
                            self.sampler.kind if self.sampler is not None else None)
        run_doc = {
            "schema": 1,
            "kind": "labs17-workload-run",
            "label": self.options.label,
            "base_url": self.options.base_url,
            "model": self.options.model,
            "tasks_file": str(self.spec_path),
            "n_sessions": self.n_sessions,
            "wall_seconds": self.wall_seconds,
            "max_turns": self.max_turns,
            "max_tokens": self.max_tokens,
            "request_timeout_s": self.request_timeout,
            "sampling": self.sampling,
            "started_at": iso_utc(self.run_start_wall),
            "ended_at": iso_utc(time.time()),
            "elapsed_s": round(elapsed_s, 3),
            "budget_exhausted": budget_exhausted,
            "interrupted": self.stop_event.is_set(),
            "interrupt_signal": self.interrupt_signal,
            "tasks": states,
            "metrics": metrics,
            "events": events,
            "reliability_events": summarize_events(events),
            "server": {
                "pid": self.options.server_pid,
                "sampler": self.sampler.kind if self.sampler is not None else None,
                "sampler_samples": self.sampler.samples if self.sampler is not None else 0,
                "peak_rss_kb": metrics["peak_rss_kb"],
                "peak_rss_file_kb": read_peak_file(Path(self.options.peak_rss_file)) if self.options.peak_rss_file else None,
            },
        }
        return run_doc


def union_seconds(intervals: list[tuple[float, float]]) -> float:
    cleaned = sorted((a, b) for a, b in intervals if a is not None and b is not None and b > a)
    if not cleaned:
        return 0.0
    total = 0.0
    cur_a, cur_b = cleaned[0]
    for a, b in cleaned[1:]:
        if a <= cur_b:
            if b > cur_b:
                cur_b = b
        else:
            total += cur_b - cur_a
            cur_a, cur_b = a, b
    total += cur_b - cur_a
    return total


def stats_ms(values: list[float]) -> dict | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, math.ceil(0.9 * len(ordered)) - 1)
    return {"median": round(statistics.median(ordered), 1), "p90": round(ordered[index], 1),
            "min": round(ordered[0], 1), "max": round(ordered[-1], 1), "n": len(ordered)}


def summarize_events(events: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for event in events:
        counts[event["kind"]] = counts.get(event["kind"], 0) + 1
    return {"total": len(events), "by_kind": dict(sorted(counts.items()))}


def summarize(turns: list[dict], elapsed_s: float, states: dict, events: list[dict],
              sampler_peak_kb: int | None, peak_file_kb: int | None, sampler_kind: str | None) -> dict:
    prompt_total = sum(t["prompt_tokens"] or 0 for t in turns if t["prompt_tokens"] is not None)
    completion_total = sum(t["completion_tokens"] or 0 for t in turns)
    completed_requests = [t for t in turns if not t["error"] and not t["aborted_budget"]
                          and not t.get("aborted_interrupt")]
    ttft_all = [t["ttft_ms"] for t in turns if t["ttft_ms"] is not None]
    first_turn_ttft = [t["ttft_ms"] for t in turns if t["turn"] == 1 and t["ttft_ms"] is not None]
    continuation_ttft = [t["ttft_ms"] for t in turns if t["turn"] > 1 and t["ttft_ms"] is not None]
    decode_intervals = []
    active_intervals = []
    decode_tokens = 0
    for turn in completed_requests:
        active_intervals.append((turn["started_ms"], turn["ended_ms"]))
        if turn["first_delta_ms"] is not None and turn["completion_tokens"] > 0:
            decode_intervals.append((turn["first_delta_ms"], turn["ended_ms"]))
            decode_tokens += max(0, turn["completion_tokens"] - 1)
    decode_wall_s = union_seconds([(a / 1000.0, b / 1000.0) for a, b in decode_intervals])
    active_wall_s = union_seconds([(a / 1000.0, b / 1000.0) for a, b in active_intervals])
    tool_ms = sum(r["ms"] for t in turns for r in t.get("tool_results", []))
    tool_calls = sum(len(t["tool_calls"]) for t in turns)
    usage_turns = sum(1 for t in turns if t["tokens_source"] == "usage")
    fallback_turns = sum(1 for t in turns if t["tokens_source"] == "deltas")
    cached_tokens_total = None
    for turn in turns:
        usage = turn.get("usage")
        if not isinstance(usage, dict):
            continue
        details = usage.get("prompt_tokens_details")
        if isinstance(details, dict) and isinstance(details.get("cached_tokens"), int):
            cached_tokens_total = (cached_tokens_total or 0) + details["cached_tokens"]
    peaks = [p for p in (sampler_peak_kb, peak_file_kb) if p]
    peak_kb = max(peaks) if peaks else None
    return {
        "requests": len(turns),
        "completed_requests": len(completed_requests),
        "failed_requests": sum(1 for t in turns if t["error"]),
        "aborted_requests": sum(1 for t in turns if t["aborted_budget"]),
        "interrupted_requests": sum(1 for t in turns if t.get("aborted_interrupt")),
        "prompt_tokens_total": prompt_total,
        "completion_tokens_total": completion_total,
        "reported_cached_tokens_total": cached_tokens_total,
        "tokens_source": {"usage": usage_turns, "deltas_fallback": fallback_turns},
        "ttft_ms": stats_ms(ttft_all),
        "ttft_ms_first_turn": stats_ms(first_turn_ttft),
        "ttft_ms_continuation": stats_ms(continuation_ttft),
        "decode": {
            "definition": "sum(max(completion_tokens-1,0)) / union of [first_delta, end] intervals across completed streaming requests",
            "tokens": decode_tokens,
            "wall_s": round(decode_wall_s, 3),
            "agg_decode_tps": round(decode_tokens / decode_wall_s, 2) if decode_wall_s > 0 else None,
        },
        "effective": {
            "definition": "completion_tokens / union of [request start, request end] active intervals",
            "wall_s": round(active_wall_s, 3),
            "tps": round(completion_total / active_wall_s, 2) if active_wall_s > 0 else None,
        },
        "wall_tps": round(completion_total / elapsed_s, 2) if elapsed_s > 0 else None,
        "tool_calls": tool_calls,
        "tool_exec_ms_total": round(tool_ms, 1),
        "peak_rss_kb": peak_kb,
        "peak_rss_mb": round(peak_kb / 1024.0, 1) if peak_kb else None,
        "rss_sampler": sampler_kind,
        "reliability_events": summarize_events(events),
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", required=True, help="server root, e.g. http://127.0.0.1:8077")
    parser.add_argument("--out", type=Path, required=True, help="fresh run directory")
    parser.add_argument("--tasks-file", type=Path, default=DEFAULT_TASKS)
    parser.add_argument("--model", default=None)
    parser.add_argument("--label", default="engine")
    parser.add_argument("--n", type=int, default=None, help="concurrent sessions (default tasks limits)")
    parser.add_argument("--wall-seconds", type=float, default=None)
    parser.add_argument("--max-turns", type=int, default=None)
    parser.add_argument("--max-tokens", type=int, default=None)
    parser.add_argument("--request-timeout", type=float, default=None)
    parser.add_argument("--server-pid", type=int, default=0)
    parser.add_argument("--peak-rss-file", type=Path, default=None)
    parser.add_argument("--toolbin", type=Path, default=None, help="directory with xsht/xsh for the run tool")
    parser.add_argument("--tool-lib", type=Path, default=None, help="DYLD_LIBRARY_PATH for the run tool")
    args = parser.parse_args(argv)
    return args


def install_signal_handlers(workload: Workload) -> dict[str, int]:
    """Cooperative interrupt: first signal stops sessions at the next boundary and
    writes partial run.json; a second signal restores the default disposition."""
    state = {"count": 0}

    def handler(signum: int, _frame: object) -> None:
        state["count"] += 1
        if state["count"] >= 2:
            signal.signal(signum, signal.SIG_DFL)
            os.kill(os.getpid(), signum)
            return
        workload.interrupt_signal = signum
        workload.stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        try:
            signal.signal(sig, handler)
        except (ValueError, OSError):
            pass
    return state


def main(argv: list[str] | None = None) -> int:
    options = parse_args(argv)
    spec_path = options.tasks_file.resolve()
    spec = load_tasks(spec_path)
    limits = spec["limits"]
    options.n = options.n if options.n is not None else int(limits["n_sessions"])
    options.wall_seconds = options.wall_seconds if options.wall_seconds is not None else float(limits["wall_seconds"])
    options.max_turns = options.max_turns if options.max_turns is not None else int(limits["max_turns"])
    options.max_tokens = options.max_tokens if options.max_tokens is not None else int(limits["max_tokens"])
    options.request_timeout = options.request_timeout if options.request_timeout is not None else float(limits["request_timeout_s"])
    options.model = options.model or spec.get("model") or "Muse-Glimmer-1.5-30B-oQ4e"
    if options.n < 1 or options.wall_seconds <= 0 or options.max_turns < 1 or options.max_tokens < 1:
        raise SystemExit("n, wall-seconds, max-turns and max-tokens must be positive")
    out = options.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if (out / "run.json").exists() or (out / "workspaces").exists() and any((out / "workspaces").iterdir()):
        raise SystemExit(f"refusing to reuse {out}")
    prepare_workspaces(out, spec["tasks"])
    runtime = ToolRuntime(options.toolbin, options.tool_lib, int(limits["tool_output_chars"]),
                          int(limits["run_timeout_ms"]), int(limits["max_write_bytes"]))
    workload = Workload(options, spec, spec_path, out, runtime)
    install_signal_handlers(workload)
    print(f"workload start label={options.label} url={options.base_url} model={options.model} "
          f"sessions={options.n} tasks={len(spec['tasks'])} wall={options.wall_seconds}s", flush=True)
    run_doc = workload.run()
    write_text_atomic(out / "run.json", json.dumps(run_doc, ensure_ascii=False, indent=1) + "\n")
    m = run_doc["metrics"]
    print(f"workload done elapsed={run_doc['elapsed_s']}s requests={m['requests']} "
          f"tokens={m['completion_tokens_total']} decode_tps={m['decode']['agg_decode_tps']} "
          f"events={run_doc['reliability_events']}", flush=True)
    if workload.interrupt_signal is not None:
        print(f"interrupted by signal {workload.interrupt_signal}; partial results written to {out / 'run.json'}",
              file=sys.stderr, flush=True)
        signal.signal(workload.interrupt_signal, signal.SIG_DFL)
        os.kill(os.getpid(), workload.interrupt_signal)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
