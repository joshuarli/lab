"""Selected, bounded refresh gates for the shipped stack.

List or plan gates without side effects, then run only the selected ones. A selector is a gate name or a tier
(edit, change, scenario). A Full gate runs only when named in --authorize-full as well as selected; no tier or
alias expands to one without that. Each gate runs in its own process group under its tier ceiling: a timeout, a
nonzero exit or a process left behind is a nonpass. Change and Scenario gates need the oMLX server already
serving the model; the gate never starts or stops it. Logs go to .work/tmp/gate/<UTC time>/.

    python3 lab/gate.py list
    python3 lab/gate.py plan edit serve-2k
    python3 lab/gate.py run edit
    python3 lab/gate.py run serve-2k --label RF-01
"""

import argparse
import dataclasses
import datetime
import json
import os
import pathlib
import re
import shlex
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from typing import Literal, TypedDict

from telemetry import battery_percent

REPO = pathlib.Path(__file__).resolve().parent.parent
LOG_ROOT = REPO / ".work" / "tmp" / "gate"
DEFAULT_URL = "http://127.0.0.1:8000/v1"
MIN_VALID_AC_WATTS = 60
KILL_GRACE_S = 5.0

Tier = Literal["edit", "change", "scenario", "full"]
TIERS: tuple[Tier, ...] = ("edit", "change", "scenario", "full")
SELECTABLE_TIERS = frozenset(TIERS) - {"full"}
Status = Literal["pass", "fail", "timeout", "leaked", "blocked"]


@dataclasses.dataclass(frozen=True)
class Context:
    model: str
    label: str
    url: str


@dataclasses.dataclass(frozen=True)
class Gate:
    name: str
    tier: Tier
    ceiling_s: float
    needs_server: bool
    summary: str
    argv: Callable[[Context], list[str]]
    cwd: pathlib.Path = REPO


def shipped_model() -> str:
    settings = json.loads((REPO / "fx" / "settings.json").read_text(encoding="utf-8"))
    return settings["models"][settings["provider"]]


SHELL_SCRIPTS = ("setup.sh", "bin/build-omlx", "bin/serve", "bin/stop", "bin/status", "bin/fx")
LAB_TESTS = ("test_gate.py", "test_omlx_build.py", "test_runner.py", "test_telemetry.py")
TASK_PY = REPO / ".work" / "venv-task" / "bin" / "python"

GATES: tuple[Gate, ...] = (
    Gate("shell-syntax", "edit", 60, False, "sh -n on setup.sh and bin/ scripts",
         lambda c: ["/bin/sh", "-c", 'for f; do /bin/sh -n "$f" || exit 1; done', "sh", *SHELL_SCRIPTS]),
    Gate("lab-unit", "edit", 60, False, "gate, runner and telemetry unit tests with the task venv",
         lambda c: [str(TASK_PY), "-m", "pytest", "-q", *LAB_TESTS], cwd=REPO / "lab"),
    Gate("grading-unit", "edit", 60, False, "coding grader tests against the frozen task fixture",
         lambda c: [str(TASK_PY), "-m", "pytest", "-q", "test_grading.py"], cwd=REPO / "lab"),
    Gate("serve-2k", "change", 180, True, "one lane: 2K fresh prefill, cached follow-up, 128-token decode",
         lambda c: [sys.executable, "lab/serve_probe.py", c.model, "--url", c.url, "--lanes", "1",
                    "--tokens", "2000", "--decode-tokens", "128", "--label", c.label]),
    Gate("c2-8k", "change", 180, True, "8K cold/warm needle retrieval with 1 s footprint sampling",
         lambda c: [sys.executable, "lab/c2_probe.py", c.model, "--url", c.url, "--tokens", "8000",
                    "--label", c.label, "--sample-interval", "1"]),
    Gate("scheduler-8k", "change", 180, True, "short latency and stream gaps during 8K prefill",
         lambda c: [sys.executable, "lab/serve_probe.py", c.model, "--url", c.url, "--scheduler",
                    "--label", c.label]),
    Gate("c2-64k-mixed", "scenario", 1200, True, "64K cold prefill with a concurrent short request",
         lambda c: [sys.executable, "lab/c2_probe.py", c.model, "--url", c.url, "--tokens", "64000",
                    "--concurrent-short", "--label", c.label, "--sample-interval", "1"]),
    Gate("coding-all", "full", 14400, True, "historical control disabled pending agent and patch containment",
         lambda c: [sys.executable, "lab/coding.py", "run", c.label, "--model", c.model, "--require-all"]),
)


class SelectionError(ValueError):
    pass


def select(gates: Sequence[Gate], selectors: Sequence[str], authorized_full: Sequence[str]) -> list[Gate]:
    by_name = {gate.name: gate for gate in gates}
    if not selectors:
        raise SelectionError("no gates selected; name gates or tiers (see list)")
    chosen: list[Gate] = []
    for selector in selectors:
        if selector in by_name:
            matches = [by_name[selector]]
        elif selector in SELECTABLE_TIERS:
            matches = [gate for gate in gates if gate.tier == selector]
        elif selector == "full":
            raise SelectionError("the full tier is not selectable; name each Full gate and pass --authorize-full NAME")
        else:
            raise SelectionError(f"unknown selector {selector!r}; known gates: {', '.join(by_name)}; "
                                 f"tiers: {', '.join(sorted(SELECTABLE_TIERS))}")
        chosen += [gate for gate in matches if gate not in chosen]
    if not chosen:
        raise SelectionError(f"selectors {list(selectors)} match no gates")
    for name in authorized_full:
        if name not in by_name or by_name[name].tier != "full":
            raise SelectionError(f"--authorize-full {name!r} is not a Full gate")
        if by_name[name] not in chosen:
            raise SelectionError(f"--authorize-full {name!r} is not selected")
    unauthorized = [gate.name for gate in chosen if gate.tier == "full" and gate.name not in authorized_full]
    if unauthorized:
        raise SelectionError(f"Full gates need --authorize-full NAME for each: {', '.join(unauthorized)}")
    return chosen


def describe(gate: Gate, context: Context) -> dict:
    return {"gate": gate.name, "tier": gate.tier, "ceiling_s": gate.ceiling_s, "needs_server": gate.needs_server,
            "cwd": str(gate.cwd), "command": shlex.join(gate.argv(context)), "summary": gate.summary}


def serving_models(url: str) -> list[str]:
    with urllib.request.urlopen(url + "/models", timeout=5) as response:
        return [entry["id"] for entry in json.load(response)["data"]]


def server_block_reason(url: str, model: str) -> str | None:
    try:
        models = serving_models(url)
    except (OSError, urllib.error.URLError, ValueError, KeyError) as exc:
        return f"oMLX is not serving {url}: {exc}"
    if model not in models:
        return f"{url} does not serve {model!r}; it serves {models}"
    return None


class HostSample(TypedDict):
    ac_watts: int | None
    battery_percent: int | None
    on_ac: bool
    thermal_clear: bool
    gpu_percent: int | None


def parse_host(ac: str, batt: str, therm: str, gpu: str) -> HostSample:
    watts = re.search(r"^\s*Wattage\s*=\s*(\d+)W?\s*$", ac, re.MULTILINE)
    utilization = re.findall(r'"Device Utilization %"\s*=\s*(\d+)\s*(?=[,}]|$)', gpu)
    percent = battery_percent(batt)
    state = re.search(r"\d+%;\s*(charging|charged|AC attached|finishing charge|not charging)(?:;|\s+present:)", batt)
    clear = therm.strip().splitlines() == [
        "Note: No thermal warning level has been recorded",
        "Note: No performance warning level has been recorded",
        "Note: No CPU power status has been recorded",
    ]
    return {"ac_watts": int(watts[1]) if watts else None,
            "battery_percent": percent if percent is not None and percent <= 100 else None,
            "on_ac": batt.startswith("Now drawing from 'AC Power'") and state is not None
                     and "discharging" not in batt.lower(),
            "thermal_clear": clear, "gpu_percent": max(map(int, utilization), default=None)}


def sample_host() -> HostSample:
    def read(*command: str) -> str:
        try:
            return subprocess.check_output(command, text=True, timeout=3, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            return ""

    ac = read("/usr/bin/pmset", "-g", "ac")
    batt = read("/usr/bin/pmset", "-g", "batt")
    therm = read("/usr/bin/pmset", "-g", "therm")
    gpu = read("/usr/sbin/ioreg", "-r", "-c", "IOAccelerator", "-d", "1")
    return parse_host(ac, batt, therm, gpu)


def timing_valid(sample: HostSample) -> bool:
    return ((sample["ac_watts"] or 0) >= MIN_VALID_AC_WATTS and sample["on_ac"]
            and sample["battery_percent"] is not None and sample["thermal_clear"]
            and sample["gpu_percent"] is not None and sample["gpu_percent"] <= 5)


def group_alive(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)
    except (ProcessLookupError, PermissionError):
        # macOS killpg reports EPERM instead of ESRCH when only unreaped zombies remain in the group.
        return False
    return True


def terminate_group(pgid: int) -> None:
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(pgid, sig)
        except (ProcessLookupError, PermissionError):
            return
        deadline = time.monotonic() + KILL_GRACE_S
        while time.monotonic() < deadline:
            if not group_alive(pgid):
                return
            time.sleep(0.05)


def run_gate(gate: Gate, context: Context, log_dir: pathlib.Path) -> dict:
    stdout_path = log_dir / f"{gate.name}.out"
    stderr_path = log_dir / f"{gate.name}.err"
    started = time.monotonic()
    with stdout_path.open("wb") as out, stderr_path.open("wb") as err:
        process = subprocess.Popen(gate.argv(context), cwd=gate.cwd, stdin=subprocess.DEVNULL, stdout=out,
                                   stderr=err, start_new_session=True)
        status: Status
        try:
            code = process.wait(timeout=gate.ceiling_s)
        except subprocess.TimeoutExpired:
            terminate_group(process.pid)
            code = process.wait()
            status = "timeout"
        except BaseException:
            terminate_group(process.pid)
            process.wait()
            raise
        else:
            if group_alive(process.pid):
                terminate_group(process.pid)
                status = "leaked"
            else:
                status = "pass" if code == 0 else "fail"
    return {"gate": gate.name, "tier": gate.tier, "status": status, "exit_code": code,
            "seconds": round(time.monotonic() - started, 2), "ceiling_s": gate.ceiling_s,
            "stdout": str(stdout_path), "stderr": str(stderr_path)}


def run_selected(gates: Sequence[Gate], context: Context, log_root: pathlib.Path) -> int:
    log_dir = log_root / datetime.datetime.now(datetime.UTC).strftime("%Y%m%dT%H%M%SZ")
    log_dir.mkdir(parents=True, exist_ok=False)
    server_block = server_block_reason(context.url, context.model) if any(g.needs_server for g in gates) else None
    host = sample_host()
    print(json.dumps({"event": "preflight", "log_dir": str(log_dir), "model": context.model, "url": context.url,
                      "label": context.label, **host,
                      "perf_valid": timing_valid(host),
                      "server_block": server_block, "gates": [g.name for g in gates]}), flush=True)
    results = []
    for gate in gates:
        if gate.needs_server and server_block:
            result = {"gate": gate.name, "tier": gate.tier, "status": "blocked", "reason": server_block}
        else:
            before = sample_host() if gate.needs_server else None
            result = run_gate(gate, context, log_dir)
            if before:
                after = sample_host()
                result.update(before=before, after=after,
                              perf_valid=result["status"] == "pass" and timing_valid(before) and timing_valid(after)
                              and after["battery_percent"] >= before["battery_percent"])
        results.append(result)
        print(json.dumps(result), flush=True)
    failed = [r["gate"] for r in results if r["status"] != "pass"]
    print(json.dumps({"event": "summary", "passed": len(results) - len(failed), "nonpass": failed}), flush=True)
    return 1 if failed else 0


def main(argv: Sequence[str] | None = None, gates: Sequence[Gate] = GATES, log_root: pathlib.Path = LOG_ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="print every gate, one JSON object per line")
    for name, text in (("plan", "print the selected gates and commands without running them"),
                       ("run", "run the selected gates in order")):
        command = sub.add_parser(name, help=text)
        command.add_argument("selectors", nargs="*", help="gate names or tiers: edit, change, scenario")
        command.add_argument("--authorize-full", action="append", default=[], metavar="NAME",
                             help="authorize one named Full gate; repeat per gate")
        command.add_argument("--model", default=None, help="oMLX model id (default: the model in fx/settings.json)")
        command.add_argument("--label", default="gate", help="label passed to probes and used as the coding run id")
        command.add_argument("--url", default=DEFAULT_URL, help="OpenAI-compatible base URL")
    args = parser.parse_args(argv)
    if args.command == "list":
        context = Context(model=shipped_model(), label="gate", url=DEFAULT_URL)
        for gate in gates:
            print(json.dumps(describe(gate, context)))
        return 0
    try:
        chosen = select(gates, args.selectors, args.authorize_full)
    except SelectionError as exc:
        parser.error(str(exc))
    context = Context(model=args.model or shipped_model(), label=args.label, url=args.url.rstrip("/"))
    if any(g.name == "coding-all" for g in chosen) and context.url != DEFAULT_URL:
        parser.error("coding-all uses the local FX endpoint")
    if args.command == "plan":
        for gate in chosen:
            print(json.dumps(describe(gate, context)))
        print(json.dumps({"event": "plan", "gates": len(chosen),
                          "ceiling_total_s": sum(g.ceiling_s for g in chosen),
                          "needs_server": any(g.needs_server for g in chosen)}))
        return 0
    if any(g.name == "coding-all" for g in chosen):
        parser.error("coding-all lacks containment for agents and patches")
    return run_selected(chosen, context, log_root)


if __name__ == "__main__":
    def _on_signal(signum: int, _frame: object) -> None:
        raise KeyboardInterrupt(signum)

    signal.signal(signal.SIGTERM, _on_signal)
    try:
        raise SystemExit(main())
    except KeyboardInterrupt as exc:
        signum = exc.args[0] if exc.args and isinstance(exc.args[0], int) else signal.SIGINT
        print(f"gate: interrupted by signal {signum}; stopped active gate", file=sys.stderr, flush=True)
        signal.signal(signum, signal.SIG_DFL)
        os.kill(os.getpid(), signum)
