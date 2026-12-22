"""Offline controls for lab operations. No author and no inference endpoint."""

import hashlib
from itertools import permutations
import json
import os
from pathlib import Path
import subprocess

import pytest

from autonomy import MODULES
from guest_inference import LINT_COMMAND
import telemetry
from xsh_cli import DRIVER, LOG, Task, file_cases, prepare_cli
from xsh_history import HISTORY, reference
from xsh_port import BINDING_TRACKS, LINT_TRACKS, Track, grade, selected_track, verify_track


HOST = DRIVER.with_name("parse_host_control.xsh").read_text()
MEMORY = DRIVER.with_name("memory_summary_control.xsh").read_text()
SAVE = r'''let path = fp"{args[0]}"
path.parent().mkdir(parents: true)?
let value = json.decode(args[1])?
path.write_atomic(json.encode(value, pretty: true, ensure_ascii: true)? + "\n")?
'''
SAVE_TRY = r'''let path = fp"{args[0]}"
let value = json.decode(args[1])?
match try {
  path.parent().mkdir(parents: true)
  path.write_atomic(json.encode(value, pretty: true, ensure_ascii: true)? + "\n")?
} {
  Ok(_) => exit 0
  Err(e) => {
    eprint $e.message
    exit 3
  }
}
'''
PUBLISH = '''let source = fp"{args[0]}"
let dest = fp"{args[1]}"
let parent = dest.parent()
let pid = process.current_pid()?
let tmp = fp"{parent}/.link-{pid}"
tmp.symlink(to: source.resolve()?)?
defer tmp.remove()
tmp.rename(to: dest, overwrite: true)?
'''
PUBLISH_TRY = '''proc swap(source: Path, dest: Path) {
  let target = source.resolve()?
  let pending = fs.temp_sibling(dest)?
  pending.symlink(to: target)?
  defer pending.remove()
  pending.rename(to: dest, overwrite: true)?
}
let source = fp"{args[0]}"
let dest = fp"{args[1]}"
match try { swap(source, dest)? } {
  Ok(_) => exit 0
  Err(e) => eprint $e.message
}
exit 3
'''
TAIL = '''let source = args[0] as Path
let target = args[1] as Path
let offset = args[2] as Int
match try {
  let data = (source / "server.log").read_bytes()?
  (target / "server.log").write(data[offset..])?
} {
  Ok(_) => exit 0
  Err(e) => eprint $e.message
}
exit 3
'''
REPLACE = r'''proc change() {
  let path = args[0] as Path
  let old = args[1]
  let text = path.read_text()?.replace("\r\n", with: "\n").replace("\r", with: "\n")
  let parts = text.split(old, maxsplit: 1)
  if parts.len() != 2 { fail "missing" }
  path.write(parts.join(args[2]))
}
match try { change()? } {
  Ok(_) => exit 0
  Err(e) => eprint $e.message
}
exit 3
'''
BOUND_RESULT = REPLACE.replace("match try { change()? }", "let result = try { change()? }\nmatch result")
BOUND_BAD = BOUND_RESULT.replace("change()?", "change()")
DEADLINE = '''let logs = fp"{args[0]}"
let child = spawn process.command_argv(args[1], args[1..], stdin: b"", stdout: logs / "check.out",
  stderr: logs / "check.err", new_session: true)?
if let done = process.wait_timeout([child], 1s)? {
  let code = done.status.exit_code()?
  print (if code == 0 { "pass" } else { "fail" })
  exit code
}
child.cancel(signal: "TERM", kill_after: 250ms)
print "timeout"
exit 124
'''


@pytest.fixture(scope="module")
def driver(tmp_path_factory: pytest.TempPathFactory) -> Path:
    if "CODEMODE_ROOT" not in os.environ:
        pytest.skip("requires the pinned Code Mode image")
    xsh = Path(os.environ["CODEMODE_ROOT"])
    command = xsh / "bench/codemode/codemode"
    verify_track(command, tmp_path_factory.mktemp("track") / "api", (xsh / "docs/agent-context.md").read_text())
    return command


NESTED_RESULTS = [
    (Task.SAVE, SAVE_TRY, SAVE_TRY.replace('")?', '")'), [5]),
    (Task.PUBLISH, PUBLISH_TRY, PUBLISH_TRY.replace("swap(source, dest)?", "swap(source, dest)"), [3, 4, 5]),
    (Task.TAIL, TAIL, TAIL.replace("data[offset..])?", "data[offset..])"), [7, 8]),
    (Task.REPLACE, REPLACE, REPLACE.replace("change()?", "change()"), [5, 6, 7, 8]),
]


@pytest.mark.parametrize(("task", "good", "bad", "broken"), [
    *NESTED_RESULTS,
    (Task.REPLACE, BOUND_RESULT, BOUND_BAD, [5, 6, 7, 8]),
    (Task.TAIL, TAIL, TAIL.replace("data[offset..]", "data"), [2, 3, 4, 5]),
    (Task.REPLACE, REPLACE, REPLACE.replace("parts.join(args[2])", "text.replace(old, with: args[2])"), [0, 1, 2, 3]),
    (Task.REPLACE, REPLACE, REPLACE.replace("path.write(parts.join(args[2]))",
                                          "if let i = text.find(old) { path.write(text[..i] + args[2] + "
                                          "text[i + old.byte_len()..]) }"), [2]),
    (Task.HOST, HOST, HOST.replace(' and !("discharging" in batt.lower())', ""), [11]),
    (Task.MEMORY, MEMORY, MEMORY.replace("start ?? used", "used"), [3]),
    (Task.MEMORY, MEMORY, MEMORY.replace('"K" => 1048576.0', '"K" => 1024.0'), [7]),
    (Task.SAVE, SAVE, SAVE.replace(".write_atomic(", ".write("), [3]),
    (Task.PUBLISH, PUBLISH, PUBLISH.replace("defer tmp.remove()", ""), [4]),
    (Task.PUBLISH, PUBLISH, PUBLISH.replace(", overwrite: true", ""), [1, 2]),
    (Task.DEADLINE, DEADLINE, DEADLINE.replace("new_session: true", "same_group: true"), [3]),
])
def test_operation_controls(driver: Path, tmp_path: Path, task: Task, good: str, bad: str, broken: list[int]) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "", "", True, task)
    for source, failures in ((good, []), (bad, broken)):
        (stage / "solution.xsh").write_text(source)
        subprocess.run([driver, "module", stage], check=True)
        execution = json.loads((stage / "execution.json").read_text())
        assert execution["exit"] == 0 and not execution["stderr"], execution["stderr"]
        actual = [json.loads(line) for line in execution["stdout"].splitlines()]
        mismatches = [i for i, (left, right) in enumerate(zip(expected, actual, strict=True)) if left != right]
        assert mismatches == failures, (actual, expected)
        assert grade(stage, expected) == (not failures)
        if failures and task == Task.DEADLINE:
            assert actual[3]["running"] and not expected[3]["running"]
    if task == Task.DEADLINE:
        (stage / "solution.xsh").write_text(good.replace("[child], 1s", "[child], 200ms"))
        subprocess.run([driver, "module", stage], check=True)
        execution = json.loads((stage / "execution.json").read_text())
        actual = [json.loads(line) for line in execution["stdout"].splitlines()]
        assert actual[3] == expected[3] | {"deadline": False}
        assert not grade(stage, expected)


@pytest.mark.parametrize(("good", "bad", "diagnoses"), [
    *(pytest.param(good, bad, LINT_TRACKS, id=task.value) for task, good, bad, _ in NESTED_RESULTS),
    pytest.param(BOUND_RESULT, BOUND_BAD, BINDING_TRACKS, id="replace_once-binding"),
])
def test_nested_result_diagnostic(driver: Path, tmp_path: Path, good: str, bad: str,
                                  diagnoses: tuple[Track, ...]) -> None:
    track = selected_track()
    candidate = track in LINT_TRACKS
    command = LINT_COMMAND if candidate else "xsht lint solution.xsh"
    (tmp_path / "input.json").write_text("[]")
    (tmp_path / "main.xsh").write_text(f"let out = run.capture --text {command}\n"
                                      "print (json.encode({status: out.status.exit_code()?, text: out.stderr})?)\n")
    for source, diagnosed in ((bad, track in diagnoses), (good, False)):
        (tmp_path / "solution.xsh").write_text(source)
        subprocess.run([driver, "module", tmp_path], check=True)
        ran = json.loads((tmp_path / "execution.json").read_text())
        assert ran["exit"] == 0 and not ran["stderr"], ran["stderr"]
        lint = json.loads(ran["stdout"])
        assert lint["status"] in ((0,) if candidate else (0, 1)), lint
        assert lint["text"].count("note[lint.try-result-match]:") == int(diagnosed), lint
        if diagnosed:
            assert "add `?` to the call inside `try`" in lint["text"]


PROPOSALS = Path(__file__).parent / "evidence/refresh/2026-12-22-proposals"


def apply_patch(tmp_path: Path, patch: Path) -> None:
    env = dict(PATH=os.environ["PATH"], GIT_CEILING_DIRECTORIES=str(tmp_path.parent.resolve()),
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    subprocess.run(["git", "apply", "--no-index", patch.resolve()], cwd=tmp_path, env=env, check=True)


def apply_proposal(tmp_path: Path, task: Task, digest: str, *, patch: str | None = None) -> bytes:
    apply_patch(tmp_path, PROPOSALS / f"{patch or task}.patch")
    source = (tmp_path / f"proposals/{task}.xsh").read_bytes()
    assert hashlib.sha256(source).hexdigest() == digest
    return source


@pytest.mark.parametrize(("task", "patch", "digest"), [
    (Task.SETTLE, "settle", "8b960d01b6dbe61b1b5ad36ecda41f047e050a6eab1930172bea1d41a565d47e"),
    (Task.SETTLE, "settle-native", "10a73ce6aff60dd23e40c82f624bfd6b06b88651321a67afec157386c27b759a"),
    (Task.CAUSES, "settle_tests", "b5e7ae7b7a11953f4dbe476b8441a31385353fdfcd6e9551df1a1d642b41a001"),
    (Task.CAUSES, "settle_tests-reviewed", "0fb9a49d246b45acb7c56e46213ea6af33165dbc8b1b91fbaefbc5370b5c7286"),
    (Task.JSON, "python_json", "3bb8ef344d0552813dab2682e3f33bfa25c053d9eeaf0472b8d87033a5ac75da"),
    (Task.QUOTED, "quoted", "5b169c7fa393402adead1e298ebbaceec46b89a7977990ff0b9dd3fb5b12536a"),
    (Task.QUOTED, "quoted-serial", "a6b9631ca692463fbd50da4824eee11c545069ebc40044ff5bb8a696adbd4016"),
    (Task.NUMBERS, "lock_numbers-timeout", "7f3a1104f16649ed3262f61ee115c0501009b54f0ac5fac7851d13170ee80b31"),
])
def test_int4_module_proposal(driver: Path, tmp_path: Path, task: Task, patch: str, digest: str) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "", "", True, task)
    target = tmp_path / "src/buildlib/xsh" / MODULES[task]
    target.parent.mkdir(parents=True)
    target.write_bytes((stage / "parent.xsh").read_bytes())
    apply_patch(tmp_path, PROPOSALS / "parents" / f"{patch}.patch")
    source = target.read_bytes()
    assert hashlib.sha256(source).hexdigest() == digest
    (stage / "solution.xsh").write_bytes(source)
    subprocess.run([driver, "module", stage], check=True)
    assert grade(stage, expected)
    if task is Task.QUOTED:
        pairs = [("a'", "\\"), ('"😀', "'"), ("未\\\n", '"é'), ("\\x0", "\u0301Ω")]
        cases = [left + chr(n) + right for left, right in pairs for n in range(256)]
        symbols = ["•", "—", "…", "€", "→", "▪", "♠", "✓", "☃", "火", "𝄞", "←x‘quote’→", "• \x07 café", "『』", "🤖"]
        misses = diagnostic_misses(driver, stage, task, cases + symbols, 1039)
        assert misses == (symbols[:9] + symbols[11:13] if patch == "quoted-serial" else [])
    if task is Task.NUMBERS:
        heads = ("0", "-0", "12", "-91", "0.5", "-7.2")
        endings = ("E", "e+", "e-", "e?", "e\r", "E+\r\n", "e-\n", "E\t", "e+😀", "E-火",
                   "eE+", "e++", "e--", "e-+", "e 9", "ex", "e0.", "e-1E")
        numbers = [head + end for head in heads for end in endings]
        numbers.extend(head + end for head in ("0", "-0", "400", "-10")
                       for end in (".", ".🔥", ".e1", ".\n", ".\r\n", ".\t", ".+", ".?", ".3."))
        numbers.extend(["00", "-01", "0094", "-02e3", "-", "-e", "-?", "-.3", "+\n", ".5"])
        contexts = [("", ""), (" \n\t", " "), ("[", "]"), ('{"💡":\n', "}"), ('[null, \n{"未":[', "]}]")]
        cases = [prefix + n + suffix for prefix, suffix in contexts for n in numbers]
        misses = diagnostic_misses(driver, stage, task, cases, 767)
        assert misses == ['{"💡":\n' + head + end + "}" for head in heads for end in ("E", "e+", "e-")]


def diagnostic_misses(driver: Path, stage: Path, task: Task, cases: list[str], count: int) -> list[str]:
    data = json.loads((stage / "input.json").read_text())
    original = set(json.loads(data["inputs"]))
    extra = list(dict.fromkeys(case for case in cases if case not in original))
    assert len(extra) == count
    _, expected = reference(task, extra)
    if task is Task.NUMBERS:
        for text, row in zip(extra, expected, strict=True):
            with pytest.raises(json.JSONDecodeError) as exc:
                json.loads(text)
            assert row[0] == f"invalid JSON: {exc.value}"
    misses = []
    for start in range(0, len(extra), 144):
        sample = extra[start:start + 144]
        (stage / "input.json").write_text(json.dumps(data | dict(inputs=json.dumps(sample)), ensure_ascii=False))
        subprocess.run([driver, "module", stage], check=True)
        answers = expected[start:start + len(sample)]
        if not grade(stage, answers):
            record = json.loads((stage / "execution.json").read_text())
            assert record["exit"] == 0 and not record["stderr"] and not record["timed_out"], record
            actual = [json.loads(s) for s in record["stdout"].removesuffix("\n").split("\n")]
            misses.extend(s for s, a, b in zip(sample, answers, actual, strict=True) if a != b)
    return misses


def test_int4_intervals_proposal(driver: Path, tmp_path: Path) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "", "", True, Task.EVENTS)
    code = apply_proposal(tmp_path, Task.EVENTS, "ac00678324089d65c72b6cb70fe39c18ce716939ac61c82afbb6f46d4bc4cc3e")
    (stage / "solution.xsh").write_bytes(code)
    events = tmp_path / "input file"
    inputs = json.loads((stage / "input.json").read_text())
    for offset in ("-2.25", "0.0", "0.001"):
        for separator in ("\n", "\r\n"):
            for sequence in ("s", "r", "sr", "rs", "ssr", "srr", "srssr", "s?r", "sxsr", "rsrxs", "rssrr", "sxrsxr"):
                lines = ["progress", "", " {}", "{}"]
                for n, tag in enumerate(sequence):
                    kind = {"s": "turn_start", "r": "result", "x": "message", "?": None}[tag]
                    lines.append(json.dumps(dict(type=kind, _elapsed=n * 0.125, extra=dict(text="☃")), ensure_ascii=False))
                text = separator.join(lines)
                inputs.append(dict(input=text, argv=[events.name, offset]))
                events.write_text(text)
                pairs = telemetry.inference_intervals(events, float(offset))
                expected.append(["0", json.dumps(pairs) + "\n", "", text, LOG, "input file,run.log"])
    (stage / "input.json").write_text(json.dumps(inputs))
    subprocess.run([driver, "module", stage], check=True)
    assert grade(stage, expected)


@pytest.mark.parametrize(("task", "patch", "digest"), [
    (Task.TAIL, "save_server_log", "587a2415020f0f6f211e00780f707b9e9f5263f46de4ab3c896fe91665aa9747"),
    (Task.TAIL, "save_server_log-lint", "c8c6d5ab97790d80eb751a51d300f30e27e0e6d5a78647c3ade62c080f576d00"),
    (Task.REPLACE, "replace_once", "8e9f0f99f3684f828b3a8566d876a7c0e7b687d8f4c0522704c6b385f59efa2c"),
])
def test_int4_log_proposal(driver: Path, tmp_path: Path, task: Task, patch: str, digest: str) -> None:
    [(stage, expected)] = prepare_cli(tmp_path, "", "", True, task)
    source = apply_proposal(tmp_path, task, digest, patch=patch)
    (stage / "solution.xsh").write_bytes(source)
    subprocess.run([driver, "module", stage], check=True)
    assert grade(stage, expected)


BUILDLIB_EDITS = [
    (Task.LOGS, "49924a69c5c5e54ddf68ed610173d0b4c404ee1ee2642adea7c351f204f816c2"),
    (Task.CHANGES, "be4b6923cdd3f01216392b1042d4285a4785460f0d0dd83a8ca3344bcfcd0d57"),
    (Task.CAPTURE, "2e9f29415706fad816f7beb603cbe2aa23af31571776d5b6f32560f885d82bc0"),
    (Task.GRAPH, "845a11a9aaff7daff05643840101aafd51479725d5c2ef1e46a61284cfd566c1"),
    (Task.REPLY, "aab4ac8b169e5ab6962fdbb0bb6c4566a776e80e1721067bd871f1fc50342dfd"),
    (Task.REQUIRED, "d00b53e7cd6a7b9f717495baee6dc5094eed00de59ea0470ca37d5664d409fb2"),
]


@pytest.mark.parametrize(("task", "digest"), BUILDLIB_EDITS)
def test_buildlib_proposal(driver: Path, tmp_path: Path, task: Task, digest: str) -> None:
    change = HISTORY[task]
    cases, expected = change.examples()
    if task is Task.LOGS:
        for byte in range(256):
            cases.append(dict(console=[65, byte, 90], qemu=[0xc3, 0xa9]))
            expected.append("A" + (chr(byte) if byte < 128 else "") + "Z\né")
    if task is Task.CHANGES:
        for prefix in ("", " ", "  ", "目录 ", "dir/", "ü/ "):
            for suffix in ("", " ", "  ", " #1", "foo", " 🦊"):
                files = [prefix + "a", "  internal space ", "z" + suffix]
                cases.append(dict(output="\n".join(files) + "\n", code="0"))
                expected.append(files)
    if task is Task.REPLY:
        event = '{"event":"STOP"}\r\n'
        for prefix in ("", event, event * 4):
            for kind in ("Error", "错", 1, False, None):
                for detail in ("missing\n'asset'", "🔴", [], None):
                    error = {k: v for k, v in (("class", kind), ("desc", detail)) if v is not None}
                    cases.append(prefix + json.dumps({"id": 5, "error": error}) + "\r\n")
                    expected.append(dict(kind=kind if isinstance(kind, str) else "",
                                         message=detail if isinstance(detail, str) else ""))
            for pending in ("", event, '{"partial"'):
                cases.append(prefix + '{"id":5,"return":[1,false]}\n' + pending)
                expected.append(dict(value=[1, False], pending=pending))
    if task is Task.REQUIRED:
        for base in ("a", "nightly.A_0-9", ".hidden", "release.2.4"):
            for suffix in ("yml", "yaml"):
                paths = [f".{owner}/workflows/{base}.{suffix}" for owner in ("niceforge", "github")]
                for a, b in permutations(paths):
                    cases.extend([f"\t{a} \r\n\n {b}\t", f"{a}\n {b} \n {a}"])
                    expected.extend([[a, b], f"duplicate required workflow: {a}"])
        for base in ("", "dir/a", "a b", "🧰", "x@y", "a.yaml/", "é", "a#b"):
            for owner in ("niceforge", "github"):
                path = f".{owner}/workflows/{base}.yaml"
                cases.append(f" {path}\n{path}\n")
                expected.append(f"invalid required workflow path: {path}")
    if task is Task.GRAPH:
        extra: list[object] = []
        names = ["parse", "lint", "test", "pack"]
        edges = [(child, parent) for i, child in enumerate(names) for parent in names[:i]]
        for bits in range(1 << len(edges)):
            needs = {name: [] for name in names}
            for index, (child, parent) in enumerate(edges):
                if bits & (1 << index):
                    needs[child].append(parent)
            extra.append(dict(declared=names[::-1], needs=needs, targets=["pack", "test"]))
        for order in permutations("abc"):
            extra.append(dict(declared=order, needs=dict(a=["c"], b=["a"], c=["b"]), targets=["b"]))
        names = [f"step{i}" for i in range(32)]
        extra.append(dict(declared=names, needs={n: names[max(0, i - 1):i] for i, n in enumerate(names)},
                          targets=names[-1:]))
        cases.extend(extra)
        expected.extend(reference(task, extra)[1])
    (tmp_path / "solution.xsh").write_bytes(apply_proposal(tmp_path, task, digest))
    (tmp_path / "input.json").write_text(json.dumps(cases))
    (tmp_path / "main.xsh").write_bytes(DRIVER.with_name(change.driver).read_bytes())
    subprocess.run([driver, "module", tmp_path], check=True)
    assert grade(tmp_path, expected)


REGRESSIONS = {
    Task.LOGS: ["logs_with_bytes_that_are_not_utf8_still_show_markers"],
    Task.CHANGES: ["a_path_keeps_its_leading_space"],
    Task.CAPTURE: ["buildlib_pilot_reads_and_executes_configuration"],
    Task.GRAPH: ["graph_diagnostics_match_buildlib_dag"],
    Task.REQUIRED: ["a_native_workflow_is_proved_by_the_same_rules_as_a_github_one",
                    "a_run_of_one_workflow_directory_never_satisfies_the_other",
                    "inputs_are_validated_at_the_boundary"],
    Task.REPLY: ["qmp_query_reports_qmp_error_class_and_message"],
}
PARENT_FAILURES = {
    Task.LOGS: "invalid-utf8:",
    Task.CHANGES: "a file whose name starts with a space: want test=true",
    Task.CAPTURE: "bytes-resize: No such file or directory",
    Task.GRAPH: '== "duplicate task name"',
    Task.REQUIRED: "invalid required workflow path: .niceforge/workflows/test.yml",
    Task.REPLY: "vm_test.xsh:457:",
}


def apply_historical_edit(tmp_path: Path, task: Task, digest: str, parent: str) -> str:
    change = HISTORY[task]
    excerpt = apply_proposal(tmp_path, task, digest).decode()
    target = tmp_path / "src/buildlib/xsh" / f"{change.filename}.xsh"
    target.parent.mkdir(parents=True)
    target.write_text(parent)
    apply_patch(tmp_path, PROPOSALS / "parents" / f"{task}.patch")
    patched = target.read_text()
    original = parent.splitlines(keepends=True)
    edited = patched.splitlines(keepends=True)
    *prefix, (start, end) = change.parent_lines
    last = end + len(edited) - len(original)
    slices = (*prefix, (start, last))
    assert change.excerpt(patched, slices).rstrip("\n") == excerpt.rstrip("\n")
    previous = 0
    for first, stop in change.parent_lines:
        assert edited[previous:first - 1] == original[previous:first - 1]
        previous = stop
    assert edited[last:] == original[end:]
    return patched


@pytest.mark.parametrize(("task", "digest"), BUILDLIB_EDITS)
def test_buildlib_integration(driver: Path, tmp_path: Path, task: Task, digest: str) -> None:
    change = HISTORY[task]
    filename = f"{change.filename}.xsh"
    parent = change.read(filename, fixed=False)
    proposal = apply_historical_edit(tmp_path, task, digest, parent)
    test = f"{change.filename}_test.xsh"
    paths = [test, "xsht-config.ini"]
    if task is Task.REPLY:
        paths.append("fixtures/vm/fake_qmp.xsh")
    files = {name: change.read(name, fixed=True) for name in paths}
    tests = [f"./{test}::test_{name}" for name in REGRESSIONS[task]]
    if task is Task.CAPTURE:
        for dep in ("check_config", "check_graph", "lifecycle", "tool_cache", "lock_text", "targets"):
            path = dep + ".xsh"
            files[path] = change.read(path, fixed=False)
            assert files[path] == change.read(path, fixed=True)
        files["capture_test.xsh"] = DRIVER.with_name("capture_integration.xsh").read_text()
        tests.append("./capture_test.xsh::native_reporter_with_missing_tmpdir")
    cases, expected = change.examples()
    _, use, caller = DRIVER.with_name(change.driver).read_text().partition("\nuse solution\n")
    assert use and "solution." in caller
    data = dict(name=filename, files=files, tests=tests, external=False,
                caller=caller.replace("solution.", ""), inputs=json.dumps(cases))

    def check(version: str, source: str, failure: str | None = None) -> None:
        stage = tmp_path / version
        stage.mkdir()
        (stage / "input.json").write_text(json.dumps(data, ensure_ascii=False))
        (stage / "solution.xsh").write_text(source)
        (stage / "main.xsh").write_bytes(DRIVER.with_name("integration_driver.xsh").read_bytes())
        subprocess.run([driver, "module", stage], check=True)
        record = json.loads((stage / "execution.json").read_text())
        assert not record["timed_out"]
        if failure:
            assert record["exit"] == (2 if task is Task.REPLY else 1), record["stderr"]
            assert failure in record["stderr"], record["stderr"]
            if task is Task.REPLY:
                assert "err[check.pattern-field]" in record["stderr"]
            else:
                assert "1 failed; 0 skipped" in record["stderr"]
        assert grade(stage, expected) == (failure is None), record["stderr"]

    check("parent", parent, PARENT_FAILURES[task])
    check("fixed", change.read(filename, fixed=True))
    if task is Task.REPLY:
        check("submission", proposal, "vm.xsh:178:")
        old = "Rejected {class, desc}) => return Err(QmpError.Rejected(class:, desc:))"
        assert proposal.count(old) == 1
        check("manual", proposal.replace(old, old.replace("desc", "message")))
    else:
        check("submission", proposal)


def test_publish_proposal(driver: Path, tmp_path: Path) -> None:
    source = apply_proposal(tmp_path, Task.PUBLISH, "e259565bf5ef49a5ad789439a181854a1d279a278bc9b7f1407804fa0ae0be28")
    [(stage, expected)] = prepare_cli(tmp_path, "", "", True, Task.PUBLISH)
    (stage / "solution.xsh").write_bytes(source)
    subprocess.run([driver, "module", stage], check=True)
    assert grade(stage, expected)
    cases = [[root, dest]
             for root in ("build one", "alias", "alias/info", "build one/../alias", "alias/missing")
             for dest in ("old", "live", "empty", "empty/中文 🦊", " .current ", "alias/.other", "none/current")]
    expected = file_cases(stage, Task.PUBLISH, cases)
    subprocess.run([driver, "module", stage], check=True)
    assert grade(stage, expected)


def check_process_effect(driver: Path, stage: Path, source: bytes, call: str) -> dict:
    stage.mkdir()
    (stage / "solution.xsh").write_bytes(source)
    (stage / "input.json").write_text("[]")
    (stage / "main.xsh").write_text(f"""use solution
without process {{
  tempdir room {{
    let _ = solution.{call}
  }}
}}
""")
    subprocess.run([driver, "module", stage], check=True)
    return json.loads((stage / "execution.json").read_text())


@pytest.mark.parametrize("source", [b'''##! Test a helper called through an imported module.
proc helper() {
  let _ = run.capture --text true
}
## Return a fixed value.
export proc answer() -> Int {
  helper()
  42
}
''', b'''##! Test a declared effect bound.
## Return a fixed value.
export proc answer() [io] -> Int { 42 }
'''], ids=["helper", "broad-declaration"])
def test_transitive_process_effect(driver: Path, tmp_path: Path, source: bytes) -> None:
    record = check_process_effect(driver, tmp_path / "indirect", source, "answer()")
    assert record["exit"] == 2 and not record["stdout"]
    assert "err[check.effect-violation]" in record["stderr"]
    assert "solution.answer" in record["stderr"] and "without process" in record["stderr"]


@pytest.mark.parametrize(("task", "digest", "call"), [
    (Task.TARGET, "3638c4aca58517d0ef994bc7650f35d8abbdbeb2d477ff8fe91520da739ccdbb", 'native_target("Linux", "arm64")'),
    (Task.ASSETS, "0371677aae8808d9944146b5b85ae1860ac5597f4bcaa9f14279c20537513540", 'checksum_assets(room, "sha")'),
    (Task.BUDGETS, "303d1250717ad08b0ee0e42e8d28880488bf0cd78ee272e5388644783275f619", 'load_budgets(room / "absent")'),
])
def test_fleet_proposal(driver: Path, tmp_path: Path, task: Task, digest: str, call: str) -> None:
    source = apply_proposal(tmp_path, task, digest)
    record = check_process_effect(driver, tmp_path / "effects", source, call)
    assert record["exit"] == 0 and not record["stderr"] and not record["timed_out"], record["stderr"]
    [(stage, expected)] = prepare_cli(tmp_path, "", "", True, task)
    (stage / "solution.xsh").write_bytes(source)
    cases = json.loads((stage / "input.json").read_text())
    extra: list[object] = []
    if task is Task.TARGET:
        for system in ("Darwin", "dArWiN", "Linux", "LINUX", "linux ", "Windows", "FreeBSD", "东方"):
            for machine in ("x86_64", "amd64", "AMD64", "X86_64", "arm64", "ARM64", "AARCH64", "aarch64", "",
                            " x86_64", "x86-64", "riscv64", "arm64\n", "💻"):
                extra.append([system, machine])
    elif task is Task.BUDGETS:
        for name in ("aarch64-apple-darwin", "x86_64-unknown-linux-musl", "aarch64-unknown-linux-musl",
                     "aarch64-apple-darwin ", "雪"):
            for limits in ({}, {"x": 0}, {"size": 1.0, "extra": [None, True, {"n": -7}]}, {"obj": {"🔥": []}}, [], ""):
                for version in (1, True, 1.0):
                    extra.append(json.dumps(dict(schema_version=version, targets={name: limits}, comment="1.0")))
    else:
        for name in (" file", "tail ", "ß", "装", ".hidden", "a\tb", "z\n", "a\\b", "two words", "📦"):
            for kind in ("file", "link", "dir"):
                entries = [dict(name=name, kind=kind), dict(name="target", kind="file")]
                extra.extend(dict(entries=entries, skip=skip) for skip in (name, "absent"))
    (stage / "input.json").write_text(json.dumps(cases + extra))
    subprocess.run([driver, "module", stage], check=True)
    assert grade(stage, expected + reference(task, extra)[1])


@pytest.mark.parametrize("destination", ["old", "empty/item.json", "abc def/中文/.item", "live"])
def test_json_proposal(driver: Path, tmp_path: Path, destination: str) -> None:
    source = apply_proposal(tmp_path, Task.SAVE, "962a992e8cd5d4ee343eb8a8e427e184212e92ebbd2685c18c5f766c20c88410")
    [(stage, _)] = prepare_cli(tmp_path, "", "", True, Task.SAVE)
    (stage / "solution.xsh").write_bytes(source)
    values = [None, True, False, 0, -1, 2147483648, -2147483648, 9223372036854775807, -9223372036854775808,
              "", "escape\b\r\f\n\t\\\"/", "\0\x1f\x7f", "café 東京 🌍", "a\u2028b", [], {},
              [False, [], {"雪": "🌍", "1": None}], {"z": [1, 2], "a": {"x": "Ω", "b": "B"}}, ["--", 0, True], " leading "]
    decimals = [-0.0, 1.0, 0.123456789, 1e-7, 1e20, {"elapsed": 0.25, "nested": [1e-5, 4.0]}]
    cases = [[destination, json.dumps(v, ensure_ascii=False)] for v in values + decimals]
    expected = file_cases(stage, Task.SAVE, cases)
    subprocess.run([driver, "module", stage], check=True)
    record = json.loads((stage / "execution.json").read_text())
    assert record["exit"] == 0 and not record["stderr"], record["stderr"]
    actual = [json.loads(line) for line in record["stdout"].splitlines()]
    assert actual[:len(values)] == expected[:len(values)]
    extended = zip(actual[len(values):], expected[len(values):], strict=True)
    differences = [i for i, (a, b) in enumerate(extended) if a != b]
    assert differences == [3, 5]
    for index in differences:
        entry = actual[len(values) + index]
        assert entry["status"] == 0 and not entry["stdout"] and not entry["stderr"]
        [text] = [content for name, kind, content in entry["tree"] if name == destination and kind == "file"]
        assert json.loads(text) == decimals[index]
