import base64
from io import BytesIO
import json
import os
from pathlib import Path
import sys

import pytest

from xsh_cli import Task, submission
from xsh_port import main, replay


def frame(source: bytes) -> bytes:
    return b"CANARY-PASS\r\nARTIFACT " + base64.b64encode(source) + b"\r\nVM-LINKED\r\n"


def test_bounded_submission() -> None:
    code = b"x" * 16384
    assert submission(BytesIO(frame(code))) == code
    for bad in (frame(code + b"x"), frame(b""), frame(b"\xff"), frame(b"nul\0"),
                frame(code) * 2, frame(code)[:-6], frame(code) + b"extra",
                b"x" * 262144 + frame(code), b"ARTIFACT ????\nVM-LINKED\n"):
        with pytest.raises(ValueError):
            submission(BytesIO(bad))


@pytest.mark.parametrize("option", ["--model", "--repair-from"])
def test_guest_cannot_invoke_an_author(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, option: str) -> None:
    out = tmp_path / "guest"
    monkeypatch.setattr(sys, "argv", ["xsh_port", str(out), "--xsh", ".", "--guest", "overlay", option, "other"])
    with pytest.raises(SystemExit) as failure:
        main()
    assert failure.value.code == 2
    assert not out.exists()


OVERLAY = b'''let root = args[0]
for pair in json.decode(args[1])?.require(List[List[Str]])? {
  let dest = fp"{root}/{pair[0]}"
  dest.parent().mkdir(parents: true)
  dest.write(pair[1])
}
'''


def test_overlay_replay(tmp_path: Path) -> None:
    if "CODEMODE_ROOT" not in os.environ:
        pytest.skip("requires the pinned Code Mode image")
    xsh = Path(os.environ["CODEMODE_ROOT"])
    for source, passed in [(OVERLAY, True), (OVERLAY + b'p"target tree/.keep".write("changed")\n', False)]:
        root = tmp_path / str(passed)
        actual = replay(root, xsh, Task.TREE, BytesIO(frame(source)))
        stage = root / "overlay"
        ran = json.loads((stage / "execution.json").read_text())
        assert ran["exit"] == 0, ran["stderr"]
        rows = [json.loads(line) for line in ran["stdout"].splitlines()]
        assert [row["status"] for row in rows] == [0, 0, 0, 0, 3, 3], rows[0]
        assert actual is passed
        assert ["target tree/saved", "file", "first"] in rows[4]["tree"]
        assert not any("later" in entry[0] for entry in rows[4]["tree"])
        with pytest.raises(FileExistsError):
            replay(root, xsh, Task.TREE, BytesIO(frame(source)))
