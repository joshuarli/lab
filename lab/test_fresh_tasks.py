import json
from pathlib import Path
import subprocess
import sys

import pytest

import fresh_tasks
from fresh_tasks import Bench, Budget, Seed, Track


def reply(**files: str) -> str:
    return "\n".join(f"=== FILE {name} ===\n{body}=== END ===" for name, body in files.items())


def test_a_reply_writes_only_the_files_of_a_task() -> None:
    answer = reply(**{"task.json": "{}\n", "wrong/late.mts": "1\n", "../escape.py": "2\n", "wrong/../../x.mts": "3\n",
                      "reference.xsh": "4\n"})
    assert fresh_tasks.files(answer) == {"task.json": "{}\n", "wrong/late.mts": "1\n"}


def test_an_empty_wrong_program_is_deleted(tmp_path: Path) -> None:
    fresh_tasks.save(tmp_path, {"wrong/a.mts": "1\n", "wrong/b.mts": "2\n"})
    fresh_tasks.save(tmp_path, {"wrong/a.mts": ""})
    assert [path.name for path in (tmp_path / "wrong").iterdir()] == ["b.mts"]


def test_a_task_that_changed_its_selectors_is_malformed(tmp_path: Path) -> None:
    seed = Seed("pre5-x", Track.NATIVE, "an idea")
    task = {"id": seed.id, "split": fresh_tasks.SPLIT, "track": "native", "xsh_api": ["module:json"],
            "variants": ["public", "a", "b", "c", "d"], "exit_codes": [0]}
    fresh_tasks.save(tmp_path, {"task.json": json.dumps(task), "fixture.py": "", "reference.mts": ""}
                     | {f"wrong/{name}.mts": "1\n" for name in "abcde"})
    problem = fresh_tasks.malformed(seed, tmp_path, [])
    assert problem is not None and "xsh_api" in problem


def test_a_failed_revision_restores_the_task(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bench = Bench(tmp_path, tmp_path, tmp_path, tmp_path, tmp_path)
    seed = Seed("pre5-x", Track.NATIVE, "an idea")
    folder = bench.task(seed)
    fresh_tasks.save(folder, {"task.json": "old", "wrong/a.mts": "1\n"})

    def half_done(*_: object) -> None:
        fresh_tasks.save(folder, {"task.json": "new", "wrong/a.mts": ""})
        raise RuntimeError("the correction did not settle")

    monkeypatch.setattr(fresh_tasks, "correct", half_done)
    with pytest.raises(RuntimeError):
        fresh_tasks.revise(bench, Budget.__new__(Budget), seed, "a correction")
    assert (folder / "task.json").read_text() == "old" and (folder / "wrong/a.mts").exists()
    assert not (tmp_path / "before-revision" / seed.id).exists()


def test_a_task_name_without_a_seed_is_refused(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds.json"
    seeds.write_text("[]")
    paths = [part for name in ("bench", "xsh", "xsht", "toolchain", "out") for part in (f"--{name}", str(tmp_path))]
    ran = subprocess.run([sys.executable, "-B", fresh_tasks.__file__, seeds, *paths, "--dollars", "1", "--only", "pre5-typo"], capture_output=True, text=True)
    assert ran.returncode == 2 and "pre5-typo" in ran.stderr and not ran.stdout
