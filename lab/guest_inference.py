"""One private serial connection between a Buildlib guest and a dedicated oMLX server."""

import asyncio
import base64
from collections.abc import AsyncIterator, Callable
from contextlib import aclosing, asynccontextmanager
from dataclasses import dataclass
from enum import StrEnum
import hashlib
import json
from pathlib import Path
import socket
import tempfile
import time


MODEL = "Muse-Glimmer-1.5-30B-oQ4e"
CALL_LIMIT = 12
TOKEN_LIMIT = 2048
GUEST_SECONDS = 225
TOOLS = {"read_file", "edit_file", "write_file", "shell"}
SCHEMA = "2b5ff3280ae1c018136a45074200f64b2c879dde74bfb9d2145ca213b0c2110b"
SAMPLING = dict(temperature=1.0, top_p=0.95, top_k=20,
                chat_template_kwargs=dict(enable_thinking=True, preserve_thinking=True, reasoning_effort="low"))


def settings() -> dict:
    metadata = dict(context_window=131072, max_output_tokens=TOKEN_LIMIT, supports_tool_use=True,
                    supports_vision=False, output_limit_field="max_tokens", request=SAMPLING,
                    reasoning_efforts={"low": {"chat_template_kwargs": SAMPLING["chat_template_kwargs"]}})
    local = dict(protocol="openai-chat-completions", base_url="http://127.0.0.1:8000/v1",
                 auth={"type": "none"}, model_metadata={MODEL: metadata})
    return dict(provider="omlx", models={"omlx": MODEL}, effort="low", providers={"omlx": local},
                permission_mode="full-access", yolo_acknowledged=True, context=True,
                max_agent_steps=CALL_LIMIT, auto_compact_percent=80)


def message(item: dict) -> dict:
    role = item["role"]
    if role not in ("user", "assistant", "system", "tool"):
        raise ValueError("unexpected message role")
    result = {"role": role, "content": item.get("content")}
    for field in ("tool_call_id", "reasoning_content"):
        if field in item:
            result[field] = item[field]
    if any(value is not None and not isinstance(value, str) for value in result.values()):
        raise ValueError("only text messages are supported")
    calls = item.get("tool_calls")
    if calls is not None:
        if role != "assistant" or not isinstance(calls, list):
            raise ValueError("unexpected tool calls")
        result["tool_calls"] = []
        for call in calls:
            function = call["function"]
            if (call["type"] != "function" or function["name"] not in TOOLS
                    or not isinstance(call["id"], str) or not isinstance(function["arguments"], str)):
                raise ValueError("unexpected tool call")
            result["tool_calls"].append(dict(id=call["id"], type="function",
                                             function=dict(name=function["name"], arguments=function["arguments"])))
    return result


LINT_COMMAND = "xsht lint --only lint.try-result-match solution.xsh"


class Command(StrEnum):
    API = "api"
    SOLUTION = "check_solution"
    LINT = "lint_solution"
    CHECK = "check"
    OTHER = "other"


@dataclass(frozen=True)
class Shell:
    command: Command
    status: int | None
    nested_result_note: bool | None = None


def shell_results(messages: list[dict]) -> tuple[Shell, ...]:
    responses = {}
    for item in reversed(messages):
        if item["role"] != "tool":
            break
        responses[item.get("tool_call_id")] = item["content"]
    else:
        return ()
    observed = []
    for call in item.get("tool_calls", []):
        function = call["function"]
        if function["name"] != "shell" or call["id"] not in responses:
            continue
        kind = Command.OTHER
        status = None
        note = None
        try:
            args = json.loads(function["arguments"])
            command = args.get("command", "")
            prefix = command.split(None, 2)[:2]
            if prefix == ["xsht", "api"]:
                kind = Command.API
            elif command == "xsht check solution.xsh":
                kind = Command.SOLUTION
            elif command == LINT_COMMAND:
                kind = Command.LINT
            elif prefix == ["xsht", "check"]:
                kind = Command.CHECK
            result = json.loads(responses[call["id"]])
            value = result.get("exit_code")
            if type(value) is int:
                status = value
            if kind is Command.LINT and isinstance(output := result.get("output_delta"), str):
                note = any(line.startswith("note[lint.try-result-match]:") for line in output.splitlines())
        except (ValueError, AttributeError, TypeError, RecursionError):
            status = None
        observed.append(Shell(kind, status, note))
    return tuple(observed)


def request(payload: bytes) -> tuple[bytes, tuple[Shell, ...]]:
    try:
        body = json.loads(payload)
        if body["model"] != MODEL or body["stream"] is not True:
            raise ValueError("unexpected inference route")
        if not isinstance(body["messages"], list) or not body["messages"]:
            raise ValueError("empty conversation")
        messages = [message(item) for item in body["messages"]]
        tools = [tool for tool in body["tools"] if tool["function"]["name"] in TOOLS]
    except (KeyError, AttributeError, TypeError, RecursionError) as exc:
        raise ValueError("malformed FX request") from exc
    encoded = json.dumps(tools, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    if hashlib.sha256(encoded).hexdigest() != SCHEMA:
        raise ValueError("FX tool definitions changed")
    fixed = dict(model=MODEL, stream=True, stream_options=dict(include_usage=True),
                 max_tokens=TOKEN_LIMIT, tools=tools, messages=messages, **SAMPLING)
    return json.dumps(fixed, ensure_ascii=False).encode(), shell_results(messages)


@dataclass
class Call:
    started: float
    snapshot: bytes | None = None
    seconds: float | None = None
    output: int | None = None
    reasoning: int | None = None
    shells: tuple[Shell, ...] = ()
    prompt_tokens: int | None = None


Author = Callable[[bytes, Call], AsyncIterator[bytes]]


class GuestDeadline(TimeoutError):
    pass


@asynccontextmanager
async def child(*command, **options) -> AsyncIterator[asyncio.subprocess.Process]:
    process = await asyncio.create_subprocess_exec(*command, **options)
    try:
        yield process
    finally:
        if process.returncode is None:
            try:
                process.terminate()
                await asyncio.wait_for(process.wait(), 5)
            except TimeoutError:
                if process.returncode is None:
                    process.kill()
            except ProcessLookupError:
                pass
            await process.wait()


async def completion(body: bytes, call: Call) -> AsyncIterator[bytes]:
    command = ["curl", "-q", "--silent", "--show-error", "--fail", "--no-buffer", "--noproxy", "*",
               "--connect-timeout", "3", "--max-time", "120", "--max-filesize", "2097152",
               "--header", "Content-Type: application/json", "--data-binary", "@-",
               "http://127.0.0.1:8000/v1/chat/completions"]
    async with child(*command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, limit=2097152) as proc:
        assert proc.stdin and proc.stdout
        proc.stdin.write(body)
        await proc.stdin.drain()
        proc.stdin.close()
        done = False
        async for raw in proc.stdout:
            line = raw.rstrip(b"\r\n")
            if not line or line.startswith(b":"):
                continue
            if done or not line.startswith(b"data: "):
                raise ValueError("unexpected oMLX event")
            if line == b"data: [DONE]":
                done = True
                continue
            event = json.loads(line[6:])
            if event.get("model") != MODEL or "error" in event:
                raise ValueError("unexpected oMLX completion")
            if usage := event.get("usage"):
                call.output = usage["completion_tokens"]
                call.reasoning = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
                call.prompt_tokens = usage.get("prompt_tokens")
                if (type(call.output) is not int or not 0 <= call.output <= TOKEN_LIMIT
                        or call.prompt_tokens is not None and (type(call.prompt_tokens) is not int or call.prompt_tokens < 0)
                        or call.reasoning is not None and (type(call.reasoning) is not int
                                                          or not 0 <= call.reasoning <= call.output)):
                    raise ValueError("invalid oMLX usage")
            yield line + b"\n"
        if await proc.wait() or not done:
            raise RuntimeError("incomplete oMLX stream")


async def exchange(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, origin: float,
                   calls: list[Call], author: Author) -> None:
    try:
        while header := await reader.readline():
            count, sep, snapshot = header.removesuffix(b"\n").partition(b" ")
            if len(calls) >= CALL_LIMIT or not sep or len(count) > 7 or not count.isdigit():
                raise ValueError("invalid serial frame or request limit exceeded")
            length = int(count)
            if not 0 < length <= 1048576 or not snapshot or not header.endswith(b"\n"):
                raise ValueError("invalid serial lengths")
            if snapshot == b"-":
                source = None
            elif snapshot == b"!":
                source = b""
            else:
                source = base64.b64decode(snapshot, validate=True)
                if len(source) > 16384:
                    source = b""
            body, shells = request(await reader.readexactly(length))
            started = time.monotonic()
            call = Call(started - origin, source, shells=shells)
            calls.append(call)
            async with aclosing(author(body, call)) as events:
                async for event in events:
                    writer.write(event)
                    await writer.drain()
            call.seconds = time.monotonic() - started
            writer.write(b"data: [DONE]\n")
            await writer.drain()
    finally:
        writer.close()
        await writer.wait_closed()


async def guest(kit: Path, xsh: Path, stage: Path, calls: list[Call], author: Author) -> int:
    origin = time.monotonic()
    with tempfile.TemporaryDirectory(dir=Path.home() / ".s") as tmp, socket.socket(socket.AF_UNIX) as server:
        address = str(Path(tmp) / "author")
        server.bind(address)
        server.listen(1)
        server.setblocking(False)
        with (stage / "vm.log").open("xb") as log:
            async with child(xsh, kit / "boot.xsh", "--", address, cwd=stage, stdin=asyncio.subprocess.DEVNULL,
                             stdout=log, stderr=log) as vm:
                try:
                    conn, _ = await asyncio.wait_for(asyncio.get_running_loop().sock_accept(server), 15)
                except TimeoutError as exc:
                    raise RuntimeError("guest did not open its serial connection") from exc
                server.close()
                reader, writer = await asyncio.open_unix_connection(sock=conn)
                lane = asyncio.create_task(exchange(reader, writer, origin, calls, author))
                stopped = asyncio.create_task(vm.wait())
                try:
                    async with asyncio.timeout(origin + GUEST_SECONDS - time.monotonic()):
                        await asyncio.wait([lane, stopped], return_when=asyncio.FIRST_COMPLETED)
                        if lane.done():
                            await lane
                        return await stopped
                except TimeoutError as exc:
                    raise GuestDeadline from exc
                finally:
                    lane.cancel()
                    stopped.cancel()
                    await asyncio.gather(lane, stopped, return_exceptions=True)
                    if not lane.cancelled():
                        lane.result()
