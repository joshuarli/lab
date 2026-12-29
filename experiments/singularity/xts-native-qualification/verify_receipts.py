#!/usr/bin/env python3
"""Offline integrity & invariant verifier for Native XTS Qualification receipts."""

from __future__ import annotations

import hashlib
import json
import tarfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
REC = BASE / "receipts"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_receipt_hashes() -> None:
    manifest = REC / "RECEIPTS.sha256"
    assert manifest.exists(), "missing receipts/RECEIPTS.sha256"
    lines = [l.strip() for l in manifest.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(lines) >= 13, f"expected >= 13 manifest entries, got {len(lines)}"
    for line in lines:
        expected_hex, rel = line.split(None, 1)
        target = BASE / rel
        assert target.exists(), f"missing file listed in manifest: {rel}"
        actual = sha256_file(target)
        assert actual == expected_hex, f"SHA-256 mismatch for {rel}: {actual} != {expected_hex}"


def main() -> None:
    check_receipt_hashes()

    # 1. Provenance + patch integrity
    prov = json.loads((REC / "provenance.json").read_text(encoding="utf-8"))
    assert prov["repos"]["xts_main"] == "3b56d5c8b70bda657be2e2af2ca005edd715d965"
    assert prov["repos"]["xsh_master"] == "93c3c8301446b4137618ece5aa8d296d49145a2a"
    patch_path = BASE / prov["exported_patch"]["path"]
    assert sha256_file(patch_path) == prov["exported_patch"]["sha256"]

    # 2. Unresolved-ops census (6 real consumer projects)
    census = json.loads((REC / "unresolved-ops-census.json").read_text(encoding="utf-8"))
    expected_unresolved = {
        "stuff-worker-clean": 5,
        "mitt-clean": 0,
        "tinyspy-clean": 2,
        "voxl-page-clean": 0,
        "voxl-worker-clean": 0,
        "voxl-worklet-clean": 0,
    }
    for proj, cnt in expected_unresolved.items():
        row = census[proj]
        assert row["exit_code"] == 0, f"{proj} exit_code={row['exit_code']}"
        assert row["report"]["unresolved"] == cnt, f"{proj} unresolved={row['report']['unresolved']} != {cnt}"
        assert len(row["report"]["unresolved_ops"]) == cnt

    # 3. Cache v7 qualification (ordinary + native + cross-engine byte identity)
    c_ord = json.loads((REC / "cache-v7-ordinary-aeff83c0.json").read_text(encoding="utf-8"))
    c_nat = json.loads((REC / "cache-v7-native-unmodified.json").read_text(encoding="utf-8"))
    assert c_ord["all_passed"] is True and len(c_ord["checks"]) == 10
    assert c_nat["all_passed"] is True and len(c_nat["checks"]) == 10
    for stage in ("artifacts_after_cold", "artifacts_after_mut"):
        oa = {k: (v["format"], v["key"], v["kind"], v["bytes"], v["sha256"]) for k, v in c_ord[stage].items()}
        na = {k: (v["format"], v["key"], v["kind"], v["bytes"], v["sha256"]) for k, v in c_nat[stage].items()}
        assert oa == na, f"cross-engine Cache v7 artifact mismatch at {stage}"

    # 4. Native parity (8/8 workloads) + dispatch log (256 unique named functions)
    parity = json.loads((REC / "native-unmodified-parity.json").read_text(encoding="utf-8"))
    assert parity["all_parity_ok"] is True
    workloads = parity["workloads"]
    assert len(workloads) == 8, f"expected 8 parity workloads, got {len(workloads)}"
    for wid, row in workloads.items():
        assert row["parity_ok"] is True, f"parity failed for {wid}"
        assert row["dispatched_count"] >= 100, f"low dispatch count for {wid}: {row['dispatched_count']}"
    dispatch_lines = [
        l for l in (REC / "native-unmodified-dispatch.tsv").read_text(encoding="utf-8").splitlines() if l.strip()
    ]
    assert len(dispatch_lines) == 256, f"expected 256 dispatched functions, got {len(dispatch_lines)}"

    # 5. Alternating A/B benchmarks + verified proof=trusted warmup receipts
    ab_chk = json.loads((REC / "native-unmodified-ab-check.json").read_text(encoding="utf-8"))
    ab_emt = json.loads((REC / "native-unmodified-ab-emit.json").read_text(encoding="utf-8"))
    assert ab_chk["prepared_cache_warmup_receipts"]["check"]["run3"]["proof"] == "trusted"
    assert ab_emt["prepared_cache_warmup_receipts"]["transpile"]["run3"]["proof"] == "trusted"
    assert ab_emt["prepared_cache_warmup_receipts"]["bundle-library"]["run3"]["proof"] == "trusted"
    assert set(ab_chk["benchmarks"].keys()) == {"stuff-check-clean", "mitt-check-clean", "tinyspy-check-clean"}
    assert set(ab_emt["benchmarks"].keys()) == {"stuff-worker-transpile", "voxl-bundle-client"}
    assert ab_chk["references"]["tsc_7_1_2_stuff_clean"]["exit_codes"] == [0, 0, 0]
    assert ab_emt["references"]["bun_voxl_bundle_client"]["exit_codes"] == [0, 0, 0]

    # 6. Startup floor receipt
    floor = json.loads((REC / "native-unmodified-startup-floor.json").read_text(encoding="utf-8"))
    assert floor["native_help"]["median_ms"] > floor["interp_warm_prep_help"]["median_ms"]

    # 7. Coverage receipts + monotonic unlock ladder + profiles archive
    for name in ("stuff-check-clean", "tinyspy-check-clean", "stuff-worker-transpile", "voxl-bundle-client"):
        cov = json.loads((REC / f"coverage-{name}.json").read_text(encoding="utf-8"))
        assert cov["raw_functions"]["compiled"] == 566
        assert cov["raw_functions"]["total"] == 1768
        assert 0.0 < cov["exclusive_ns"]["weighted_dispatched_pct"] <= cov["exclusive_ns"]["weighted_compiled_pct"]

    ladder = json.loads((REC / "coverage-unlock-ladder.json").read_text(encoding="utf-8"))["steps"]
    assert len(ladder) == 8
    prev_fns = 0
    for step in ladder:
        assert step["admitted_fns"] >= prev_fns
        prev_fns = step["admitted_fns"]
    assert ladder[5]["weighted_coverage_pct"]["stuff-check-clean"] >= 90.0
    assert ladder[5]["weighted_coverage_pct"]["tinyspy-check-clean"] >= 90.0

    with tarfile.open(REC / "profiles.tar.gz", "r:gz") as tf:
        names = sorted(m.name for m in tf.getmembers())
        assert names == [
            "profile-stuff-check-clean.json",
            "profile-stuff-worker-transpile.json",
            "profile-tinyspy-check-clean.json",
            "profile-voxl-bundle-client.json",
        ]

    print("verify_receipts: ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
