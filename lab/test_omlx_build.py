import json
from pathlib import Path
import subprocess

import pytest

import omlx_build as build


def test_checkpoint_requires_every_indexed_shard(tmp_path: Path):
    name = "first.safetensors"
    second = "second.safetensors"
    index = "model.safetensors.index.json"
    records = tmp_path / ".cache/huggingface/download"
    records.mkdir(parents=True)

    def install(filename: str, contents: bytes) -> None:
        (tmp_path / filename).write_bytes(contents)
        (records / (filename + ".metadata")).write_text("revision\netag\n")

    install("config.json", b"{}")
    install(index, json.dumps({"weight_map": {"one": name, "also": name, "two": second}}).encode())
    install(name, b"example")
    with pytest.raises(ValueError, match="incomplete"):
        build.verify_model(tmp_path, "revision")
    install(second, b"")
    with pytest.raises(ValueError, match="incomplete"):
        build.verify_model(tmp_path, "revision")
    install(second, b"example")
    build.verify_model(tmp_path, "revision")
    install(index, b'{"weight_map":{"bad":[]}}')
    with pytest.raises(ValueError, match="weight map"):
        build.verify_model(tmp_path, "revision")


def test_live_tracks_listener_mapping_after_switch(tmp_path: Path, monkeypatch):
    old, new = tmp_path / "old", tmp_path / "new"
    old.mkdir()
    new.mkdir()
    current = tmp_path / "current"
    build.publish(old, current)
    (old / "attestation.json").write_text(json.dumps(
        dict(omlx_commit="old", omlx_version="1", omlx_dirty=False)))
    mapped = old / build.SITE / build.KERNELS / "attention/_ext.so"
    def listener(cmd, **kw):
        if "-t" in cmd:
            return "41\n" if "-iTCP:18124" in cmd else "42\n"
        return f"n{mapped}\n"

    monkeypatch.setattr(subprocess, "check_output", listener)
    build.publish(new, current)
    assert current.resolve() == new
    assert build.live_build("42") == "pid 42, omlx 1 (old)"
    assert build.live_attestation("41", port=18124) == ("1", "old")
    with pytest.raises(ValueError):
        build.live_attestation("42", port=18124)
    with pytest.raises(ValueError):
        build.live_build("41")


def test_listener_distinguishes_free_foreign_and_probe_failure(monkeypatch):
    def no_listener(cmd, **kw):
        raise subprocess.CalledProcessError(1, cmd, output="", stderr="")

    monkeypatch.setattr(subprocess, "check_output", no_listener)
    assert not build.owns_listener("", 8000)
    with pytest.raises(ValueError, match="no listener"):
        build.live_build("42")
    for owners in ("57\n", "42\n57\n"):
        monkeypatch.setattr(subprocess, "check_output", lambda *a, **kw: owners)
        for pid in ("", "42"):
            with pytest.raises(ValueError, match="unmanaged listener"):
                build.owns_listener(pid, 8000)

    def broken(cmd, **kw):
        raise subprocess.CalledProcessError(1, cmd, output="", stderr="inspection failed")

    monkeypatch.setattr(subprocess, "check_output", broken)
    with pytest.raises(subprocess.CalledProcessError):
        build.owns_listener("42", 8000)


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
