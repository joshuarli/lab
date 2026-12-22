"""Replay isolated Buildlib ports and function edits from pinned Git objects."""

from collections.abc import Callable
from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Literal

from guest_inference import pair_source


DRIVERS = Path(__file__).with_name("xsh")


def reference(entry: str, cases: list[object]) -> tuple[str, list[object]]:
    result = json.loads(subprocess.check_output(
        [sys.executable, "-I", "-B", DRIVERS / "buildlib_reference.py"],
        input=json.dumps(dict(entry=entry, cases=cases)), text=True))
    if len(result["expected"]) != len(cases):
        raise ValueError("incomplete Buildlib reference")
    return result["source"], result["expected"]


def target_cases() -> list[object]:
    return [["Linux", "aarch64"], ["linux", "arm64"], ["LINUX", "AMd64"], ["liNuX", "X86_64"],
            ["Darwin", "arm64"], ["DARWIN", "AARCH64"], ["Darwin", "x86_64"], ["Linux", "riscv64"],
            ["FreeBSD", "arm64"], ["", ""], ["Linux ", "amd64"], ["darwin", " arm64"]]


def asset_cases() -> list[object]:
    def case(files: list[str], *, link: str = "", directory: str = "", skip: str = "SHA256SUMS") -> dict:
        entries = [dict(name=name, kind="file") for name in files]
        if link:
            entries.append(dict(name=link, kind="link"))
        if directory:
            entries.append(dict(name=directory, kind="dir"))
        return dict(entries=entries, skip=skip)

    return [case([]), case(["SHA256SUMS"]), case(["z", "a b", ".hidden", "SHA256SUMS", " a", "汉", "😀"]),
            case(["a", "SHA256SUMS", "b"], skip="a"), case(["target"], link="alias"), case([], link="broken"),
            case(["a"], directory="nested"), case(["a\nb"]), case(["x\\y"]), case(["a"], directory="SHA256SUMS"),
            case(["target"], link="current", skip="current"), case(["x\ny", "good"], skip="x\ny")]


def sums_cases() -> list[object]:
    def case(files: dict[str, list[int]], *, name: str = "SHA256SUMS", link: str = "", folder: str = "") -> dict:
        return dict(files=files, name=name, link=link, folder=folder)

    payload = [0, 255, 65, 10, 128]
    return [case({}), case({"SHA256SUMS": [88]}), case({"empty": []}),
            case({"z": payload, "a b": [10], ".hidden": [], "火": [1], " A": [0]}),
            case({"keep": payload, "sha": [88], "SHA256SUMS": [0]}, name="sha"),
            case({"keep": payload}, link="SHA256SUMS"), case({"keep": payload}, link="alias"),
            case({"keep": payload, "SHA256SUMS": [65]}, folder="nested"),
            case({"bad\nname": []}), case({"a\\b": payload}), case({"all bytes": list(range(256))})]


def budget_cases() -> list[object]:
    linux, mac = "x86_64-unknown-linux-musl", "aarch64-apple-darwin"
    good = {linux: {"n": 4, "nested": [False, None, {"max": 1.25}]}, mac: {"label": "快"}}
    documents = [dict(schema_version=1, targets={}), dict(schema_version=1, targets=good, ignore=True),
                 dict(schema_version=1, targets={"aarch64-unknown-linux-musl": {}}),
                 dict(schema_version=1, targets={"unknown": {}}), dict(schema_version=1, targets={linux: []}),
                 dict(schema_version=1, targets={linux: None}), dict(schema_version=1, targets=[]),
                 dict(schema_version=1), dict(targets=good), None, [],
                 *(dict(schema_version=v, targets=good) for v in (True, 1.0, "1", 2, None))]
    return [*(json.dumps(item, ensure_ascii=False) for item in documents), "{", "", '{"schema_version":1e0,"targets":{}}']


def native_cases() -> list[object]:
    check = dict(name="compile", status="pass", target="cpu", hint="")
    base = dict(operation="build", target=dict(cpu="arm64", variant=None), checks=[check],
                evidence={"test": "pass"}, ready=True, observed_at=12.5)
    many = [check | dict(name=str(i)) for i in range(65)]
    changes = [{}, dict(ready=False), dict(ready=1), dict(evidence={}), dict(evidence=None),
               dict(operation="run"), dict(extra=1), dict(target={}), dict(target={"n": 5}),
               dict(target={str(i): "x" for i in range(17)}), dict(target={"x": "火" * 1024}),
               dict(target={"x": "a" * 1025}), dict(checks=[]), dict(checks=[check, check]),
               dict(checks=many[:64]), dict(checks=many), dict(observed_at=True), dict(observed_at=0),
               *(dict(checks=[check | alteration]) for alteration in
                 [dict(status="fail"), dict(status="skipped"), dict(status="passed"), dict(name=""),
                  dict(hint="bad\ttext"), dict(target=0), dict(extra=1)])]
    examples = [dict(text=json.dumps(base | change, ensure_ascii=False), suffix=[]) for change in changes]
    return [*examples, dict(text="{", suffix=[]), dict(text="null", suffix=[]), dict(text="{}", suffix=[255])]


def graph_cases() -> tuple[list[object], list[object]]:
    def case(needs: dict, *targets: str, repeat: str = "") -> dict:
        return dict(needs=needs, declared=[*needs, *([repeat] if repeat else [])], targets=targets)

    cases: list[object] = [
        case(dict(single=[]), "single"),
        case(dict(pack=["build", "docs"], docs=["fetch"], fetch=[], build=["fetch"], unused=[]), "pack"),
        case(dict(b=["a"], c=["a"], a=[], d=["b"]), "c", "b", "c"),
        case(dict(a=[]), "a", repeat="a"),
        case(dict(child=["z", "a", "z"], other=["a", "b"]), "child"),
        case(dict(good=[], unused=["none"]), "good"),
        case(dict(valid=[]), "absent"),
        case(dict(valid=[]), "valid", "absent"),
        case(dict(a=["b"], b=["a"]), "a"),
        case(dict(good=[], a=["a"], tail=["a"]), "good"),
        case(dict(a=["c"], b=["a"], c=["b"]), "a"),
        case(dict(a=["missing"]), "absent", repeat="a"),
        case(dict(a=["a"], b=["missing"]), "absent"),
    ]
    return cases, reference("prepare", cases)[1]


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


def required_cases() -> tuple[list[object], list[object]]:
    github = ".github/workflows/build.yaml"
    nice = ".niceforge/workflows/build.yaml"
    short = ".niceforge/workflows/lint-2.0_arm.yml"
    cases: list[object] = [github, nice, f" \t{nice}\r\n\n {github} \n{short}", f"{nice}\n {nice} ",
                           f"{github}\n{github}", "\n \t", ".niceforge/workflows/nested/job.yml",
                           "xniceforge/workflows/run.yml", ".niceforge/workflows/ci.txt",
                           ".niceforge/workflows/name with space.yaml", ".github/workflows/.yml",
                           ".niceforge/workflows/job.xyml"]
    return cases, [[github], [nice], [nice, github, short], f"duplicate required workflow: {nice}",
                   f"duplicate required workflow: {github}", "no required workflows",
                   *(f"invalid required workflow path: {path}" for path in cases[6:])]


def document_cases() -> tuple[list[object], list[object]]:
    samples = ['{"tools": [true, null]}', '"café"', "null", "[] extra", '{"鍵": 0,}',
               '{"name": 1, "name": 2}', '{"outer": {"a": false, "a": 0}}',
               "9223372036854775808", "-9223372036854775809", '[{"a": 0, "\\u0061": 3}]']
    cases = [dict(source=f"dir {i}/lock-ü.json", text=text) for i, text in enumerate(samples)]
    expected: list[object] = [dict(value=json.loads(text)) for text in samples[:3]]
    expected.extend([dict(syntax="invalid JSON: Extra data: line 1 column 4 (char 3)"),
                     dict(syntax="invalid JSON: Illegal trailing comma before end of object: line 1 column 8 (char 7)")])
    return cases, expected + [dict(wrapped=True) for _ in samples[5:]]


def reply_cases() -> tuple[list[object], list[object]]:
    def frames(*replies: dict) -> str:
        return "".join(json.dumps(item) + "\r\n" for item in replies)

    event = dict(event="RESUME")
    value = {"id": 5, "return": {"running": True}}
    messages = [("CommandNotFound", "missing command"), ("GenericError", "résumé: 火"),
                ("DeviceNotFound", 'quoted "text"\nsecond line'), ("Custom", ""), (42, "unknown class")]
    cases: list[object] = [frames(value), frames(event, event, value, event), frames({"id": 3, "return": {}})]
    expected: list[object] = [dict(value=value["return"], pending=""), dict(value=value["return"], pending=frames(event)),
                              dict(protocol="unexpected QMP response id")]
    for kind, text in messages:
        cases.append(frames(event, {"id": 5, "error": {"class": kind, "desc": text}}))
        expected.append(dict(kind=kind if isinstance(kind, str) else "", message=text))
    return cases, expected


SETTLE_FIX = "818def82d52a4aac89e23cf5fb8b27bee11f9b8b"
SETTLE_FILE = "check_graph.xsh"
FLEET_BASE = "a8dee71a38360e7cddea279087b05653615a4d54"
LOCK_BASE = "93ea1d6a5ee610aa62fca07248cabe176c433766"
RELOCK_BASE = "3a1af82ce58f7920e81a6fcd71d52ca67b06afc3"
CAUSES_FILE = "check_graph_test.xsh"
JSON_FILE = "python_json.xsh"
IMAGE_FILE = "image_bytes.xsh"
TARGETS_FILE = "targets.xsh"
LOCK_TEXT_FILE = "lock_text.xsh"
WATCH_FILES = ("vm.xsh", "vm_test.xsh")
DHCP_REVISION = "23734a5e9dc0619d9e23facc7a501f7a8dcb12a2"
ROOTFS_FILES = ("system/image.xsh", "installer/rootfs_size.xsh")
ROOTFS_REVISION = "23734a5e9dc0619d9e23facc7a501f7a8dcb12a2"


def buildlib_file(revision: str, path: str) -> str:
    if "BUILDLIB_VM" not in os.environ:
        raise ValueError("set BUILDLIB_VM to use the local Buildlib history")
    root = Path(os.environ["BUILDLIB_VM"]).resolve(strict=True).parent
    return subprocess.check_output(["git", "--no-replace-objects", "show",
                                    f"{revision}:src/buildlib/xsh/{path}"], text=True, cwd=root)


def prepare_rootfs(stage: Path, guide: str) -> tuple[Path, list[object]]:
    if "LAPUTA_ROOT" not in os.environ:
        raise ValueError("set LAPUTA_ROOT to use the Laputa history")
    pair = [subprocess.check_output(["git", "--no-replace-objects", "show", f"{ROOTFS_REVISION}:{name}"],
                                    cwd=os.environ["LAPUTA_ROOT"]) for name in ROOTFS_FILES]
    instructions = (
        "Fix Laputa LAP-118. The growable QEMU rootfs can end in an ext4 group too small for "
        "the formatter's metadata. Extract the installer's existing final-group padding into "
        "export pure ext4_growable_mib(required_mib: Int) -> Int in installer/rootfs_size.xsh. "
        "Share that rule with system/image.xsh via use installer.rootfs_size. "
        "Preserve QEMU's 25% plus 64 MiB margin, MiB rounding and 256 MiB floor. "
        "Only grow short tails to the smallest usable whole MiB. Leave exact boundaries, "
        "sufficient tails, installer estimates and fixed partitions unchanged. "
        "Preserve the rest of both modules. Only edit the two files already present. "
        "Use shell only for xsht check system/image.xsh installer/rootfs_size.xsh. "
        "No delegation. You have twelve requests. Finish with a short answer once checked.\n")
    mib = 1 << 20
    group = 32768
    metadata = 516

    def padded(size: int) -> int:
        base, tail = divmod(size, 128)
        return base * 128 + max(3, tail) if tail else size

    cases = []
    expected: list[object] = []
    for n in (1, 2, 3, 4, 7, 16, 33):
        for tail in (-1, 0, 1, 2, 3, 4):
            required = n * 128 + tail
            boundary = (required - 64) * mib * 4 // 5
            for delta in (-1, 0, 1):
                used = boundary + delta
                blocks = n * (group - metadata) + delta
                sectors = (n * group + metadata + tail - 2) * 8 + delta
                cases.append([required, used, blocks, sectors])
    cases += [[n, n * mib, n, n] for n in (0, 1, 2, 3, 128, 153, 154, 155, 256, 257, 258)]
    for required, used, blocks, sectors in cases:
        rounded = max(256, -(-(used * 5 // 4) // mib) + 64)
        groups = -(-blocks // (group - metadata))
        estimate = -(-(blocks + groups * metadata) // 256) + 1
        full, tail_blocks = divmod(sectors // 8, group)
        fixed = (full * group + (tail_blocks if tail_blocks >= metadata else 0)) * 8
        expected.append([padded(required), padded(rounded) * mib, max(8, padded(estimate)), fixed])
    stage.mkdir()
    (stage / "parent.xsh").write_bytes(pair_source(pair[0], pair[1]))
    (stage / "prompt.md").write_text(instructions + guide)
    (stage / "main.xsh").write_bytes((DRIVERS / "rootfs_driver.xsh").read_bytes())
    (stage / "input.json").write_text(json.dumps(cases))
    return stage, expected


def prepare_watch(stage: Path, guide: str) -> tuple[Path, list[object]]:
    if "LAPUTA_ROOT" not in os.environ:
        raise ValueError("set LAPUTA_ROOT to the Laputa checkout with the DHCP caller")
    module, tests = (buildlib_file(FLEET_BASE, name) for name in WATCH_FILES)
    fake = buildlib_file(FLEET_BASE, "fixtures/vm/fake-qemu")
    caller = subprocess.check_output(["git", "--no-replace-objects", "show",
                                      f"{DHCP_REVISION}:xinit/tests/fixtures/dhcp_vm_host.xsh"],
                                     cwd=os.environ["LAPUTA_ROOT"], text=True)
    instructions = (
        "Implement Buildlib BLIB-22 in /work/vm.xsh and /work/vm_test.xsh, already present. "
        "Read and edit those two files only. Use shell only for xsht check vm.xsh vm_test.xsh. "
        "No delegation. Stop with a short answer once checked. You have twelve requests. "
        "Extend vm.watch with a final optional console_lines: Int? = null. When omitted keep the current "
        "substring behavior on both logs. A positive count waits for that many complete LF-terminated "
        "console lines equal to the ready marker after trimming ASCII whitespace. Ignore matching QEMU "
        "lines and partial or longer lines. Reject nonpositive counts. Keep failure priority on both logs, "
        "incremental reads, split writes, deadlines, final scan and exit status. Do not reread the full log. "
        "Append a test named test_watch_console_lines using existing helpers and the fake QEMU. It must "
        "detect an implementation that returns on the first match. Keep all original test bytes. "
        "No new dependencies. Read-only references follow.\n")
    needle = "  deadline: Int,\n) [fs, process, time, error] -> Result[Ready, Error]"
    if module.count(needle) != 1 or caller.count("wait_for_count(console,") != 3:
        raise ValueError("unexpected watch or DHCP caller")
    legacy = module.replace(needle, needle.replace("\n)", "\n  console_lines: Int? = null,\n)"))
    migrated = (caller[:caller.index("proc occurrences(")] + (DRIVERS / "dhcp_wait.xsh").read_text()
                + "\n" + caller[caller.index("proc line_with("):])
    migrated = migrated.replace("  let console = guest.console_log\n", "").replace(
        "wait_for_count(console,", "wait_for_count(guest,")
    checks = ["test_a_failure_marker_beats_the_ready_marker", "test_an_early_exit_is_reported_at_once",
              "test_a_ready_marker_printed_before_the_exit_still_counts_and_the_status_survives",
              "test_watch_stops_at_its_deadline", "test_a_marker_split_between_two_writes_is_seen",
              "test_markers_are_found_past_the_first_read_of_a_long_log"]
    independent = (DRIVERS / "watch_checks.xsh").read_text()
    checks.extend(line.split()[1] for line in independent.splitlines() if line.startswith("test "))
    data = dict(tests=tests, checks=checks, independent=independent, fake=fake, legacy=legacy,
                original=caller, migrated=migrated)
    stage.mkdir()
    (stage / "parent.xsh").write_bytes(pair_source(module.encode(), tests.encode()))
    (stage / "prompt.md").write_text(instructions + guide + "\nfixtures/vm/fake-qemu\n" + fake
                                     + "\nLaputa dhcp_vm_host.xsh\n" + caller)
    (stage / "main.xsh").write_bytes((DRIVERS / "watch_driver.xsh").read_bytes())
    (stage / "input.json").write_text(json.dumps(data, ensure_ascii=False))
    return stage, ["callers", *checks, "passed", "failed"]


def lock_imports(stem: str) -> list[str]:
    closure = ("tool_cache", "tool_lock", "tool_install", "http_status", "lock_text", "locks",
               "python_json", "targets", "hashing", "image_bytes")
    if stem == "tool_lock":
        closure += ("install", "tool_query", "tool_selection")
    return [f"{name}.xsh" for name in closure if name != stem]


def prepare_lock(stage: Path, guide: str, stem: str) -> tuple[Path, list[object]]:
    revision = RELOCK_BASE if stem == "tool_lock" else LOCK_BASE
    module = buildlib_file(revision, f"{stem}.xsh")
    tests = buildlib_file(revision, f"{stem}_test.xsh")
    files = {name: buildlib_file(revision, name) for name in lock_imports(stem)}
    independent = (DRIVERS / f"{stage.name}_checks.xsh").read_text()
    regression = f"test_{stage.name}"
    job = (
        "Fix Buildlib BLIB-15. Allow write_lock to replace an obsolete tool entry. "
        "Use tool_cache.updated_lock(source, tool, entry) to validate the resulting lock before publishing it. "
        "An invalid document, sibling or replacement must leave the original bytes intact or a new path absent. "
        "Keep typed errors, sorted JSON and atomic 0644 writes. Update the API contract. "
        if stem == "tool_lock" else
        "Fix Buildlib BLIB-14. The release planner accepts older mold .tar.gz archives, "
        "but the lock reader rejects the resulting pins. Accept both .tar.gz and .tar.xz "
        "for mold only. Preserve exact name, version, architecture and integrity checks. "
        "Keep the current canonical name returned by expected_asset and all public APIs. ")
    prompt = (
        job + f"Edit only /work/{stem}.xsh and /work/{stem}_test.xsh, already present. "
        f"Append one test named {regression} that fails on the original bug. Keep every original test byte. "
        "Read-only dependencies and callers are in /modules, on XSH_MODULE_PATH. "
        f"Use the shell only for xsht check {stem}.xsh {stem}_test.xsh. "
        "No delegation. You have twelve requests. Finish with a short answer once checked.\n" + guide)
    checks = [line.split()[1] for line in (tests + "\n" + independent).splitlines() if line.startswith("test ")]
    data = dict(stem=stem, files=files, parent=module, tests=tests, checks=checks, independent=independent,
                regression=regression)
    stage.mkdir()
    for name, body in files.items():
        (stage / name).write_text(body)
    (stage / "parent.xsh").write_bytes(pair_source(module.encode(), tests.encode()))
    (stage / "prompt.md").write_text(prompt)
    (stage / "main.xsh").write_bytes((DRIVERS / "lock_driver.xsh").read_bytes())
    (stage / "input.json").write_text(json.dumps(data, ensure_ascii=False))
    return stage, [*checks, "passed", "failed"]


def prepare_diagnostic(stage: Path, guide: str) -> tuple[Path, list[object]]:
    files = {name: buildlib_file(FLEET_BASE, name) for name in ("targets_test.xsh", "lock_text_test.xsh")}
    files["xsht-config.ini"] = "test_roots = .\nmodule_path = .\n"
    dependency = ""
    cases: list[object]
    if stage.name == "quoted":
        name = TARGETS_FILE
        caller = LOCK_TEXT_FILE
        instructions = (
            "Fix quoted in targets.xsh. Buildlib diagnostics currently include raw control characters. "
            "Match Python repr for every Latin-1 character, including in mixed strings. For example a "
            "bell should appear as \\x07. Preserve printable Unicode, quote selection and all public "
            "APIs. Keep targets.xsh standalone. No external programs.")
        cases = [chr(code) for code in range(256)]
        cases.extend(["", "café 火 😀", "can't", "a'\"\\b", "a\n\tb\r", "\0a\x1b[0m",
                      "π\x7f\x85", "'\xa0'", "é\xadé", "\a'\\\"\b\f", "".join(map(chr, range(256)))])
    elif stage.name == "lock_numbers":
        name = LOCK_TEXT_FILE
        caller = "locks.xsh"
        files.update({file: buildlib_file(FLEET_BASE, file) for file in (TARGETS_FILE, "hashing.xsh", "http_status.xsh")})
        dependency = files[TARGETS_FILE]
        instructions = (
            "Fix malformed number diagnostics in lock_text.xsh to match Python json.loads. For example "
            "0. at the top level should report Extra data, and [0e followed by a newline should point "
            "at the e, not the next line. Cover leading zeroes, missing fractional digits and truncated "
            "exponents, including nested values. Preserve character coordinates, the typed errors, valid "
            "documents and other diagnostics. Keep all public APIs. No external programs. "
            "The imported targets.xsh precedes lock_text.xsh.")
        numbers = ["01", "-03", "2.", "-0.e", "1e", "-0E+", "2.50e-", "1e--", "3eé", "1e\n", "-2E+\n", "0.4e-\n"]
        cases = [prefix + number + suffix
                 for prefix, suffix in [("", ""), (" \n\t", " "), ("[", "]"), ('{"é": ', "}"), ('[1,\n{"火":[', "]}]")]
                 for number in numbers]
        cases.extend(["[1 2]", "[1.2.3]", "2e2e", "[-]", "true false", '{"x":01}', '{"x": 2,}', "[.5]", "0."])
    else:
        raise ValueError("unknown diagnostic ticket")
    files[caller] = buildlib_file(FLEET_BASE, caller)
    parent = buildlib_file(FLEET_BASE, name)
    _, expected = reference(stage.name, cases)
    data = dict(name=name, files=files, tests=[], external=True, inputs=json.dumps(cases),
                caller=(DRIVERS / f"{stage.name}_driver.xsh").read_text())
    stage.mkdir()
    (stage / "parent.xsh").write_text(parent)
    if dependency:
        (stage / TARGETS_FILE).write_text(dependency)
    (stage / "prompt.md").write_text(
        instructions + "\n" + guide + f"\nRead-only caller {caller}:\n" + files[caller]
        + f"\nEdit only {name} copied into solution.xsh.\n" + dependency + parent)
    (stage / "main.xsh").write_bytes((DRIVERS / "integration_driver.xsh").read_bytes())
    (stage / "input.json").write_text(json.dumps(data, ensure_ascii=False))
    return stage, expected


def prepare_json(stage: Path, guide: str) -> tuple[Path, list[object]]:
    parent = buildlib_file(FLEET_BASE, JSON_FILE)
    dependency = buildlib_file(FLEET_BASE, IMAGE_FILE)
    instructions = (
        "Fix the complete python_json.xsh module below. Release manifests must match Python json.dumps "
        "byte for byte. The current renderer emits 0.00001 where Python writes 1e-05. Match Python's "
        "notation for finite floats of either sign, preserving precision, including nested values. "
        "Keep the public API, indentation, object ordering, escaping and existing errors unchanged. "
        "No external programs. The imported image_bytes.xsh comes first, followed by python_json.xsh.\n")
    values: list[object] = [
        sign * float(f"{digits}e{exponent}")
        for exponent in (-7, -6, -5, -4, -3, 0, 15, 16)
        for digits in ("1", "2.5", "4.00001", "9.87654321012345")
        for sign in (1, -1)
    ]
    values.extend([0.0, -0.0, 5e-324, 1.7976931348623157e308, 1.0000000000000003e-5,
                   -9.999999999999999e-5, "0.00001", {"z": [1e-5, {"b": -8.13e-5, "a": True}], "a": "café"}])
    manifests: list[object] = [
        dict(product="cpython", version="3.15.1", target="aarch64-apple-darwin",
             source_revision="a" * 40, sources_lock_sha256="b" * 64, schema_version=1, **extra)
        for extra in ({"ratio": 1e-5}, {"z": {"times": [0.0001, -3.14159e-5]}, "a": "µs"}, {"count": 3})
    ]
    _, written = reference("write_manifest", manifests)
    expected: list[object] = [json.dumps(value, sort_keys=True, indent=2) for value in values]
    expected.extend(written)
    inputs = dict(values=[json.dumps(v) for v in values], manifests=[json.dumps(m) for m in manifests])
    files = {name: buildlib_file(FLEET_BASE, name) for name in (
        "python_json_test.xsh", "release_assets.xsh", "hashing.xsh", "lock_text.xsh", "targets.xsh")}
    files[IMAGE_FILE] = dependency
    files["xsht-config.ini"] = "test_roots = .\nmodule_path = .\n"
    data = dict(name=JSON_FILE, files=files, tests=[], external=True,
                caller=(DRIVERS / "python_json_driver.xsh").read_text(), inputs=json.dumps(inputs))
    stage.mkdir()
    (stage / "parent.xsh").write_text(parent)
    (stage / IMAGE_FILE).write_text(dependency)
    (stage / "prompt.md").write_text(instructions + guide + "\n" + dependency + parent)
    (stage / "main.xsh").write_bytes((DRIVERS / "integration_driver.xsh").read_bytes())
    (stage / "input.json").write_text(json.dumps(data, ensure_ascii=False))
    return stage, expected


def settlement_cases() -> tuple[list[dict], list[object]]:
    outcomes = {"ready": ("current", "cached"), "ok": ("applied", "added"),
                **{name: ("failed", "failed") for name in ("probe", "apply", "verify", "conflict", "post")},
                "dependent": ("blocked", "failed prerequisites: probe"),
                "join": ("blocked", "failed prerequisites: dependent, apply")}
    causes = {"probe": "probe:31:failed", "apply": "apply:47:failed", "verify": "verify:59:failed"}
    parents = {"dependent": ["probe"], "join": ["dependent", "apply"]}
    phases = {"ready": 1, "ok": 3, "probe": 1, "apply": 2, "verify": 3, "conflict": 1, "post": 3}
    cases = []
    expected: list[object] = []
    for order in [[], ["ready", "ok"], ["conflict", "post"], ["verify", "apply", "probe"], list(outcomes)]:
        for jobs in (1, 3):
            cases.append(dict(order=order, needs={name: parents.get(name, []) for name in order}, jobs=jobs))
            rows = [dict(name=name, state=outcomes[name][0], detail=outcomes[name][1]) for name in order]
            calls = [f"{name}-{phase}" for name in order for phase in ("probe", "apply", "verify")[:phases.get(name, 0)]]
            expected.append(dict(outcomes=rows, causes={name: causes[name] for name in order if name in causes},
                                 legacy=True, calls=sorted(calls)))
    cases.append(dict(order=["ok"], needs={"ok": []}, jobs=0))
    expected.append(dict(failure="jobs must be positive", legacy=True, calls=[]))
    return cases, expected


def prepare_settlement(stage: Path, guide: str) -> tuple[Path, list[object]]:
    source = buildlib_file(SETTLE_FIX + "^", SETTLE_FILE)
    instructions = (
        "Extend the complete check_graph.xsh module below. Export type Settlement = "
        "{outcomes: List[Outcome], causes: Map[Error]} and export proc settle(graph: Graph, "
        "tasks: Map[Task], jobs: Int) -> Result[Settlement, Error]. Return the same ordered outcomes as "
        "reconcile. In causes keep each original callback error under the failing task name, preserving "
        "its type and payload. Omit tasks that returned normally, including conflicts, blocked tasks and "
        "failed postconditions. Preserve scheduling, jobs validation, all existing exports and behavior. "
        "Execute each callback only as required in the existing run. No external programs.\n")
    cases, expected = settlement_cases()
    regressions = ["selection_preserves_first_discovery_and_topological_waves", "outcomes_keep_states_and_details",
                   "failures_block_dependents_with_ordered_prerequisites", "shared_resources_exclude_each_other_while_others_run"]
    tests = [f"./check_graph_test.xsh::test_{name}" for name in regressions]
    files = {name: buildlib_file(SETTLE_FIX + "^", name) for name in ("check_graph_test.xsh", "xsht-config.ini")}
    data = dict(name=SETTLE_FILE, files=files, tests=tests, external=True,
                caller=(DRIVERS / "settle_driver.xsh").read_text(), inputs=json.dumps(cases))
    stage.mkdir()
    (stage / "parent.xsh").write_text(source)
    (stage / "prompt.md").write_text(instructions + guide + "\n" + source)
    (stage / "main.xsh").write_bytes((DRIVERS / "integration_driver.xsh").read_bytes())
    (stage / "input.json").write_text(json.dumps(data, ensure_ascii=False))
    return stage, expected


def prepare_causes(stage: Path, guide: str) -> tuple[Path, list[object]]:
    parent = buildlib_file(FLEET_BASE, CAUSES_FILE)
    module = buildlib_file(FLEET_BASE, SETTLE_FILE)
    name = "test_settle_preserves_typed_causes"
    instructions = (
        f"Append a native test named {name} to {CAUSES_FILE}. Keep all existing bytes. "
        "Cover the public check_graph.settle contract relied on by the task runner. Check the original "
        "error variants and messages are keyed by the task that raised them, including probe and apply "
        "errors. A conflict, a blocked dependent and a current task must not get causes. Check ordered "
        "outcomes agree with reconcile. Exercise one and multiple jobs without relying on completion order. "
        "Reuse existing helpers. No external programs or filesystem operations in the new test. "
        f"The reference module {SETTLE_FILE} comes first, followed by the test file.\n")
    changes = [
        ("cause: failure)", "cause: null)"),
        ("cause: failure)", "cause: error.failure(failure.message))"),
        ("causes.set(item.name, failure)", 'causes.set("other", failure)'),
        ("Ok(settle(graph, tasks, jobs)?.outcomes)", "Ok([])"),
    ]
    for state in ("failed", "blocked", "current"):
        changes.append(("  Ok(Settlement(", "  for item in state.finished.values() {\n"
                        f'    if item.state == "{state}" and item.name not in causes {{\n'
                        "      causes = causes.set(item.name, error.failure(item.detail))\n"
                        "    }\n  }\n  Ok(Settlement("))
    variants = [module]
    for original, replacement in changes:
        if module.count(original) != 1:
            raise ValueError("Buildlib settlement source changed")
        variants.append(module.replace(original, replacement))
    data = dict(parent=parent, variants=variants, test=f"./{CAUSES_FILE}::{name}",
                config=buildlib_file(FLEET_BASE, "xsht-config.ini"))
    stage.mkdir()
    (stage / "parent.xsh").write_text(parent)
    (stage / SETTLE_FILE).write_text(module)
    (stage / "prompt.md").write_text(instructions + guide + "\n" + module + parent)
    (stage / "main.xsh").write_bytes((DRIVERS / "causes_driver.xsh").read_bytes())
    (stage / "input.json").write_text(json.dumps(data, ensure_ascii=False))
    return stage, ["passed"] + ["failed"] * len(changes)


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
    action: Literal["Fix", "Extend"] = "Fix"

    def read(self, path: str, *, fixed: bool) -> str:
        return buildlib_file(self.fix if fixed else self.fix + "^", path)

    def module(self, *, fixed: bool) -> str:
        return self.excerpt(self.read(self.filename + ".xsh", fixed=fixed),
                            self.fixed_lines if fixed else self.parent_lines)

    def excerpt(self, data: str, selected: tuple[tuple[int, int], ...]) -> str:
        lines = data.splitlines(keepends=True)
        parts = ["##! Buildlib maintenance exercise.\n"]
        for start, end in selected:
            for line in lines[start - 1:end]:
                if line.startswith(f"proc {self.entry}("):
                    parts.append(f"## {self.entry} for the standalone fixture.\nexport ")
                    line = line.replace("Result[List[Str]]", "Result[List[Str], Error]")
                parts.append(line)
            parts.append("\n")
        module = "".join(parts)
        if sum(module.count(f"export {kind} {self.entry}(") for kind in ("proc", "pure")) != 1:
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
GRAPH = Change("prepare", "check_graph", "7b5b8cc7eb030f40634f3e8cae16400ed36855d2",
               ((3, 4), (37, 129)), ((3, 4), (37, 168)), "graph_driver.xsh",
               "Add specific dependency diagnostics. Validate the full graph before selection. In priority order "
               "report exactly: duplicate task name, missing task prerequisites: a, b (all missing names, sorted "
               "and deduplicated), task dependency cycle: ['a', 'b', 'a'] (begin at the first declared cycle "
               "member and follow dependency to dependent, repeating the start), unknown task 'name' (first "
               "unknown requested target). Each cyclic graph has one simple cycle. Keys are exactly the distinct "
               "declared names, identifiers are plain ASCII, targets are nonempty. Preserve successful ordering, "
               "predecessor closure and priority. Use only XSH built-ins.", graph_cases, "Extend")
REQUIRED = Change("parse_required", "release_gate", "073ad919c4e9ab5e9ab08df5cdb27c8dae46e4a3",
                  ((89, 105),), ((89, 106),), "required_driver.xsh",
                  "Support native .niceforge/workflows/ files alongside .github/workflows/. The same basename "
                  "in both directories identifies two distinct workflows. Keep the same basename restrictions, "
                  "validation order, error messages and treatment of whitespace. No file access.",
                  required_cases, "Extend")
DOCUMENT = Change("decode_json", "lock_text", "4d6225c382d63eb932438c7e59d10b8098610ff5",
                  ((4, 5), (16, 105)), ((4, 5), (16, 108)), "document_driver.xsh",
                  "Duplicate object keys and integers beyond 64 bits can lose the lock path. Wrap every "
                  "decoder failure as LockDocumentError.Invalid with the supplied path, reason 'invalid JSON: "
                  "<detail>' and message '<source>: <reason>'. Keep existing syntax locations and successful "
                  "values. Otherwise preserve the original decoder message as the detail. No I/O.",
                  document_cases)
REPLY = Change("qmp_response", "vm", "9c47b7166647dcadcee01fc8d3615995b42c553f",
               ((51, 86), (98, 121)), ((51, 86), (98, 121)), "reply_driver.xsh",
               "A QEMU command rejection loses its description when the caller prints the error message. "
               "Keep QmpError.Rejected and its class but carry the server's desc as the error message. "
               "You can change the rejected variant's payload. Keep successful replies, pending bytes, event "
               "skipping, deadline, protocol failures and existing default values. No external commands.",
               reply_cases)
HISTORY = {change.entry: change for change in (LOGS, CHANGES, CAPTURE, GRAPH, REQUIRED, DOCUMENT, REPLY)}


@dataclass(frozen=True)
class Port:
    entry: str
    contract: str
    cases: Callable[[], list[object]]


TARGET = Port("native_target", "Export proc native_target(system: Str, machine: Str) -> Result[Str, Error]. "
              "Both arguments are supplied. On success return the matching triple only. On unsupported input "
              "return an error with the exact Python message, including original case and the sorted list of "
              "supported triples. Do not inspect the real host.", target_cases)
ASSETS = Port("checksum_assets", "Export proc checksum_assets(directory: Path, name: Str) -> Result[List[Str], Error]. "
              "The directory exists and has UTF-8 names. Return only the basenames, in byte order. On any "
              "rejection return an error. Error text is not graded. Do not modify directory contents.", asset_cases)
SUMS = Port("write_sha256sums", "Export proc write_sha256sums(directory: Path, name: Str) -> Result[Path, Error]. "
            "Write the exact checksum file for an existing directory of UTF-8 names and arbitrary binary contents. "
            "Use built-in hashing. The output name is one safe component. Replace it atomically even if it is a "
            "symlink. Publish mode 0644. Leave other entries intact. On invalid input return an error without "
            "changing the directory. Error text is not graded.", sums_cases)
BUDGETS = Port("load_budgets", "Export type ReleaseBudgets = {path: Path, targets: Map[Map[Any]]} and export proc "
               "load_budgets(source: Path) -> Result[ReleaseBudgets, Error]. The supplied UTF-8 file must be "
               "preserved. Return an error for invalid input. Error text is not graded. Objects have unique "
               "keys and numbers are finite within range.", budget_cases)
NATIVE = Port("native_result", "Define type Native = {ready: Bool, report: Any} and export proc "
              "native_result(output: Bytes, level: Str, operation: Str) -> Result[Native, Error]. "
              "Return the Python pair as Native, including the empty report for invalid input. "
              "Inputs are UTF-8 JSON (unique keys) or invalid. Preserve all fields of the returned report. "
              "Do not read files or query the host.", native_cases)
TICKETS: dict[str, Change | Port] = {
    task.entry: task for task in (*HISTORY.values(), TARGET, ASSETS, SUMS, BUDGETS, NATIVE)
}


def prepare(root: Path, change: Change | Port, guide: str) -> tuple[Path, list[object]]:
    stage = root / change.entry
    stage.mkdir()
    if isinstance(change, Port):
        instructions = "Port the following Python function to a complete XSH module. No external commands. "
        inputs = change.cases()
        before, expected = reference(change.entry, inputs)
        driver = f"{change.entry}_driver.xsh"
    else:
        instructions = f"{change.action} the following existing XSH module. Preserve the export signature. Return the entire module. "
        before = change.module(fixed=False)
        inputs, expected = change.examples()
        driver = change.driver
    (stage / "prompt.md").write_text(instructions + change.contract + "\n" + before + "\n" + guide)
    (stage / "main.xsh").write_bytes((DRIVERS / driver).read_bytes())
    (stage / "input.json").write_text(json.dumps(inputs))
    return stage, expected
