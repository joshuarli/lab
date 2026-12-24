#!/usr/bin/env python3
"""Answer one Code Mode author call from the local Neutrino-2 server, in the record format of `muse exec --json`.

The Code Mode harness runs `muse` from PATH. Put a link of that name to this file first on PATH, and set
MUSE_MODEL to neutrino-2 and MUSE_PROVIDER to local in the harness, so that its records name the real author.
NEUTRINO_EFFORT replaces the effort the harness asks for. It has no tools and starts no process.
The server does not count reasoning tokens, so the records give the length of the reasoning text instead.
"""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import neutrino

MAX_TOKENS = 16384


def records(reply: dict, effort: str) -> list[dict]:
    [choice] = reply["choices"]
    usage = reply["usage"]
    stats = reply.get("fermion_stats", {})
    thought = len(choice["message"].get("reasoning_content") or "")
    spent = dict(model=reply["model"], calls=1, input_tokens=usage["prompt_tokens"], output_tokens=usage["completion_tokens"],
                 cached_tokens=usage["prompt_tokens_details"]["cached_tokens"], reasoning_tokens=0)
    source = dict(kind="provider", provider="local", model=reply["model"])
    return [
        dict(payload_type="task.lifecycle.status", payload=dict(event=dict(details=dict(facets=[dict(kind="producer", detail=source)])))),
        dict(payload_type="run.usage", payload=dict(models=[spent], effort=effort, finish_reason=choice["finish_reason"],
                                                     reasoning_chars=thought, stats=stats)),
        dict(payload_type="run.terminal.completed",
             payload=dict(terminal="completed", reason=None, text=choice["message"].get("content") or "")),
    ]


def main() -> int:
    if sys.argv[1:] == ["--version"]:
        print(f"neutrino-2 runtime {neutrino.PINS['runtime']['version']} through neutrino_author.py")
        return 0
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument("--model", required=True)
    parser.add_argument("--reasoning-effort", required=True)
    parser.add_argument("--prompt-file", type=Path, required=True)
    parser.add_argument("-c", dest="config", action="append", default=[])
    args, _ = parser.parse_known_args(sys.argv[2:])
    if args.model != neutrino.MODEL:
        print(f"this author is {neutrino.MODEL}, not {args.model}", file=sys.stderr)
        return 2
    system = [json.loads(value) for key, _, value in (item.partition("=") for item in args.config) if key == "run.system_prompt"]
    effort = os.environ.get("NEUTRINO_EFFORT", args.reasoning_effort)
    port = int(os.environ.get("NEUTRINO_PORT", neutrino.PORT))
    body = dict(model=neutrino.MODEL, reasoning_effort=effort, max_tokens=MAX_TOKENS,
                messages=[dict(role="system", content=text) for text in system]
                + [dict(role="user", content=args.prompt_file.read_text())])
    for record in records(neutrino.call("/v1/chat/completions", body, port=port), effort):
        print(json.dumps(record))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
