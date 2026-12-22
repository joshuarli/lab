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


def verify_model(root: Path, revision: str) -> None:
    download = root / ".cache/huggingface/download"
    files = {file.name for file in root.iterdir() if file.name != ".cache"}
    records = {file.name.removesuffix(".metadata"): file for file in download.glob("*.metadata")}
    if (files != records.keys() or "config.json" not in files
            or any(record.read_text().split("\n", 1)[0] != revision for record in records.values())):
        raise ValueError(f"unexpected {root.name} file inventory or revision")
    weights = {name for name in files if name.endswith(".safetensors")}
    index = root / "model.safetensors.index.json"
    expected = {"model.safetensors"}
    if index.exists():
        manifest = json.loads(index.read_text())
        if (not isinstance(manifest, dict) or not isinstance(manifest.get("weight_map"), dict)
                or not all(isinstance(name, str) for name in manifest["weight_map"].values())):
            raise ValueError(f"invalid {root.name} weight map")
        expected = set(manifest["weight_map"].values())
    if (not weights or weights != expected
            or any(not (root / name).is_file() or not (root / name).stat().st_size for name in weights)):
        raise ValueError(f"incomplete {root.name} weights")


def publish(root: Path, dest: Path) -> None:
    link = dest.with_name(f".link-{uuid.uuid4().hex}")
    link.symlink_to(root.resolve(strict=True))
    try:
        os.replace(link, dest)
    finally:
        link.unlink(missing_ok=True)


def owns_listener(pid: str, port: int) -> bool:
    try:
        listeners = subprocess.check_output(["/usr/sbin/lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"],
                                            text=True, stderr=subprocess.PIPE).split()
    except subprocess.CalledProcessError as exc:
        if exc.returncode == 1 and not exc.output and not exc.stderr:
            return False
        raise
    if not pid.isdecimal() or set(listeners) != {pid}:
        raise ValueError(f"port {port} has an unmanaged listener")
    return True


def live_attestation(pid: str, *, port: int = 8000) -> tuple[str, str]:
    if not owns_listener(pid, port):
        raise ValueError(f"no listener on port {port}")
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
        elif command == "listener":
            print("owned" if owns_listener(args[0], 8000) else "free")
        elif command == "verify":
            verify(Path(args[0]), *args[1:])
        elif command == "verify-model":
            verify_model(Path(args[0]), args[1])
        elif command == "publish":
            publish(*map(Path, args))
        else:
            raise ValueError(command)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
