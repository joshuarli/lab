"""Grade one role answer. Runs only inside the offline container that role_guest.py starts.

usage: role_grade.py TASK STAGE: grades STAGE, which holds result.json, image and tree, and prints the grade as JSON.
"""

import json
from pathlib import Path
import shutil
import sys

from grading import Grader, snapshot

LAB = Path(__file__).resolve().parent


def mechanic(grader: Grader, task: str, stage: Path) -> dict:
    if not (stage / "tree").is_dir():
        return dict(accepted=False, kind="no-artifact")
    work = Path("/tmp/work")
    shutil.copytree(stage / "image/work", work)
    snapshot(work)
    for entry in work.iterdir():
        if entry.name != ".git":
            shutil.rmtree(entry) if entry.is_dir() else entry.unlink()
    shutil.copytree(stage / "tree", work, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
    return grader.mechanic(task, work, stage / "image/work", Path("/tmp/out"))


def main() -> None:
    name, stage = sys.argv[1], Path(sys.argv[2])
    grader = Grader(Path(sys.executable), LAB / "mechanic_check.py", LAB / "tasks/base/pytest-parallel", Path("/tmp/scratch"))
    task = next(item for item in json.loads((LAB / "tasks/manifest.json").read_text())["tasks"] if item["id"] == name)
    match task["role"]:
        case "scout":
            grade = grader.scout(task["required"], json.loads((stage / "result.json").read_text())["answer"])
        case "mechanic":
            grade = mechanic(grader, name, stage)
        case role:
            raise ValueError(f"{name} has the unknown role {role}")
    print(json.dumps(grade))


if __name__ == "__main__":
    main()
