"""The console of a role guest is untrusted, so its archive must stay inside the limits."""

import base64
import io
from pathlib import Path
import tarfile

import pytest

import role_guest


def console(stage: Path, *members: tarfile.TarInfo, repeat: int = 1) -> None:
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as archive:
        for member in members:
            archive.addfile(member, io.BytesIO(bytes(member.size)))
    line = b"ARTIFACT " + base64.b64encode(data.getvalue()) + b"\n"
    (stage / "console.log").write_bytes(b"GUEST-READY\nFX-STATUS 0\n" + line * repeat + b"VM-LINKED\n")


def member(name: str, size: int = 0, kind: bytes = tarfile.REGTYPE, link: str = "") -> tarfile.TarInfo:
    info = tarfile.TarInfo(name)
    info.size, info.type, info.linkname = size, kind, link
    return info


def test_returned_files_are_unpacked(tmp_path: Path) -> None:
    console(tmp_path, member("src/a.py", 3))
    role_guest.unpack(tmp_path)
    assert (tmp_path / "tree/src/a.py").read_bytes() == bytes(3)


@pytest.mark.parametrize("bad", [
    member("../outside.py", 1),
    member("link", kind=tarfile.SYMTYPE, link="/etc/passwd"),
    member("large", 5_000_000),
    member("pipe", kind=tarfile.FIFOTYPE),
], ids=["traversal", "symlink", "size", "pipe"])
def test_hostile_archives_are_refused(tmp_path: Path, bad: tarfile.TarInfo) -> None:
    stage = tmp_path / "stage"
    stage.mkdir()
    console(stage, bad)
    with pytest.raises((ValueError, tarfile.FilterError)):
        role_guest.unpack(stage)
    assert not (tmp_path / "outside.py").exists()


def test_a_second_archive_is_refused(tmp_path: Path) -> None:
    console(tmp_path, member("a.py", 1), repeat=2)
    with pytest.raises(ValueError, match="no artifact"):
        role_guest.unpack(tmp_path)
