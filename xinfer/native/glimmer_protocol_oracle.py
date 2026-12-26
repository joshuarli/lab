#!/usr/bin/env python3
"""Offline oracle for the FX/OpenAI wire prompt path (oracle only, never candidate code).

Renders each committed wire body with pinned transformers apply_chat_template
and pinned tokenizers, and emits the expected token-id digest for the XSH
parse -> render -> tokenize path (server.parse_wire_chat_request ->
server.request_prompt).
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BODIES = ROOT / "xinfer/fixtures/glimmer-protocol-bodies.json"
CURRENT_DATE = "2026-12-25"
TODAY = "2026-12-25"

EXPECTED_ERRORS = {
    "error_bad_effort": "request-effort",
    "error_empty_messages": "request-empty-messages",
    "error_missing_messages": "request-schema",
    "error_tool_no_name": "request-tools",
}


def metadata_dir() -> Path:
    for candidate in (
        Path(sys.argv[3]) if len(sys.argv) > 3 else None,
        ROOT / ".work/tmp/x6/hf",
    ):
        if candidate is not None and (candidate / "tokenizer.json").is_file():
            return candidate
    raise SystemExit("missing pinned metadata directory with tokenizer.json")


def coerce_arguments(messages: list) -> list:
    out = []
    for message in messages:
        copy = json.loads(json.dumps(message))
        for call in copy.get("tool_calls") or []:
            if isinstance(call, dict):
                fn = call.get("function")
                if isinstance(fn, dict) and isinstance(fn.get("arguments"), str):
                    fn["arguments"] = json.loads(fn["arguments"])
        out.append(copy)
    return out


def expected_tokens(tok, body: dict) -> list[int]:
    kwargs = dict(tokenize=False, add_generation_prompt=True, current_date=TODAY)
    template_kwargs = body.get("chat_template_kwargs") or {}
    for key in ("enable_thinking", "preserve_thinking", "reasoning_effort"):
        if key in template_kwargs:
            kwargs[key] = template_kwargs[key]
    if body.get("tools") is not None:
        kwargs["tools"] = body["tools"]
    if body.get("response_format") is not None:
        kwargs["response_format"] = body["response_format"]
    messages = body.get("messages")
    if any(m.get("tool_calls") for m in messages or []):
        messages = coerce_arguments(messages)
    text = tok.apply_chat_template(messages, **kwargs)
    return list(tok.encode(text, add_special_tokens=False)), text


def digest_ids(ids: list[int]) -> str:
    return hashlib.sha256(json.dumps(ids, separators=(",", ":")).encode()).hexdigest()


def build(directory: Path) -> int:
    from tokenizers import Tokenizer
    from transformers import AutoTokenizer

    meta = metadata_dir()
    tok = AutoTokenizer.from_pretrained(str(meta), local_files_only=True)
    raw_tok = Tokenizer.from_file(str(meta / "tokenizer.json"))
    cases = []
    for entry in json.loads(BODIES.read_text()):
        name = entry["name"]
        body = json.loads(entry["body"])
        if body.get("model") != "Muse-Glimmer-1.5-30B-oQ4e":
            raise SystemExit(f"unexpected model in {name}")
        if name in EXPECTED_ERRORS:
            cases.append({"name": name, "error": EXPECTED_ERRORS[name]})
            continue
        ids, text = expected_tokens(tok, body)
        check = list(raw_tok.encode(text, add_special_tokens=False).ids)
        if check != ids:
            raise SystemExit(f"oracle disagreement for {name}")
        cases.append({"name": name, "tokens": len(ids), "ids_sha256": digest_ids(ids)})
    out = {"current_date": CURRENT_DATE, "model": "Muse-Glimmer-1.5-30B-oQ4e", "cases": cases}
    target = directory / "glimmer_protocol_vectors.json"
    target.write_text(json.dumps(out, indent=1) + "\n")
    print(f"wrote {target}: {len(cases)} cases")
    return 0


def check(actual_path: Path, vectors_path: Path) -> int:
    vectors = json.loads(vectors_path.read_text())
    records: dict[str, Any] = {}
    for line in actual_path.read_text().splitlines():
        if not line.strip():
            continue
        name, _, raw = line.partition(" ")
        if name in records:
            raise SystemExit(f"duplicate record {name}")
        records[name] = raw
    problems = []
    for case in vectors["cases"]:
        name = case["name"]
        got = records.get(name)
        if got is None:
            problems.append(f"missing {name}")
            continue
        if "error" in case:
            value = json.loads(got)
            if value.get("error") != case["error"]:
                problems.append(f"{name}: error {value.get('error')!r} != {case['error']!r}")
        else:
            value = json.loads(got)
            if value.get("tokens") != case["tokens"]:
                problems.append(f"{name}: tokens {value.get('tokens')} != {case['tokens']}")
            if value.get("ids_sha256") != case["ids_sha256"]:
                problems.append(f"{name}: ids digest mismatch")
    state = records.get("server_state")
    if state is None or json.loads(state) != {"real": True, "today": "2026-12-25"}:
        problems.append(f"server_state: {state!r} != real true and pinned date after tick/take_events")
    for problem in problems:
        print("FAIL", problem)
    if problems:
        print(f"protocol: {len(problems)} failures")
        return 1
    print(f"protocol vectors: {len(vectors['cases'])} passed, 0 failed")
    return 0


def main() -> int:
    if len(sys.argv) >= 3 and sys.argv[1] == "build":
        return build(Path(sys.argv[2]))
    if len(sys.argv) >= 4 and sys.argv[1] == "check":
        return check(Path(sys.argv[2]), Path(sys.argv[3]))
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
