#!/usr/bin/env python3
"""Matched control and allocator census oracle for the frozen LAB-15 experiment."""
import argparse
import json
import os
import re
import selectors
import signal
import subprocess
import time
from pathlib import Path

MODES = {"alias": 0, "shard": 0, "tail": 0, "fault": 3, "measure": 0, "measure-zero": 0}
REQUIRED = {"alias": "sort_run", "shard": "shard_order", "tail": "shard_order", "fault": "shard_order", "measure": "ownership_repeat", "measure-zero": "ownership_repeat"}


def common_env(force=False, witness=False, stats=False):
    env = dict(os.environ)
    for key in ("XSH_MODULE_PATH", "XSH_INTERNAL_TEST_FORCE_FRAMES", "XSH_NATIVE_TEST_DISPATCH", "LAB15_STATS"):
        env.pop(key, None)
    env.update(LC_ALL="C", XSH_PREPARED_CACHE="off")
    if force:
        env["XSH_INTERNAL_TEST_FORCE_FRAMES"] = "1"
    if witness:
        env["XSH_NATIVE_TEST_DISPATCH"] = "1"
    if stats:
        env["LAB15_STATS"] = "1"
    return env


def native_table(path):
    pairs = re.findall(r'Native \{ index: (\d+), name: "([^"]+)", depth:', path.read_text())
    assert len(pairs) == len(dict(pairs)) == len({name for _, name in pairs}) == 5
    return dict(pairs)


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


def command(exe, script, mode, interpreter):
    return [str(exe), str(script), "--", mode] if interpreter else [str(exe), mode]


def capture(exe, script, mode, env, interpreter, directory, stem):
    result = subprocess.run(command(exe, script, mode, interpreter), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    (directory / (stem + ".stdout")).write_bytes(result.stdout)
    (directory / (stem + ".stderr")).write_bytes(result.stderr)
    (directory / (stem + ".status")).write_text(str(result.returncode) + "\n")
    return result


def signal_control(exe, script, interpreter, table, directory, arm):
    process = subprocess.Popen(command(exe, script, "interrupt", interpreter), env=common_env(witness=not interpreter), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    observed = {"out": bytearray(), "err": bytearray()}
    selector = selectors.DefaultSelector()
    selector.register(process.stdout, selectors.EVENT_READ, "out")
    selector.register(process.stderr, selectors.EVENT_READ, "err")
    deadline = time.monotonic() + 15
    try:
        while time.monotonic() < deadline:
            if (interpreter and b"ready\n" in observed["out"]) or (not interpreter and re.search(rb"(?m)^xsh-native-dispatch\t[0-9]+\tshard_order\n", observed["err"])):
                break
            for key, _ in selector.select(timeout=.05):
                chunk = os.read(key.fileobj.fileno(), 4096)
                if not chunk:
                    selector.unregister(key.fileobj)
                observed[key.data].extend(chunk)
            if process.poll() is not None:
                raise AssertionError("workload exited before signal")
        else:
            raise AssertionError("did not observe owned process ready/native dispatch")
        # Interpreter has no native witness; do not claim exact async location.
        process.send_signal(signal.SIGTERM)
        stdout, stderr = process.communicate(timeout=15)
        observed["out"].extend(stdout); observed["err"].extend(stderr)
        out, err = bytes(observed["out"]), bytes(observed["err"])
        (directory / (arm + ".signal.stdout")).write_bytes(out)
        (directory / (arm + ".signal.stderr")).write_bytes(err)
        (directory / (arm + ".signal.status")).write_text(str(process.returncode) + "\n")
        _, calls = normalize(err, exe, table, not interpreter)
        assert out == b"ready\ncleanup\n" and process.returncode != 0, (arm, process.returncode, out)
        if not interpreter:
            assert "shard_order" in calls
        return {"status": process.returncode, "stdout": out.decode(), "witnesses": calls}
    finally:
        selector.close()
        if process.poll() is None:
            process.kill()
            stdout, stderr = process.communicate()
            observed["out"].extend(stdout); observed["err"].extend(stderr)
            (directory / (arm + ".signal.failed.stdout")).write_bytes(observed["out"])
            (directory / (arm + ".signal.failed.stderr")).write_bytes(observed["err"])
            (directory / (arm + ".signal.failed.status")).write_text(str(process.returncode) + "\n")


def stats_fields(stderr):
    text = stderr.decode()
    first, tail = text.split("LAB15_BEFORE\n", 1)
    before, after = tail.split("LAB15_AFTER\n", 1)
    assert not first
    out = {}
    for name in ("malloc_count", "malloc_requested"):
        read = lambda body: int(re.search(r"(?m)^\s*" + name + r"\s+([0-9]+)\s*$", body)[1])
        out[name] = {"before": read(before), "after": read(after), "delta": read(after) - read(before)}
    assert all(v["delta"] >= 0 for v in out.values())
    return out


def main():
    parser = argparse.ArgumentParser()
    for name in ("interpreter", "script", "baseline", "candidate", "compiled", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--resume-controls", type=Path)
    a = parser.parse_args()
    a.out.mkdir(exist_ok=False)
    table = native_table(a.compiled)
    result = {"comparisons": [], "interrupt": {}, "allocator_census": []}
    def recorded_or_run(exe, mode, env, interp, stem):
        if a.resume_controls is None:
            return capture(exe, a.script, mode, env, interp, a.out, stem)
        path = a.resume_controls / stem
        return subprocess.CompletedProcess([], int(Path(str(path) + ".status").read_text()), Path(str(path) + ".stdout").read_bytes(), Path(str(path) + ".stderr").read_bytes())
    for mode, code in MODES.items():
        anchor = recorded_or_run(a.interpreter, mode, common_env(), True, mode + ".interpreter")
        assert anchor.returncode == code
        want = normalize(anchor.stderr, a.interpreter, table, False)[0]
        for arm, exe, force, witness, interp in [
            ("forced-interpreter", a.interpreter, True, False, True),
            ("baseline", a.baseline, False, False, False),
            ("baseline-observed", a.baseline, False, True, False),
            ("baseline-forced", a.baseline, True, True, False),
            ("candidate", a.candidate, False, False, False),
            ("candidate-observed", a.candidate, False, True, False),
            ("candidate-forced", a.candidate, True, True, False),
        ]:
            observed = recorded_or_run(exe, mode, common_env(force, witness), interp, mode + "." + arm)
            err, calls = normalize(observed.stderr, exe, table, witness)
            assert observed.returncode == code and observed.stdout == anchor.stdout and err == want, (mode, arm, observed.returncode)
            if witness and not force:
                assert REQUIRED[mode] in calls, (mode, arm, calls)
            if force:
                assert not calls, (mode, arm, calls)
            result["comparisons"].append({"mode": mode, "arm": arm, "status": code, "witnesses": calls})
    for mode in ("measure-zero", "measure"):
        expected = b"0\n" if mode == "measure-zero" else b"120000\n"
        for repetition in range(3):
            # AB then BA then AB; repeated same-product arm samples are a noise control.
            order = [("baseline", a.baseline), ("candidate", a.candidate)]
            if repetition % 2:
                order.reverse()
            for arm, exe in order:
                p = capture(exe, a.script, mode, common_env(stats=True), False, a.out, f"stats.{mode}.{repetition}.{arm}")
                assert p.returncode == 0 and p.stdout == expected
                result["allocator_census"].append({"mode": mode, "repetition": repetition, "arm": arm, "counts": stats_fields(p.stderr)})
    (a.out / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    # Preserve successful semantic/census receipt before separate signal control.
    arms = [("baseline", a.baseline), ("candidate", a.candidate)]
    if a.resume_controls is None:
        arms.insert(0, ("interpreter", a.interpreter))
    else:
        result["interrupt_interpreter"] = "unqualified: readiness not observable through piped interpreter stdout"
    for arm, exe in arms:
        result["interrupt"][arm] = signal_control(exe, a.script, arm == "interpreter", table, a.out, arm)
        (a.out / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    assert len({value["status"] for value in result["interrupt"].values()}) == 1
    print("comparisons", len(result["comparisons"]), "allocator_census", len(result["allocator_census"]), "interrupt", result["interrupt"])


if __name__ == "__main__":
    main()
