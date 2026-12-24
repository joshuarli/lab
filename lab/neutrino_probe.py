"""Measure the running Neutrino-2 server: API behaviour, context sizes, cancellation and concurrent requests.

Each check prints one JSON line. Start the server first (make neutrino-serve) and leave the GPU to it.
"""

from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
import os
from pathlib import Path
import subprocess
import threading
import time
import urllib.error

import neutrino

TOOL = {"type": "function", "function": {"name": "read_file", "description": "Read one file",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}}
FACTS = ("The heron ledger code is 48213.", "The copper archive code is 90577.", "The winter ferry code is 31648.")
QUESTION = ("\n\nThe text above contains three codes: the heron ledger code, the copper archive code and the winter ferry code. "
            "Reply with the three numbers only, in that order, separated by spaces.")


def say(check: str, **values) -> None:
    print(json.dumps(dict(check=check, **values)), flush=True)


def ask(port: int, messages: list[dict], **options) -> dict:
    return neutrino.call("/v1/chat/completions", dict(model=neutrino.MODEL, messages=messages) | options, port=port, timeout=1200)


def user(text: str) -> list[dict]:
    return [dict(role="user", content=text)]


def stream(port: int, body: dict, *, stop_after: int | None = None) -> dict:
    """One streamed request: when each kind of output first arrived, and everything it carried."""
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=1200)
    headers = {"Content-Type": "application/json", "Authorization": "Bearer " + (neutrino.HOME / "api-key").read_text().strip()}
    started = time.monotonic()
    connection.request("POST", "/v1/chat/completions", json.dumps(dict(model=neutrino.MODEL, stream=True) | body), headers)
    response = connection.getresponse()
    result: dict = dict(status=response.status, first={}, content="", reasoning="", calls=[], events=0)
    for raw in response:
        line = raw.strip()
        if not line.startswith(b"data: ") or line == b"data: [DONE]":
            continue
        event = json.loads(line[6:])
        result["events"] += 1
        for choice in event.get("choices", []):
            delta = choice["delta"]
            for kind, field in (("content", "content"), ("reasoning", "reasoning_content")):
                if delta.get(field):
                    result["first"].setdefault(kind, time.monotonic() - started)
                    result[kind] += delta[field]
            if delta.get("tool_calls"):
                result["first"].setdefault("tool", time.monotonic() - started)
                result["calls"] += delta["tool_calls"]
            result["finish"] = choice["finish_reason"]
        result["stats"] = event.get("fermion_stats", result.get("stats"))
        if stop_after is not None and result["events"] >= stop_after:
            break
    connection.close()
    result["seconds"] = time.monotonic() - started
    return result


def protocol(port: int) -> None:
    hello = user("Reply with the word ready.")
    for name, extra in dict(unknown=dict(nonsense_field=1), top_k=dict(top_k=20), parallel=dict(parallel_tool_calls=False),
                            template=dict(chat_template_kwargs=dict(enable_thinking=False)), effort=dict(reasoning_effort="extreme"),
                            choices=dict(n=2), image=dict(messages=[dict(role="user", content=[dict(type="image_url", image_url={})])]),
                            schema=dict(response_format=dict(type="json_schema", json_schema=dict(schema=dict(type="object"))))).items():
        body = dict(max_tokens=600, reasoning_effort="none", messages=hello) | extra
        try:
            reply = ask(port, body.pop("messages"), **body)
            say("field", field=name, status=200, content=reply["choices"][0]["message"]["content"][:80])
        except urllib.error.HTTPError as error:
            say("field", field=name, status=error.code, error=json.load(error)["error"]["message"])
    puzzle = user("A shop sells pens at 3 for 2 euros. How much do 21 pens cost? Give only the amount.")
    for effort in ("none", "low", "medium", "high"):
        found = stream(port, dict(messages=puzzle, reasoning_effort=effort, max_tokens=4096, temperature=0))
        say("effort", effort=effort, answer=found["content"].strip()[:60], reasoning_chars=len(found["reasoning"]),
            tokens=found["stats"]["completion_tokens"], tok_s=found["stats"]["decode_tok_s"], leaked="<|" in found["content"])
    two = dict(messages=user("Read both a.txt and b.txt. Make the two calls together."), tools=[TOOL], reasoning_effort="low",
               max_tokens=1024, temperature=0)
    found = stream(port, two)
    say("tools", finish=found["finish"], calls=[call["function"] for call in found["calls"]], indexes=[call["index"] for call in found["calls"]])


def corpus(root: Path) -> str:
    return "\n".join(path.read_text(errors="replace") for path in sorted(root.rglob("*.rs")))


def context(port: int, text: str, sizes: list[int]) -> None:
    ratio = 3.6
    for size in sizes:
        body = text[size:size + int(size * ratio)]
        cuts = [int(len(body) * part) for part in (0.1, 0.5, 0.9)]
        pieces = [body[:cuts[0]], body[cuts[0]:cuts[1]], body[cuts[1]:cuts[2]], body[cuts[2]:]]
        prompt = "".join(piece + "\n" + fact + "\n" for piece, fact in zip(pieces, FACTS)) + pieces[3] + QUESTION
        messages = user(prompt)
        for turn in ("first", "next"):
            try:
                found = stream(port, dict(messages=messages, reasoning_effort="low", max_tokens=1024, temperature=0))
            except (OSError, http.client.HTTPException) as error:
                say("context", target=size, error=str(error))
                break
            if found["status"] != 200:
                say("context", target=size, status=found["status"])
                break
            stats = found["stats"]
            ratio *= size / stats["prompt_tokens"] if turn == "first" else 1
            messages = [*messages, dict(role="assistant", content=found["content"], reasoning_content=found["reasoning"]),
                        dict(role="user", content="Give the same three numbers again, in the same order.")]
            health = neutrino.call("/health", port=port)
            say("context", target=size, turn=turn, prompt=stats["prompt_tokens"], cached=stats["cached_tokens"],
                prefill_s=stats["prefill_s"], first_s=round(min(found["first"].values()), 2), tok_s=stats["decode_tok_s"],
                drafting=stats["spec_active"], accepted=stats.get("spec_tau"), output=stats["completion_tokens"],
                found=sum(code in found["content"] for code in ("48213", "90577", "31648")), kv_mb=health["kv_mb"],
                memory_gb=health["phys_footprint_gb"])


def decode(port: int) -> None:
    for name, prompt in dict(code="Write a Python module with a thread-safe LRU cache, a TTL cache and tests for both.",
                             prose="Explain how a B-tree splits and merges its nodes, in about 600 words.").items():
        found = stream(port, dict(messages=user(prompt), reasoning_effort="none", max_tokens=1200, temperature=0.6, seed=7))
        say("decode", kind=name, tokens=found["stats"]["completion_tokens"], tok_s=found["stats"]["decode_tok_s"],
            drafting=found["stats"]["spec_active"], accepted=found["stats"].get("spec_tau"), gpu=neutrino.gpu_busy())


def cancel(port: int) -> None:
    essay = dict(messages=user("Write 3000 words about rivers."), reasoning_effort="none", max_tokens=6000)
    stream(port, essay, stop_after=30)
    after = stream(port, dict(messages=user("Reply with the word ready."), reasoning_effort="none", max_tokens=20))
    say("cancel", next_first_s=round(after["first"]["content"], 2), content=after["content"].strip())


def lanes(port: int, widths: list[int]) -> None:
    topics = ("ordering", "caching", "retries", "locking", "parsing", "logging", "paging", "hashing")
    for width in widths:
        barrier = threading.Barrier(width)

        def one(topic: str) -> dict:
            barrier.wait()
            return stream(port, dict(messages=user(f"Explain {topic} in distributed systems in about 250 words."),
                                     reasoning_effort="none", max_tokens=400, temperature=0))

        started = time.monotonic()
        with ThreadPoolExecutor(width) as pool:
            found = list(pool.map(one, topics[:width]))
        wall = time.monotonic() - started
        tokens = sum(item["stats"]["completion_tokens"] for item in found)
        say("lanes", width=width, wall_s=round(wall, 2), total_tok_s=round(tokens / wall, 1),
            first_s=sorted(round(item["first"]["content"], 2) for item in found), done_s=sorted(round(item["seconds"], 2) for item in found))


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("checks", nargs="+", choices=("protocol", "context", "decode", "cancel", "lanes"))
    parser.add_argument("--port", type=int, default=neutrino.PORT)
    parser.add_argument("--sizes", type=int, nargs="+", default=[2000, 8000, 16000, 30000])
    parser.add_argument("--widths", type=int, nargs="+", default=[1, 2, 4])
    parser.add_argument("--corpus", type=Path, help="directory of .rs files for the context check")
    args = parser.parse_args()
    health = neutrino.check_identity(args.port)
    say("host", load=os.getloadavg(), pressure=subprocess.check_output(["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"], text=True).strip(),
        swap=subprocess.check_output(["/usr/sbin/sysctl", "-n", "vm.swapusage"], text=True).strip(),
        server=neutrino.describe(health))
    for check in args.checks:
        if check == "context":
            if args.corpus is None:
                parser.error("context needs --corpus")
            context(args.port, corpus(args.corpus), args.sizes)
        elif check == "lanes":
            lanes(args.port, args.widths)
        else:
            dict(protocol=protocol, decode=decode, cancel=cancel)[check](args.port)


if __name__ == "__main__":
    main()
