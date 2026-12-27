#!/usr/bin/env python3
"""Source-bound eager count/emptiness sink research prototype.

Only the seven registered, typed, nonescaping resource-free roots may change.
Every projection and predicate is still evaluated in the original full order.
"""
import argparse
import hashlib
import re
from pathlib import Path

ROOTS = ["local_count", "conflict_method", "conflict_getter", "conflict_setter", "late_projection_count", "late_projection_empty", "late_predicate"]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def once(text, a, b):
    assert text.count(a) == 1, a
    return text.replace(a, b, 1)


def find(code, name):
    matches = list(re.finditer(r"(?m)^fn (xsh_\d+_" + name + r")\(", code))
    assert len(matches) == 1, name
    m = matches[0]
    end = re.search(r"(?m)^fn |^pub const NATIVE:", code[m.end():])
    assert end
    return m[1], code[m.start(): m.end() + end.start()].rstrip("\n")


def transform_root(fn):
    # Typed resource-free projection verified by original source. No escape
    # or other reads permitted: exactly one temporary, push and count sink.
    start = "let mut items = Vec::new();"
    push = "items.push(item);"
    sink = "V::list(items) }).borrow().count()"
    assert "return Ok(" in fn and len(re.findall(r"\bitems\b", fn)) == 3
    assert fn.count("let item = ") == 1 and fn.count(push) == 1 and fn.count(sink) == 1
    assert fn.index(start) < fn.index("let item = ") < fn.index(push) < fn.index(sink)
    # Original R.count is len() as i64. Modular accumulation preserves that
    # exact cast even for large counts; no new source-level arithmetic fault.
    changed = once(fn, start, "let mut count = 0_i64;")
    changed = once(changed, push, "drop(item); count = count.wrapping_add(1);")
    changed = once(changed, sink, "count })")
    for pattern in [r"rt\.poll(?:_while)?\(At\([^)]*\)\)", r"At\([^)]*\)", r"let item = [^;]+;"]:
        assert re.findall(pattern, fn) == re.findall(pattern, changed), pattern
    assert "break" not in changed and "continue" not in changed
    return changed


def stats(code):
    for name in ("repeat_local", "repeat_conflict"):
        root, _ = find(code, name)
        matches = list(re.finditer(r'(?m)^    Native \{[^\n]+name: "' + name + r'"[^\n]+run: \|rt, image, args\| ([^\n]+) \},$', code))
        assert len(matches) == 1
        entry, expr = matches[0][0], matches[0][1]
        assert root in expr
        measured = ('{ let enabled = std::env::var_os("LAB16_STATS").is_some(); '
                    'if enabled { eprintln!("LAB16_BEFORE\\n{}", xsh_allocator::mi_stats()); } '
                    f'let observed = {expr}; '
                    'if enabled { eprintln!("LAB16_AFTER\\n{}", xsh_allocator::mi_stats()); } observed }')
        code = once(code, entry, entry.replace(expr, measured))
    return code


def main():
    ap = argparse.ArgumentParser()
    for name in ("assemble", "parser", "fixture", "compiled", "baseline", "candidate"):
        ap.add_argument(name, type=Path)
    a = ap.parse_args()
    assert digest(a.assemble.read_bytes()) == "da02e2e9e70dd4e7e5b2233c67d93f10b701205ce1dd8f9d7c17598a66ff1644"
    assert digest(a.parser.read_bytes()) == "35760066ff3a3d6cfb29f20b16782ca69d169e2ec312f2112a8387f661af9cad"
    xld = "[symbol for part in parts for symbol in part.symbols if symbol.bind == abi.STB_LOCAL].len()"
    assert xld in a.assemble.read_text() and xld in a.fixture.read_text()
    for kind in (2, 3, 4):
        expr = f"![kind for kind in prior if kind != {kind}].is_empty()"
        assert expr in a.parser.read_text() and expr in a.fixture.read_text()
    code = a.compiled.read_text()
    changed = code
    for name in ROOTS:
        _, fn = find(changed, name)
        changed = once(changed, fn, transform_root(fn))
    # `retain_list` has an escaped/retained temporary and must fail shape check.
    _, retained = find(code, "retain_list")
    try:
        transform_root(retained)
    except AssertionError:
        pass
    else:
        raise AssertionError("retained list incorrectly admitted")
    assert find(changed, "retain_list")[1] == retained
    # Reject changes with additional uses or missing sink.
    _, one = find(code, "local_count")
    for bad in [one.replace("items.push(item);", "items.push(item); let _keep = items.len();"), one.replace(".borrow().count()", ".borrow().len()")]:
        assert bad != one
        try:
            transform_root(bad)
        except AssertionError:
            pass
        else:
            raise AssertionError("escaping/unknown sink admitted")
    assert not a.baseline.exists() and not a.candidate.exists()
    a.baseline.write_text(stats(code)); a.candidate.write_text(stats(changed))
    print("source-bound eager sinks", len(ROOTS), "negative analysis controls 3")
    print("baseline", digest(a.baseline.read_bytes()), "candidate", digest(a.candidate.read_bytes()))


if __name__ == "__main__":
    main()
