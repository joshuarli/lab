"""Execute pinned Buildlib Python functions on the lab's synthetic development inputs."""

import hashlib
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


def checksums(release, case: dict) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name in [case["name"], *case["files"], case["link"], case["folder"]]:
            if name and (name in (".", "..") or Path(name).name != name):
                raise ValueError("expected only asset basenames")
        for name, data in case["files"].items():
            (root / name).write_bytes(bytes(data))
        if case["folder"]:
            (root / case["folder"]).mkdir()
        if case["link"]:
            (root / case["link"]).symlink_to("keep")
        try:
            returned = release.write_sha256sums(root, name=case["name"]).relative_to(root).as_posix()
        except release.ReleaseError:
            returned = None
        entries = {}
        for path in root.iterdir():
            if path.is_symlink():
                info = "link:" + os.readlink(path)
            elif path.is_dir():
                info = "dir"
            else:
                info = hashlib.sha256(path.read_bytes()).hexdigest()
            entries[path.name] = info
        mode = (root / returned).stat().st_mode & 0o777 if returned else None
        return dict(returned=returned, entries=entries, mode=mode)


def budgets(locks, text: str) -> dict | None:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "release budgets.json"
        path.write_text(text)
        try:
            values = locks.load_budgets(path)
        except locks.LockError:
            return None
        if values.path != path:
            raise ValueError("reference changed the input path")
        return {name: dict(limit) for name, limit in values.targets.items()}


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
        for name in ("__init__", "_atomic", "_dirpath", "_lock_support", "dag", "hashing", "locks",
                     "project", "release", "targets"):
            data = subprocess.check_output(["git", "--no-replace-objects", "show", f"{REVISION}:src/buildlib/{name}.py"],
                                           cwd=root)
            (package / f"{name}.py").write_bytes(data)
        sys.path.insert(0, tmp)
        from buildlib import dag, hashing, locks, project, release, targets

        match request["entry"]:
            case "quoted":
                source = inspect.getsource(targets.target_for_triple)
                expected = []
                for value in cases:
                    try:
                        targets.target_for_triple(value)
                    except targets.UnsupportedTargetError as exc:
                        expected.append([repr(value), repr([value, "plain"]), str(exc)])
            case "lock_numbers":
                source = inspect.getsource(locks._read_object)
                expected = []
                path = Path(tmp) / "budgets.json"
                for text in cases:
                    path.write_text(text, encoding="utf-8")
                    try:
                        locks.load_budgets(path)
                    except locks.LockError as exc:
                        if exc.path != path or not isinstance(exc.__cause__, json.JSONDecodeError):
                            raise ValueError("expected malformed JSON") from exc
                        expected.append([exc.reason, exc.reason])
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
            case "write_sha256sums":
                source = inspect.getsource(release.write_sha256sums) + "\n" + inspect.getsource(release._checksum_assets)
                source += "\n" + inspect.getsource(hashing.sha256_file) + inspect.getsource(hashing.digest_file)
                expected = [checksums(release, case) for case in cases]
            case "write_manifest":
                source = inspect.getsource(release.write_manifest)
                expected = []
                for case in cases:
                    with tempfile.TemporaryDirectory() as directory:
                        written = release.write_manifest(Path(directory), case)
                        expected.append(written.read_bytes().decode("utf-8"))
            case "load_budgets":
                source = inspect.getsource(locks.load_budgets) + "\n" + inspect.getsource(locks._read_object)
                source += f"\nSCHEMA_VERSION = {locks.SCHEMA_VERSION}\nSupported triples: {list(targets.TARGETS)!r}\n"
                expected = [budgets(locks, text) for text in cases]
            case "native_result":
                source = inspect.getsource(project.native_result)
                expected = []
                for case in cases:
                    output = case["text"].encode() + bytes(case["suffix"])
                    ready, report = project.native_result(output, "test", "build")
                    expected.append(dict(ready=ready, report=report))
            case "prepare":
                source = ""
                expected = [graph(dag, case) for case in cases]
            case _:
                raise ValueError("unknown Buildlib entry")
        json.dump(dict(source=source, expected=expected), sys.stdout)


if __name__ == "__main__":
    main()
