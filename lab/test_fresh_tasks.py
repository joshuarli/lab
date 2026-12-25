import json
from pathlib import Path

import fresh_tasks
from fresh_tasks import Seed, Track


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
