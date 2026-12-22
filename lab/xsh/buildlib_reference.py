"""Execute pinned Buildlib Python functions on the lab's synthetic development inputs."""

import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


REVISION = "3ac11fa2742e3ce4ff78797f3d07bc79e3959ad2"


def inventory(release, case: dict) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for item in case["entries"]:
            name = item["name"]
            if not name or name in (".", "..") or Path(name).name != name:
                raise ValueError("expected a single asset name")
            path = root / name
            match item["kind"]:
                case "file":
                    path.write_text("asset\n")
                case "dir":
                    path.mkdir()
                case "link":
                    path.symlink_to("target")
                case _:
                    raise ValueError("unknown asset type")
        try:
            assets = [path.name for path in release._checksum_assets(root, case["skip"])]
        except release.ReleaseError:
            assets = None
        return dict(assets=assets, entries=sorted(case["entries"], key=lambda item: item["name"]))


def graph(dag, case: dict) -> dict | str:
    def unused(*args):
        raise AssertionError("graph preparation must not run a task")

    tasks = [dag.Task(name, tuple(case["needs"][name]), unused, unused, unused) for name in case["declared"]]
    try:
        selected = dag.Graph(tasks).select(case["targets"])
    except dag.GraphError as exc:
        return str(exc)
    return dict(order=[task.name for task in selected.order()], priority=selected._priority(),
                needs={name: list(task.needs) for name, task in selected.tasks.items()})


def main() -> None:
    if sys.version_info < (3, 15):
        raise RuntimeError("the pinned Buildlib Python references require Python 3.15")
    root = Path(os.environ["BUILDLIB_VM"]).resolve(strict=True).parent
    request = json.load(sys.stdin)
    cases = request["cases"]
    with tempfile.TemporaryDirectory() as tmp:
        package = Path(tmp) / "buildlib"
        package.mkdir()
        for name in ("__init__", "_atomic", "dag", "hashing", "release", "targets"):
            data = subprocess.check_output(["git", "--no-replace-objects", "show", f"{REVISION}:src/buildlib/{name}.py"],
                                           cwd=root)
            (package / f"{name}.py").write_bytes(data)
        sys.path.insert(0, tmp)
        from buildlib import dag, release, targets

        match request["entry"]:
            case "native_target":
                source = inspect.getsource(targets.native_target)
                source += f"\n_MACHINE_ALIASES = {targets._MACHINE_ALIASES!r}\n"
                source += "Rows (triple, os, machine):\n"
                source += "".join(f"{(t.triple, t.os, t.machine)!r}\n" for t in targets.TARGETS.values())
                expected = []
                for system, machine in cases:
                    try:
                        expected.append(dict(ok=True, result=targets.native_target(system, machine).triple))
                    except targets.UnsupportedTargetError as exc:
                        expected.append(dict(ok=False, result=str(exc)))
            case "checksum_assets":
                source = inspect.getsource(release._checksum_assets)
                expected = [inventory(release, case) for case in cases]
            case "prepare":
                source = ""
                expected = [graph(dag, case) for case in cases]
            case _:
                raise ValueError("unknown Buildlib entry")
        json.dump(dict(source=source, expected=expected), sys.stdout)


if __name__ == "__main__":
    main()
