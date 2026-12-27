#!/usr/bin/env python3
"""Paired call-count sweep over one compiled leaf, interpreted vs native.

Runs `xsh leaf.xsh COUNT` and `native-program COUNT` alternately for each
count and round, recording wall time, child user/sys CPU time, the host load
average, the printed checksum and (native arm) the `xsh-native-boundary
calls=.. ns=..` counter line from stderr.
"""

import argparse
import hashlib
import os
import re
import resource
import subprocess
import sys
import time

BOUNDARY = re.compile(r"xsh-native-boundary calls=(\d+) ns=(\d+)")


def run(command, env):
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.monotonic()
    result = subprocess.run(command, capture_output=True, env=env, timeout=3600)
    wall = time.monotonic() - start
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    user = after.ru_utime - before.ru_utime
    sys = after.ru_stime - before.ru_stime
    return result, wall, user, sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--xsh", required=True)
    parser.add_argument("--native", required=True)
    parser.add_argument("--script", required=True)
    parser.add_argument("--counts", default="1,10,1000,100000,1000000")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    counts = [int(value) for value in options.counts.split(",")]
    rows = []
    for round_index in range(1, options.rounds + 1):
        for count in counts:
            load_before = os.getloadavg()[0]
            engines = [("interpreted", False), ("native", True)]
            if round_index % 2 == 0:
                engines.reverse()
            for engine, native in engines:
                env = dict(os.environ)
                if native:
                    command = [options.native, str(count)]
                    env["XSH_NATIVE_BOUNDARY_STATS"] = "1"
                else:
                    command = [options.xsh, options.script, str(count)]
                    env["XSH_PREPARED_CACHE"] = "off"
                result, wall, user, sys = run(command, env)
                stderr = result.stderr.decode("utf-8", "replace").strip()
                stdout = result.stdout.decode("utf-8", "replace").strip()
                calls = ns = ""
                if result.returncode != 0:
                    print(f"{engine} count {count} failed: {stderr[:400]}", file=sys.stderr)
                    sys.exit(1)
                if native:
                    match = BOUNDARY.search(stderr)
                    if match:
                        calls, ns = match.group(1), match.group(2)
                    else:
                        print(f"missing boundary line: {stderr}", file=sys.stderr)
                        sys.exit(1)
                rows.append((round_index, engine, count, f"{wall * 1000:.2f}", f"{user * 1000:.2f}",
                             f"{sys * 1000:.2f}", calls, ns, f"{load_before:.2f}", stdout,
                             result.returncode, hashlib.sha256(stdout.encode()).hexdigest()[:12]))
                print("\t".join(str(field) for field in rows[-1]), flush=True)
    os.makedirs(os.path.dirname(options.out), exist_ok=True)
    with open(options.out, "w") as handle:
        handle.write("round\tengine\tcount\twall_ms\tuser_ms\tsys_ms\tboundary_calls\tboundary_ns\tload1\toutput\tstatus\toutput_sha\n")
        for row in rows:
            handle.write("\t".join(str(field) for field in row) + "\n")


if __name__ == "__main__":
    main()
