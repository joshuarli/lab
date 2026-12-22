"""Grade an interface change across two Laputa modules in one guest."""

import asyncio
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import subprocess

import pytest

import autonomy as runner
import guest_inference as link
from xsh_cli import Task, prepare_cli
from xsh_history import ROOTFS_FILES
from xsh_port import PACKAGES, WITH_IMPORTS, grade, selected_track, verify_track


def test_rootfs_requires_package_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CODEMODE_MODULE_REVISION", WITH_IMPORTS.module_revision)
    monkeypatch.setenv("CODEMODE_HARNESS_REVISION", WITH_IMPORTS.harness)
    with pytest.raises(ValueError, match="package harness"):
        asyncio.run(runner.queue(tmp_path / "out", [Task.ROOTFS], runner.Aid.NONE))
    assert not (tmp_path / "out").exists()


@pytest.fixture
def prepared(tmp_path: Path) -> tuple[Path, Path, list[object]]:
    if not all(key in os.environ for key in ("CODEMODE_ROOT", "LAPUTA_ROOT")) or selected_track() != PACKAGES:
        pytest.skip("requires the package harness and Laputa history")
    root = Path(os.environ["CODEMODE_ROOT"])
    driver = root / "bench/codemode/codemode"
    guide = (root / "docs/agent-context.md").read_text()
    api = verify_track(driver, tmp_path / "api", guide)
    [(stage, expected)] = prepare_cli(tmp_path, guide, api, True, Task.ROOTFS)
    return driver, stage, expected


def changes(image: str, installer: str) -> list[tuple[str, str]]:
    tail = installer[installer.index("  let last_group_blocks"):installer.index("  return minimum_image_mib")]
    return [
        (image.splitlines()[0], image.splitlines()[0] + "\nuse installer.rootfs_size"),
        ("  rounded\n}", "  rootfs_size.ext4_growable_mib(rounded / mib) * mib\n}"),
        (tail, "  let padded_mib = ext4_growable_mib(needed_mib)\n"),
        ("const ext4_block_size = 4096", "const ext4_block_size = 4096\n\n## Pad a growable image.\n"
         "export pure ext4_growable_mib(required_mib: Int) -> Int {\n" +
         tail.replace("needed_mib", "required_mib") + "  padded_mib\n}"),
    ]


def test_rootfs_judge(prepared: tuple[Path, Path, list[object]]) -> None:
    driver, stage, expected = prepared
    image, installer = json.loads((stage / "parent.xsh").read_text())
    for n, (old, new) in enumerate(changes(image, installer)):
        if n < 2:
            image = image.replace(old, new)
        else:
            installer = installer.replace(old, new)

    def run(first: str, second: str) -> bool:
        (stage / "solution.xsh").write_bytes(link.pair_source(first.encode(), second.encode()))
        subprocess.run([driver, "module", stage], check=True)
        return grade(stage, expected)

    assert run(image, installer), (stage / "execution.json").read_text()[-650:]
    assert not run(image.replace("used_bytes / 4", "used_bytes / 5"), installer)
    assert not run(image.replace("rootfs_size.ext4_growable_mib(rounded / mib) * mib", "rounded"), installer)
    assert not run(image, installer.replace("blocks - last_group_blocks", "blocks"))
    assert not run(image, installer.replace("ext4_group_metadata_blocks = 516", "ext4_group_metadata_blocks = 512"))
    assert not run(installer, image)


def test_package_guest(prepared: tuple[Path, Path, list[object]], tmp_path: Path,
                       monkeypatch: pytest.MonkeyPatch) -> None:
    if "FX_GUEST_BIN" not in os.environ:
        pytest.skip("requires the arm64 FX guest")
    _, stage, _ = prepared
    original = (stage / "parent.xsh").read_bytes()
    image, installer = json.loads(original)
    first, second = ROOTFS_FILES
    steps = []
    edits = changes(image, installer)
    for name, updates in [(first, edits[:2]), (second, edits[2:])]:
        steps.append(("read_file", dict(path=name, start_line=1, line_count=52)))
        steps.extend(("edit_file", dict(path=name, old_string=old, new_string=new)) for old, new in updates)
    steps.append(("shell", dict(action="run", command=f"xsht check {first} {second}")))
    snapshots = []

    async def stream(body: bytes, call: link.Call):
        n = len(snapshots)
        snapshots.append(call.snapshot)
        if n == len(steps):
            assert call.shells[-1] == link.Shell(link.Command.CHECK, 0), json.loads(body)["messages"][-1]
        for event in runner.scripted_reply(n, steps[n] if n < len(steps) else None, link.INT4):
            yield event

    @asynccontextmanager
    async def scripted(*args):
        yield link.Author(link.INT4, stream)

    monkeypatch.setattr(runner, "serving", scripted)
    root = tmp_path / "queue"
    asyncio.run(runner.queue(root, [Task.ROOTFS], runner.Aid.NONE, int4=tmp_path / "unused"))
    actual = root / Task.ROOTFS
    assert snapshots[0] == original
    assert snapshots[-1] == (actual / "solution.xsh").read_bytes()
    assert json.loads((actual / "result.json").read_text())["accepted"]
    patch = (actual / "proposal.patch").read_text()
    assert sorted(row for row in patch.splitlines() if row.startswith("+++ ")) == [f"+++ b/{second}", f"+++ b/{first}"]
    assert not (actual / "guest.cpio").exists()
