#!/usr/bin/env python3
"""LAB16 actual eager sink replay; no source or product mutation."""
import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

BASE_MODES = {
    "xld": (0, {"local_count", "local_reference"}),
    "xts": (0, {"conflict_method", "conflict_getter", "conflict_setter", "retain_list"}),
    "fault-count": (3, {"late_projection_count"}),
    "fault-empty": (3, {"late_projection_empty"}),
    "fault-predicate": (3, {"late_predicate"}),
    "measure-xld": (0, {"repeat_local", "local_count"}),
    "measure-xld-zero": (0, {"repeat_local"}),
    "measure-xts": (0, {"repeat_conflict", "conflict_method", "conflict_getter", "conflict_setter"}),
    "measure-xts-zero": (0, {"repeat_conflict"}),
}
FIXTURES = {
    "main.o": "960efe52f2af5c51d2d258c6f7bf1fabdb9a8e1514aeb061c391ef22fefe8040",
    "answer.o": "917a73e45365bab257e91f2a9cbd4c04bd1e8c24864c77d8acde4e976e5fe59c",
    "sample-crel.o": "0ea153e879e5e121dddbc882b3efa1dc1ed5f7a127bd658222039758b20ece3c",
    "sample-rela.o": "c3a5928852a2aa194e39f5e68dcf5eeaee4a6a8d7020a9b32f4357c55eda7751",
}


def env_for(xld, interp, force=False, witness=False, stats=False):
    env = dict(os.environ)
    for key in ("XSH_MODULE_PATH", "XSH_INTERNAL_TEST_FORCE_FRAMES", "XSH_NATIVE_TEST_DISPATCH", "LAB16_STATS"):
        env.pop(key, None)
    env.update(LC_ALL="C", XSH_PREPARED_CACHE="off")
    if interp:
        env["XSH_MODULE_PATH"] = str(xld)
    if force:
        env["XSH_INTERNAL_TEST_FORCE_FRAMES"] = "1"
    if witness:
        env["XSH_NATIVE_TEST_DISPATCH"] = "1"
    if stats:
        env["LAB16_STATS"] = "1"
    return env


def normalize(stderr, exe, table, witness):
    calls, result = [], []
    for line in stderr.splitlines(keepends=True):
        if line.startswith(b"xsh-native-dispatch\t"):
            split = line.decode().rstrip("\n").split("\t")
            assert witness and len(split) == 3 and table.get(split[1]) == split[2] and split[2] not in calls
            calls.append(split[2])
        elif line.startswith(b"executable: "):
            assert line == f"executable: {exe}\n".encode(), line
            result.append(b"executable: <invoked program>\n")
        else:
            result.append(line)
    return b"".join(result), calls


def census(stderr):
    first, tail = stderr.decode().split("LAB16_BEFORE\n", 1)
    before, after = tail.split("LAB16_AFTER\n", 1)
    assert not first
    out = {}
    for name in ("malloc_count", "malloc_requested"):
        read = lambda body: int(re.search(r"(?m)^\s*" + name + r"\s+([0-9]+)\s*$", body)[1])
        out[name] = {"before": read(before), "after": read(after), "delta": read(after) - read(before)}
    assert all(v["delta"] >= 0 for v in out.values())
    return out


def main():
    ap = argparse.ArgumentParser()
    for name in ("interpreter", "script", "xld", "baseline", "candidate", "compiled", "out"):
        ap.add_argument(name, type=Path)
    a = ap.parse_args()
    a.out.mkdir(exist_ok=False)
    for name, sha in FIXTURES.items():
        assert hashlib.sha256((a.xld / "fixture" / name).read_bytes()).hexdigest() == sha
    pairs = re.findall(r'Native \{ index: (\d+), name: "([^"]+)", depth:', a.compiled.read_text())
    table = dict(pairs)
    assert len(table) == len(pairs) == len({name for _, name in pairs}) == 31
    results = {"compares": [], "allocator_census": []}

    def run(name, mode, exe, interp, force, witness, stats=False, alternate=False):
        files = ("sample-crel.o", "sample-rela.o") if alternate else ("main.o", "answer.o")
        args = [str(exe)] + ([str(a.script), "--"] if interp else []) + [mode] + [str(a.xld / "fixture" / f) for f in files]
        p = subprocess.run(args, env=env_for(a.xld, interp, force, witness, stats), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90)
        (a.out / (name + ".stdout")).write_bytes(p.stdout)
        (a.out / (name + ".stderr")).write_bytes(p.stderr)
        (a.out / (name + ".status")).write_text(str(p.returncode) + "\n")
        return p

    for scenario in [*BASE_MODES, "xld-alternate"]:
        alt = scenario == "xld-alternate"; mode = "xld" if alt else scenario
        expected, required = BASE_MODES[mode]
        anchor = run(scenario + ".interpreter", mode, a.interpreter, True, False, False, alternate=alt)
        assert anchor.returncode == expected
        if mode == "xld":
            first, empty = anchor.stdout.decode().splitlines()
            left, right = first.split(":")
            assert left == right and empty == "empty:0"
        if expected != 0:
            assert anchor.stdout == b"cleanup\n" and b"index-out-of-range" in anchor.stderr
        want = normalize(anchor.stderr, a.interpreter, table, False)[0]
        for arm, exe, interp, force, witness in [
            ("interpreter-forced", a.interpreter, True, True, False),
            ("base", a.baseline, False, False, False),
            ("base-observed", a.baseline, False, False, True),
            ("base-forced", a.baseline, False, True, True),
            ("candidate", a.candidate, False, False, False),
            ("candidate-observed", a.candidate, False, False, True),
            ("candidate-forced", a.candidate, False, True, True),
        ]:
            p = run(scenario + "." + arm, mode, exe, interp, force, witness, alternate=alt)
            err, calls = normalize(p.stderr, exe, table, witness)
            assert p.returncode == expected and p.stdout == anchor.stdout and err == want, (scenario, arm, p.returncode)
            if witness and not force:
                assert required <= set(calls), (scenario, arm, required, calls)
            if force:
                assert not calls
            results["compares"].append({"scenario": scenario, "arm": arm, "status": expected, "witnesses": calls})
    (a.out / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    for mode in ("measure-xld-zero", "measure-xld", "measure-xts-zero", "measure-xts"):
        expected = {"measure-xld-zero": b"0\n", "measure-xld": b"2000\n", "measure-xts-zero": b"0\n", "measure-xts": b"30000\n"}[mode]
        for repetition in range(3):
            order = [("base", a.baseline), ("candidate", a.candidate)]
            if repetition % 2:
                order.reverse()
            for arm, exe in order:
                p = run(f"stats.{mode}.{repetition}.{arm}", mode, exe, False, False, False, stats=True)
                assert p.returncode == 0 and p.stdout == expected
                results["allocator_census"].append({"mode": mode, "arm": arm, "repetition": repetition, "counts": census(p.stderr)})
    (a.out / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    print("semantic comparisons", len(results["compares"]), "allocator census", len(results["allocator_census"]))


if __name__ == "__main__":
    main()
