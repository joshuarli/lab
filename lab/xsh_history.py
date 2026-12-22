"""Replay isolated Buildlib function edits from pinned Git objects."""

from collections.abc import Callable
from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess


def log_cases() -> tuple[list[object], list[object]]:
    good = "Málaga 火".encode()
    pairs = [(None, None), (b"", None), (None, good), (good, b"OK\n"),
             (b"boot \xf0\x9f", b"serial\n"), (good, b"Q\xffEMU"), (good + b"\xc3", good),
             (b"\xf0\x9f\x8c\x90", b"\xc0\x80err"), (b"x\x00y", b"\x80\xff")]

    def text(data: bytes | None) -> str:
        if data is None:
            return ""
        try:
            return data.decode()
        except UnicodeDecodeError:
            return data.decode("ascii", errors="ignore")

    cases = [dict(console=None if a is None else list(a), qemu=None if b is None else list(b)) for a, b in pairs]
    return cases, [text(a) + "\n" + text(b) for a, b in pairs]


def path_cases() -> tuple[list[object], list[object]]:
    paths = [[], ["src/x.xsh"], [" TODO.md"], ["end "], [" first", "middle", "last "],
             ["x", "a b/c", "café"], ["   "], ["first", " inner ", "last"]]
    cases = [dict(output="".join(path + "\n" for path in names), code="0") for names in paths]
    return [*cases, dict(output="partial\n", code="3")], [*paths, None]


def capture_cases() -> tuple[list[object], list[object]]:
    locations = ["working directory", "missing", "blocked", "blocked/child"]
    expected = []
    for location in locations:
        preferred = location == "working directory"
        entry = dict(preferred=preferred, fallback=not preferred, bytes=0, mode=0o600, kind="file")
        expected.append(dict(distinct=True, entries=[entry, entry], preserved="occupied"))
    return locations, expected


@dataclass(frozen=True)
class Change:
    entry: str
    filename: str
    fix: str
    parent_lines: tuple[tuple[int, int], ...]
    fixed_lines: tuple[tuple[int, int], ...]
    driver: str
    contract: str
    examples: Callable[[], tuple[list[object], list[object]]]

    def module(self, *, fixed: bool) -> str:
        if "BUILDLIB_VM" not in os.environ:
            raise ValueError("set BUILDLIB_VM to use the local Buildlib history")
        root = Path(os.environ["BUILDLIB_VM"]).resolve(strict=True).parent
        revision = self.fix if fixed else self.fix + "^"
        data = subprocess.check_output(["git", "show", f"{revision}:src/buildlib/xsh/{self.filename}.xsh"],
                                       text=True, cwd=root)
        lines = data.splitlines(keepends=True)
        selected = self.fixed_lines if fixed else self.parent_lines
        parts = ["##! Buildlib maintenance exercise.\n"]
        for start, end in selected:
            for line in lines[start - 1:end]:
                if line.startswith(f"proc {self.entry}("):
                    parts.append(f"## {self.entry} for the standalone fixture.\nexport ")
                    line = line.replace("Result[List[Str]]", "Result[List[Str], Error]")
                parts.append(line)
            parts.append("\n")
        module = "".join(parts)
        if module.count(f"export proc {self.entry}(") != 1:
            raise ValueError(f"unexpected Buildlib source for {self.entry}")
        return module


LOGS = Change("qemu_log_text", "vm", "80a2e864b4705ae21926a8fdffe339bc3abd4e29",
              ((301, 307),), ((301, 311),), "log_text_driver.xsh",
              "A VM log read can end inside a UTF-8 character. Keep each valid UTF-8 file intact. "
              "For an invalid file retain only its ASCII bytes, in order. Handle the two logs independently. "
              "Preserve the separator, missing-file behavior and other I/O errors. No external programs.",
              log_cases)
CHANGES = Change("changed", "ci_filter", "906145ddba624e4d7d7a8261924d515313580055",
                 ((455, 459), (532, 536)), ((455, 459), (532, 536)), "changes_driver.xsh",
                 "A filename starting with a space was classified as a different file. Preserve all spaces in "
                 "the sequence of paths returned by changed, including at either end. Git emits one path per "
                 "line with LF terminators. Keep the exact Git command, order and error handling.", path_cases)
CAPTURE = Change("new_capture", "readiness", "3eb4747cc088353b83482ff70846900fa0226c54",
                 ((144, 150),), ((147, 161),), "capture_driver.xsh",
                 "If TMPDIR is unusable, retry capture creation in /tmp. Keep using TMPDIR when possible. "
                 "Each call must return a distinct existing empty regular file with mode 0600. Preserve "
                 "exclusive creation. Do not create missing directories or use external programs.", capture_cases)
HISTORY = {change.entry: change for change in (LOGS, CHANGES, CAPTURE)}


def prepare(root: Path, change: Change, guide: str) -> tuple[Path, list[object]]:
    stage = root / change.entry
    stage.mkdir()
    before = change.module(fixed=False)
    prompt = ("Fix the following existing XSH module. Preserve the export signature. Return the entire module. "
              + change.contract + "\n" + before + "\n" + guide)
    inputs, expected = change.examples()
    (stage / "prompt.md").write_text(prompt)
    (stage / "main.xsh").write_bytes((Path(__file__).with_name("xsh") / change.driver).read_bytes())
    (stage / "input.json").write_text(json.dumps(inputs))
    return stage, expected
