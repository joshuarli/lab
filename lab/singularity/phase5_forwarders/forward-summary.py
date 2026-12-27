#!/usr/bin/env python3
"""Source-bound screen of consuming-forwarder candidates, NOT an XSH checker.

Actual typed IR/effect/CFG verification is still required. This fail-closed
recognizer accepts only the pinned source's simple guard-return / terminal-call
pattern and rejects multiple whole-state uses. No generated code is changed.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def function(text, name):
    m = re.search(r"(?m)^(?:export )?pure " + re.escape(name) + r"\(([^\n]*)\) -> ([^\n]+) \{\n", text)
    assert m, name
    end = re.search(r"(?m)^\}\s*$", text[m.end():])
    assert end, name
    return {"params": m[1], "result": m[2], "start_line": text[:m.start()].count("\n") + 1, "body": text[m.end():m.end()+end.start()].strip("\n")}


def top_level(text, delimiters):
    """Split exact source form at top-level comma or guard keyword.

    Quoted strings/fmt strings may contain identifiers, checked conservatively
    for state elsewhere. Nested parentheses/braces remain intact."""
    chunks, start, stack, quote, escaped, i = [], 0, [], None, False, 0
    while i < len(text):
        ch = text[i]
        if quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            i += 1; continue
        if ch in ('"', "'"):
            quote = ch; i += 1; continue
        if ch in "([{":
            stack.append(ch)
        elif ch in ")]}":
            assert stack and {')':'(', ']':'[', '}':'{'}[ch] == stack.pop(), text
        if not stack:
            delimiter = next((d for d in delimiters if text.startswith(d, i)), None)
            if delimiter:
                chunks.append(text[start:i].strip()); start = i + len(delimiter); i = start; continue
        i += 1
    assert not stack and not quote, text
    chunks.append(text[start:].strip())
    return chunks


def whole_words(text, identifier):
    return list(re.finditer(r"\b" + re.escape(identifier) + r"\b", text))


def condition_is_prior_field_read(text):
    # Actual guards only compare/read known state fields and methods. A bare
    # state anywhere (including in a quoted interpolation) is refused.
    for token in whole_words(text, "state"):
        if not text[token.end():].startswith("."):
            return False
    # No explicit call of an unrecognized function, index or statement in guards.
    for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", text):
        if m[1] not in ("is_empty", "byte_len"):
            return False
    return not any(x in text for x in ("[", "]", "{", "}", "=" + ">"))


def terminal_chain(expr, consumers):
    if expr.strip() == "state":
        return []
    m = re.fullmatch(r"([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\((.*)\)", expr)
    if not m:
        raise ValueError("not a direct returned consumer or original state")
    name, raw = m.groups()
    args = top_level(raw, [","])
    if any(whole_words(arg, "state") for arg in args[1:]):
        raise ValueError("retained state in other call argument")
    if name not in consumers:
        raise ValueError("callee not a proven consuming summary: " + name)
    return terminal_chain(args[0], consumers) + [name]


def wrapper(info, consumers):
    if info["result"] != "scanner.Cursor":
        return {"eligible_source_shape": False, "reason": "does not return original cursor type"}
    lines = [line.strip() for line in info["body"].splitlines() if line.strip()]
    exits = []
    for i, line in enumerate(lines):
        guard = line.startswith("return ")
        if not guard and i != len(lines) - 1:
            return {"eligible_source_shape": False, "reason": "non-guard statement before terminal transfer"}
        body = line[7:] if guard else line
        parts = top_level(body, [" when ", " unless "])
        if len(parts) > 2 or len(parts) == 2 and not condition_is_prior_field_read(parts[1]):
            return {"eligible_source_shape": False, "reason": "guard not a prior field read"}
        if guard and i != len(lines) - 1 and len(parts) != 2:
            return {"eligible_source_shape": False, "reason": "unexpected unconditional early exit"}
        try:
            chain = terminal_chain(parts[0], consumers)
        except ValueError as error:
            return {"eligible_source_shape": False, "reason": str(error), "terminal": parts[0]}
        exits.append({"terminal": parts[0], "guard": parts[1] if len(parts) == 2 else None, "consumer_chain": chain})
    return {"eligible_source_shape": True, "paths": exits, "qualification": "source shape only; callee ownership summaries, typed field lifetimes and effects remain required"}


def taken_source(info):
    body = info["body"]
    copies = list(re.finditer(r"(?m)^\s*var s = state\s*$", body))
    assert len(copies) == 1
    subsequent = body[copies[0].end():]
    for token in whole_words(subsequent, "state"):
        assert subsequent[token.end():].startswith("."), "later whole read"
    return {"copy_update_source_shape": True, "subsequent_field_reads": len(whole_words(subsequent, "state")), "qualification": "existing typed taken() must confirm after admission"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("parser", type=Path)
    ap.add_argument("scanner", type=Path)
    a = ap.parse_args()
    assert digest(a.parser) == "35760066ff3a3d6cfb29f20b16782ca69d169e2ec312f2112a8387f661af9cad"
    assert digest(a.scanner) == "fab47733a0945e05dc84c56c60c101be78666e47215a17830d6ae7792b2da2ca"
    parser, scanner = a.parser.read_text(), a.scanner.read_text()
    report = {"direct_copy_update_candidates": {}, "forwarder_candidates": {}, "actual_negative_controls": {}, "static_same_slot_sites": {}}
    consumers = set()
    for name, source in [("reject", parser), ("fail_token", parser), ("escaped_keyword", parser), ("scanner.scan", scanner)]:
        info = function(source, name.split(".")[-1]); report["direct_copy_update_candidates"][name] = taken_source(info); consumers.add(name)
    for name in ("expect", "expect_token", "expect_syntax"):
        result = wrapper(function(parser, name), consumers)
        assert result["eligible_source_shape"], (name, result)
        report["forwarder_candidates"][name] = result; consumers.add(name)
    for name in ("name_token", "reserved_expression_start", "arrow_statement_word"):
        result = wrapper(function(parser, name), consumers)
        assert not result["eligible_source_shape"], (name, result)
        if name == "name_token":
            terminal = function(parser, name)["body"].splitlines()[-1].strip()
            try:
                terminal_chain(terminal, consumers)
            except ValueError as error:
                assert str(error) == "retained state in other call argument"
                result["independent_terminal_rejection"] = str(error)
                result["terminal"] = terminal
            else:
                raise AssertionError("actual retained-state negative accepted")
        report["actual_negative_controls"][name] = result
    # Only direct same-slot rebindings in source; not a count of dynamic calls
    # or proof of ownership. Every candidate needs actual typed slot/liveness.
    for name in ("expect", "expect_token", "expect_syntax", "scanner.scan"):
        pattern = re.compile(r"\b([A-Za-z_]\w*)\s*=\s*" + re.escape(name) + r"\(\1(?:,|\))")
        report["static_same_slot_sites"][name] = [{"line": parser[:m.start()].count("\n")+1, "text": parser.splitlines()[parser[:m.start()].count("\n")].strip()} for m in pattern.finditer(parser)]
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
