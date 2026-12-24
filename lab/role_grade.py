"""Grade role answers. Runs only inside the offline container that role_guest.py starts.

usage: role_grade.py RUN: grades each RUN/TASK/SAMPLE that has a result.json and writes grade.json beside it.
"""

import json
from pathlib import Path
import shutil
import sys

from grading import Grader, snapshot

LAB = Path(__file__).resolve().parent


def main() -> None:
    run = Path(sys.argv[1])
    grader = Grader(Path(sys.executable), LAB / "mechanic_check.py", LAB / "tasks/base/pytest-parallel", Path("/tmp/scratch"))
    tasks = {task["id"]: task for task in json.loads((LAB / "tasks/manifest.json").read_text())["tasks"]}
    for file in sorted(run.glob("*/*/result.json")):
        stage, task = file.parent, tasks[file.parent.parent.name]
        if task["role"] == "scout":
            grade = grader.scout(task["required"], json.loads(file.read_text())["answer"])
        elif not (stage / "tree").is_dir():
            grade = dict(accepted=False, kind="no-artifact")
        else:
            work = Path("/tmp/work") / task["id"] / stage.name
            shutil.copytree(stage / "image/work", work)
            snapshot(work)
            for entry in work.iterdir():
                if entry.name != ".git":
                    shutil.rmtree(entry) if entry.is_dir() else entry.unlink()
            shutil.copytree(stage / "tree", work, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
            grade = grader.mechanic(task["id"], work, stage / "image/work", Path("/tmp/out") / task["id"] / stage.name)
        (stage / "grade.json").write_text(json.dumps(grade, indent=2) + "\n")
        print(task["id"], stage.name, "accepted" if grade["accepted"] else "rejected",
              json.dumps(grade.get("checks", grade)), flush=True)


if __name__ == "__main__":
    main()
