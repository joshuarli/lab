"""XINF-6 oracle and vector check for the pinned Glimmer chat template.

Tooling only: never executed by the candidate. `build` renders the committed
case matrix with the pinned transformers tokenizer and writes the expected
vectors. `verify` re-renders and compares an existing vector file. `check`
compares candidate JSON lines (ok/text or ok/error) byte-for-byte with the
vectors.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
VECTORS = Path(__file__).resolve().with_name("glimmer_template_vectors.json")
DEFAULT_HF = Path("/Users/josh/repos/lab/.work/tmp/x6/hf")
PINNED_DATE = "2026-12-25"


def raw(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def tool_fn(name, description=None, parameters=None, defer_loading=None, parameters_raw=None, omit_parameters=False):
    tool = {"name": name}
    if description is not None:
        tool["description"] = description
    if parameters_raw is not None:
        tool["parameters"] = parameters_raw
    elif not omit_parameters:
        tool["parameters"] = raw(parameters if parameters is not None else {})
    if defer_loading is not None:
        tool["defer_loading"] = defer_loading
    return tool


def tool_ns(name, description=None, defer_loading=None, members=None):
    tool = {"type": "namespace", "name": name}
    if description is not None:
        tool["description"] = description
    if defer_loading is not None:
        tool["defer_loading"] = defer_loading
    if members is not None:
        tool["tools"] = members
    return tool


def member_fn(name, description=None, parameters=None, defer_loading=None, parameters_raw=None, omit_parameters=False):
    return tool_fn(name, description, parameters, defer_loading, parameters_raw, omit_parameters)


def call(call_id, name, arguments=None, raw_arguments=None, omit_arguments=False):
    function = {"name": name}
    if raw_arguments is not None:
        function["arguments"] = raw_arguments
    elif not omit_arguments:
        function["arguments"] = raw(arguments if arguments is not None else {})
    return {"id": call_id, "type": "function", "function": function}


def assistant(content=None, **fields):
    message = {"role": "assistant"}
    if content is not None:
        message["content"] = content
    message.update(fields)
    return message


def user(content, **fields):
    message = {"role": "user", "content": content}
    message.update(fields)
    return message


def base_options(**overrides):
    options = {"current_date": PINNED_DATE, "add_generation_prompt": True}
    options.update(overrides)
    return options


def guest_constants():
    source = (ROOT / "lab" / "guest_inference.py").read_text(encoding="utf-8")
    values = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                values[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, SyntaxError):
                pass
    return values


def tool_catalog():
    return {
        "read_file": {
            "name": "read_file",
            "description": "Read a text file as numbered lines, or view an image file. For part of a large file, pass start_line and line_count.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative to the workspace, or absolute."},
                    "start_line": {"type": "integer", "description": "1-based first line."},
                    "line_count": {"type": "integer", "description": "Number of lines to return."},
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
        "edit_file": {
            "name": "edit_file",
            "description": "Replace old_string with new_string in an existing file. old_string must match the file exactly, including whitespace, and appear exactly once.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "old_string": {"type": "string", "description": "Exact text to replace."},
                    "new_string": {"type": "string"},
                },
                "required": ["path", "old_string", "new_string"],
                "additionalProperties": False,
            },
        },
        "write_file": {
            "name": "write_file",
            "description": "Create a file, or overwrite one, with the complete content given.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
                "additionalProperties": False,
            },
        },
        "shell": {
            "name": "shell",
            "description": "Run a shell command. Each call starts a new shell, so cd and export do not carry over.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["run", "interact", "stop"]},
                    "command": {"type": "string", "description": "Shell command for run."},
                    "cwd": {"type": "string", "description": "Working directory for run."},
                    "yield_time_ms": {"type": "integer"},
                    "timeout_ms": {"type": "integer"},
                },
                "required": ["action"],
                "additionalProperties": False,
            },
        },
        "glob_files": {
            "name": "glob_files",
            "description": "Search for files by glob pattern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Glob such as **/*.py."},
                    "path": {"type": "string", "description": "Directory to search. Defaults to the workspace."},
                },
                "required": ["pattern"],
            },
        },
        "grep_files": {
            "name": "grep_files",
            "description": "Search file contents for literal text or a regex pattern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string"},
                    "path": {"type": "string"},
                    "glob": {"type": "string"},
                    "case_insensitive": {"type": "boolean"},
                    "context_lines": {"type": "integer"},
                    "head_limit": {"type": "integer"},
                },
                "required": ["pattern"],
            },
        },
    }


def build_cases():
    cases = []
    catalog = tool_catalog()
    guest = guest_constants()
    settings = json.loads((ROOT / "fx" / "settings.json").read_text(encoding="utf-8"))
    metadata = settings["providers"]["omlx"]["model_metadata"][settings["models"]["omlx"]]
    settings_effort = metadata["request"]["chat_template_kwargs"]["reasoning_effort"]
    scout_profile = json.loads((ROOT / "fx" / "agents" / "scout" / "profile.json").read_text(encoding="utf-8"))
    worker_profile = json.loads((ROOT / "fx" / "agents" / "worker" / "profile.json").read_text(encoding="utf-8"))
    scout_prompt = (ROOT / "fx" / "agents" / "scout" / "prompt.md").read_text(encoding="utf-8").strip()
    mechanic_prompt = (ROOT / "fx" / "agents" / "mechanic" / "prompt.md").read_text(encoding="utf-8").strip()
    worker_prompt = (ROOT / "fx" / "agents" / "worker" / "prompt.md").read_text(encoding="utf-8").strip()
    guest_tools = guest["TOOLS"]
    guest_order = [name for name in ("read_file", "edit_file", "write_file", "shell") if name in guest_tools]
    compaction_system = guest["COMPACTION_SYSTEM"]

    def add(name, messages, options):
        cases.append({"name": name, "messages": messages, "options": options})

    def catalog_tool(name):
        schema = catalog[name]
        tool = {"name": schema["name"]}
        if schema.get("description") is not None:
            tool["description"] = schema["description"]
        if schema.get("parameters") is not None:
            tool["parameters"] = raw(schema["parameters"])
        return tool

    guest_defs = [catalog_tool(name) for name in guest_order]

    add("minimal-user", [user("Hello, world!")], base_options())

    add(
        "system-and-user",
        [
            {"role": "system", "content": "You are a concise assistant."},
            user("What is 2+2?"),
        ],
        base_options(reasoning_effort="high"),
    )

    add(
        "developer-message",
        [
            {"role": "developer", "content": "Follow the developer rules. Reasoning effort matters."},
            user("Do the task."),
            {"role": "developer", "content": "A later developer note with <|marker|>."},
            assistant("Done.", recipient="user", end_turn=True),
        ],
        base_options(reasoning_effort="medium"),
    )

    add(
        "multi-turn-reasoning-recipient",
        [
            {"role": "system", "content": "System prompt."},
            user("First question."),
            assistant(
                "visible update",
                reasoning_content="private thinking <|x|>",
                recipient="commentary",
                end_turn=False,
            ),
            user("Second question."),
            assistant("final answer", reasoning_content="", reasoning="fallback reasoning", recipient="user", end_turn=True),
            assistant(reasoning="only private thought"),
            user("Third question."),
            assistant("answer two", reasoning_content="primary thought", reasoning="ignored secondary", recipient="self", end_turn=True),
            user("Fourth question."),
        ],
        base_options(reasoning_effort="low"),
    )

    add(
        "assistant-self-empty-and-empty-calls",
        [
            user("Start."),
            assistant("thinking out loud", recipient="self", end_turn=True),
            assistant(""),
            assistant("after empty calls", tool_calls=[]),
            user("Next."),
        ],
        base_options(reasoning_effort="high"),
    )

    add(
        "assistant-tool-calls-atem",
        [
            user("Inspect the files."),
            assistant(
                "I will inspect both files.",
                tool_calls=[
                    call(
                        "call_1",
                        "read_file",
                        {
                            "path": "xinfer/glimmer.xsh",
                            "flag": True,
                            "disabled": False,
                            "count": 3,
                            "ratio": 1.0,
                            "nothing": None,
                            "tags": ["a", 1, False, {"k": "v"}],
                            "nested": {"z": 1, "a": [True, "x"]},
                        },
                    ),
                    call("call_2", "shell", {"action": "run", "command": "pwd"}),
                ],
                recipient="commentary",
            ),
            {"role": "tool", "name": "read_file", "content": "file body\nline 2"},
            assistant("Done."),
        ],
        base_options(reasoning_effort="high"),
    )

    add(
        "tool-results-name-and-id",
        [
            user("Read and run."),
            assistant(tool_calls=[call("call_a", "read_file", {"path": "a.txt"})]),
            {"role": "tool", "name": "read_file", "content": "alpha\n"},
            assistant(tool_calls=[call("call_b", "shell", {"action": "run", "command": "true"})]),
            {"role": "tool", "tool_call_id": "call_b", "content": "ok\n"},
            {"role": "tool", "tool_call_id": "call_b", "content": "second by same id"},
            assistant("All done.", recipient="user", end_turn=True),
        ],
        base_options(reasoning_effort="low"),
    )

    add(
        "tool-result-unmatched-id",
        [
            user("Run."),
            {"role": "tool", "tool_call_id": "custom_id", "content": "result"},
            assistant("ok"),
        ],
        base_options(),
    )

    add(
        "consecutive-roles-and-end-token",
        [
            user("u1"),
            user("u2"),
            assistant(
                tool_calls=[call("c1", "read_file", {"path": "x"}), call("c2", "shell", {"action": "run"})]
            ),
            assistant(content="middle note", recipient="commentary"),
            assistant(tool_calls=[call("c3", "shell", {"action": "run"})]),
            assistant(content="final", end_turn=True, recipient="user"),
            assistant(content="another"),
        ],
        base_options(reasoning_effort="high"),
    )

    add(
        "namespace-mixed-deferral",
        [
            user("Use a tool."),
        ],
        base_options(
            reasoning_effort="low",
            tools=[
                tool_ns(
                    "fs",
                    "File tools",
                    defer_loading=True,
                    members=[
                        member_fn(
                            "read",
                            "Read a file",
                            parameters={
                                "type": "object",
                                "properties": {"path": {"type": "string"}},
                                "required": ["path"],
                            },
                        ),
                        member_fn(
                            "write",
                            "Write a file",
                            parameters={
                                "type": "object",
                                "properties": {"path": {"type": "string"}},
                                "required": ["path"],
                                "additionalProperties": False,
                            },
                            defer_loading=False,
                        ),
                        member_fn("remove", "Remove a file", parameters={}, defer_loading=True),
                    ],
                ),
                tool_ns(
                    "web",
                    "Web tools",
                    members=[
                        member_fn(
                            "search",
                            "Search the web",
                            parameters={
                                "type": "object",
                                "properties": {"query": {"type": "string"}},
                                "required": ["query"],
                            },
                        ),
                        member_fn("fetch", "Fetch a URL", parameters={"type": "object"}, defer_loading=True),
                    ],
                ),
                tool_fn(
                    "calc",
                    "Evaluate arithmetic",
                    parameters={
                        "type": "object",
                        "properties": {"expr": {"type": "string"}},
                        "required": ["expr"],
                    },
                    defer_loading=False,
                ),
            ],
        ),
    )

    add(
        "namespace-deferred-no-emitted-members",
        [user("Hello")],
        base_options(
            tools=[
                tool_ns(
                    "hidden",
                    "Deferred namespace",
                    defer_loading=True,
                    members=[
                        member_fn("one", "One", parameters={"type": "object"}, defer_loading=True),
                        member_fn("two", "Two", parameters={}, omit_parameters=False),
                    ],
                )
            ]
        ),
    )

    add(
        "deferred-render-mode-tool-name-only",
        [user("Hello")],
        base_options(
            deferred_render_mode="tool_name_only",
            tools=[
                tool_ns(
                    "fs",
                    "File tools",
                    defer_loading=True,
                    members=[
                        member_fn("read", "Read a file", parameters={"type": "object"}),
                        member_fn("write", "Write a file", parameters={"type": "object"}, defer_loading=False),
                        member_fn("stat", "Stat a file", parameters={"type": "object"}, defer_loading=True),
                    ],
                ),
                tool_ns("web", "Web", members=[member_fn("search", "Search", parameters={"type": "object"})]),
                tool_fn("slow", "Slow tool", parameters={"type": "object"}, defer_loading=True),
                tool_fn("fast", "Fast tool", parameters={"type": "object"}),
            ],
        ),
    )

    add(
        "function-tool-schemas",
        [user("Use a function.")],
        base_options(
            tools=[
                tool_fn("empty_schema", "Empty schema", parameters={}),
                tool_fn("missing_params", "No parameters field", omit_parameters=True),
                tool_fn("null_params", "Null parameters", parameters_raw="null"),
                tool_fn("falsy_list_params", "Empty list parameters", parameters_raw="[]"),
                tool_fn(
                    "partial_schema",
                    "Partial schema",
                    parameters={
                        "type": "object",
                        "properties": {"a": {"type": "string"}},
                        "required": ["a"],
                    },
                ),
                tool_fn(
                    "full_schema",
                    "Full schema",
                    parameters={
                        "type": "object",
                        "properties": {"b": {"type": "integer"}},
                        "required": ["b"],
                        "additionalProperties": False,
                    },
                ),
                tool_fn(
                    "open_schema",
                    "Open schema",
                    parameters={
                        "type": "object",
                        "properties": {"c": {"type": "boolean"}},
                        "additionalProperties": True,
                    },
                ),
                tool_fn("non_mapping_params", "List schema", parameters_raw='["weird"]'),
            ]
        ),
    )

    add(
        "deferred-function-tools",
        [user("Search for tools.")],
        base_options(
            tools=[
                tool_fn("deferred_desc", "Deferred with description", parameters={"type": "object"}, defer_loading=True),
                tool_fn("deferred_empty_desc", "", parameters={"type": "object"}, defer_loading=True),
                tool_fn("eager", "Eager tool", parameters={"type": "object"}, defer_loading=False),
                tool_fn("plain", "Plain tool", parameters={"type": "object"}),
            ]
        ),
    )

    for effort in ("low", "medium", "high", "xhigh"):
        add(f"reasoning-effort-{effort}", [user("Effort check.")], base_options(reasoning_effort=effort))
    add("reasoning-effort-default", [user("Effort check.")], base_options())
    add("reasoning-effort-empty-default", [user("Effort check.")], base_options(reasoning_effort=""))

    add(
        "response-format-json-schema",
        [user("Return JSON.")],
        base_options(
            reasoning_effort="medium",
            response_format=raw(
                {
                    "type": "json_schema",
                    "json_schema": {
                        "name": "answer",
                        "strict": True,
                        "schema": {
                            "type": "object",
                            "properties": {
                                "z_answer": {"type": "string", "description": "keep <| and <image>"},
                                "a_score": {"type": "number", "minimum": 0.5, "default": 1e-5},
                            },
                            "required": ["z_answer"],
                        },
                    },
                }
            ),
        ),
    )

    add(
        "response-format-ignored",
        [user("Plain text.")],
        base_options(response_format=raw({"type": "json_object"})),
    )

    add(
        "instructions-effort-replacement",
        [
            {
                "role": "system",
                "content": "Reasoning effort: one. Reasoning Effort: two. reasoning effort: three. REASONING EFFORT: four. <|esc|>",
            },
            user("Go."),
        ],
        base_options(reasoning_effort="low"),
    )

    add(
        "instructions-reasoning-strength-dedup",
        [
            {"role": "system", "content": "Policy: ReAsOnInG sTrEnGtH: none."},
            user("Go."),
        ],
        base_options(reasoning_effort="high"),
    )

    add(
        "instructions-reasoning-effort-no-colon",
        [
            {"role": "system", "content": "Weigh reasoning effort carefully and Reasoning Effort too."},
            user("Go."),
        ],
        base_options(reasoning_effort="xhigh"),
    )

    add(
        "escaping-content-and-tools",
        [
            {
                "role": "system",
                "content": "System <|special|> <image> <video> & \" ' < > \r\n next",
            },
            user("User <|special|> <image> <video> & \" ' < > \r\n\t next \u0001"),
            assistant(
                "Body <|x|> <image> & \" ' < > \n end",
                reasoning_content="Reason <|r|> <video> \r\n",
                recipient="worker<|x\nnext",
                end_turn=True,
            ),
            assistant(tool_calls=[call("c_esc", "tool\n&\"<|'<>", {"a&\"'<|": "v<|", "line\r\n": "x\ty"})]),
            {"role": "tool", "name": "tool\n&\"<|'<>", "content": "out <| <image> & \" ' < > \r\n"},
            user("Timestamped", render_timestamp=True, timestamp="2026-12-25\r\n<|ts|<image>"),
            user("No render timestamp", render_timestamp=False, timestamp="2026-01-01"),
            user("No timestamp", render_timestamp=True),
        ],
        base_options(
            reasoning_effort="low",
            tools=[
                tool_fn(
                    "tool\n&\"<|'<>",
                    "Desc <|d|> <image> <video> & \" ' < > \r\n",
                    parameters={
                        "type": "object",
                        "properties": {
                            "a&\"'<|": {
                                "type": "string",
                                "description": "param <| <image> & \" ' < > \r\n",
                            }
                        },
                    },
                )
            ],
        ),
    )

    add(
        "tool-call-order-units-unicode",
        [
            user("Run."),
            assistant(
                tool_calls=[
                    call(
                        "c_order",
                        "numeric",
                        raw_arguments=(
                            '{ "z": 1, "a": [1.0, 0.5, 1e-05, 1e+20, -0.0, 0.0001, 1.5e20], '
                            '"m": {"\u03b2": "h\u00e9llo", "\u03b1": "<|>"}, '
                            '"esc": "\\b\\f\\n\\r\\t\\u0001\\u007f\\/\\"\\\\", '
                            '"dup": 1, "dup": 2, "big": 1234567890123456.0 }'
                        ),
                    )
                ]
            ),
        ],
        base_options(
            reasoning_effort="medium",
            tools=[
                tool_fn(
                    "numeric",
                    "Numeric schema",
                    parameters={
                        "type": "object",
                        "properties": {
                            "ratio": {"type": "number", "minimum": 0.5, "maximum": 1e20, "default": 1e-5},
                            "whole": {"type": "number", "default": 1.0, "examples": [0.0, -0.0, 123.456]},
                        },
                        "additionalProperties": False,
                    },
                )
            ],
        ),
    )

    add("add-generation-prompt-false", [user("No generation prompt.")], base_options(add_generation_prompt=False))
    add("current-date-omitted", [user("Hi")], {"add_generation_prompt": True, "current_date": None})
    add("cutoff-date-custom", [user("Hi")], base_options(cutoff_date="2030-01-02"))
    add("empty-tools-list", [user("Hi")], base_options(tools=[]))
    add("empty-messages", [], base_options())

    add(
        "error-unsupported-effort",
        [user("Hi")],
        base_options(reasoning_effort="extreme"),
    )
    add(
        "error-arguments-list",
        [assistant(tool_calls=[call("bad", "read_file", raw_arguments="[1, 2]")])],
        base_options(),
    )
    add(
        "error-arguments-string",
        [assistant(tool_calls=[call("bad", "read_file", raw_arguments='"not a dict"')])],
        base_options(),
    )
    add(
        "error-arguments-missing",
        [assistant(tool_calls=[call("bad", "read_file", omit_arguments=True)])],
        base_options(),
    )
    add(
        "error-tool-no-name",
        [{"role": "tool", "content": "output"}],
        base_options(),
    )

    add(
        "real-fx-scout-request",
        [
            {"role": "system", "content": scout_prompt},
            user("Inspect xinfer/glimmer.xsh and report the template entry point with line evidence."),
            assistant(
                reasoning_content="I will read the beginning of the Glimmer policy module.",
                tool_calls=[
                    call(
                        "call_read_1",
                        "read_file",
                        {"path": "xinfer/glimmer.xsh", "start_line": 1, "line_count": 12},
                    )
                ],
            ),
            {
                "role": "tool",
                "tool_call_id": "call_read_1",
                "content": "1\t##! Glimmer stateful generation policy: template, channels, caches, sampling, grammar.",
            },
        ],
        base_options(
            reasoning_effort=settings_effort,
            tools=[catalog_tool(name) for name in scout_profile["tools"] if name in catalog],
        ),
    )

    add(
        "real-fx-worker-request",
        [
            {"role": "system", "content": worker_prompt},
            user("Add a helper to xinfer/glimmer.xsh and verify it with xsht check."),
            assistant(
                reasoning_content="Write the small helper first, then run the check.",
                tool_calls=[
                    call(
                        "call_write_1",
                        "write_file",
                        {
                            "path": "xinfer/helper.xsh",
                            "content": "##! Helper.\nexport pure twice(x: Int) -> Int {\n  x * 2\n}\n",
                        },
                    )
                ],
            ),
            {"role": "tool", "tool_call_id": "call_write_1", "content": "wrote xinfer/helper.xsh (42 bytes)"},
            assistant(
                tool_calls=[
                    call(
                        "call_shell_1",
                        "shell",
                        {"action": "run", "command": "xsht check xinfer/helper.xsh", "cwd": "/work/repo"},
                    )
                ]
            ),
            {"role": "tool", "tool_call_id": "call_shell_1", "content": "{\"exit_code\": 0, \"output_delta\": \"\"}"},
            assistant(
                "Added the helper and confirmed it checks.",
                recipient="commentary",
                end_turn=False,
            ),
            user("Report the changed files."),
        ],
        base_options(
            reasoning_effort=worker_profile["effort"],
            tools=[catalog_tool(name) for name in worker_profile["tools"] if name in catalog],
        ),
    )

    add(
        "real-guest-four-tools-low",
        [
            {"role": "system", "content": mechanic_prompt},
            user("Change one.txt to exactly `alpha integrated`, then verify it."),
            assistant(
                reasoning_content="The edit is small; apply it with edit_file.",
                tool_calls=[
                    call(
                        "call_edit_1",
                        "edit_file",
                        {"path": "one.txt", "old_string": "alpha fact", "new_string": "alpha integrated"},
                    )
                ],
            ),
            {"role": "tool", "tool_call_id": "call_edit_1", "content": "edited one.txt"},
            assistant(
                tool_calls=[
                    call(
                        "call_shell_2",
                        "shell",
                        {
                            "action": "run",
                            "command": "python3 -c \"from pathlib import Path; assert Path('one.txt').read_text() == 'alpha integrated'\"",
                            "cwd": "/work",
                            "timeout_ms": 30000,
                        },
                    )
                ]
            ),
            {"role": "tool", "tool_call_id": "call_shell_2", "content": "{\"state\": \"completed\", \"exit_code\": 0}"},
        ],
        base_options(reasoning_effort="low", tools=guest_defs),
    )

    add(
        "real-guest-four-tools-high",
        [
            {"role": "system", "content": worker_prompt},
            user("Write /work/solution.xsh with write_file, check it with xsht, and report."),
            assistant(
                reasoning_content="Create the program, then run xsht check.",
                tool_calls=[
                    call(
                        "call_write_2",
                        "write_file",
                        {
                            "path": "/work/solution.xsh",
                            "content": "proc main() [error] {\n  let value = 42\n  print f\"{value}\"\n}\n",
                        },
                    )
                ],
            ),
            {"role": "tool", "name": "write_file", "content": "wrote /work/solution.xsh"},
            assistant(
                "The program is written.",
                recipient="commentary",
                end_turn=False,
            ),
            assistant(
                tool_calls=[
                    call(
                        "call_shell_3",
                        "shell",
                        {"action": "run", "command": "xsht check /work/solution.xsh", "cwd": "/work"},
                    )
                ]
            ),
            {"role": "tool", "name": "shell", "content": "check passed"},
            user("Reply with the final status."),
        ],
        base_options(reasoning_effort="high", tools=guest_defs),
    )

    add(
        "real-compaction-request",
        [
            {"role": "system", "content": compaction_system},
            user("Summarize the assistant's work on the template parity task in three bullets."),
        ],
        base_options(reasoning_effort=settings_effort),
    )

    return cases


def oracle_message(message):
    converted = dict(message)
    if "tool_calls" in message and message["tool_calls"] is not None:
        calls = []
        for tool_call in message["tool_calls"]:
            function = dict(tool_call["function"])
            if "arguments" in function:
                if function["arguments"] is None:
                    function.pop("arguments")
                else:
                    function["arguments"] = json.loads(function["arguments"])
            calls.append({**tool_call, "function": function})
        converted["tool_calls"] = calls
    return converted


def oracle_member(member):
    converted = {"name": member["name"]}
    if member.get("description") is not None:
        converted["description"] = member["description"]
    if "parameters" in member and member["parameters"] is not None:
        converted["parameters"] = json.loads(member["parameters"])
    if member.get("defer_loading") is not None:
        converted["defer_loading"] = member["defer_loading"]
    return converted


def oracle_tool(tool):
    if tool.get("type") == "namespace":
        converted = {"type": "namespace", "name": tool["name"]}
        if tool.get("description") is not None:
            converted["description"] = tool["description"]
        if tool.get("defer_loading") is not None:
            converted["defer_loading"] = tool["defer_loading"]
        if tool.get("tools") is not None:
            converted["tools"] = [oracle_member(member) for member in tool["tools"]]
        return converted
    converted = {"name": tool["name"]}
    if tool.get("type") is not None:
        converted["type"] = tool["type"]
    if tool.get("description") is not None:
        converted["description"] = tool["description"]
    if "parameters" in tool and tool["parameters"] is not None:
        converted["parameters"] = json.loads(tool["parameters"])
    if tool.get("defer_loading") is not None:
        converted["defer_loading"] = tool["defer_loading"]
    return converted


def oracle_call(tokenizer, messages, options):
    kwargs = {
        "tokenize": False,
        "add_generation_prompt": bool(options.get("add_generation_prompt")),
        "current_date": options.get("current_date"),
    }
    if "tools" in options and options["tools"] is not None:
        kwargs["tools"] = [oracle_tool(tool) for tool in options["tools"]]
    if "reasoning_effort" in options and options["reasoning_effort"] is not None:
        kwargs["reasoning_effort"] = options["reasoning_effort"]
    if "response_format" in options and options["response_format"] is not None:
        kwargs["response_format"] = json.loads(options["response_format"])
    if "cutoff_date" in options and options["cutoff_date"] is not None:
        kwargs["cutoff_date"] = options["cutoff_date"]
    if "deferred_render_mode" in options and options["deferred_render_mode"] is not None:
        kwargs["deferred_render_mode"] = options["deferred_render_mode"]
    converted = [oracle_message(message) for message in messages]
    return tokenizer.apply_chat_template(converted, **kwargs)


def load_tokenizer(hf: Path):
    from transformers import AutoTokenizer

    return AutoTokenizer.from_pretrained(str(hf), local_files_only=True)


def render_cases(hf: Path):
    tokenizer = load_tokenizer(hf)
    rendered = []
    for case in build_cases():
        entry = {"name": case["name"], "messages": case["messages"], "options": case["options"]}
        try:
            entry["expected"] = oracle_call(tokenizer, case["messages"], case["options"])
        except Exception as error:  # noqa: BLE001 - template exceptions carry the expected text
            entry["error"] = str(error)
        rendered.append(entry)
    return {"format": "xinfer-glimmer-template-vectors-1", "cases": rendered}


def cmd_build(args):
    document = render_cases(args.hf)
    args.out.write_text(json.dumps(document, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    success = sum(1 for case in document["cases"] if "expected" in case)
    errors = len(document["cases"]) - success
    print(f"wrote {len(document['cases'])} cases ({success} rendered, {errors} errors) to {args.out}")


def cmd_verify(args):
    document = render_cases(args.hf)
    stored = json.loads(args.vectors.read_text(encoding="utf-8"))
    if stored == document:
        print(f"vectors match oracle: {len(document['cases'])} cases")
        return 0
    stored_by_name = {case["name"]: case for case in stored.get("cases", [])}
    current_by_name = {case["name"]: case for case in document["cases"]}
    names = list(dict.fromkeys([*stored_by_name, *current_by_name]))
    mismatches = 0
    for name in names:
        if stored_by_name.get(name) != current_by_name.get(name):
            mismatches += 1
            print(f"MISMATCH {name}")
    print(f"{mismatches} mismatched cases of {len(names)}")
    return 1


def cmd_check(args):
    vectors = json.loads(args.vectors.read_text(encoding="utf-8"))
    cases = {case["name"]: case for case in vectors["cases"]}
    if len(cases) != len(vectors["cases"]):
        print("duplicate case names in vectors", file=sys.stderr)
        return 1
    actual = {}
    total = 0
    for lineno, line in enumerate(args.actual.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        total += 1
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            print(f"line {lineno}: invalid JSON: {error}", file=sys.stderr)
            return 1
        name = row.get("name")
        if name in actual:
            print(f"line {lineno}: duplicate result {name}", file=sys.stderr)
            return 1
        actual[name] = row
    passed = 0
    failed = 0
    for name, case in cases.items():
        row = actual.get(name)
        if row is None:
            failed += 1
            print(f"FAIL {name}: missing from actual output")
            continue
        if "expected" in case:
            if row.get("ok") is not True:
                failed += 1
                print(f"FAIL {name}: expected success, got error {row.get('error')!r}")
            elif row.get("text") != case["expected"]:
                failed += 1
                print(f"FAIL {name}: text differs")
                expected = case["expected"]
                got = row.get("text", "")
                for index, (left, right) in enumerate(zip(expected, got)):
                    if left != right:
                        print(f"  first difference at char {index}: expected {left!r} got {right!r}")
                        print(f"  expected context {expected[max(0, index - 30):index + 30]!r}")
                        print(f"  actual context   {got[max(0, index - 30):index + 30]!r}")
                        break
                else:
                    print(f"  length expected {len(expected)} got {len(got)}")
            else:
                passed += 1
        else:
            if row.get("ok") is not False:
                failed += 1
                print(f"FAIL {name}: expected error {case.get('error')!r}, got success")
            elif row.get("error") != case.get("error"):
                failed += 1
                print(f"FAIL {name}: error differs: expected {case.get('error')!r} got {row.get('error')!r}")
            else:
                passed += 1
    extra = sorted(set(actual) - set(cases))
    for name in extra:
        failed += 1
        print(f"FAIL {name}: unexpected case in actual output")
    print(f"template vectors: {passed} passed, {failed} failed, {total} actual rows, {len(cases)} cases")
    return 0 if failed == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hf", type=Path, default=DEFAULT_HF)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="render cases with pinned transformers and write vectors")
    build.add_argument("--out", type=Path, default=VECTORS)
    build.set_defaults(func=cmd_build)
    verify = sub.add_parser("verify", help="re-render cases and compare with stored vectors")
    verify.add_argument("--vectors", type=Path, default=VECTORS)
    verify.set_defaults(func=cmd_verify)
    check = sub.add_parser("check", help="check candidate JSON lines against vectors")
    check.add_argument("--vectors", type=Path, default=VECTORS)
    check.add_argument("actual", type=Path)
    check.set_defaults(func=cmd_check)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
