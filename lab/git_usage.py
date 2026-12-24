"""Count the model calls that run Git in local agent transcripts. Prints totals only, never a command or a path.

usage: python3 -I lab/git_usage.py [BRIDGE_LOG ...]

Reads Claude Code and Codex sessions in the home directory, and the bridge event logs named as arguments
(*.fx.json.events.ndjson). A Git-only call runs nothing but Git, cd, echo and assignments. A Git-only call right
after another one is the kind that a better recipe could have joined to it.
"""

from collections import Counter
from collections.abc import Iterator
import json
from pathlib import Path
import re
import sys

GIT = re.compile(r"(?:^|[\s;&|()\x60'\"])git(?:\s+(?:-C\s+\S+|-c\s+\S+|--no-pager|--git-dir[= ]\S+|--work-tree[= ]\S+))*\s+([a-z][a-z-]+)\b")
COMMANDS = set("""add am apply bisect blame branch cat-file check-ignore checkout cherry cherry-pick clean clone commit
    config describe diff fetch for-each-ref format-patch grep init log ls-files ls-remote ls-tree merge merge-base
    merge-tree mv pull push range-diff rebase reflog remote reset restore rev-list rev-parse revert rm show show-ref
    stash status switch symbolic-ref tag update-index update-ref worktree""".split())
QUOTED = re.compile(r"<<-?\s*'?(\w+)'?.*?\n\1\b|'[^']*'|\"(?:[^\"\\]|\\.)*\"", re.S)
LITERAL = re.compile(r"\x60((?:[^\x60\\]|\\.)*)\x60|'((?:[^'\\\n]|\\.)*)'|\"((?:[^\"\\\n]|\\.)*)\"", re.S)
SHELL = re.compile(r"^\s*\(?\s*(?:cd|git|rg|fd|cat|sed|head|tail|ls|ps|for|if|cargo|make|sh|gh|jaq|echo|printf|python3?|xsht?|docker|date|mkdir|cp|cmp|standards|todo|subagent-bridge|test|\w+=)\b")
EDITS = re.compile(r"\b(?:edit|write|apply_patch|Read)\(|load\(['\"]append")
WAITS = {"Poll", "wait"}
SHELLS = {"Bash", "bash", "shell", "exec_command", "local_shell"}
SCRIPTS = {"REPL", "exec"}
Call = list[tuple[str, dict]]


def rows(path: Path) -> Iterator[dict]:
    with path.open(errors="replace") as file:
        for line in file:
            try:
                yield json.loads(line)
            except ValueError:
                continue


def claude(path: Path) -> list[Call]:
    calls: dict[str, dict] = {}
    for row in rows(path):
        message = row.get("message") or {}
        if row.get("type") != "assistant" or not message.get("id") or message.get("model") == "<synthetic>":
            continue
        tools = calls.setdefault(message["id"], {})
        for block in message.get("content") or []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                tools[block["id"]] = (block["name"], block.get("input") or {})
    return [list(tools.values()) for tools in calls.values()]


def codex(path: Path) -> list[Call]:
    calls, current = [], []
    for row in rows(path):
        body = row.get("payload") or {}
        if body.get("type") in ("function_call", "custom_tool_call", "local_shell_call"):
            given = body.get("arguments") or body.get("input") or body.get("action") or {}
            if isinstance(given, str):
                try:
                    given = json.loads(given)
                except ValueError:
                    given = {"command": given}
            current.append((body.get("name", "shell"), given if isinstance(given, dict) else {"command": str(given)}))
        elif body.get("type") == "token_count" and body.get("info"):
            calls.append(current)
            current = []
    return calls + ([current] if current else [])


def bridge(path: Path) -> list[Call]:
    calls: list[Call] = []
    fresh = True
    for row in rows(path):
        update = row.get("update") or {}
        kind = update.get("sessionUpdate")
        if kind in ("agent_thought_chunk", "agent_message_chunk") and fresh:
            calls.append([])
            fresh = False
        elif kind == "tool_call":
            if not calls:
                calls.append([])
            calls[-1].append((update.get("name", ""), update.get("rawInput") or {}))
            fresh = True
    return calls if any(name in SHELLS for call in calls for name, _ in call) else []


def text(name: str, given: dict) -> str:
    if name not in SHELLS | SCRIPTS:
        return ""
    value = given.get("command") or given.get("cmd") or given.get("code") or ""
    return " ".join(value) if isinstance(value, list) else str(value)


def only_git(name: str, source: str) -> bool:
    if name in SHELLS:
        shells = [source]
    elif EDITS.search(source):
        return False
    else:
        literals = [next(part for part in match.groups() if part is not None) for match in LITERAL.finditer(source)]
        shells = [part for part in literals if SHELL.match(part) or GIT.search(part)]
    parts = [part.strip().lstrip("({ ") for shell in shells for part in re.split(r"&&|\|\||[;\n]", QUOTED.sub("Q", shell))]
    return bool(shells) and all(re.match(r"(?:git|cd|echo|printf|true)\b|[})]|\w+=\S*$", part) for part in parts if part)


def count(sessions: list[list[Call]]) -> dict:
    total: Counter[str] = Counter()
    commands: Counter[str] = Counter()
    for calls in filter(None, sessions):
        total["sessions"] += 1
        previous = False
        for call in calls:
            total["calls"] += 1
            tools = [(name, text(name, given)) for name, given in call if name not in WAITS]
            found = {name for _, source in tools for name in GIT.findall(source) if name in COMMANDS}
            alone = bool(found) and all(only_git(name, source) for name, source in tools)
            total["with_git"] += bool(found)
            total["git_only"] += alone
            total["git_only_after_git_only"] += alone and previous
            if alone:
                commands.update(found)
            previous = alone
    return dict(total) | dict(git_only_by_command=dict(commands.most_common(8)))


def main() -> None:
    if any(argument.startswith("-") for argument in sys.argv[1:]):
        raise SystemExit(__doc__)
    home = Path.home()
    print(json.dumps(dict(
        claude=count([claude(path) for path in (home / ".claude/projects").rglob("*.jsonl")]),
        codex=count([codex(path) for path in (home / ".codex/sessions").rglob("*.jsonl")]),
        bridge_workers=count([bridge(Path(name)) for name in sys.argv[1:]])), indent=2))


if __name__ == "__main__":
    main()
