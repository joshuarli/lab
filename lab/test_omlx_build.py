import json
from pathlib import Path
import subprocess

import pytest

import omlx_build as build


def test_live_tracks_listener_mapping_after_switch(tmp_path: Path, monkeypatch):
    old, new = tmp_path / "old", tmp_path / "new"
    old.mkdir()
    new.mkdir()
    current = tmp_path / "current"
    build.publish(old, current)
    (old / "attestation.json").write_text(json.dumps(
        dict(omlx_commit="old", omlx_version="1", omlx_dirty=False)))
    mapped = old / build.SITE / build.KERNELS / "attention/_ext.so"
    monkeypatch.setattr(subprocess, "check_output", lambda cmd, **kw: "42\n" if "-t" in cmd else f"n{mapped}\n")
    build.publish(new, current)
    assert current.resolve() == new
    assert build.live_build("42") == "pid 42, omlx 1 (old)"
    with pytest.raises(ValueError):
        build.live_build("41")


def test_reuse_checks_full_lock_and_artifacts(tmp_path: Path, monkeypatch):
    lock = tmp_path / "lock"
    lock.write_text("pkg==1\n")
    monkeypatch.setattr(build, "LOCK", lock)
    monkeypatch.setattr(subprocess, "check_output", lambda cmd, **kw: "pkg==1\nomlx @ file:///src\n"
                        if cmd[0] == "uv" else "1\n")
    site = tmp_path / build.SITE
    kernel = site / build.KERNELS / "attention/_ext.so"
    kernel.parent.mkdir(parents=True)
    kernel.write_bytes(b"good")
    (tmp_path / "attestation.json").write_text(json.dumps(dict(
        omlx_commit="pin", omlx_version="1", omlx_dirty=False, kernel_sha256=build.hashes(site),
        native_kernels={"attention": {"available": True}})))
    build.verify(tmp_path, "pin", "1")
    lock.write_text("pkg==2\n")
    with pytest.raises(ValueError, match="lock"):
        build.verify(tmp_path, "pin", "1")
    kernel.write_bytes(b"bad")
    with pytest.raises(ValueError, match="kernel"):
        build.verify(tmp_path, "pin", "1")
    kernel.unlink()
    with pytest.raises(ValueError, match="kernel"):
        build.verify(tmp_path, "pin", "1")


def test_failed_publication_preserves_working_build(tmp_path: Path, monkeypatch):
    current = tmp_path / "current"
    current.symlink_to(tmp_path / "old")
    def fail_replace(*args):
        raise OSError("cannot replace")
    monkeypatch.setattr(build.os, "replace", fail_replace)
    with pytest.raises(OSError):
        build.publish(tmp_path, current)
    assert current.readlink() == tmp_path / "old"
    assert list(tmp_path.iterdir()) == [current]
