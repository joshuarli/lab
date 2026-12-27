#!/usr/bin/env python3
"""Validate LAB181 ledger arithmetic; not a checker or runtime oracle."""
import argparse
import copy
import json
from pathlib import Path

FIELD = "checker_traffic_lab181"
SCOPES = (
    "checker_other_exclusive", "call_contract_other_exclusive",
    "instantiate_callable_exclusive", "resolve_evidence_other_exclusive",
    "resolve_callable_exclusive", "generalize_body_exclusive",
    "evidence_collect_exclusive", "evidence_publish_exclusive",
    "root_output_clone_exclusive", "owner_rebase_exclusive",
    "owner_merge_exclusive", "summary_clone_exclusive",
    "deferred_capture_exclusive", "scope_snapshot_exclusive",
    "scope_cow_exclusive", "hidden_remove_other_exclusive",
    "hidden_scope_cow_exclusive",
)
EVENTS = (
    "reused_calls", "fresh_calls", "quantified_resolved",
    "pending_evidence_inserts", "generalized_evidence_inserts",
    "resolved_evidence_inserts", "owner_rebase_borrowed",
    "owner_rebase_owned", "deferred_capture_cheap",
    "deferred_capture_mutable", "deferred_visible_rows",
    "deferred_mutable_rows", "snapshot_scope_count",
    "cow_shared_calls", "cow_shared_rows", "hidden_remove_present",
    "hidden_remove_absent", "hidden_cow_shared_calls",
    "hidden_cow_shared_rows",
)
def require(predicate, message):
    if not predicate:
        raise ValueError(message)

def integer(value):
    require(type(value) is int and 0 <= value < 2**53, "unsafe integer")
    return value

def unique_ordered(rows, key, expected):
    require(isinstance(rows, list), "expected rows")
    require(tuple(row[key] for row in rows) == expected, "missing/duplicate/reordered rows")
    return {row[key]: row for row in rows}

def validate(report, mode, expected_quantified=None):
    require(report["tracking_active"] is True, "allocation tracking inactive")
    parent = report["allocation_by_phase"]["check_solve_fact_build_exclusive"]
    for metric in ("alloc_count", "alloc_bytes"):
        integer(parent[metric])
    if mode == "off":
        require(FIELD not in report, "unexpected observer in off arm")
        return {}
    obj = report[FIELD]
    require(obj["valid"] is True, "invalid observer")
    require(integer(obj["attempts"]) > 0, "no observed checker attempts")
    buckets = unique_ordered(obj["buckets"], "scope", SCOPES)
    events = unique_ordered(obj["events"], "event", EVENTS)
    for metric in ("alloc_count", "alloc_bytes"):
        total = sum(integer(b[metric]) for b in buckets.values())
        observed = integer(obj["observed_"+metric])
        outside = integer(obj["outside_"+metric])
        stated = integer(obj["parent_"+metric])
        require(total == observed, "bucket sum != observed")
        require(observed + outside == stated == parent[metric], "parent conservation failure")
    count = {scope: integer(row["enters"]) for scope, row in buckets.items()}
    ev = {key: integer(row["value"]) for key, row in events.items()}
    require(count[SCOPES[0]] == 0, "residual should never be entered explicitly")
    require(ev["reused_calls"] + ev["fresh_calls"] == count[SCOPES[1]], "call route count mismatch")
    require(ev["deferred_capture_cheap"] + ev["deferred_capture_mutable"] == count[SCOPES[12]], "capture route count mismatch")
    require(ev["deferred_mutable_rows"] <= ev["deferred_visible_rows"], "invalid capture row counts")
    require(ev["cow_shared_calls"] <= count[SCOPES[14]], "invalid shared COW count")
    require(ev["hidden_remove_present"] + ev["hidden_remove_absent"] == count[SCOPES[15]], "hidden removal count mismatch")
    require(ev["hidden_cow_shared_calls"] <= count[SCOPES[16]], "invalid hidden shared COW count")
    require(ev["quantified_resolved"] <= count[SCOPES[4]], "invalid quantified resolution count")
    if expected_quantified is not None:
        require(ev["quantified_resolved"] == expected_quantified, "quantified witness mismatch")
    return {"attempts": obj["attempts"], "observed": [obj["observed_alloc_count"], obj["observed_alloc_bytes"]], "events": ev}

def self_test():
    r = {"tracking_active": True, "allocation_by_phase": {"check_solve_fact_build_exclusive": {"alloc_count": 12, "alloc_bytes": 120}}}
    validate(r, "off")
    r[FIELD] = {"valid": True, "attempts": 1,
        "observed_alloc_count": 10, "observed_alloc_bytes": 100,
        "outside_alloc_count": 2, "outside_alloc_bytes": 20,
        "parent_alloc_count": 12, "parent_alloc_bytes": 120,
        "buckets": [{"scope": s, "alloc_count": 10 if i == 0 else 0,
                     "alloc_bytes": 100 if i == 0 else 0, "enters": 0}
                    for i, s in enumerate(SCOPES)],
        "events": [{"event": e, "value": 0} for e in EVENTS]}
    validate(r, "on", 0)
    mutants = [
        lambda x: x[FIELD].update(valid=False),
        lambda x: x[FIELD].update(outside_alloc_count=1),
        lambda x: x[FIELD]["buckets"][0].update(alloc_bytes=101),
        lambda x: x[FIELD]["buckets"].append(copy.deepcopy(x[FIELD]["buckets"][0])),
        lambda x: x[FIELD]["events"][0].update(value=1),
        lambda x: x[FIELD]["events"].pop(),
        lambda x: x[FIELD].update(attempts=0),
        lambda x: x.update(tracking_active=False),
        lambda x: x[FIELD].update(observed_alloc_count=True),
        lambda x: x[FIELD].update(parent_alloc_count=2**53),
    ]
    for m in mutants:
        bad = copy.deepcopy(r)
        m(bad)
        try:
            validate(bad, "on", 0)
        except ValueError:
            continue
        raise RuntimeError("mutant unexpectedly passed")
    print("constructed-ledger validator: 2 positive, 10 negative; no runtime observations")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("report", nargs="?")
    ap.add_argument("--mode", choices=["off", "on"], default="on")
    ap.add_argument("--expected-quantified", type=int)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        require(args.report is not None, "report required")
        print(json.dumps(validate(json.loads(Path(args.report).read_text()), args.mode, args.expected_quantified), sort_keys=True))
