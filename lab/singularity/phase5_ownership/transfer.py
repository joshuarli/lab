#!/usr/bin/env python3
"""Fail-closed source-bound *research* transformation on actual native output.

This deliberately recognizes one verified List[Int] copy-update shape and two
liveness patterns, rather than replacing native-lex's IR or claiming a complete
analysis. No source rewrite, pointer tricks, or product integration.
"""
import argparse
import hashlib
import re
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def replace_once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after, 1)


def find_function(code, name):
    found = list(re.finditer(r"(?m)^fn (xsh_[0-9]+_" + name + r")\(", code))
    assert len(found) == 1, name
    start = found[0].start()
    end = re.search(r"(?m)^fn |^pub const NATIVE:", code[found[0].end():])
    assert end is not None
    return found[0].group(1), code[start:found[0].end() + end.start()].rstrip("\n")


def transform(code):
    # The controlling typed source is verified separately; no arbitrary new types.
    callee, sort = find_function(code, "sort_run")
    caller, shard = find_function(code, "shard_order")
    sig, rest = sort.split("\n", 1)
    assert sig.endswith("s0: R<'_>, s1: R<'_>) -> Result<V, Exit> {")
    assert len(re.findall(r"\bs1\b", rest)) == 1, "parameter read beyond copy"
    copy = re.match(r"let mut (s[0-9]+) = s1\.to_owned\(\);", rest)
    assert copy is not None
    out = copy[1]
    assert "rt.list_store(&mut " + out + "," in rest
    assert "defer" not in sort and "defer" not in shard
    owned = callee + "_owned"
    owned_sig = sig.replace(callee, owned).replace("s1: R<'_>", "s1: V")
    owned_body = replace_once(rest, copy[0], f"let mut {out} = s1;")
    # Preserve original public/borrowed dispatch and *all* unrelated callers.
    wrapper = sig + f"\n{owned}(rt, image, s0, s1.to_owned())\n}}\n\n"
    replacement = wrapper + owned_sig + "\n" + owned_body
    # Local dead-after-copy: no old slot reads anywhere after the clone.
    clones = list(re.finditer(r"let mut (s[0-9]+) = (s[0-9]+)\.clone\(\);", shard))
    assert len(clones) == 1
    clone = clones[0]; pending, head = clone.groups()
    assert not re.search(r"\b" + head + r"\b", shard[clone.end():]), "head read after clone"
    # Exactly two call edges in this real function. First has a definite
    # overwrite after success, the second has no subsequent read; '?' exits
    # the pure function before any reset on fault. List[Int] has no resource
    # destruction effect; all other operations and At/poll sites stay put.
    call = (r"let a1 = " + pending + r"\.borrow\(\); let prior = rt\.enter_call\([0-9]+, At\([0-9]+, [0-9]+, [0-9]+\)\); let result = "
            + callee + r"\(rt, image, a0, a1\); rt\.leave_call\(prior\); result \}\?; rt\.list_extend\(&mut s[0-9]+, &value\); \}")
    calls = list(re.finditer(call, shard))
    assert len(calls) == 2 and shard.count(callee + "(") == 2
    first, second = calls
    assert shard[first.end():].startswith(f"\n{pending} = V::empty_list();\n"), "no immediate reset"
    assert not re.search(r"\b" + pending + r"\b", shard[second.end():]), "pending read after tail"
    changed = shard
    for match in reversed(calls):
        changed = changed[:match.start()] + match[0].replace(pending + ".borrow()", pending).replace(callee + "(", owned + "(") + changed[match.end():]
    changed = replace_once(changed, clone[0], f"let mut {pending} = {head};")
    # Preserve exact source-bound enter/leave, native table, checks and polls.
    for pattern in [r"rt\.poll(?:_while)?\(At\([^)]*\)\)", r"rt\.enter_call\([^;]+", r"rt\.list_store\([^;]+"]:
        assert re.findall(pattern, sort + shard) == re.findall(pattern, replacement + changed)
    code = replace_once(code, sort, replacement)
    code = replace_once(code, shard, changed)
    return code, (callee, caller, pending, head)


def stats(code):
    # Same narrow observer on both arms. Native wrapper's return result is
    # preserved and census runs only in explicit measurement mode.
    root, fn = find_function(code, "ownership_repeat")
    matches = list(re.finditer(r"(?m)^    Native \{[^\n]+name: \"ownership_repeat\"[^\n]+run: \|rt, image, args\| ([^\n]+) \},$", code))
    assert len(matches) == 1
    entry = matches[0][0]; expr = matches[0][1]
    assert root in expr
    measured = ('{ let enabled = std::env::var_os("LAB15_STATS").is_some(); '
                'if enabled { eprintln!("LAB15_BEFORE\\n{}", xsh_allocator::mi_stats()); } '
                f'let observed = {expr}; '
                'if enabled { eprintln!("LAB15_AFTER\\n{}", xsh_allocator::mi_stats()); } observed }')
    return replace_once(code, entry, entry.replace(expr, measured))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("donor", type=Path)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("compiled", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    donor = args.donor.read_bytes()
    assert digest(donor) == "5b95ebab3bee07f0b7afc61318ae23d3582bfe5ee094676de43dc4c661413579"
    real = donor.decode()
    donor_slice = real[real.index("pure earlier("):real.index("pure lay_out(")].strip()
    assert donor_slice in args.fixture.read_text(), "fixture donor body differs"
    code = args.compiled.read_text()
    assert args.baseline != args.candidate and not args.baseline.exists() and not args.candidate.exists()
    changed, witness = transform(code)
    # Negative analysis controls, all must be refused; no native package can
    # limp through with a silently disabled optimization.
    for mutation in [
        lambda c: c.replace("let mut s3 = s1.to_owned();", "let mut s3 = s1.to_owned(); let _keep = s1;", 1),
        lambda c: c.replace("let mut s9 = s7.clone();", "let mut s9 = s7.clone(); let _keep = s7;", 1),
        lambda c: c.replace("\ns9 = V::empty_list();\n", "\nlet _keep = s9; s9 = V::empty_list();\n", 1),
    ]:
        bad = mutation(code)
        assert bad != code
        try:
            transform(bad)
        except AssertionError:
            pass
        else:
            raise AssertionError("unsafe mutation was admitted")
    args.baseline.write_text(stats(code))
    args.candidate.write_text(stats(changed))
    print("source-bound transfer", *witness, "negative_controls=3")
    print("baseline", digest(args.baseline.read_bytes()), "candidate", digest(args.candidate.read_bytes()))


if __name__ == "__main__":
    main()
