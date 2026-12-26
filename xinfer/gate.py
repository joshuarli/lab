"""Offline LAB-2 fixture gate. No engine, model runner or network mode."""

import argparse
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import sys
import tempfile
from enum import StrEnum
from hashlib import sha256

from oracle import TASKS, Vector, vectors

ROOT = Path(__file__).resolve().parent
BASELINE = ROOT / "baseline.json"
IMAGE = "alpine@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e"
TOOLS = {
    "xsh": "f5078fac8cb23afba9dc453ddc77bef3b463e0a7a53e11c3c7b7c4d174018863",
    "xsht": "11311e08d4c02de4b46174353ad68c13e5b9257cacae9766ba5ef8eb9b652455",
}
PUBLIC = b"LAB-2"


def require(ok: object, message: str) -> None:
    if not ok:
        raise ValueError(message)


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT.parent, text=True).strip()


def ledger() -> dict[str, str | None]:
    raw = (ROOT / "cases.txt").read_bytes()
    require(sha256(raw).hexdigest() == "5325f8af180b4c178ea4780ef2884041edd7da65cad0de128d172a791d9a918e",
            "case ledger changed")
    cases = {}
    for line in raw.decode().splitlines():
        stage, profile, *names = line.split()
        for name in names:
            key = f"{stage}/{profile}/{name}"
            require(key not in cases, key)
            cases[key] = name if profile == "fixture" else None
    require([name for name in cases.values() if name] == list(TASKS), "fixture set changed")
    return cases


def corpus(seed: bytes) -> list[Vector]:
    metadata = (ROOT / "glimmer.json").read_bytes()
    require(sha256(metadata).hexdigest() == "c4892adc96284bf4bdc0fa53d43094114bc821410e065c5585fbb9e805b2c6c4",
            "Glimmer metadata changed")
    rows = list(vectors(seed))
    if seed == PUBLIC:
        digest = sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()
        require(digest == "264e707acee781968e9a12af4e2271687e0012749a02245bbff5f0d23267f53a",
                "reference failure: public oracle changed")
    require({name for name, _, _ in rows} == TASKS.keys(), "incomplete oracle")
    return rows


def source(name: str) -> bytes:
    path = ROOT / "fixtures" / f"{name}.xsh"
    require(not path.parent.is_symlink() and not path.is_symlink() and path.is_file(),
            f"missing or linked {path}")
    require(path.stat().st_size <= 16384, "oversized fixture module")
    return path.read_bytes()


def harness(name: str, inputs: tuple[list[int | list[int]], ...]) -> str:
    signature = TASKS[name][0]
    args = ", ".join(field.split(":")[0] for field in signature.split(", "))
    lines = ["use unit", f"pure checked({signature}) -> List[Int] {{ unit.{name}({args}) }}"]
    for values in inputs:
        params = ", ".join(json.dumps(value) for value in values)
        lines.append(f"print (json.encode(checked({params}))?)")
    return "\n".join(lines) + "\n"


def run(directory: Path, seconds: int = 10) -> bytes:
    name = "xinfer-" + secrets.token_hex(10)
    command = [
        "docker", "run", "--pull=never", "--rm", "--name", name,
        "--network=none", "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--user=65534:65534", "--pids-limit=16", "--memory=128m", "--cpus=1",
        "--tmpfs=/tmp:noexec,nosuid,nodev,size=1m", "--ulimit", "fsize=65536:65536",
        "-v", f"{directory}:/kit:ro", "-w", "/kit", IMAGE, "sh", "-c",
        "timeout 5 ./xsht check main.xsh >/tmp/check 2>&1 || { cat /tmp/check >&2; exit 1; }; "
        f"timeout {seconds} ./xsh main.xsh >/tmp/out 2>/tmp/err || {{ echo runtime rejected >&2; cat /tmp/err >&2; exit 1; }}; "
        "test ! -s /tmp/err && cat /tmp/out",
    ]
    try:
        result = subprocess.run(command, capture_output=True, timeout=seconds+12)
    except (KeyboardInterrupt, subprocess.TimeoutExpired):
        subprocess.run(["docker", "rm", "-f", name], timeout=10, check=False)
        raise
    require(result.returncode == 0, f"isolated check/run failed: {result.stderr[:1600]!r}")
    return result.stdout


def evaluate(name: str, module: bytes, rows: list[Vector]) -> None:
    inputs, answers = zip(*[(i, a) for n, i, a in rows if n == name])
    tmp = ROOT.parent / ".work/tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    primary = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")).parent
    tools = primary / ".work/tmp/xinfer-tools"
    require(tools.is_dir(), f"missing {tools}. Follow xinfer/README.md setup")
    with tempfile.TemporaryDirectory(dir=tmp) as folder:
        kit = Path(folder)
        kit.chmod(0o755)
        for tool, digest in TOOLS.items():
            binary = (tools / tool).read_bytes()
            require(sha256(binary).hexdigest() == digest, f"wrong {tool} pin")
            (kit / tool).write_bytes(binary)
            (kit / tool).chmod(0o755)
        (kit / "unit.xsh").write_bytes(module)
        (kit / "main.xsh").write_text(harness(name, inputs))
        for file in ("unit.xsh", "main.xsh"):
            (kit / file).chmod(0o644)
        output = run(kit)
    compare(name, output, answers)


def compare(name: str, output: bytes, answers: tuple[list[int], ...]) -> None:
    lines = output.splitlines()
    require(len(lines) == len(answers) > 0, f"{name}: missing or extra rows")
    wrong = [i for i, (line, answer) in enumerate(zip(lines, answers, strict=True))
             if line != json.dumps(answer, separators=(",", ":")).encode()]
    if wrong:
        raise ValueError(f"{name}: incorrect result on {len(wrong)}/{len(lines)} rows, first index {wrong[0]}")


def verify(names: list[str], baseline: dict[str, str], rows: list[Vector]) -> dict[str, str]:
    require(names and baseline.keys() <= set(names), "empty selection or lost accepted identity")
    verified = {}
    for name in names:
        module = source(name)
        digest = sha256(module).hexdigest()
        require(baseline.get(name, digest) == digest, f"stale accepted module: {name}")
        evaluate(name, module, rows)
        verified[name] = digest
        print(f"0/fixture/{name} passed")
    return verified


class Action(StrEnum):
    STATUS = "status"
    NEXT = "next"
    CHECK = "check"
    RATCHET = "ratchet"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Use make xinfer-status for recorded coverage, make xinfer-next for work, "
        "make xinfer-check UNIT=layout for a candidate plus regressions, or "
        "make xinfer-ratchet UNIT=layout for coordinator acceptance. "
        "Uses .work/tmp/xinfer-tools in the primary checkout. Ctrl-C cancels the current run "
        "and preserves committed state (SIGINT, shell 130). A second interrupt may force exit."
    ))
    parser.add_argument("action", type=Action, choices=list(Action), help="offline operation")
    if len(sys.argv) == 1:
        parser.print_help()
        return
    action = parser.parse_args().action
    unit = os.environ.get("UNIT", "")
    require(not unit or unit in TASKS and action in (Action.CHECK, Action.RATCHET), "invalid UNIT")
    cases = ledger()
    rows = corpus(PUBLIC)
    saved = git("show", "HEAD:xinfer/baseline.json")
    require(BASELINE.read_text().strip() == saved, "baseline differs from HEAD")
    baseline = json.loads(saved)
    require(isinstance(baseline, dict) and baseline.keys() <= TASKS.keys()
            and all(isinstance(v, str) for v in baseline.values()), "invalid accepted units")
    if action in (Action.NEXT, Action.STATUS):
        for name, digest in baseline.items():
            require(sha256(source(name)).hexdigest() == digest, f"repair {name} first")
        if action == Action.STATUS:
            for key, name in cases.items():
                state = "recorded" if name in baseline else "manual: make xinfer-native-check" if "/boundary/" in key else "untested"
                print(key, state)
            print(f"fixture units {len(baseline)}/{len(TASKS)}, native proof separate, total identities {len(cases)}")
            return
        print("XINF-0", git("rev-parse", "HEAD"), "read xinfer/README.md before claiming")
        print("XSH 5490e600, offline fixtures only. Two attempts without progress, then stop.")
        for name, (signature, task) in TASKS.items():
            if name not in baseline:
                print(f"0/fixture/{name} only xinfer/fixtures/{name}.xsh\n"
                      f"export pure {name}({signature}) -> List[Int]\n{task}\n"
                      f"make xinfer-check UNIT={name}")
        print("Coordinator verifies the CPU boundary with make xinfer-native-check. Stop before XINF-1.")
        return
    names = [n for n in TASKS if n in baseline or n == unit]
    extras = {p.name for p in (ROOT / "fixtures").iterdir()} - {f"{n}.xsh" for n in names}
    require(not extras, f"unselected fixture files: {sorted(extras)}. Check exactly one new UNIT.")
    if action == Action.CHECK:
        verify(names, baseline, rows)
        return
    require(unit and unit not in baseline, "ratchet needs one new UNIT")
    path = f"xinfer/fixtures/{unit}.xsh"
    require(git("diff", "--cached", "--name-only") == path and not git("diff", "--name-only"),
            "stage only the new module in a clean integration tree")
    require(git("ls-files", "-s", path).startswith("100644 "), "expected regular source")
    seed = secrets.token_bytes(32)
    try:
        verified = verify(names, baseline, rows + corpus(seed))
    except (ValueError, OSError, subprocess.SubprocessError):
        print(f"Reviewer only, failed draw seed {seed.hex()}", file=sys.stderr)
        raise
    require(sha256(subprocess.check_output(["git", "show", ":" + path])).hexdigest() == verified[unit],
            "staged source differs")
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        pending = Path(folder) / BASELINE.name
        pending.write_text(json.dumps(verified, indent=2, sort_keys=True) + "\n")
        pending.replace(BASELINE)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Interrupted. Committed state preserved. Rerun the gate.", file=sys.stderr)
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        signal.raise_signal(signal.SIGINT)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error))
