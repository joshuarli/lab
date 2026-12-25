"""Offline LAB-2 fixture gate. No engine, model runner or network mode."""

import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import tempfile
from hashlib import sha256

from oracle import TASKS, vectors

ROOT = Path(__file__).resolve().parent
BASELINE = ROOT / "baseline.json"
IMAGE = "alpine@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e"
TOOLS = {
    "xsh": "f5078fac8cb23afba9dc453ddc77bef3b463e0a7a53e11c3c7b7c4d174018863",
    "xsht": "11311e08d4c02de4b46174353ad68c13e5b9257cacae9766ba5ef8eb9b652455",
}
PUBLIC = b"LAB-2"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT.parent, text=True).strip()


def ledger():
    raw = (ROOT / "cases.txt").read_bytes()
    require(sha256(raw).hexdigest() == "fd1de2dbb432e575e5282d2720289a03ecee7c42ef27110b36958152c2f5d325",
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


def corpus(seed):
    rows = list(vectors(seed))
    if seed == PUBLIC:
        digest = sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()
        require(digest == "264e707acee781968e9a12af4e2271687e0012749a02245bbff5f0d23267f53a",
                "reference failure: public oracle changed")
    require({name for name, _, _ in rows} == TASKS.keys(), "incomplete oracle")
    return rows


def source(name):
    path = ROOT / "fixtures" / f"{name}.xsh"
    require(not path.parent.is_symlink() and not path.is_symlink() and path.is_file(),
            f"missing or linked {path}")
    require(path.stat().st_size <= 16384, "oversized fixture module")
    return path.read_bytes()


def harness(name, inputs):
    signature = TASKS[name][0]
    args = ", ".join(field.split(":")[0] for field in signature.split(", "))
    lines = ["use unit", f"pure checked({signature}) -> List[Int] {{ unit.{name}({args}) }}"]
    for values in inputs:
        params = ", ".join(json.dumps(value) for value in values)
        lines.append(f"print (json.encode(checked({params}))?)")
    return "\n".join(lines) + "\n"


def run(directory, seconds=10):
    name = "xinfer-" + secrets.token_hex(10)
    command = [
        "docker", "run", "--pull=never", "--rm", "--name", name,
        "--network=none", "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--user=65534:65534", "--pids-limit=16", "--memory=128m", "--cpus=1",
        "--tmpfs=/tmp:noexec,nosuid,nodev,size=1m", "--ulimit", "fsize=65536:65536",
        "-v", f"{directory}:/kit:ro", "-w", "/kit", IMAGE, "sh", "-c",
        "timeout 5 ./xsht check main.xsh >/tmp/check 2>&1 || { cat /tmp/check >&2; exit 1; }; "
        f"timeout {seconds} ./xsh main.xsh >/tmp/out 2>/tmp/err || {{ cat /tmp/err >&2; exit 1; }}; "
        "test ! -s /tmp/err && cat /tmp/out",
    ]
    try:
        result = subprocess.run(command, capture_output=True, timeout=seconds+12)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], timeout=10, check=False)
        raise
    require(result.returncode == 0, f"isolated check/run failed: {result.stderr[:1600]!r}")
    return result.stdout


def evaluate(name, module, rows):
    inputs, answers = zip(*[(i, a) for n, i, a in rows if n == name])
    tmp = ROOT.parent / ".work/tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    tools = Path(os.environ.get("XINFER_TOOLS", tmp / "xinfer-tools"))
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


def compare(name, output, answers):
    lines = output.splitlines()
    require(len(lines) == len(answers) > 0, f"{name}: missing or extra rows")
    for index, (line, answer) in enumerate(zip(lines, answers)):
        require(line == json.dumps(answer, separators=(",", ":")).encode(),
                f"{name} row {index}: incorrect result")


def verify(names, baseline, rows):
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["status", "next", "check", "ratchet"])
    action = parser.parse_args().action
    unit = os.environ.get("UNIT", "")
    require(not unit or unit in TASKS and action in ("check", "ratchet"), "invalid UNIT")
    cases = ledger()
    rows = corpus(PUBLIC)
    saved = git("show", "HEAD:xinfer/baseline.json")
    require(BASELINE.read_text().strip() == saved, "baseline differs from HEAD")
    baseline = json.loads(saved)
    require(baseline.keys() <= TASKS.keys(), "unknown accepted unit")
    if action in ("next", "status"):
        for name, digest in baseline.items():
            require(sha256(source(name)).hexdigest() == digest, f"repair {name} first")
        if action == "status":
            for key, name in cases.items():
                state = "recorded" if name in baseline else "blocked" if "/boundary/" in key else "untested"
                print(key, state)
            print(f"fixture units {len(baseline)}/{len(TASKS)}, native passes 0, total identities {len(cases)}")
            return
        print("XINF-0", git("rev-parse", "HEAD"), "read xinfer/README.md before claiming")
        for name, (signature, task) in TASKS.items():
            if name not in baseline:
                print(f"0/fixture/{name} only xinfer/fixtures/{name}.xsh\n"
                      f"export pure {name}({signature}) -> List[Int]\n{task}\n"
                      f"make xinfer-check UNIT={name}")
        print("Stop at native boundary. No Metal, checkpoint or optimization.")
        return
    names = [n for n in TASKS if n in baseline or n == unit]
    if action == "check":
        verify(names, baseline, rows)
        return
    require(unit and unit not in baseline, "ratchet needs one new UNIT")
    path = f"xinfer/fixtures/{unit}.xsh"
    require(git("diff", "--cached", "--name-only") == path and not git("diff", "--name-only"),
            "stage only the new module in a clean integration tree")
    require(git("ls-files", "-s", path).startswith("100644 "), "expected regular source")
    verified = verify(names, baseline, rows + corpus(secrets.token_bytes(32)))
    require(sha256(subprocess.check_output(["git", "show", ":" + path])).hexdigest() == verified[unit],
            "staged source differs")
    BASELINE.write_text(json.dumps(verified, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error))
