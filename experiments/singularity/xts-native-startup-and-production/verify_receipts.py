#!/usr/bin/env python3
"""Offline integrity & invariant verifier for xts-native-startup-and-production."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def main() -> None:
    # 1. Verify RECEIPTS.sha256
    manifest = ROOT / "RECEIPTS.sha256"
    assert manifest.exists(), "missing RECEIPTS.sha256"
    checked_files = 0
    for line in manifest.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        expected, rel = line.split("  ", 1)
        fp = ROOT / rel
        assert fp.exists(), f"missing file listed in RECEIPTS.sha256: {rel}"
        actual = sha256_file(fp)
        assert actual == expected, f"SHA-256 mismatch for {rel}: expected {expected}, got {actual}"
        checked_files += 1
    assert checked_files >= 25, f"expected >=25 hashed artifacts, got {checked_files}"
    print(f"[ok] RECEIPTS.sha256: {checked_files} files verified")

    # 2. Verify provenance & donor patch hash
    prov = load_json("provenance.json")
    patch_rel = "patches/0001-perf-native-lex-embed-verified-XSH-483-proof-for-nat.patch"
    assert sha256_file(ROOT / patch_rel) == prov["built_artifacts"]["xts_native_2a38f87_hybrid_proof_donor"]["donor_patch"]["sha256"]
    print("[ok] provenance.json & exported donor patch SHA-256 verified")

    # 3. Census (unresolved == 0 on all 6 projects + 2 controls) & 12/12 Parity
    census_count = 0
    for fn in ["receipts/census-2a38f87-batch-stuff.json", "receipts/census-2a38f87-batch-rest.json"]:
        c = load_json(fn)
        for name, entry in c.items():
            assert entry["parsed"]["unresolved"] == 0, f"non-zero unresolved on {name}: {entry}"
            census_count += 1
    assert census_count == 8, f"expected 8 census check entries, got {census_count}"

    parity_count = 0
    for fn, min_def, min_hyb in [
        ("receipts/parity-2a38f87-default-hybrid-batch-stuff.json", 269, 347),
        ("receipts/parity-2a38f87-default-hybrid-batch-rest.json", 354, 443),
    ]:
        p = load_json(fn)
        assert p["unique_dispatched_default"] >= min_def, f"low default dispatch in {fn}"
        assert p["unique_dispatched_hybrid"] >= min_hyb, f"low hybrid dispatch in {fn}"
        for wname, wres in p["workloads"].items():
            arms = wres["arms"]
            o, d, h = arms["ordinary"], arms["native_default"], arms["native_hybrid"]
            assert o["exit_code"] == d["exit_code"] == h["exit_code"], f"exit mismatch on {wname}"
            assert o["stdout_sha256"] == d["stdout_sha256"] == h["stdout_sha256"], f"stdout mismatch on {wname}"
            assert o["stderr_sha256"] == d["stderr_sha256"] == h["stderr_sha256"], f"stderr mismatch on {wname}"
            arts = wres.get("artifacts_sha256") or {}
            for aname, adigest in arts.items():
                assert isinstance(adigest, str) and len(adigest) == 64, f"invalid artifact digest for {wname}/{aname}"
            if wname == "tinyspy-check-clean":
                # xts@2a38f87 strict checker emits 4 real TS7009 diagnostics (exit 1, unresolved=0) across all 3 engines
                assert o["exit_code"] == 1
                assert json.loads(o["stdout_preview"]) == {"diagnostics": ["TS7009"] * 4, "unresolved": 0}
            else:
                assert wres["parity_default_ok"] is True, f"parity_default_ok=False on {wname}"
                assert wres["parity_hybrid_ok"] is True, f"parity_hybrid_ok=False on {wname}"
            parity_count += 1
    assert parity_count == 12, f"expected 12 parity workloads, got {parity_count}"
    print(f"[ok] Census ({census_count} check entries, all unresolved=0) & Parity ({parity_count}/12 byte-identical default+hybrid)")

    # 4. Direct in-process startup attribution invariants
    ha = load_json("receipts/attr/startup-attr-native_hybrid-help.json")
    phases = {ph["name"]: ph for ph in ha["phases"]}
    setup_ns = sum(
        phases[k]["wall_ns"]
        for k in ["image_map_fault_in", "restore_sources", "source_digests", "image_blake3", "prepared_image_load", "evaluator_setup", "install_prepared_image", "install_native"]
    )
    vfull = phases["verify_full_semantic"]
    assert vfull["wall_ns"] / setup_ns > 0.80, "verify_full_semantic should be >80% of baseline setup"
    assert vfull["alloc_bytes"] > 400_000_000, "verify_full_semantic should allocate >400MB"

    cols = {c["name"]: c for c in ha["decode_columns"]}
    tot_wire = sum(c["wire_bytes"] for c in ha["decode_columns"])
    tot_wall = sum(c["wall_ns"] for c in ha["decode_columns"])
    schema_cols = ["scheme_schema_expectations", "scheme_schema_children", "schema_identities", "scheme_schema_instances"]
    schema_wire_share = sum(cols[k]["wire_bytes"] for k in schema_cols) / tot_wire
    schema_wall_share = sum(cols[k]["wall_ns"] for k in schema_cols) / tot_wall
    assert schema_wire_share > 0.75 and schema_wall_share > 0.80

    attr_sum = load_json("receipts/attr/startup-attr-summary.json")["runs"]
    for w in ["mitt-check", "voxl-bundle-client", "stuff-check"]:
        assert attr_sum[w]["native_hybrid"]["exec_wall_ms"] < attr_sum[w]["xsh_warm_prep"]["exec_wall_ms"]
    print(
        f"[ok] Startup attribution: verify_full_semantic={vfull['wall_ns']/setup_ns*100:.1f}% setup, "
        f"scheme_schema_*={schema_wire_share*100:.1f}% wire / {schema_wall_share*100:.1f}% decode wall"
    )

    # 5. Embedded-proof safety controls
    sc = load_json("receipts/embedded-proof-safety-controls.json")
    assert sc["valid_probe"]["exit_code"] == 0 and sc["valid_probe"]["stdout"] == "42\n"
    for bad in ["tampered_proof_1bit", "tampered_image_1bit"]:
        assert sc[bad]["exit_code"] == 2
        assert sc[bad]["stdout"] == ""
        assert "its embedded proof does not verify" in sc[bad]["stderr"]
    print("[ok] Embedded-proof safety controls (valid + 1-bit tampered proof & image refused exit 2)")

    # 6. Quiet A/B matrix & incumbents
    ab_workloads = 0
    noisy_arms: list[str] = []
    for fn in ["receipts/ab-2a38f87-batch-a.json", "receipts/ab-2a38f87-batch-b-stuff.json", "receipts/ab-2a38f87-batch-b-tinyspy.json"]:
        ab = load_json(fn)
        for cmd, rec in ab["prepared_cache_warmup_receipts"].items():
            assert rec["r3"]["lookup"] == "hit" and rec["r3"]["proof"] == "trusted", f"warm-prep not trusted for {cmd}"
        for w, wd in ab["benchmarks"].items():
            ab_workloads += 1
            s = wd["summary"]
            assert s["native_hybrid_proof"]["wall_ms_median"] < s["interp_warm_prep"]["wall_ms_median"], f"proof slower than warm_prep on {w}"
            rss_drop = 1.0 - (s["native_hybrid_proof"]["max_rss_kib_median"] / s["native_hybrid"]["max_rss_kib_median"])
            assert rss_drop > 0.48, f"expected >48% RSS drop on {w}, got {rss_drop*100:.1f}%"
            if w == "help":
                assert s["native_hybrid_proof"]["wall_ms_median"] < 300.0
            # Verify output/exit consistency across all arms & samples
            exits = set()
            stdouts = set()
            stderrs = set()
            for arm, samples in wd["raw_samples"].items():
                if s[arm]["wall_spread_pct"] > 20.0:
                    noisy_arms.append(f"{w}:{arm}({s[arm]['wall_spread_pct']}%)")
                for row in samples:
                    exits.add(row["exit_code"])
                    stdouts.add(row["stdout_sha256"])
                    stderrs.add(row["stderr_sha256"])
            assert len(exits) == 1 and len(stdouts) == 1 and len(stderrs) == 1, f"A/B output drift on {w}"
    assert ab_workloads == 8, f"expected 8 A/B workloads, got {ab_workloads}"
    inc = load_json("receipts/incumbent-references.json")
    assert set(inc.keys()) == {"tsc_7_1_2_stuff_clean", "bun_1_2_14_voxl_client", "bun_1_2_14_stuff_catalog"}
    print(f"[ok] Quiet A/B ({ab_workloads}/8 workloads beat warm_prep, >48% RSS cut; flagged noisy>20%: {', '.join(noisy_arms)})")

    # 7. Coverage & blocker ladder cross-check
    cov = load_json("receipts/coverage/coverage-2a38f87-default-vs-hybrid.json")
    assert "NOT_native_cpu" in cov["basis_caveat"]
    for w in ["stuff-check-clean", "voxl-bundle-client", "stuff-dashboard-transpile"]:
        wd = cov["workloads"][w]
        assert wd["join_cross_check"]["discrepancy_pct_of_total"] == 0.0
        assert wd["official_native_lex_default"]["unmatched_sites"] == 0
        assert wd["hybrid_greedy_unlock_ladder_grouped"][4]["projected_hybrid_pct"] > 92.0
    print("[ok] Coverage & 5-construct ladder (0.000% join diff vs native-lex coverage, 0 unmatched sites)")

    # 8. Milestone C downstream oracles
    mc = load_json("receipts/milestone-c-downstream-oracles.json")
    assert mc["all_passed"] is True
    assert mc["suites"]["stuff_dashboard_transpile"]["all_syntax_ok"] is True
    assert mc["suites"]["stuff_dashboard_transpile"]["corrupt_control_rejected"] is True
    assert mc["suites"]["stuff_catalog_iife_bundle"]["behavior_match"] is True
    assert mc["suites"]["stuff_catalog_iife_bundle"]["corrupt_control_detected"] is True
    assert mc["suites"]["stuff_worker_transpile_esm"]["all_esm_syntax_ok"] is True
    assert mc["suites"]["stuff_worker_transpile_esm"]["corrupt_control_rejected"] is True
    assert mc["suites"]["voxl_web_and_sourcemap_oracle"]["all_voxl_syntax_ok"] is True
    assert mc["suites"]["voxl_web_and_sourcemap_oracle"]["sourcemap_oracle"]["valid_map_ok"] is True
    assert mc["suites"]["voxl_web_and_sourcemap_oracle"]["sourcemap_oracle"]["corrupt_map_rejected"] is True
    print("[ok] Milestone C downstream oracles (4/4 suites + 4/4 negative controls PASS)")

    # 9. Cache v8 qualification + cross-engine byte-identity
    cv8 = load_json("receipts/cache-v8-2a38f87-native-hybrid-proof.json")
    assert cv8["all_passed"] is True and cv8["expected_format"] == 8
    assert all(v["format"] == 8 for v in cv8["artifacts_after_cold"].values())
    xeng = load_json("receipts/cache-v8-2a38f87-cross-engine-parity.json")
    assert xeng["all_passed"] is True and xeng["expected_format"] == 8
    assert xeng["checks"]["cross_engine_v8_artifacts_byte_identical"] is True
    assert xeng["xsh_prepared_cache_separated_from_xts_env_cache"] is True
    print("[ok] XTS_ENV_CACHE v8 qualification (10/10 PASS + cross-engine byte-identical artifacts)")

    print("\nALL CHECKS PASSED")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        print(f"VERIFICATION FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1)
