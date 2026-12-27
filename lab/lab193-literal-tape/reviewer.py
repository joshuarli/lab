#!/usr/bin/env python3
"""Independent permissive upper bound; existing emitted Program data only."""
import hashlib
import json
import pathlib
import sys

EXPECTED = "853c9674cee60c70ec60b0834390cc797c796cac604bd1e196481e6f363ffcee"
raw = pathlib.Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest() == EXPECTED
PUSH = {"int": "Int", "bool": "Bool"}
UNARY = {"neg": ("Int", "Int"), "not": ("Bool", "Bool")}
BINARY = {op: "Int" for op in ("+", "-", "*", "/", "%")}
BINARY.update({op: "Bool" for op in ("<", "<=", ">", ">=")})
EQUAL = {"==", "!="}
all_rows = 0
upper = 0
windows = []
for receipt in json.loads(raw)["results"]:
    program = receipt.get("program", {})
    if not program.get("admitted"):
        continue
    functions = program["functions"]
    remaining = {len(functions) - 1}
    visited = set()
    while remaining:
        fn = remaining.pop()
        visited.add(fn)
        remaining.update(
            o["arg"] for o in functions[fn]["code"]
            if o["op"] == "call" and o["arg"] not in visited
        )
    for fn in sorted(visited):
        code = functions[fn]["code"]
        all_rows += len(code)
        union = set()
        for pc in range(len(code)):
            types = []
            nonliteral = False
            for end in range(pc, min(pc + 16, len(code))):
                op = code[end]["op"]
                if op in PUSH:
                    types.append(PUSH[op])
                elif op in UNARY:
                    if not types or types.pop() != UNARY[op][0]:
                        break
                    types.append(UNARY[op][1])
                    nonliteral = True
                elif op in BINARY or op in EQUAL:
                    if len(types) < 2:
                        break
                    rhs, lhs = types.pop(), types.pop()
                    if lhs != rhs or (op in BINARY and lhs != "Int"):
                        break
                    types.append(BINARY.get(op, "Bool"))
                    nonliteral = True
                else:
                    break
                # Ignore control-flow/admission/channel checks and overlap;
                # union every type-only candidate for a permissive bound.
                if nonliteral and end > pc and len(types) == 1:
                    union.update(range(pc, end + 1))
                    windows.append([receipt["id"], functions[fn]["name"], pc, end + 1])
        upper += len(union)
assert all_rows == 519
assert upper * 20 < all_rows
print(json.dumps({"upper_bound": upper, "reachable_PCs": all_rows, "windows": windows, "material_gate": False}, sort_keys=True))
