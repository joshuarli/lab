#!/usr/bin/env python3
"""Audit the archived Phase IV receipts; not a replay or shipping qualification."""

import ast
import hashlib
import json
import math
import re
from pathlib import Path

LAB = Path(__file__).resolve().parents[3]
PHASE = LAB / "lab/singularity"
LEDGER = LAB / "docs/research/PHASE-4-NATIVE-CONVERGENCE.md"


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def number(cell):
    match = re.search(r"[0-9][0-9,]*(?:\.[0-9]+)?", cell)
    require(match is not None, f"expected numeric table cell: {cell}")
    return float(match[0].replace(",", ""))


def ratio(label, numerator, denominator, cell):
    actual = numerator / denominator
    displayed = re.search(r"[0-9][0-9,]*(?:\.[0-9]+)?", cell)[0]
    reported = number(cell)
    decimals = len(displayed.partition(".")[2])
    # Comparisons derive their tolerance from the precision displayed in the ledger.
    tolerance = max(0.02, 0.5 * 10 ** (-decimals))
    require(abs(actual - reported) <= tolerance,
            f"{label}: {actual:.4f}x != {reported}x")
    print(f"  OK arithmetic only: {label}: {actual:.2f}x")


def table(text, heading):
    section = text.split(heading, 1)[1]
    lines = section.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("|"))
    rows = []
    for line in lines[start:]:
        if not line.startswith("|"):
            break
        rows.append(re.split(r"(?<!\\)\|", line)[1:-1])
    return rows[2:]


def row(rows, contains):
    choices = [r for r in rows if contains in r[0]]
    require(len(choices) == 1, f"expected one row for {contains}")
    return choices[0]


def archived_workloads(ledger):
    measures = {}
    for name, heading, reference, target in [
        ("XTS", "### 3.1", "Bun", "native-xts"),
        ("XLD", "### 3.2", "GNU", "native-xld"),
    ]:
        rows = table(ledger, heading)
        baseline = row(rows, reference)
        cold = row(rows, "(cold,")
        warm = row(rows, "(warm disk")
        full = row(rows, "XSH_NATIVE_VERIFY_FULL")
        trust = row(rows, "embedded")
        for r in (cold, warm, full, trust):
            timing = number(r[2])
            ratio(f"{name} incumbent gap {r[0]}", timing, number(baseline[2]), r[5])
            ratio(f"{name} cold comparison {r[0]}", number(cold[2]), timing, r[3])
            ratio(f"{name} warm comparison {r[0]}", number(warm[2]), timing, r[4])
        print(f"  Recorded {target} startup comparison: {number(full[1]) / number(trust[1]):.2f}x")
        measures[name] = (number(cold[2]), number(warm[2]), number(trust[2]))
    economics = table(ledger, "### 5.2")
    for name, times in measures.items():
        build = row(economics, f"native-{name.lower()}")
        require(abs(number(build[1]) + number(build[2]) - number(build[3])) <= 0.02,
                f"{name} build components do not sum")
        for denominator, column in ((times[0], 6), (times[1], 7)):
            require(math.ceil(number(build[3]) * 1000 / (denominator - times[2])) == number(build[column]),
                    f"{name} break-even arithmetic")
        print(f"  OK {name} recorded break-even arithmetic")


def model_arithmetic(ledger):
    # These are deliberately synthetic layout tables, not real consumer profiles.
    layouts = table(ledger, "### Part 1")
    base = row(layouts, "L0")
    for r in layouts:
        ratio(f"toy {r[0]} retained memory", number(base[1]), number(r[1]), r[2])
        ratio(f"toy {r[0]} reloc pass", number(base[5]), number(r[5]), r[6])
    cursors = table(ledger, "### Part 2")
    base = row(cursors, "C0")
    for r in cursors:
        ratio(f"toy {r[0]} cursor", number(base[1]), number(r[1]), r[2])
    trees = table(ledger, "### Part 3")
    base = row(trees, "A0")
    for r in trees:
        ratio(f"toy {r[0]} AST memory", number(base[1]), number(r[1]), r[2])
        ratio(f"toy {r[0]} AST walk", number(base[5]), number(r[5]), r[6])


def receipt_json(ledger):
    inc = json.loads((PHASE / "phase4_inc/results.json").read_text())
    res = inc["results"]
    require(len(res) == 7, "wrong recorded scenario count")
    require(0 < inc["info"]["leaf_fns_sharded"] < inc["info"]["total_real_fns"],
            "expected partial shard corpus, not full compiler")
    require(res["2_unchanged_noop"]["rebuilt_crates"] == 0, "recorded no-op mismatch")
    edit = res["3_edit_one_function"]
    for opt in ("opt0", "opt2"):
        require(abs(edit[f"{opt}_rlib_ms"] + edit[f"{opt}_relink_ms"] -
                    edit[f"{opt}_total_ms"]) <= 0.2, "recorded edit times do not sum")
    require(edit["opt0_total_ms"] < 1000.0, "reported toy edit isn't subsecond")
    require(res["5_impl_only_early_cutoff"]["early_cutoff"] is True and
            res["5_impl_only_early_cutoff"]["mod1_recompiled"] is False,
            "recorded toy trait result mismatch")
    # Do not silently turn the historical failed ABI identity into a pass.
    require(res["6_interface_change"]["abi_changed"] is False,
            "preserved receipt changed: independently review new evidence")
    code = ast.parse((PHASE / "phase4_inc/bench_inc.py").read_text())
    fn = next(n for n in code.body if isinstance(n, ast.FunctionDef) and n.name == "abi_fingerprint")
    source = (PHASE / "phase4_inc/bench_inc.py").read_text()
    body = ast.get_source_segment(source, fn)
    require('sigs.append(s if s.startswith("pub trait ") else s.split("{")[0].strip())' in body
            and r'hashlib.sha256("\n".join(sigs).encode()).hexdigest()[:16]' in body,
            "fingerprint implementation changed: review scenario 6 again")
    trait = "pub trait Mod0Abi { fn entry(&self, x: i64) -> i64; }"
    changed = trait.replace("x: i64)", "x: i64, y: i64)")
    require(hashlib.sha256(trait.encode()).hexdigest()[:16] !=
            hashlib.sha256(changed.encode()).hexdigest()[:16],
            "expected changed fingerprint from full trait line")
    print("  HOLD: archived scenario 6 says abi_changed=false; actual checked-in fingerprint changes")
    rows = table(ledger, "### 5.3")
    times = {
        "1": res["1_clean_split"]["total_ms"],
        "2": res["2_unchanged_noop"]["total_ms"],
        "3a": edit["opt2_total_ms"],
        "3b": edit["opt0_total_ms"],
        "4": res["4_edit_one_module"]["total_ms"],
        "5": res["5_impl_only_early_cutoff"]["total_ms"],
        "6": res["6_interface_change"]["total_ms"],
    }
    for r in rows:
        label = r[0].strip()
        if label in times:
            require(abs(number(r[4]) - times.pop(label)) <= 0.02, f"receipt mismatch scenario {label}")
    require(not times, "missing measured microfixture scenarios")
    print("  OK microfixture table matches archived times, not a matched speedup")
    require(res["7_stale_artifact_refusal"]["refused"] is True and
            res["7_stale_artifact_refusal"]["exit_code"] == 3,
            "recorded toy digest refusal mismatch")
    fuzz = json.loads((PHASE / "phase4_fuzz/results.json").read_text())
    code = ast.parse((PHASE / "phase4_fuzz/run_optimuzz.py").read_text())
    cases = next(n.value for n in ast.walk(code)
                 if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "cases" for t in n.targets))
    names = [n[0] for n in ast.literal_eval(cases)]
    require(len(names) == len(set(names)) and [x["case"] for x in fuzz["cases"]] == names,
            "recorded case inventory differs from harness")
    passed = sum(x["passed"] is True for x in fuzz["cases"])
    require(passed == len(names) == fuzz["total_differential_cases"] and fuzz["mismatches"] == 0,
            "recorded mismatch or inconsistent case pass count")
    require(fuzz["sigterm_interruption"]["interpreter"]["returncode"] ==
            fuzz["sigterm_interruption"]["native"]["returncode"] == 3,
            "recorded signal exit-code mismatch")
    print(f"  OK recorded {passed}/{len(names)} case flags and separate process exit codes; no replay")


def main():
    patch = (PHASE / "patches-phase4/0001-phase4-unified-native-substrate.patch").read_text()
    unsafe = [line for line in patch.splitlines() if line.startswith("+")
              and not line.startswith("+++") and re.search(r"\bunsafe\b", line)]
    require(not unsafe, "unsafe token added to donor patch")
    print("  OK donor patch lexical unsafe scan (not a full safety proof; allocator model separate)")
    lean = (PHASE / "proofs/LayoutAndBorrowLegality.lean").read_text()
    lean = re.sub(r"/-.*?-/", "", lean, flags=re.S)
    lean = "\n".join(line.split("--", 1)[0] for line in lean.splitlines())
    require(not re.search(r"\b(sorry|admit|ofReduceBool)\b", lean), "banned Lean token")
    print("  OK Lean lexical scan only; no kernel or runtime proof replay")
    ledger = LEDGER.read_text()
    archived_workloads(ledger)
    model_arithmetic(ledger)
    receipt_json(ledger)
    print("ARCHIVED RECEIPTS CHECKED; PRODUCTION QUALIFICATION HELD.")


if __name__ == "__main__":
    main()
