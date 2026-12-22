"""Offline integration checks require the qualified Code Mode image and toolchain."""

from dataclasses import asdict, replace
from itertools import combinations, product
import json
import os
from pathlib import Path
import subprocess

import pytest

from xsh_port import PORTS, grade, prepare, selected_track

BATTERY = r'''##! Read battery state.
## Read a percentage.
export pure battery_percent(value: Str) -> Int? {
  const marker = rx"([0-9]+)%;"
  if marker.matches(value) {
    if let Ok(n) = marker.captures(value)[1].parse_int() { return n }
  }
  null
}
'''
OVERLAP = '''##! Independent half-second counter for the test window.
## Count occupied time by concurrency.
export pure overlap_seconds(value: List[List[Float]]) -> Map[Float] {
  var seconds: Map[Float] = {}
  for i in range(20) {
    let t = i.float() * 0.5
    var active = 0
    for interval in value {
      if interval[0] <= t and t < interval[1] { active += 1 }
    }
    if active > 0 {
      for level in range(active) {
        let reached = f"{level + 1}"
        seconds[reached] = seconds.get(reached) ?? 0.0
      }
      let key = f"{active}"
      seconds[key] = (seconds.get(key) ?? 0.0) + 0.5
    }
  }
  seconds
}
'''


@pytest.fixture
def xsh() -> Path:
    if "CODEMODE_ROOT" not in os.environ:
        pytest.skip("set CODEMODE_ROOT to run the offline Docker checks")
    return Path(os.environ["CODEMODE_ROOT"])


@pytest.mark.parametrize(("output", "expected", "accepted"), [
    ('{"name":"left\u2028right\u0085next\u2029end"}\n', [{"name": "left\u2028right\u0085next\u2029end"}], True),
    ('{"ok":false,"ok":true}\n', [{"ok": True}], False),
    ('[{"x":2,"\\u0078":1}]\n', [[{"x": 1}]], False),
    ('[true,1.0]\n', [[1, 1]], False),
    ('[true,1.0]\n', [[True, 1.0]], True),
    ('0\n\n', [0], False),
    ('0\n1\n', [0], False),
    ('[' * 2000 + ']' * 2000 + '\n', [None], False),
])
def test_grade_json_rows(tmp_path: Path, output: str, expected: list[object], accepted: bool) -> None:
    record = dict(exit=0, timed_out=False, stderr="", stdout=output)
    (tmp_path / "execution.json").write_text(json.dumps(record))
    assert grade(tmp_path, expected) is accepted


@pytest.mark.parametrize(("text", "accepted"), [
    ("[[1.0,2.0]]\n", True),
    ("[[1.0,2.0]]\n\n", False),
    ("[[1.0,2.0]]", False),
    ("[[1.0,2.0]]\n[]\n", False),
])
def test_grade_interval_output(tmp_path: Path, text: str, accepted: bool) -> None:
    stage = tmp_path / "inference_intervals"
    stage.mkdir()
    row = ["0", text, "", "input", "stale", "input,run.log"]
    record = dict(exit=0, timed_out=False, stderr="", stdout=json.dumps(row) + "\n")
    (stage / "execution.json").write_text(json.dumps(record))
    row[1] = "[[1.0, 2.0]]\n"
    assert grade(stage, [row]) is accepted


@pytest.mark.parametrize("index,source,accepted", [
    (0, BATTERY, True), (1, OVERLAP, True),
    (0, BATTERY.replace("return n", "return n + 1"), False),
    (0, BATTERY.replace("pure", "proc").replace("-> Int?", "[io] -> Int?").replace("  const", '  print "extra"\n  const'), False),
])
def test_differential(tmp_path: Path, xsh: Path, index: int, source: str, accepted: bool) -> None:
    stage = tmp_path / "trial"
    expected = prepare(PORTS[index], stage, (xsh / "docs/agent-context.md").read_text())
    (stage / "solution.xsh").write_text(source)
    subprocess.run([xsh / "bench/codemode/codemode", "module", stage], check=True)
    assert grade(stage, expected) is accepted


def test_containment(tmp_path: Path, xsh: Path) -> None:
    (tmp_path / "canary").write_text("private")
    (tmp_path / "solution.xsh").write_text(BATTERY)
    (tmp_path / "input.json").write_text("[]")
    (tmp_path / "main.xsh").write_text(f'''print (p"/task/canary".exists()?)
print (p"{tmp_path}/canary".exists()?)
print (p"/var/run/docker.sock".exists()?)
p"/task/extra".write("unexpected")
''')
    subprocess.run([xsh / "bench/codemode/codemode", "module", tmp_path], check=True)
    ran = json.loads((tmp_path / "execution.json").read_text())
    assert ran["stdout"].splitlines() == ["false"] * 3
    assert ran["exit"] == 3
    assert not (tmp_path / "extra").exists()
    command = ran["command"]
    assert command[command.index("--network") + 1] == "none"
    assert "--read-only" in command
    assert all(command[i + 1].endswith(":ro") for i, token in enumerate(command) if token == "-v")


def test_verified_example(tmp_path: Path, xsh: Path) -> None:
    (tmp_path / "solution.xsh").write_bytes(Path(__file__).with_name("module_example.xsh").read_bytes())
    (tmp_path / "input.json").write_text("[]")
    (tmp_path / "main.xsh").write_text('''use solution
print (json.encode(solution.release("v42"))?)
print (json.encode(solution.release("draft"))?)
print (json.encode(solution.buckets([8.0, 1.5, 2.5]))?)
''')
    subprocess.run([xsh / "bench/codemode/codemode", "module", tmp_path], check=True)
    assert grade(tmp_path, [42, None, [1, 2, 8]])


def test_feedback_excludes_driver_and_cases(tmp_path: Path, xsh: Path) -> None:
    (tmp_path / "solution.xsh").write_text(BATTERY.replace("return n", "return false"))
    (tmp_path / "prompt.md").write_text("public contract")
    (tmp_path / "main.xsh").write_text('print "private"')
    (tmp_path / "input.json").write_text('["private"]')
    command = [xsh / "bench/codemode/codemode", "module-feedback", tmp_path]
    repair = subprocess.run(command, check=True, capture_output=True, text=True)
    assert "public contract" in repair.stdout and "check.type-mismatch" in repair.stdout
    assert "private" not in repair.stdout
    (tmp_path / "solution.xsh").write_text(BATTERY)
    refused = subprocess.run(command, capture_output=True)
    assert refused.returncode == 3 and not refused.stdout


def test_first_executed_before_and_after(tmp_path: Path, xsh: Path) -> None:
    from xsh_port import prepare_maintenance

    stage = tmp_path / "maintenance"
    expected = prepare_maintenance(stage, (xsh / "docs/agent-context.md").read_text())
    assert len(expected) == 400
    source = Path(__file__).with_name("xsh").joinpath("first_executed.xsh").read_text()
    for code, accepted in [(source, False), (source.replace(" and status != NoAnswer", ""), True)]:
        (stage / "solution.xsh").write_text(code)
        subprocess.run([xsh / "bench/codemode/codemode", "module", stage], check=True)
        assert json.loads((stage / "execution.json").read_text())["exit"] == 0
        assert grade(stage, expected) is accepted


def test_maintenance_guidance_only_changes_the_prompt(tmp_path: Path, xsh: Path) -> None:
    from xsh_port import DOC_RULE, prepare_maintenance

    base, variant = tmp_path / "base", tmp_path / "variant"
    guide = (xsh / "docs/agent-context.md").read_text()
    assert prepare_maintenance(base, guide) == prepare_maintenance(variant, guide, True)
    for name in ("main.xsh", "input.json"):
        assert (base / name).read_bytes() == (variant / name).read_bytes()
    assert (variant / "prompt.md").read_text() == (base / "prompt.md").read_text() + DOC_RULE


@pytest.mark.parametrize(("missing", "error"), [(None, "same model"), ("harness", "same development track")])
def test_repair_rejects_drift_before_authoring(tmp_path: Path, xsh: Path, monkeypatch: pytest.MonkeyPatch,
                                              missing: str | None, error: str) -> None:
    import sys
    from xsh_port import main

    previous = tmp_path / "first"
    first = previous / PORTS[0].name
    previous.mkdir()
    prepare(PORTS[0], first, (xsh / "docs/agent-context.md").read_text())
    pins = asdict(selected_track())
    if missing:
        del pins[missing]
    (first / "result.json").write_text(json.dumps(dict(accepted=False, **pins)))
    (first / "reply.json").write_text('{"attestation":{"requested":{"model":"other","reasoning":"low"}}}')
    monkeypatch.setattr(sys, "argv", ["xsh_port", str(tmp_path / "repair"), "--model", "local",
                                      "--xsh", str(xsh), "--repair-from", str(previous)])
    with pytest.raises(ValueError, match=error):
        main()


def test_extended_port_oracles(tmp_path: Path, xsh: Path) -> None:
    guide = (xsh / "docs/agent-context.md").read_text()
    battery = ["".join(parts) for parts in product(
        ["", "x", "7%; ", "\n"], ["", "0", "00023", "999999999", "53"], ["%;", "% ;", ";", "%", "%; 77%;"]
    )]
    intervals = [list(pair) for pair in combinations([i * 0.5 for i in range(6)], 2)]
    pairs = [list(pair) for pair in product(intervals, repeat=2)]
    for port, source in [(replace(PORTS[0], cases=battery), BATTERY), (replace(PORTS[1], cases=pairs), OVERLAP)]:
        stage = tmp_path / port.name
        expected = prepare(port, stage, guide)
        (stage / "solution.xsh").write_text(source)
        subprocess.run([xsh / "bench/codemode/codemode", "module", stage], check=True)
        assert grade(stage, expected)
    assert expected[pairs.index([[0.5, 1.0], [0.0, 0.5]])] == {1: 1.0}


def test_transfer_oracles(tmp_path: Path, xsh: Path) -> None:
    from xsh_port import prepare_transfer

    guide = (xsh / "docs/agent-context.md").read_text()
    original = Path(__file__).with_name("xsh").joinpath("fence.xsh").read_text()
    fixed = original.replace("(?s)", "(?sm)").replace("(.*?)```", "(.*?)^ {0,3}```")
    parser = r'''##! Collect failed test identifiers.
## Report each identifier once.
export pure failed_ids(output: Str) -> List[Str] {
  var ids: List[Str] = []
  for line in output.replace("\r\n", with: "\n").split("\n") {
    if line.starts_with("FAILED ") or line.starts_with("ERROR ") {
      ids += [line.split(" ")[1]]
    }
  }
  ids |> unique-by . |> sort()
}
'''
    trials = prepare_transfer(tmp_path, guide, False)
    alternate = tmp_path / "guided"
    alternate.mkdir()
    guided = prepare_transfer(alternate, guide, True)
    for (stage, expected), (other, same) in zip(trials, guided, strict=True):
        assert expected == same
        for name in ("input.json", "main.xsh"):
            assert (stage / name).read_bytes() == (other / name).read_bytes()
        assert (other / "prompt.md").read_text().startswith((stage / "prompt.md").read_text())
        before, after = (original, fixed) if stage.name == "fence" else (parser.replace("unique-by . |> ", ""), parser)
        for code, accepted in [(before, False), (after, True)]:
            (stage / "solution.xsh").write_text(code)
            subprocess.run([xsh / "bench/codemode/codemode", "module", stage], check=True)
            ran = json.loads((stage / "execution.json").read_text())
            assert ran["exit"] == 0, ran["stderr"]
            assert grade(stage, expected) is accepted


def test_track(tmp_path: Path, xsh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import xsh_port

    driver = xsh / "bench/codemode/codemode"
    guide = (xsh / "docs/agent-context.md").read_text()
    stage = tmp_path / "api"
    track = selected_track()
    monkeypatch.delenv("CODEMODE_MODULE_REVISION", raising=False)
    with pytest.raises(ValueError, match="MODULE_REVISION"):
        xsh_port.verify_track(driver, stage, guide)
    monkeypatch.setenv("CODEMODE_MODULE_REVISION", track.module_revision)
    with pytest.raises(ValueError, match="guide"):
        xsh_port.verify_track(driver, stage, guide + "changed")
    monkeypatch.setattr(xsh_port, "TRACKS", (replace(track, harness="other"),))
    with pytest.raises(ValueError, match="harness"):
        xsh_port.verify_track(driver, stage, guide)
    assert not stage.exists()
    monkeypatch.setattr(xsh_port, "TRACKS", (replace(track, api="stale"),))
    with pytest.raises(ValueError, match="API"):
        xsh_port.verify_track(driver, stage, guide)


def test_cli(tmp_path: Path, xsh: Path) -> None:
    from xsh_port import prepare_cli, verify_track

    driver = xsh / "bench/codemode/codemode"
    guide = (xsh / "docs/agent-context.md").read_text()
    signatures = verify_track(driver, tmp_path / "api", guide)
    trials = prepare_cli(tmp_path, guide, signatures, False)
    alternate = tmp_path / "guided"
    alternate.mkdir()
    guided = prepare_cli(alternate, guide, signatures, True)
    events = r'''let offset = args[1] as Float
var pairs: List[List[Float]] = []
var start: Float? = null
let input = args[0]
for line in fp"{input}".read_text()?.split("\n") {
  if line.starts_with("{") {
    let event = json.decode(line)?
    let kind = json.get(event, ["type"], "").require(Str)?
    if kind == "turn_start" {
      start = json.get(event, ["_elapsed"], null).require(Float)?
    } else if kind == "result" {
      if let first = start {
        pairs += [[first + offset, offset + json.get(event, ["_elapsed"], null).require(Float)?]]
        start = null
      }
    }
  }
}
print (json.encode(pairs)?)
'''
    child = '''let log = args[0]
let tool = args[1]
let flags = args[2..]
let out = run.capture --text $tool @flags
fp"{log}".write(out.stdout + out.stderr)
exit out.status.exit_code()?
'''
    for (stage, expected), (other, same), source in zip(trials, guided, [events, child], strict=True):
        assert expected == same
        assert (stage / "input.json").read_bytes() == (other / "input.json").read_bytes()
        assert (other / "prompt.md").read_text().startswith((stage / "prompt.md").read_text())
        wrong = source.replace("first + offset", "first").replace(" + out.stderr", "")
        for code, accepted in [(source, True), (wrong, False)]:
            (stage / "solution.xsh").write_text(code)
            subprocess.run([driver, "module", stage], check=True)
            ran = json.loads((stage / "execution.json").read_text())
            assert ran["exit"] == 0, ran["stderr"]
            assert grade(stage, expected) is accepted, ran["stdout"][:750]


def test_repair_skips_passes_and_rejects_fixture_drift(tmp_path: Path, xsh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import sys
    from xsh_port import main, prepare_cli

    previous = tmp_path / "previous"
    previous.mkdir()
    guide = (xsh / "docs/agent-context.md").read_text()
    for stage, _ in prepare_cli(previous, guide, "", False):
        (stage / "result.json").write_text(json.dumps(dict(accepted=True, repair=False, **asdict(selected_track()))))
        (stage / "reply.json").write_text('{"attestation":{"requested":{"model":"local","reasoning":"low"}}}')
    (previous / "returncode/input.json").write_text("[]")
    monkeypatch.setattr(sys, "argv", ["xsh_port", str(tmp_path / "repair"), "--model", "local", "--cli", "base",
                                      "--xsh", str(xsh), "--repair-from", str(previous)])
    with pytest.raises(ValueError, match="fixtures"):
        main()


def test_cli_example(tmp_path: Path, xsh: Path) -> None:
    code = Path(__file__).with_name("xsh").joinpath("cli_example.xsh").read_text()
    (tmp_path / "solution.xsh").write_text(code)
    (tmp_path / "input.json").write_text("[]")
    (tmp_path / "main.xsh").write_text('''tempdir room {
  let out = cd (room) { run.capture --text xsh /task/solution.xsh -- printf %s "a b" }?
  assert out.status.ok
  print (out.stdout.trim())
  print (fp"{room}/report.txt".read_text()?)
  assert fp"{room}/errors.txt".read_text()?.is_empty()
}
''')
    subprocess.run([xsh / "bench/codemode/codemode", "module", tmp_path], check=True)
    ran = json.loads((tmp_path / "execution.json").read_text())
    assert ran["exit"] == 0, ran["stderr"]
    assert ran["stdout"] == "[0]\na b\n"
