"""Install, run and check the pinned Neutrino-2 server. It never downloads anything except in `setup`."""

from argparse import ArgumentParser
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PINS = json.loads((ROOT / "lab/config/neutrino.json").read_text())
HOME = Path(os.environ.get("NEUTRINO_HOME", Path.home() / ".local/share/neutrino"))
MODEL = "neutrino-2"
PORT = 8127
SANDBOX = """(version 1)
(allow default)
(deny network*)
(allow network-bind (local ip "localhost:*"))
(allow network-inbound (local ip "localhost:*"))
(allow network-outbound (remote ip "localhost:*"))
(deny file-write*)
(allow file-write* (subpath (param "RUN")) (subpath (param "CACHE")) (literal "/dev/null") (literal "/dev/tty"))
(deny file-read-data (subpath (param "USER")))
(allow file-read-data (subpath (param "HOME")) (literal (param "LAUNCHER")))
(deny process-exec)
(allow process-exec (subpath (param "HOME")) (literal "/usr/sbin/sysctl"))
"""


class Failure(Exception):
    pass


def digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def fetch(url: str, path: Path, sha256: str) -> None:
    if path.is_file() and digest(path) == sha256:
        return
    part = path.with_name(path.name + ".part")
    subprocess.run(["curl", "-q", "-fsSL", "--retry", "3", "-C", "-", "-o", part, url], check=True)
    if (found := digest(part)) != sha256:
        part.unlink()
        raise Failure(f"{url} has SHA-256 {found}, expected {sha256}")
    part.replace(path)


def python() -> Path:
    return HOME / "venv/bin/python"


def package() -> Path:
    found = list((HOME / "venv/lib").glob("python3.*/site-packages/fermion/_neutrino2"))
    if len(found) != 1:
        raise Failure("the Neutrino-2 runtime is not installed; run make neutrino-setup")
    return found[0]


def verify(*, weights: bool) -> None:
    native = package() / "native"
    for name, sha256 in PINS["runtime"]["native"].items():
        if digest(native / name) != sha256:
            raise Failure(f"{native / name} differs from its pin")
    for pin in PINS["weights"]:
        path = HOME / "weights" / pin["file"]
        if not path.is_file() or path.stat().st_size != pin["bytes"]:
            raise Failure(f"{path} is missing or has the wrong size; run make neutrino-setup")
        if weights and digest(path) != pin["sha256"]:
            raise Failure(f"{path} differs from its pin")


def setup() -> None:
    if (sys.platform, os.uname().machine) != ("darwin", "arm64"):
        raise Failure("this setup supports Apple silicon only")
    for name in ("weights", "run", "wheels"):
        (HOME / name).mkdir(parents=True, exist_ok=True)
    HOME.chmod(0o700)
    for pin in PINS["weights"]:
        fetch(f"https://huggingface.co/{pin['repo']}/resolve/{pin['revision']}/{pin['file']}",
              HOME / "weights" / pin["file"], pin["sha256"])
    runtime = PINS["runtime"]
    wheel = HOME / "wheels" / runtime["url"].rsplit("/", 1)[1]
    fetch(runtime["url"], wheel, runtime["sha256"])
    env = os.environ | {"UV_PYTHON_INSTALL_DIR": str(HOME / "python")}
    uv = ["uv", "--no-config"]
    if not python().exists():
        subprocess.run([*uv, "python", "install", "--no-bin", runtime["python"]], env=env, check=True)
        subprocess.run([*uv, "venv", "--managed-python", "--python", runtime["python"], HOME / "venv"], env=env, check=True)
    subprocess.run([*uv, "pip", "sync", "--python", python(), "--require-hashes", "--only-binary", ":all:",
                    ROOT / "lab/neutrino-requirements.txt"], env=env, check=True)
    subprocess.run([*uv, "pip", "install", "--python", python(), "--no-deps", "--reinstall", wheel], env=env, check=True)
    key = HOME / "api-key"
    if not key.exists():
        with os.fdopen(os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
            file.write(secrets.token_hex(32))
    verify(weights=True)
    print(f"Neutrino-2 is installed in {HOME}")


def listeners(port: int) -> set[int]:
    found = subprocess.run(["/usr/sbin/lsof", "-wnP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"], text=True, capture_output=True)
    if found.returncode not in (0, 1) or found.stderr:
        raise Failure(f"cannot list the listeners on port {port}: {found.stderr.strip()}")
    return {int(pid) for pid in found.stdout.split()}


def recorded(port: int) -> int | None:
    try:
        return int((HOME / f"run/{port}.pid").read_text())
    except (FileNotFoundError, ValueError):
        return None


def owned(port: int) -> int | None:
    """The server this tool started on the port, None when the port is free, a failure for anyone else's."""
    found = listeners(port)
    if not found:
        return None
    pid = recorded(port)
    if found != {pid}:
        raise Failure(f"port {port} belongs to another process: {sorted(found)}")
    command = subprocess.run(["ps", "-o", "command=", "-p", str(pid)], text=True, stdout=subprocess.PIPE).stdout
    if str(HOME) not in command or "neutrino_server.py" not in command:
        raise Failure(f"pid {pid} on port {port} is not this Neutrino-2 server")
    return pid


def call(path: str, body: dict | None = None, *, port: int = PORT, key: bool = True, timeout: float = 600) -> dict:
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + (HOME / "api-key").read_text().strip()
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data, headers)
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=timeout) as response:
        return json.load(response)


def check_identity(port: int) -> dict:
    models = [item["id"] for item in call("/v1/models", port=port, timeout=5)["data"]]
    health = call("/health", port=port, timeout=5)
    if models != [MODEL] or health["version"] != PINS["runtime"]["version"] or not health["auth_required"]:
        raise Failure(f"port {port} serves {models} from runtime {health['version']}")
    try:
        call("/v1/models", port=port, key=False, timeout=5)
    except urllib.error.HTTPError as error:
        if error.code == 401:
            return health
    raise Failure(f"port {port} answers without the key")


def describe(health: dict) -> str:
    return (f"Neutrino-2 (runtime {health['version']}) at http://127.0.0.1:{health['port']}/v1, pid {health['pid']}, "
            f"context {health['max_seq']}, KV {health['kv_mode']}, drafting {health['spec_label']}, "
            f"{health['phys_footprint_gb']} GB")


def command(port: int, ctx: str, kv: str, spec: bool) -> list[str]:
    cache = subprocess.check_output(["getconf", "DARWIN_USER_CACHE_DIR"], text=True).strip()
    launcher = ROOT / "lab/neutrino_server.py"
    params = dict(RUN=(HOME / "run").resolve(), CACHE=Path(cache).resolve(), USER=Path.home().resolve(),
                  HOME=HOME.resolve(), LAUNCHER=launcher)
    defines = [f"-D{name}={value}" for name, value in params.items()]
    return ["/usr/bin/sandbox-exec", "-p", SANDBOX, *defines, str(python()), "-I", "-B", str(launcher),
            "--home", str(HOME.resolve()), "--port", str(port), "--ctx", ctx, "--kv", kv, *([] if spec else ["--no-spec"])]


def serve(port: int = PORT, ctx: str = "32k", kv: str = "auto", *, spec: bool = True) -> dict:
    if owned(port) is not None:
        return check_identity(port)
    verify(weights=False)
    run = HOME / "run"
    env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": str(run), "TMPDIR": str(run), "FERMION_HOME": str(run),
           "HF_HUB_OFFLINE": "1", "FERMION_NO_PREFIX_AUTOWARM": "1", "PYTHONPATH": "", "LANG": "en_US.UTF-8"}
    with (run / f"{port}.log").open("ab") as log:
        process = subprocess.Popen(command(port, ctx, kv, spec), env=env, stdin=subprocess.DEVNULL, stdout=log,
                                   stderr=log, start_new_session=True, cwd=run)
    record = run / f"{port}.pid"
    try:
        record.write_text(f"{process.pid}\n")
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise Failure(f"the server exited with {process.returncode}; see {run / f'{port}.log'}")
            if listeners(port) == {process.pid}:
                return check_identity(port)
            time.sleep(0.2)
        raise Failure(f"the server did not answer in 120 s; see {run / f'{port}.log'}")
    except BaseException:
        process.kill()
        process.wait()
        record.unlink(missing_ok=True)
        raise


def stop(port: int = PORT) -> bool:
    pid = owned(port)
    if pid is None:
        return False
    os.kill(pid, signal.SIGTERM)
    deadline = time.monotonic() + 10
    while listeners(port):
        if time.monotonic() > deadline:
            raise Failure(f"pid {pid} is still listening on port {port}")
        time.sleep(0.1)
    (HOME / f"run/{port}.pid").unlink(missing_ok=True)
    return True


def gpu_busy() -> int:
    text = subprocess.check_output(["/usr/sbin/ioreg", "-r", "-d", "1", "-c", "IOAccelerator"], text=True)
    return max((int(value) for value in re.findall(r'"Device Utilization %"=(\d+)', text)), default=0)


def cpu_seconds(port: int) -> float:
    text = subprocess.check_output(["ps", "-o", "time=", "-p", str(owned(port))], text=True).strip()
    return sum(float(part) * 60**power for power, part in enumerate(reversed(text.split(":"))))


def smoke(port: int = PORT) -> None:
    if owned(port) is None:
        raise Failure("the server is not running; run make neutrino-serve")
    print(describe(check_identity(port)))
    tool = {"type": "function", "function": {"name": "read_file", "description": "Read a file",
            "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}}
    ask = {"model": MODEL, "messages": [{"role": "user", "content": "Read the file notes/today.md and tell me what it says."}],
           "tools": [tool], "reasoning_effort": "low", "max_tokens": 1024, "temperature": 0}
    busy, done = [], threading.Event()

    def watch() -> None:
        while not done.wait(0.1):
            busy.append(gpu_busy())

    cpu = cpu_seconds(port)
    started = time.monotonic()
    watcher = threading.Thread(target=watch)
    watcher.start()
    try:
        first = call("/v1/chat/completions", ask, port=port)
    finally:
        done.set()
        watcher.join()
    cores = (cpu_seconds(port) - cpu) / (time.monotonic() - started)
    if max(busy, default=0) < 50 or cores > 2:
        raise Failure(f"generation did not run on the GPU: at most {max(busy, default=0)}% GPU, {cores:.1f} CPU cores")
    print(f"Metal: {max(busy)}% GPU, {cores:.1f} CPU cores")
    choice = first["choices"][0]
    calls = choice["message"].get("tool_calls") or []
    if choice["finish_reason"] != "tool_calls" or json.loads(calls[0]["function"]["arguments"]) != {"path": "notes/today.md"}:
        raise Failure(f"expected one read_file call: {choice}")
    ask["messages"] += [choice["message"], {"role": "tool", "tool_call_id": calls[0]["id"], "content": "The code word is heron."}]
    second = call("/v1/chat/completions", ask, port=port)
    if "heron" not in (second["choices"][0]["message"]["content"] or "").lower():
        raise Failure(f"the tool result did not reach the answer: {second['choices'][0]}")
    print(f"tool call and its result: ok ({second['fermion_stats'].get('decode_tok_s')} tok/s)")


def purge() -> None:
    stop()
    shutil.rmtree(HOME)
    print(f"removed {HOME}")


def main() -> int:
    parser = ArgumentParser(prog="neutrino", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("setup", "status", "stop", "smoke", "purge"):
        commands.add_parser(name)
    serving = commands.add_parser("serve")
    serving.add_argument("--ctx", default="32k")
    serving.add_argument("--kv", choices=("auto", "compact", "fp16"), default="auto")
    serving.add_argument("--no-spec", action="store_true")
    args = parser.parse_args()
    try:
        match args.command:
            case "setup":
                setup()
            case "serve":
                print(describe(serve(ctx=args.ctx, kv=args.kv, spec=not args.no_spec)))
            case "status":
                print(describe(check_identity(PORT)) if owned(PORT) else "Neutrino-2 is not running")
            case "stop":
                print("stopped" if stop() else "Neutrino-2 is not running")
            case "smoke":
                smoke()
            case "purge":
                purge()
    except (Failure, OSError, subprocess.CalledProcessError) as error:
        print(f"neutrino: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
