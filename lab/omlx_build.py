"""Inspect pinned oMLX environments without importing the server."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

LOCK = Path(__file__).resolve().parents[1] / "omlx.lock"
SITE = Path("lib/python3.11/site-packages")
KERNELS = Path("omlx/custom_kernels")


def hashes(site: Path) -> dict[str, str]:
    return {str(path.relative_to(site)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (site / KERNELS).rglob("*")
            if path.is_file() and path.suffix in {".so", ".dylib", ".metallib"}}


def verify(root: Path, commit: str, version: str) -> None:
    data = json.loads((root / "attestation.json").read_text())
    if (data["omlx_commit"] != commit or data["omlx_dirty"] is not False
            or version and data["omlx_version"] != version):
        raise ValueError("wrong or dirty oMLX build")
    kernels = data["native_kernels"]
    actual = hashes(root / SITE)
    if (not actual or actual != data["kernel_sha256"] or not kernels
            or not all(info["available"] is True for info in kernels.values())):
        raise ValueError("native kernel verification failed")
    frozen = subprocess.check_output(["uv", "pip", "freeze", "--quiet", "--python", root / "bin/python"],
                                     text=True).splitlines()
    if sorted(row for row in frozen if not row.startswith("omlx @ ")) != sorted(LOCK.read_text().splitlines()):
        raise ValueError("runtime differs from omlx.lock")
    if subprocess.check_output([root / "bin/omlx", "--version"], cwd="/", text=True).strip() != data["omlx_version"]:
        raise ValueError("oMLX executable version mismatch")


def publish(root: Path, dest: Path) -> None:
    link = dest.with_name(f".link-{uuid.uuid4().hex}")
    link.symlink_to(root.resolve(strict=True))
    try:
        os.replace(link, dest)
    finally:
        link.unlink(missing_ok=True)


def live_attestation(pid: str) -> tuple[str, str]:
    listeners = subprocess.check_output(["/usr/sbin/lsof", "-nP", "-iTCP:8000", "-sTCP:LISTEN", "-t"],
                                        text=True, stderr=subprocess.DEVNULL).split()
    if not pid.isdecimal() or set(listeners) != {pid}:
        raise ValueError("unmanaged listener")
    files = subprocess.check_output(["/usr/sbin/lsof", "-nP", "-p", pid, "-Fn"], text=True)
    marker = f"/{SITE / KERNELS}/"
    roots = {Path(line[1:].split(marker)[0]) for line in files.splitlines()
             if line.startswith("n/") and marker in line and line.endswith(".so")}
    root, = roots
    data = json.loads((root / "attestation.json").read_text())
    if data["omlx_dirty"] is not False:
        raise ValueError("dirty source")
    return data["omlx_version"], data["omlx_commit"]


def live_build(pid: str) -> str:
    version, commit = live_attestation(pid)
    return f"pid {pid}, omlx {version} ({commit[:12]})"


if __name__ == "__main__":
    command, *args = sys.argv[1:]
    try:
        if command == "live":
            print(live_build(*args))
        elif command == "verify":
            verify(Path(args[0]), *args[1:])
        elif command == "publish":
            publish(*map(Path, args))
        else:
            raise ValueError(command)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
