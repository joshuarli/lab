"""Run scout and mechanic tasks with Neutrino-2 in the disposable guest, then grade them in an offline container.

The guest is the qualified FX guest with Python and pytest added. It has no network, disk or host directory, and
reaches the model only through the serial bridge. A scripted task runs first and must pass before any live call.
"""

from argparse import ArgumentParser
import asyncio
import base64
from collections.abc import AsyncIterator
from contextlib import aclosing
from dataclasses import asdict, replace
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import time
import zlib

import autonomy
import guest_inference as inference
import lab
import neutrino

LAB = Path(__file__).resolve().parent
IMAGE = "lab-role-guest:local"
PINS = {
    "vm.xsh": "3980d97d2f9a62d1b09ba0c9fa49ad821b28afc23270ec981168675568525962",
    "Image": "d2c654b11ff8be128a8007e6183663f482b42cff6b7f4a7eec09f677c8f4f60d",
    "root/bin/fx": "05f60730003a92e04241670e38a65198a7461f695a276e514130214d9ffd38ba",
    "root/bin/busybox": "5cedfa78664f5f3dc5e0bb41d95b48aeda0f4583b46447783e5361f5b091e0cc",
}
MODEL = replace(inference.NEUTRINO, budget=inference.Budget(tokens=4096, calls=40))
SECONDS = 900
ARCHIVE_LIMIT = 200_000
UNPACKED_LIMIT = 4_000_000


def prepare(kit: Path, source: Path) -> None:
    subprocess.run(["docker", "build", "-q", "-t", IMAGE, LAB / "guest", "-f", LAB / "guest/Containerfile"], check=True,
                   stdout=subprocess.DEVNULL)
    (kit / "root/bin").mkdir(parents=True)
    for name, sha256 in PINS.items():
        shutil.copy(source / name, kit / name)
        if neutrino.digest(kit / name) != sha256:
            raise RuntimeError(f"{source / name} differs from its pin")
    for name in ("init", "agent", "bin/forward"):
        shutil.copy(LAB / "guest" / Path(name).name, kit / "root" / name)
    shutil.copy(LAB / "guest/boot.xsh", kit / "boot.xsh")
    for file in (kit / "root").rglob("*"):
        file.chmod(0o755)
    name = subprocess.check_output(["docker", "create", "--network", "none", IMAGE], text=True).strip()
    try:
        subprocess.run(["docker", "export", "-o", kit / "rootfs.tar", name], check=True)
    finally:
        subprocess.run(["docker", "rm", name], check=True, stdout=subprocess.DEVNULL)


def stage_task(stage: Path, task: str, prompt: str) -> None:
    autonomy.payload(stage, prompt, MODEL)
    image = stage / "image"
    lab.copy_fixture(image / "work", task)
    shutil.rmtree(image / "work/.git")
    shutil.copytree(stage / "payload/home", image / "home")
    (image / "task.md").write_text(prompt)


def unpack(stage: Path) -> None:
    console = (stage / "console.log").read_bytes()
    found = re.findall(rb"^ARTIFACT ([A-Za-z0-9+/=]+)\r?$", console, re.MULTILINE)
    if len(found) != 1:
        raise ValueError(f"no artifact from {stage}")
    data = base64.b64decode(found[0], validate=True)
    if len(data) > ARCHIVE_LIMIT:
        raise ValueError(f"the artifact from {stage} has {len(data)} bytes")
    inflate = zlib.decompressobj(wbits=31)
    unpacked = inflate.decompress(data, UNPACKED_LIMIT)
    if not inflate.eof:
        raise ValueError(f"the artifact from {stage} is incomplete or over {UNPACKED_LIMIT} bytes")
    with tarfile.open(fileobj=io.BytesIO(unpacked), mode="r:") as archive:
        if not all(member.isfile() or member.isdir() for member in archive.getmembers()):
            raise ValueError(f"unexpected files in the artifact from {stage}")
        archive.extractall(stage / "tree", filter="data")


def recorded(author: inference.Author, texts: list[str]) -> inference.Author:
    async def stream(body: bytes, call: inference.Call) -> AsyncIterator[bytes]:
        parts: list[str] = []
        async with aclosing(author.stream(body, call)) as events:
            async for event in events:
                if event.startswith(b"data: {"):
                    for choice in json.loads(event[6:]).get("choices", []):
                        parts.append((choice.get("delta") or {}).get("content") or "")
                yield event
        texts.append("".join(parts))
    return inference.Author(author.model, stream)


async def attempt(kit: Path, xsh: Path, stage: Path, task: str, prompt: str, author: inference.Author) -> dict:
    stage_task(stage, task, prompt)
    calls: list[inference.Call] = []
    texts: list[str] = []
    started = time.monotonic()
    outcome = "finished"
    try:
        await inference.guest(kit, xsh, stage, calls, recorded(author, texts), SECONDS)
    except inference.GuestDeadline:
        outcome = "timeout"
    except inference.GuestCallLimit:
        outcome = "call_limit"
    seconds = time.monotonic() - started
    if outcome == "finished":
        try:
            unpack(stage)
        except (ValueError, tarfile.TarError, zlib.error) as error:
            print(f"refused: {error}", flush=True)
            shutil.rmtree(stage / "tree", ignore_errors=True)
            outcome = "bad_artifact"
    record = dict(task=task, outcome=outcome, seconds=seconds, answer=texts[-1] if texts and outcome == "finished" else "",
                  calls=[{key: value for key, value in asdict(call).items() if key != "snapshot"} for call in calls])
    autonomy.save(stage / "result.json", record)
    return record


async def fixture(kit: Path, xsh: Path, stage: Path) -> None:
    actions = [("shell", dict(action="run", command="PYTHONPATH=$PWD/src python3 -m pytest -p no:parallel -q tests/test_partition.py")),
               ("write_file", dict(path="tests/test_added.py", content="def test_added():\n    assert True\n")), None]
    seen: list[str] = []

    async def scripted(body: bytes, call: inference.Call) -> AsyncIterator[bytes]:
        seen.append(json.loads(body)["messages"][-1]["content"])
        for event in autonomy.scripted_reply(len(seen), actions[len(seen) - 1], MODEL):
            yield event

    record = await attempt(kit, xsh, stage, "m1-weight-zero", "Run the scripted checks.", inference.Author(MODEL, scripted))
    if (record["outcome"], record["answer"], len(seen)) != ("finished", "done", 3) or " passed" not in seen[1]:
        raise RuntimeError(f"the scripted guest failed: {record} {seen[1:]}")
    if (stage / "tree/tests/test_added.py").read_text() != "def test_added():\n    assert True\n":
        raise RuntimeError("the scripted edit did not come back from the guest")


def grade(stage: Path, task: str) -> dict:
    """Judge one answer in its own container, so an answer cannot reach another one or any saved result."""
    done = subprocess.run(["docker", "run", "--rm", "--network", "none", "--cap-drop", "ALL", "--read-only", "--tmpfs", "/tmp:exec",
                           "-v", f"{LAB}:/lab:ro", "-v", f"{stage}:/stage:ro", "-e", "PYTHONDONTWRITEBYTECODE=1", IMAGE,
                           "python3", "/lab/role_grade.py", task, "/stage"], text=True, capture_output=True)
    if done.returncode:
        return dict(accepted=False, kind="ungraded", detail=done.stderr[-2000:])
    return json.loads(done.stdout)


async def run(out: Path, xsh: Path, source: Path, names: list[str], samples: int) -> None:
    with autonomy.cancelled_by_signals():
        await queue(out, xsh, source, names, samples)


async def queue(out: Path, xsh: Path, source: Path, names: list[str], samples: int) -> None:
    out.mkdir(mode=0o700)
    kit = out / "kit"
    prepare(kit, source)
    await fixture(kit, xsh, out / "fixture")
    print("scripted guest: ok", flush=True)
    if not samples:
        return
    tasks = [task for task in lab.read_json(LAB / "tasks/manifest.json")["tasks"] if not names or task["id"] in names]
    autonomy.save(out / "plan.json", dict(tasks=[task["id"] for task in tasks], samples=samples, runtime=neutrino.PINS["runtime"],
                                          models=MODEL.pins, sampling=MODEL.sampling, budget=asdict(MODEL.budget), seconds=SECONDS))
    async with autonomy.serving_neutrino(out, MODEL) as author:
        for sample in range(samples):
            for task in tasks:
                prompt = re.sub(r"\S+/venv-task/bin/python", "python3", task["prompt"])
                record = await attempt(kit, xsh, out / task["id"] / str(sample), task["id"], prompt, author)
                print(task["id"], sample, record["outcome"], f"{record['seconds']:.0f}s", len(record["calls"]), "calls", flush=True)
    for role in ("scout", "mechanic"):
        accepted = total = 0
        for task in tasks:
            for sample in range(samples if task["role"] == role else 0):
                stage = out / task["id"] / str(sample)
                result = grade(stage, task["id"])
                autonomy.save(stage / "grade.json", result)
                print(task["id"], sample, "accepted" if result["accepted"] else "rejected",
                      json.dumps(result.get("checks", result)), flush=True)
                accepted, total = accepted + result["accepted"], total + 1
        print(f"{role}: {accepted} of {total} accepted", flush=True)


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new private directory for the run")
    parser.add_argument("--kit", type=Path, required=True, help="a kit from bench/codemode/guest/prepare.xsh")
    parser.add_argument("--xsh", type=Path, required=True, help="the native xsh that matches the kit")
    parser.add_argument("--samples", type=int, default=0, help="live samples of each task (default: scripted check only)")
    parser.add_argument("--task", action="append", default=[], help="only this task")
    args = parser.parse_args()
    try:
        asyncio.run(run(args.out.absolute(), args.xsh.resolve(strict=True), args.kit.resolve(strict=True), args.task, args.samples))
    except (asyncio.CancelledError, KeyboardInterrupt) as error:
        autonomy.die_interrupted(error)


if __name__ == "__main__":
    main()
