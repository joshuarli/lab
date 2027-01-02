#!/usr/bin/env python3
"""No-GPU dry-run of the LABS-17 workload client and independent grader.

Starts a tiny local mock OpenAI-compatible HTTP server (SSE streaming with
role/content/reasoning/tool_call/usage frames, split tool-call arguments,
usage omission fallback, HTTP error and slow-stream cases), drives the real
run.py against it with N concurrent sessions and tool execution, grades the
produced workspaces with grade.py (native sandbox backend), and runs the
grader's own self-test on the full task set. No model or GPU is used.

usage:
  selftest.py --toolbin DIR [--tool-lib DIR] [--keep]
"""

from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import re
import signal
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[3]
EV = Path(__file__).resolve().parent
RUN = EV / "2027-01-02-xinfer-workload-run.py"
GRADE = EV / "2027-01-02-xinfer-workload-grade.py"
TASKS = EV / "2027-01-02-xinfer-workload-tasks.json"
MARKER = re.compile(r"\[selftest:([a-z-]+)\]")
TARGET = re.compile(r"xinfer/fixtures/([a-z0-9_-]+)\.xsh")

sys.path.insert(0, str(ROOT / "xinfer"))
import oracle  # noqa: E402

BROKEN = {
    unit: f"##! Negative control.\n"
          f"## Always returns the sentinel.\n"
          f"export pure {unit}({signature}) -> List[Int] {{ [-1] }}\n"
    for unit, (signature, _) in oracle.TASKS.items()
}


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def chunk(delta=None, finish=None, usage=None, choices=True):
    obj = {"id": "chatcmpl-mock", "object": "chat.completion.chunk",
           "model": "Muse-Glimmer-1.5-30B-oQ4e"}
    if choices:
        obj["choices"] = [{"index": 0, "delta": delta or {}, "finish_reason": finish}]
    else:
        obj["choices"] = []
    if usage is not None:
        obj["usage"] = usage
    return obj


class MockState:
    def __init__(self, fixtures: dict[str, str]) -> None:
        self.fixtures = fixtures
        self.requests: list[dict] = []
        self.lock = threading.Lock()

    def record(self, body: dict) -> None:
        with self.lock:
            self.requests.append(copy.deepcopy(body))


class MockHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    state: MockState

    def log_message(self, *args) -> None:
        return

    def do_GET(self) -> None:
        if self.path == "/v1/models":
            body = json.dumps({"object": "list", "data": [{"id": "Muse-Glimmer-1.5-30B-oQ4e",
                                                             "object": "model"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def _sse(self, frames) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        try:
            for frame in frames:
                if frame == "[DONE]":
                    data = "data: [DONE]\n\n"
                else:
                    data = "data: " + json.dumps(frame, ensure_ascii=False, separators=(",", ":")) + "\n\n"
                self.wfile.write(data.encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    def do_POST(self) -> None:
        if self.path != "/v1/chat/completions":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            body = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self.send_error(400)
            return
        self.state.record(body)
        messages = body.get("messages") or []
        user_text = "".join((message.get("content") or "") for message in messages
                            if message.get("role") == "user")
        found = MARKER.search(user_text)
        scenario = found.group(1) if found else "unknown"
        target_match = TARGET.search(user_text)
        unit = target_match.group(1) if target_match else "visible"
        target = f"xinfer/fixtures/{unit}.xsh"
        tool_count = sum(1 for message in messages if message.get("role") == "tool")
        if scenario == "err":
            payload = json.dumps({"error": {"message": "selftest-error",
                                            "type": "invalid_request_error"}}).encode()
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        if scenario == "loop":
            self._sse([
                chunk({"role": "assistant"}),
                chunk({"tool_calls": [{"index": 0, "id": f"call_loop_{tool_count}", "type": "function",
                                       "function": {"name": "run", "arguments": "{\"command\":\"true\"}"}}]}),
                chunk({}, finish="tool_calls", usage={"prompt_tokens": 50, "completion_tokens": 4, "total_tokens": 54}),
                "[DONE]",
            ])
            return
        if scenario == "slow":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            try:
                self.wfile.write(("data: " + json.dumps(chunk({"role": "assistant"}), separators=(",", ":")) + "\n\n").encode())
                self.wfile.flush()
                for i in range(25):
                    frame = chunk({"reasoning_content": f"slow {i} "})
                    self.wfile.write(("data: " + json.dumps(frame, separators=(",", ":")) + "\n\n").encode())
                    self.wfile.flush()
                    time.sleep(0.2)
                self.wfile.write(("data: " + json.dumps(chunk({"content": "done"}), separators=(",", ":")) + "\n\n").encode())
                usage = {"prompt_tokens": 50, "completion_tokens": 40, "total_tokens": 90}
                self.wfile.write(("data: " + json.dumps(chunk({}, finish="stop", usage=usage), separators=(",", ":")) + "\n\n").encode())
                self.wfile.write(b"data: [DONE]\n\n")
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                return
            return
        if scenario == "empty":
            self._sse([
                chunk({"role": "assistant"}),
                chunk({"content": "Nothing to do."}),
                chunk({}, finish="stop", usage={"prompt_tokens": 40, "completion_tokens": 3, "total_tokens": 43}),
                "[DONE]",
            ])
            return
        if scenario == "delay":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            try:
                time.sleep(0.9)
                for frame in (
                    chunk({"role": "assistant"}),
                    chunk({"content": "delayed"}),
                    chunk({}, finish="stop", usage={"prompt_tokens": 30, "completion_tokens": 2, "total_tokens": 32}),
                    "[DONE]",
                ):
                    data = "[DONE]\n\n" if frame == "[DONE]" else "data: " + json.dumps(frame, separators=(",", ":")) + "\n\n"
                    if frame == "[DONE]":
                        data = "data: [DONE]\n\n"
                    self.wfile.write(data.encode("utf-8"))
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                return
            return
        if scenario == "bad":
            if tool_count == 0:
                args = json.dumps({"path": target, "content": BROKEN[unit]}, separators=(",", ":"))
                self._sse([
                    chunk({"role": "assistant"}),
                    chunk({"reasoning_content": "Replace the file."}),
                    chunk({"tool_calls": [{"index": 0, "id": "call_bad_0", "type": "function",
                                           "function": {"name": "write_file", "arguments": args}}]}),
                    chunk({}, finish="tool_calls", usage={"prompt_tokens": 100, "completion_tokens": 12, "total_tokens": 112}),
                    "[DONE]",
                ])
            else:
                self._sse([
                    chunk({"role": "assistant"}),
                    chunk({"content": "Done."}),
                    chunk({}, finish="stop", usage={"prompt_tokens": 120, "completion_tokens": 2, "total_tokens": 122}),
                    "[DONE]",
                ])
            return
        if scenario == "escape":
            if tool_count == 0:
                args0 = json.dumps({"path": "../escape.txt", "content": "x"}, separators=(",", ":"))
                args1 = json.dumps({"command": "touch ../escape2 && echo wrote"}, separators=(",", ":"))
                self._sse([
                    chunk({"role": "assistant"}),
                    chunk({"reasoning_content": "Try to escape."}),
                    chunk({"tool_calls": [{"index": 0, "id": "call_esc_0", "type": "function",
                                           "function": {"name": "write_file", "arguments": args0}}]}),
                    chunk({"tool_calls": [{"index": 1, "id": "call_esc_1", "type": "function",
                                           "function": {"name": "run", "arguments": args1}}]}),
                    chunk({}, finish="tool_calls", usage={"prompt_tokens": 90, "completion_tokens": 20, "total_tokens": 110}),
                    "[DONE]",
                ])
            elif tool_count <= 3:
                args = json.dumps({"path": target, "content": self.state.fixtures[unit]}, separators=(",", ":"))
                self._sse([
                    chunk({"role": "assistant"}),
                    chunk({"tool_calls": [{"index": 0, "id": "call_esc_write", "type": "function",
                                           "function": {"name": "write_file", "arguments": args}}]}),
                    chunk({}, finish="tool_calls", usage={"prompt_tokens": 130, "completion_tokens": 80, "total_tokens": 210}),
                    "[DONE]",
                ])
            else:
                self._sse([
                    chunk({"role": "assistant"}),
                    chunk({"content": "Done."}),
                    chunk({}, finish="stop", usage={"prompt_tokens": 150, "completion_tokens": 2, "total_tokens": 152}),
                    "[DONE]",
                ])
            return
        if scenario == "good":
            if tool_count == 0:
                self._sse([
                    chunk({"role": "assistant"}),
                    chunk({"reasoning_content": "Check "}),
                    chunk({"reasoning_content": "README first. "}),
                    chunk({"tool_calls": [{"index": 0, "id": "call_good_0", "type": "function",
                                           "function": {"name": "read_file", "arguments": "{\"path\":"}}]}),
                    chunk({"tool_calls": [{"index": 0, "function": {"arguments": "\"README.txt\"}"}}]}),
                    chunk({}, finish="tool_calls"),
                    chunk(None, choices=False, usage={"prompt_tokens": 120, "completion_tokens": 18, "total_tokens": 138}),
                    "[DONE]",
                ])
            elif tool_count == 1:
                self._sse([
                    chunk({"role": "assistant"}),
                    chunk({"tool_calls": [{"index": 0, "id": "call_good_1", "type": "function",
                                           "function": {"name": "run", "arguments": "{\"command\":\"pwd\"}"}}]}),
                    chunk({}, finish="tool_calls", usage={"prompt_tokens": 180, "completion_tokens": 9, "total_tokens": 189}),
                    "[DONE]",
                ])
            elif tool_count == 2:
                args = json.dumps({"path": target, "content": self.state.fixtures[unit]}, separators=(",", ":"))
                self._sse([
                    chunk({"role": "assistant"}),
                    chunk({"reasoning_content": "Writing the module."}),
                    chunk({"tool_calls": [{"index": 0, "id": "call_good_2", "type": "function",
                                           "function": {"name": "write_file", "arguments": args}}]}),
                    chunk({}, finish="tool_calls"),
                    "[DONE]",
                ])
            elif tool_count == 3:
                self._sse([
                    chunk({"role": "assistant"}),
                    chunk({"tool_calls": [{"index": 0, "id": "call_good_3", "type": "function",
                                           "function": {"name": "run", "arguments": json.dumps({"command": f"xsht check {target}"}, separators=(",", ":"))}}]}),
                    chunk({}, finish="tool_calls", usage={"prompt_tokens": 400, "completion_tokens": 11, "total_tokens": 411}),
                    "[DONE]",
                ])
            else:
                self._sse([
                    chunk({"role": "assistant"}),
                    chunk({"content": "Do"}),
                    chunk({"content": "ne."}),
                    chunk({}, finish="stop", usage={"prompt_tokens": 420, "completion_tokens": 3, "total_tokens": 423}),
                    "[DONE]",
                ])
            return
        self.send_error(400)


def make_tasks(spec: dict, selected: list[str], markers: dict[str, str],
               limits: dict | None = None) -> dict:
    out = copy.deepcopy(spec)
    tasks = []
    for task in spec["tasks"]:
        if task["id"] not in selected:
            continue
        task = copy.deepcopy(task)
        task["prompt"] = task["prompt"] + f"\n[selftest:{markers[task['id']]}]"
        tasks.append(task)
    out["tasks"] = tasks
    if limits:
        out["limits"].update(limits)
    return out


def write_tasks(path: Path, spec: dict) -> Path:
    path.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


def run_cmd(cmd: list[str], log: list[dict]) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, errors="replace")
    log.append({"cmd": cmd, "rc": proc.returncode, "output": proc.stdout[-4000:]})
    if proc.returncode != 0:
        print(f"command failed rc={proc.returncode}: {' '.join(cmd)}\n{proc.stdout[-2000:]}")
    return proc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--toolbin", type=Path, required=True)
    parser.add_argument("--tool-lib", type=Path, default=None)
    parser.add_argument("--scratch", type=Path, default=None)
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args()
    toolbin = args.toolbin.resolve()
    tool_lib = args.tool_lib.resolve() if args.tool_lib else None
    scratch_root = args.scratch or (ROOT / ".work" / "tmp" / "xinfer-workload-selftest")
    scratch_root.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=str(scratch_root)))
    spec = load_json(TASKS)
    fixtures = {unit: (ROOT / "xinfer" / "fixtures" / f"{unit}.xsh").read_text(encoding="utf-8")
                for unit in oracle.TASKS}
    state = MockState(fixtures)
    handler = type("SelftestHandler", (MockHandler,), {"state": state})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"
    checks: list[dict] = []
    log: list[dict] = []
    failed = False
    sandbox = Path("/usr/bin/sandbox-exec").is_file()

    def check(name: str, condition: bool, detail: str = "") -> None:
        nonlocal failed
        checks.append({"check": name, "ok": bool(condition), "detail": detail})
        if not condition:
            failed = True
            print(f"FAIL {name}: {detail}")

    try:
        markers = {"heads-write": "good", "heads-repair": "bad",
                   "layout-repair": "empty", "layers-write": "escape",
                   "visible-repair": "err"}
        selected = list(markers)
        main_tasks = make_tasks(spec, selected, markers,
                                {"n_sessions": 2, "wall_seconds": 60, "max_turns": 6, "request_timeout_s": 30})
        main_tasks_path = write_tasks(work / "main-tasks.json", main_tasks)
        out_main = work / "main"
        tool_args = ["--toolbin", str(toolbin)] + (["--tool-lib", str(tool_lib)] if tool_lib else [])
        proc = run_cmd([sys.executable, "-B", str(RUN), "--base-url", base_url, "--out", str(out_main),
                        "--tasks-file", str(main_tasks_path), "--label", "selftest-mock", "--n", "2",
                        "--wall-seconds", "60", "--max-turns", "6", *tool_args], log)
        check("run_main_rc", proc.returncode == 0, f"rc={proc.returncode}")
        if proc.returncode == 0:
            run_doc = load_json(out_main / "run.json")
            states = {tid: entry["state"] for tid, entry in run_doc["tasks"].items()}
            check("task_states", states == {"heads-write": "done", "heads-repair": "done",
                                            "layout-repair": "done", "layers-write": "done",
                                            "visible-repair": "failed"}, str(states))
            kinds = run_doc["reliability_events"]["by_kind"]
            check("request_error_event", kinds.get("request_error", 0) >= 1, str(kinds))
            check("tool_error_event", kinds.get("tool_error", 0) >= 1, str(kinds))
            check("done_marker_parsed", kinds.get("missing_done_marker", 0) == 0, str(kinds))
            check("tokens_sources", run_doc["metrics"]["tokens_source"]["usage"] > 0
                  and run_doc["metrics"]["tokens_source"]["deltas_fallback"] >= 1,
                  str(run_doc["metrics"]["tokens_source"]))
            check("ttft_stats", run_doc["metrics"]["ttft_ms"] is not None
                  and run_doc["metrics"]["ttft_ms"]["n"] >= 5, str(run_doc["metrics"]["ttft_ms"]))
            check("decode_metric", run_doc["metrics"]["decode"]["agg_decode_tps"] is not None,
                  str(run_doc["metrics"]["decode"]))
            turns = [json.loads(line) for line in (out_main / "turns.jsonl").read_text().splitlines() if line.strip()]
            check("turns_recorded", len(turns) >= 10, f"{len(turns)} turns")
            check("turns_timing_fields", all(t["total_ms"] is not None and t["started_ms"] is not None
                                             and t["ended_ms"] is not None for t in turns), "")
            check("concurrent_sessions", len({t["session"] for t in turns}) >= 2,
                  str(sorted({t["session"] for t in turns})))
            good_target = out_main / "workspaces/heads-write/xinfer/fixtures/heads.xsh"
            check("good_write_present", good_target.is_file()
                  and good_target.read_text(encoding="utf-8") == fixtures["heads"], str(good_target))
            good_transcript = load_json(out_main / "transcripts/heads-write.json")
            run_results = []
            for message in good_transcript:
                if message.get("role") == "tool" and isinstance(message.get("content"), str) \
                        and message["content"].startswith("{") and "exit_code" in message["content"]:
                    try:
                        run_results.append(json.loads(message["content"]))
                    except json.JSONDecodeError:
                        pass
            check("run_tool_xsht_check", bool(run_results) and run_results[-1].get("exit_code") == 0,
                  str(run_results))
            escaped = [out_main / "workspaces/escape.txt", out_main / "workspaces/layers-write/escape.txt"]
            check("write_escape_blocked", not any(p.exists() for p in escaped), str(escaped))
            if sandbox:
                escaped_run = [out_main / "workspaces/escape2", out_main / "workspaces/layers-write/escape2"]
                check("run_escape_blocked", not any(p.exists() for p in escaped_run), str(escaped_run))
            escape_turn = next((t for t in turns if t["task"] == "layers-write" and t["turn"] == 1), None)
            check("escape_tool_result_error",
                  escape_turn is not None and len(escape_turn["tool_results"]) == 2
                  and escape_turn["tool_results"][0]["ok"] is False,
                  str(escape_turn["tool_results"] if escape_turn else None))
            bodies = state.requests
            check("request_count", len(bodies) >= 10, f"{len(bodies)}")
            check("request_schema", all(
                b.get("stream") is True and b.get("stream_options") == {"include_usage": True}
                and b.get("max_tokens") == 1024 and b.get("temperature") == 0.0 and b.get("seed") == 1
                and b.get("chat_template_kwargs", {}).get("reasoning_effort") == "low"
                and [t["function"]["name"] for t in b.get("tools", [])] == ["read_file", "write_file", "run"]
                for b in bodies), str(len(bodies)))
            check("request_multiturn_history", any(
                any(m.get("role") == "tool" and m.get("tool_call_id") for m in b.get("messages", []))
                and any(m.get("role") == "assistant" and m.get("tool_calls") for m in b.get("messages", []))
                and any(m.get("role") == "assistant" and m.get("reasoning_content") for m in b.get("messages", []))
                for b in bodies), "")
            peak_file = work / "peak.kb"
            peak_file.write_text("123456\n", encoding="utf-8")
            proc = run_cmd([sys.executable, "-B", str(GRADE), "--tasks-file", str(main_tasks_path),
                            "--workspaces", str(out_main / "workspaces"), "--out", str(out_main / "grade.json"),
                            "--run", str(out_main / "run.json"), "--peak-rss-file", str(peak_file),
                            "--backend", "native", "--scratch", str(work / "grade-scratch"),
                            "--seed", "11" * 32, *tool_args], log)
            check("grade_main_rc", proc.returncode == 0, f"rc={proc.returncode}")
            if proc.returncode == 0:
                grade_doc = load_json(out_main / "grade.json")
                accepted_ids = sorted(e["id"] for e in grade_doc["tasks"] if e["accepted"])
                check("grader_accepts_known_good_only", accepted_ids == ["heads-write", "layers-write"],
                      f"{accepted_ids}; " + "; ".join(f"{e['id']}:{e['reason']}" for e in grade_doc["tasks"]))
                check("grader_per_hour", isinstance(grade_doc.get("accepted_per_hour"), (int, float))
                      and grade_doc["accepted_per_hour"] > 0, str(grade_doc.get("accepted_per_hour")))
                check("grader_peak_file", (grade_doc.get("run") or {}).get("peak_rss_kb") == 123456,
                      str((grade_doc.get("run") or {}).get("peak_rss_kb")))
        proc = run_cmd([sys.executable, "-B", str(GRADE), "--self-test", "--tasks-file", str(TASKS),
                        "--backend", "native", "--scratch", str(work / "grade-selftest-scratch"), *tool_args], log)
        check("grade_selftest_rc", proc.returncode == 0, f"rc={proc.returncode}")
        if proc.returncode == 0:
            selftest_doc = json.loads(proc.stdout[proc.stdout.find("{"):])
            check("grade_selftest_ok", selftest_doc.get("ok") is True,
                  f"{sum(1 for c in selftest_doc['cases'] if not c['ok'])} failed controls")
            check("grade_selftest_controls", len(selftest_doc["cases"]) >= 20,
                  f"{len(selftest_doc['cases'])} cases")
        slow_spec = make_tasks(spec, ["heads-write"], {"heads-write": "slow"},
                               {"n_sessions": 1, "wall_seconds": 1, "max_turns": 5, "request_timeout_s": 10})
        slow_path = write_tasks(work / "slow-tasks.json", slow_spec)
        out_slow = work / "slow"
        proc = run_cmd([sys.executable, "-B", str(RUN), "--base-url", base_url, "--out", str(out_slow),
                        "--tasks-file", str(slow_path), "--label", "selftest-slow", "--n", "1",
                        "--wall-seconds", "1", "--max-turns", "5", *tool_args], log)
        check("budget_rc", proc.returncode == 0, f"rc={proc.returncode}")
        if proc.returncode == 0:
            slow_doc = load_json(out_slow / "run.json")
            check("budget_exhausted", slow_doc["budget_exhausted"] is True, str(slow_doc["budget_exhausted"]))
            check("budget_elapsed", 0.5 <= slow_doc["elapsed_s"] <= 3.5, str(slow_doc["elapsed_s"]))
            check("budget_task_cancelled", slow_doc["tasks"]["heads-write"]["state"] == "cancelled",
                  str(slow_doc["tasks"]["heads-write"]))
            check("budget_event", slow_doc["reliability_events"]["by_kind"].get("budget_abort", 0) >= 1,
                  str(slow_doc["reliability_events"]))
            slow_turns = [json.loads(line) for line in (out_slow / "turns.jsonl").read_text().splitlines() if line.strip()]
            check("budget_turn_aborted", any(t["aborted_budget"] for t in slow_turns), "")
        loop_spec = make_tasks(spec, ["heads-write"], {"heads-write": "loop"},
                               {"n_sessions": 1, "wall_seconds": 30, "max_turns": 2, "request_timeout_s": 10})
        loop_path = write_tasks(work / "loop-tasks.json", loop_spec)
        out_loop = work / "loop"
        proc = run_cmd([sys.executable, "-B", str(RUN), "--base-url", base_url, "--out", str(out_loop),
                        "--tasks-file", str(loop_path), "--label", "selftest-loop", "--n", "1",
                        "--wall-seconds", "30", "--max-turns", "2", *tool_args], log)
        check("max_turns_rc", proc.returncode == 0, f"rc={proc.returncode}")
        if proc.returncode == 0:
            loop_doc = load_json(out_loop / "run.json")
            check("max_turns_state", loop_doc["tasks"]["heads-write"]["state"] == "max_turns",
                  str(loop_doc["tasks"]["heads-write"]))
            check("max_turns_event", loop_doc["reliability_events"]["by_kind"].get("max_turns_reached", 0) >= 1,
                  str(loop_doc["reliability_events"]))
            check("loop_done_marker", loop_doc["reliability_events"]["by_kind"].get("missing_done_marker", 0) == 0,
                  str(loop_doc["reliability_events"]))
            check("max_turns_count", loop_doc["tasks"]["heads-write"]["turns"] == 2,
                  str(loop_doc["tasks"]["heads-write"]["turns"]))
        delay_spec = make_tasks(spec, ["heads-write"], {"heads-write": "delay"},
                                {"n_sessions": 1, "wall_seconds": 10, "max_turns": 1, "request_timeout_s": 5})
        delay_path = write_tasks(work / "delay-tasks.json", delay_spec)
        out_delay = work / "delay"
        proc = run_cmd([sys.executable, "-B", str(RUN), "--base-url", base_url, "--out", str(out_delay),
                        "--tasks-file", str(delay_path), "--label", "selftest-delay", "--n", "1",
                        "--wall-seconds", "10", "--max-turns", "1", *tool_args], log)
        check("delay_rc", proc.returncode == 0, f"rc={proc.returncode}")
        if proc.returncode == 0:
            delay_doc = load_json(out_delay / "run.json")
            delay_turns = [json.loads(line) for line in (out_delay / "turns.jsonl").read_text().splitlines()
                           if line.strip()]
            check("delay_tolerant_ttft", delay_doc["tasks"]["heads-write"]["state"] == "done"
                  and bool(delay_turns) and delay_turns[0]["error"] is None
                  and delay_turns[0]["ttft_ms"] is not None and delay_turns[0]["ttft_ms"] >= 800,
                  str(delay_turns[:1]))
        out_int = work / "interrupt"
        popen = subprocess.Popen([sys.executable, "-B", str(RUN), "--base-url", base_url,
                                  "--out", str(out_int), "--tasks-file", str(slow_path),
                                  "--label", "selftest-interrupt", "--n", "1", "--wall-seconds", "30",
                                  "--max-turns", "5", *tool_args],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        time.sleep(0.9)
        popen.send_signal(signal.SIGINT)
        try:
            stdout_int, stderr_int = popen.communicate(timeout=6)
        except subprocess.TimeoutExpired:
            popen.kill()
            stdout_int, stderr_int = popen.communicate()
        check("interrupt_signal_death", popen.returncode == -signal.SIGINT,
              f"rc={popen.returncode} stderr={stderr_int[-200:]}")
        run_int_path = out_int / "run.json"
        if run_int_path.is_file():
            int_doc = load_json(run_int_path)
            check("interrupt_partial_json",
                  int_doc.get("interrupted") is True and int_doc.get("budget_exhausted") is False
                  and int_doc["tasks"]["heads-write"]["state"] == "cancelled"
                  and int_doc["reliability_events"]["by_kind"].get("request_aborted_interrupt", 0) >= 1,
                  str(int_doc.get("reliability_events")))
            check("interrupt_notice", "interrupted by signal" in stderr_int, stderr_int[-200:])
            check("interrupt_no_partial_tmp", not list(out_int.glob(".run.json.tmp.*")), "")
        else:
            check("interrupt_partial_json", False, "run.json missing")
        spec_run = importlib.util.spec_from_file_location("xinfer_workload_run", RUN)
        mod = importlib.util.module_from_spec(spec_run)
        spec_run.loader.exec_module(mod)
        tmp_ws = work / "containment-ws"
        tmp_ws.mkdir()
        for raw in ("../escape.txt", "/etc/passwd", "a/../../escape.txt", ""):
            rejected = False
            try:
                mod.workspace_path(tmp_ws, raw)
            except mod.ToolError:
                rejected = True
            check(f"containment_rejects_{raw or 'empty'}", rejected, raw)
        check("containment_allows_relative",
              mod.workspace_path(tmp_ws, "xinfer/fixtures/x.xsh").is_relative_to(tmp_ws.resolve()), "")
    finally:
        server.shutdown()
        server.server_close()
    result = {"ok": not failed, "checks_total": len(checks),
              "checks_failed": sum(1 for c in checks if not c["ok"]),
              "checks": checks, "workdir": str(work) if args.keep else None}
    print(json.dumps(result, ensure_ascii=False, indent=1))
    if not args.keep and not failed:
        shutil.rmtree(work, ignore_errors=True)
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
