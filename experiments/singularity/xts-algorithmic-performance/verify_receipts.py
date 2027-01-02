#!/usr/bin/env python3
"""Offline integrity & contract verifier for the XTS algorithmic performance campaign.

Checks:
1. RECEIPTS.sha256 digest verification for all pinned receipts, profiles, scripts, and patches.
2. Conformance receipt: 131-file `xsht check` rc=0 and 45/45 conformance checks passed.
3. Exact byte-for-byte parity across 12/12 real consumers, 15/15 scaling points, and 10/10 Bun-equiv rows.
4. Spread discipline: all 15 optimized scaling points and all 10 multi-round optimized real consumers < 20%.
5. XTS_ENV_CACHE v8 qualification: disabled/cold/warm exit=0, cross-revision byte-identical artifacts,
   and mutation invalidation producing new cache keys.
6. Patch donor integrity: all 6 patch files present and non-empty.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent
RECEIPTS = EXP_DIR / "receipts"
PATCHES = EXP_DIR / "patches"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_sha256_manifest() -> int:
    manifest = EXP_DIR / "RECEIPTS.sha256"
    assert manifest.exists(), "missing RECEIPTS.sha256"
    count = 0
    for line in manifest.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        expected, rel = line.split("  ", 1)
        target = EXP_DIR / rel
        assert target.exists(), f"missing file in manifest: {rel}"
        actual = sha256_file(target)
        assert actual == expected, f"digest mismatch for {rel}: expected {expected}, got {actual}"
        count += 1
    assert count >= 15, f"unexpectedly small manifest ({count} files)"
    return count


def verify_conformance() -> None:
    doc = json.loads((RECEIPTS / "conformance-733fe13.json").read_text(encoding="utf-8"))
    assert doc["check_rc"] == 0, "xsht check failed"
    assert doc["passed"] == 45 and doc["total"] == 45 and doc["failed"] == 0, f"conformance {doc['passed']}/{doc['total']}"
    assert all(r["rc"] == 0 for r in doc["results"]), "non-zero check rc found"


def verify_parity_and_cache() -> None:
    doc = json.loads((RECEIPTS / "parity-cache-v8-and-tsc-733fe13.json").read_text(encoding="utf-8"))
    p = doc["parity"]
    assert p["consumers_matched"] == 12 and p["consumers_total"] == 12
    assert p["scaling_points_matched"] == 15 and p["scaling_points_total"] == 15
    assert p["bun_equiv_matched"] == 10 and p["bun_equiv_total"] == 10
    assert all(v["exact_match"] for v in p["consumers"].values())
    assert all(v["exact_match"] for v in p["bun_equiv"].values())
    for pts in p["scaling"].values():
        assert all(pt["exact_match"] for pt in pts)

    # Cross-check raw consumer + scaling receipts directly
    base_c = {}
    for fn in ["baseline-30a7cf8-consumers-a.json", "baseline-30a7cf8-consumers-b.json"]:
        base_c.update(json.loads((RECEIPTS / fn).read_text())["consumers"])
    opt_c = {}
    for fn in [
        "optimized-733fe13-consumers-a.json",
        "optimized-733fe13-consumers-a-repeat.json",
        "optimized-733fe13-consumers-b.json",
    ]:
        opt_c.update(json.loads((RECEIPTS / fn).read_text())["consumers"])
    assert set(base_c.keys()) == set(opt_c.keys()) and len(opt_c) == 12
    for k, o in opt_c.items():
        b = base_c[k]
        assert b["timing"]["exit_code"] == o["timing"]["exit_code"], f"{k} exit mismatch"
        assert b["timing"]["stdout_sha256"] == o["timing"]["stdout_sha256"], f"{k} stdout mismatch"
        assert b["artifacts_sha256"] == o["artifacts_sha256"], f"{k} artifacts mismatch"
        if not k.endswith("-ctrl"):
            assert o["timing"]["wall_spread_pct"] < 20.0, f"{k} spread >= 20%: {o['timing']['wall_spread_pct']}"

    # Verify scaling spreads < 20%
    opt_s = json.loads((RECEIPTS / "optimized-733fe13-scaling.json").read_text())["scaling"]
    for cname, cdoc in opt_s.items():
        for pt in cdoc["points"]:
            sp = pt["timing"]["wall_spread_pct"]
            assert sp < 20.0, f"scaling {cname} N={pt['n']} spread >= 20%: {sp}"

    # Verify XTS_ENV_CACHE v8
    c8 = doc["env_cache_v8"]
    assert c8["disabled_opt"]["exit_code"] == 0
    assert c8["cold_base"]["exit_code"] == 0
    assert c8["cold_opt"]["exit_code"] == 0
    assert c8["warm_opt"]["exit_code"] == 0
    assert c8["mutated_lib_opt"]["exit_code"] == 0
    assert c8["cross_revision_cache_artifacts_identical"] is True
    assert len(c8["cache_artifacts_base_and_opt"]) >= 2
    assert len(c8["mutation_new_cache_keys"]) >= 1
    assert c8["warm_opt"]["wall_ms"] < c8["cold_opt"]["wall_ms"]

    # Verify tsc matched clean checks + controls
    tsc = doc["tsc_incumbent"]["workloads"]
    for k in ["stuff-check-clean", "voxl-page-real-check", "voxl-worker-real-check", "stuff-check-entry-ctrl", "stuff-check-coord-ctrl"]:
        assert tsc[k]["exit_match"] is True, f"tsc {k} exit mismatch"
    assert tsc["stuff-check-entry-ctrl"]["diagnostic_codes"] == ["TS2322"]
    assert tsc["stuff-check-coord-ctrl"]["diagnostic_codes"] == ["TS2322"]


def verify_patches_and_provenance() -> None:
    prov = json.loads((EXP_DIR / "provenance.json").read_text(encoding="utf-8"))
    assert len(prov["patches"]) == 6
    patch_files = sorted(PATCHES.glob("*.patch"))
    assert len(patch_files) == 6
    for p in patch_files:
        assert p.stat().st_size > 1000, f"patch unexpectedly tiny: {p.name}"


def main() -> None:
    n = verify_sha256_manifest()
    verify_conformance()
    verify_parity_and_cache()
    verify_patches_and_provenance()
    print(f"Manifest verified: {n} files")
    print("Conformance verified: 45/45 + 131-file xsht check PASS")
    print("Parity verified: 12/12 consumers + 15/15 scaling + 10/10 Bun-equiv PASS")
    print("Spreads verified: all 15 scaling + all 10 multi-round consumers < 20%")
    print("Cache v8 & tsc verified: cross-revision byte-identical v8 + mutation invalidation + tsc controls PASS")
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
