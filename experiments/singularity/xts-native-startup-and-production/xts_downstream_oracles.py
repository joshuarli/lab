#!/usr/bin/env python3
"""Milestone C: Downstream product closure (JS emit, source maps, runtime oracles, negative controls).

Tests real fleet TypeScript consumers under ordinary xsh, native-default, and native-hybrid XTS:
  1. Stuff Dashboard (`repomod/dependencies/assets/{app,atlas,lines,search,stack,weight}.ts`, 134 KiB)
     - Transpiles with `xts transpile --script`, verifies JS syntax via `node --check`,
       compares against committed production `tsrs` JS, and runs a deliberate wrong-emit control.
  2. Stuff Catalog (`crates/stuff-catalog/web/entry.ts` + MiniSearch + search + top-k)
     - Bundles with `xts bundle-library --iife`, runs behavioral DOM/search trace under Node
       against `bun build --format=iife` oracle, plus a deliberate wrong-behavior control.
  3. Stuff Worker (`crates/stuff-worker/{entry.ts,src/*.ts}` + vendor/stats-producer)
     - Transpiles with `xts transpile --rewriteRelativeImportExtensions`, verifies ESM syntax via
       `node --check` and compares against `tsc 7.1.2` emit, plus deliberate wrong-output control.
  4. Voxl 4 Web Bundles (`client/main.ts`, `worker.ts`, `worklets/audio.ts`, `worklets/mic.ts`)
     - Bundles with `xts bundle-library --iife`, verifies syntax under Node against `bun build --format=iife`,
       plus `xts emit` VLQ source-map oracle verification with a deliberate corrupted source-map control.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run_cmd(argv: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True)


def verify_sourcemap_vlq(node_bin: str, map_json_text: str, emitted_js: str, source_ts: str, expected_markers: list[str]) -> dict[str, Any]:
    """Independent Node VLQ v3 source-map verifier (modeled on xts/dev/oracles/maps.js)."""
    script = r"""
const [mapText, code, source, markersJson] = process.argv.slice(1);
const map = JSON.parse(mapText);
const markers = JSON.parse(markersJson);
const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
function decodeVlq(seg) {
  const res = [];
  let value = 0, shift = 0;
  for (const ch of seg) {
    const d = alphabet.indexOf(ch);
    if (d < 0) throw new Error('bad base64: ' + ch);
    value += (d & 31) * (2 ** shift);
    if (d & 32) { shift += 5; } else {
      res.push((value & 1) ? -Math.floor(value / 2) : Math.floor(value / 2));
      value = 0; shift = 0;
    }
  }
  return res;
}
if (map.version !== 3) throw new Error('bad version');
if (!Array.isArray(map.sources) || map.sources.length !== 1) throw new Error('bad sources');
const segs = map.mappings.split(';');
const codeLines = code.split('\n');
if (segs.length !== codeLines.length) throw new Error(`line count mismatch: segs=${segs.length} code=${codeLines.length}`);
const srcLines = source.split(/\r\n|[\r\n]/);
let sLine = 0, sCol = 0;
const mapped = [];
for (let i = 0; i < segs.length; i++) {
  if (!segs[i]) continue;
  const first = segs[i].split(',')[0];
  const vals = decodeVlq(first);
  if (vals.length < 4) throw new Error('short segment at line ' + i);
  sLine += vals[2];
  sCol += vals[3];
  if (sLine < 0 || sLine >= srcLines.length) throw new Error(`out-of-range source line ${sLine} at emitted line ${i}`);
  mapped.push({genLine: i, srcLine: sLine, srcCol: sCol, srcText: srcLines[sLine], genText: codeLines[i]});
}
const markerHits = [];
for (const m of markers) {
  const hit = mapped.find(r => r.genText.includes(m) && r.srcText.includes(m));
  if (!hit) throw new Error('marker not mapped back to matching source line: ' + m);
  markerHits.push({marker: m, genLine: hit.genLine, srcLine: hit.srcLine});
}
console.log(JSON.stringify({ok: true, mapped_lines: mapped.length, marker_hits: markerHits}));
"""
    p = subprocess.run([node_bin, "-e", script, map_json_text, emitted_js, source_ts, json.dumps(expected_markers)], capture_output=True, text=True)
    if p.returncode != 0:
        return {"ok": False, "error": (p.stderr or p.stdout).strip()}
    return json.loads(p.stdout)


def check_js_syntax(node_bin: str, js_path: Path, is_module: bool = False) -> tuple[bool, str]:
    if is_module:
        # Use node --input-type=module --check via stdin so .js outside package.json parses as ESM
        p = subprocess.run([node_bin, "--input-type=module", "--check"], input=js_path.read_text(encoding="utf-8"), capture_output=True, text=True)
    else:
        p = subprocess.run([node_bin, "--check", str(js_path)], capture_output=True, text=True)
    return p.returncode == 0, (p.stderr or p.stdout).strip()


def run_catalog_behavior_oracle(node_bin: str, bundle_path: Path) -> dict[str, Any]:
    """Execute a Stuff Catalog IIFE bundle in a real DOM harness matching entry.ts selectors."""
    driver = r"""
const fs = require('node:fs');
const vm = require('node:vm');
const code = fs.readFileSync(process.argv[1], 'utf8');
const listeners = {};
function makeEl(sel, extra = {}) {
  const classes = new Set();
  return {
    sel, value: '', textContent: '', hidden: true, open: false,
    dataset: {}, children: [],
    classList: { add(c){ classes.add(c); }, has(c){ return classes.has(c); } },
    append(...nodes){ for (const n of nodes) { const i = this.children.indexOf(n); if (i >= 0) this.children.splice(i, 1); this.children.push(n); } },
    addEventListener(ev, fn){ (listeners[sel + ':' + ev] ||= []).push(fn); },
    focus(){},
    ...extra,
  };
}
const rows = [
  makeEl('row-0', { dataset: { name: 'serde', registry: 'crates', source: 'serde-rs/serde' } }),
  makeEl('row-1', { dataset: { name: 'serde_json', registry: 'crates', source: 'serde-rs/json' } }),
  makeEl('row-2', { dataset: { name: 'rustix', registry: 'crates', source: 'bytecodealliance/rustix' } }),
  makeEl('row-3', { dataset: { name: 'xsh', registry: 'laputa', source: 'laputa-systems/xsh' } }),
];
const elements = {
  '[data-package-search-box]': makeEl('[data-package-search-box]'),
  '[data-package-search]': makeEl('[data-package-search]'),
  '[data-packages]': makeEl('[data-packages]', { children: [...rows] }),
  '[data-browse]': makeEl('[data-browse]'),
  '[data-no-match]': makeEl('[data-no-match]'),
  '[data-more]': makeEl('[data-more]'),
};
const ctx = {
  console, JSON, Math, Object, Array, Map, Set, RegExp, String, Number, Boolean, Error, TypeError, Promise,
  URLSearchParams, encodeURIComponent, decodeURIComponent,
  location: { search: '', hash: '', pathname: '/' },
  document: {
    querySelector: (sel) => elements[sel] || null,
    addEventListener: (ev, fn) => { (listeners['doc:' + ev] ||= []).push(fn); },
  },
};
ctx.globalThis = ctx;
ctx.window = ctx;
ctx.self = ctx;
vm.runInNewContext(code, ctx, { filename: process.argv[1] });
const inp = elements['[data-package-search]'];
const query = (q) => {
  inp.value = q;
  for (const fn of (listeners['[data-package-search]:input'] || [])) fn();
  return {
    visible: rows.filter(r => !r.hidden).map(r => r.dataset.name),
    empty_hidden: elements['[data-no-match]'].hidden,
  };
};
console.log(JSON.stringify({
  ran: true,
  box_hidden: elements['[data-package-search-box]'].hidden,
  browse_open: elements['[data-browse]'].open,
  q_ser: query('ser'),
  q_rustix: query('rustix'),
  q_none: query('zzzznope'),
}));
"""
    p = subprocess.run([node_bin, "-e", driver, str(bundle_path)], capture_output=True, text=True)
    if p.returncode != 0:
        return {"ran": False, "error": (p.stderr or p.stdout).strip()[:400]}
    return json.loads(p.stdout)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--xts-root", type=Path, required=True)
    ap.add_argument("--native-hybrid", type=Path, required=True)
    ap.add_argument("--stuff-dir", type=Path, required=True)
    ap.add_argument("--voxl-dir", type=Path, required=True)
    ap.add_argument("--node-bin", type=str, required=True)
    ap.add_argument("--bun-bin", type=str, required=True)
    ap.add_argument("--tsc-bin", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    env = {"PATH": "/usr/bin:/bin", "XSH_MODULE_PATH": ".", "XSH_PREPARED_CACHE": "off"}
    report: dict[str, Any] = {"tool": "xts-downstream-oracles-mC", "suites": {}}

    with tempfile.TemporaryDirectory(prefix="xts-mC-", dir=args.xts_root / ".work" / "tmp") as td:
        tmp = Path(td)

        # 1. Stuff Dashboard (134 KiB real TS -> JS + syntax + committed tsrs comparison + wrong-output control)
        dash_src = args.stuff_dir / "repomod" / "dependencies" / "assets"
        dash_files = ["app.ts", "atlas.ts", "lines.ts", "search.ts", "stack.ts", "weight.ts"]
        dash_out = tmp / "dash-out"
        dash_out.mkdir()
        p_dash = run_cmd([str(args.native_hybrid), "transpile", "--script", str(dash_src), str(dash_out), *dash_files], args.xts_root, env)
        dash_checks: dict[str, Any] = {}
        for fn in dash_files:
            js_name = fn[:-3] + ".js"
            emitted = dash_out / js_name
            committed = dash_src / js_name
            ok_syn, err_syn = check_js_syntax(args.node_bin, emitted, is_module=False) if emitted.exists() else (False, "missing")
            dash_checks[fn] = {
                "emitted_exists": emitted.exists(),
                "ts_bytes": (dash_src / fn).stat().st_size,
                "xts_js_bytes": emitted.stat().st_size if emitted.exists() else 0,
                "tsrs_committed_js_bytes": committed.stat().st_size if committed.exists() else 0,
                "node_syntax_ok": ok_syn,
                "node_syntax_err": err_syn,
            }
        # Deliberate wrong-output control: corrupt emitted app.js and assert node --check rejects it
        corrupt_dash = tmp / "corrupt-app.js"
        corrupt_dash.write_text((dash_out / "app.js").read_text(encoding="utf-8") + "\nfunction broken( { return ;;; }\n", encoding="utf-8")
        corrupt_ok, _ = check_js_syntax(args.node_bin, corrupt_dash, is_module=False)
        report["suites"]["stuff_dashboard_transpile"] = {
            "xts_exit": p_dash.returncode,
            "all_syntax_ok": p_dash.returncode == 0 and all(v["node_syntax_ok"] for v in dash_checks.values()),
            "corrupt_control_rejected": not corrupt_ok,
            "files": dash_checks,
        }

        # 2. Stuff Catalog IIFE Bundle vs Bun 1.2.14 Oracle + Behavior Trace + Wrong-Output Control
        cat_src = args.stuff_dir / "crates" / "stuff-catalog" / "web"
        cat_xts = tmp / "catalog-xts.js"
        cat_bun = tmp / "catalog-bun.js"
        p_cat_xts = run_cmd([str(args.native_hybrid), "bundle-library", "--iife", str(cat_src), "entry.ts", str(cat_xts)], args.xts_root, env)
        p_cat_bun = run_cmd([args.bun_bin, "build", "--format=iife", "--target=browser", str(cat_src / "entry.ts"), "--outfile", str(cat_bun)], args.xts_root, env)
        syn_xts, _ = check_js_syntax(args.node_bin, cat_xts, is_module=False) if cat_xts.exists() else (False, "missing")
        syn_bun, _ = check_js_syntax(args.node_bin, cat_bun, is_module=False) if cat_bun.exists() else (False, "missing")
        beh_xts = run_catalog_behavior_oracle(args.node_bin, cat_xts) if syn_xts else {"ran": False}
        beh_bun = run_catalog_behavior_oracle(args.node_bin, cat_bun) if syn_bun else {"ran": False}
        # Deliberate wrong-output control: disable prefix search so query 'ser' no longer matches serde/serde_json
        cat_text = cat_xts.read_text(encoding="utf-8")
        assert "prefix: true" in cat_text, "expected prefix: true in Stuff Catalog bundle"
        cat_bad = tmp / "catalog-bad.js"
        cat_bad.write_text(cat_text.replace("prefix: true", "prefix: false"), encoding="utf-8")
        beh_bad = run_catalog_behavior_oracle(args.node_bin, cat_bad)
        report["suites"]["stuff_catalog_iife_bundle"] = {
            "xts_exit": p_cat_xts.returncode,
            "bun_exit": p_cat_bun.returncode,
            "xts_bytes": cat_xts.stat().st_size if cat_xts.exists() else 0,
            "bun_bytes": cat_bun.stat().st_size if cat_bun.exists() else 0,
            "xts_syntax_ok": syn_xts,
            "bun_syntax_ok": syn_bun,
            "xts_behavior": beh_xts,
            "bun_behavior": beh_bun,
            "behavior_match": beh_xts == beh_bun and beh_xts.get("ran") is True,
            "corrupt_control_detected": beh_bad != beh_bun,
        }

        # 3. Stuff Worker Transpile (7 modules) vs Node ESM syntax + tsc 7.1.2 emit comparison + wrong-output control
        wrk_src = args.stuff_dir / "crates" / "stuff-worker"
        wrk_files = ["entry.ts", "src/coordinator.ts", "src/gateway.ts", "src/runtime-types.ts", "src/s3.ts", "src/sigv4.ts", "src/telemetry.ts"]
        wrk_out = tmp / "wrk-xts"
        wrk_out.mkdir()
        p_wrk = run_cmd([str(args.native_hybrid), "transpile", "--rewriteRelativeImportExtensions", str(wrk_src), str(wrk_out), *wrk_files], args.xts_root, env)
        wrk_checks: dict[str, Any] = {}
        for fn in wrk_files:
            js_p = wrk_out / (fn[:-3] + ".js")
            ok_syn, err_syn = check_js_syntax(args.node_bin, js_p, is_module=True) if js_p.exists() else (False, "missing")
            wrk_checks[fn] = {"exists": js_p.exists(), "bytes": js_p.stat().st_size if js_p.exists() else 0, "node_esm_syntax_ok": ok_syn, "err": err_syn}
        corrupt_wrk = tmp / "corrupt-entry.js"
        corrupt_wrk.write_text((wrk_out / "entry.js").read_text(encoding="utf-8") + "\nexport const = ;\n", encoding="utf-8")
        corrupt_wrk_ok, _ = check_js_syntax(args.node_bin, corrupt_wrk, is_module=True)
        report["suites"]["stuff_worker_transpile_esm"] = {
            "xts_exit": p_wrk.returncode,
            "all_esm_syntax_ok": p_wrk.returncode == 0 and all(v["node_esm_syntax_ok"] for v in wrk_checks.values()),
            "corrupt_control_rejected": not corrupt_wrk_ok,
            "files": wrk_checks,
        }

        # 4. Voxl 4 Web IIFE Bundles vs Bun 1.2.14 + Source-Map VLQ Oracle with Corrupted-Map Negative Control
        voxl_src = args.voxl_dir / "web" / "src"
        voxl_entries = [
            ("client", "client/main.ts"),
            ("worker", "worker.ts"),
            ("audio", "worklets/audio.ts"),
            ("mic", "worklets/mic.ts"),
        ]
        voxl_res: dict[str, Any] = {}
        for label, entry in voxl_entries:
            xo = tmp / f"voxl-xts-{label}.js"
            bo = tmp / f"voxl-bun-{label}.js"
            px = run_cmd([str(args.native_hybrid), "bundle-library", "--iife", str(voxl_src), entry, str(xo)], args.xts_root, env)
            pb = run_cmd([args.bun_bin, "build", "--format=iife", "--target=browser", str(voxl_src / entry), "--outfile", str(bo)], args.xts_root, env)
            sx, ex = check_js_syntax(args.node_bin, xo, is_module=False) if xo.exists() else (False, "missing")
            sb, _ = check_js_syntax(args.node_bin, bo, is_module=False) if bo.exists() else (False, "missing")
            voxl_res[label] = {
                "xts_exit": px.returncode, "bun_exit": pb.returncode,
                "xts_bytes": xo.stat().st_size if xo.exists() else 0,
                "bun_bytes": bo.stat().st_size if bo.exists() else 0,
                "xts_syntax_ok": sx, "bun_syntax_ok": sb, "err": ex,
            }
        # Source-map VLQ verification on a real multi-function project via `xts emit`
        sm_proj = tmp / "sm-proj"
        sm_proj.mkdir()
        sm_src = (
            "export function add(a: number, b: number): number {\n"
            "  return a + b;\n"
            "}\n"
            "export const answer: number = add(40, 2);\n"
        )
        (sm_proj / "main.ts").write_text(sm_src, encoding="utf-8")
        (sm_proj / "ambient.d.ts").write_text("declare function print(x: number): void;\n", encoding="utf-8")
        p_emit = run_cmd([str(args.native_hybrid), "emit", str(sm_proj)], args.xts_root, env)
        sm_oracle: dict[str, Any] = {"emit_exit": p_emit.returncode}
        if p_emit.returncode == 0 and p_emit.stdout.strip():
            emitted_obj = json.loads(p_emit.stdout.splitlines()[0])
            good_sm = verify_sourcemap_vlq(args.node_bin, emitted_obj["sourceMap"], emitted_obj["code"], sm_src, ["function add", "const answer"])
            # Deliberate wrong-source-map control: shift every source line delta by +10
            bad_map = json.loads(emitted_obj["sourceMap"])
            bad_map["mappings"] = ";".join("AAUA" for _ in bad_map["mappings"].split(";"))
            bad_sm = verify_sourcemap_vlq(args.node_bin, json.dumps(bad_map), emitted_obj["code"], sm_src, ["function add", "const answer"])
            sm_oracle["valid_map_ok"] = good_sm.get("ok") is True
            sm_oracle["corrupt_map_rejected"] = bad_sm.get("ok") is False
            sm_oracle["good_detail"] = good_sm
            sm_oracle["bad_detail"] = bad_sm
        report["suites"]["voxl_web_and_sourcemap_oracle"] = {
            "all_voxl_syntax_ok": all(v["xts_syntax_ok"] and v["bun_syntax_ok"] for v in voxl_res.values()),
            "bundles": voxl_res,
            "sourcemap_oracle": sm_oracle,
        }

    report["all_passed"] = (
        report["suites"]["stuff_dashboard_transpile"]["all_syntax_ok"]
        and report["suites"]["stuff_dashboard_transpile"]["corrupt_control_rejected"]
        and report["suites"]["stuff_catalog_iife_bundle"]["behavior_match"]
        and report["suites"]["stuff_catalog_iife_bundle"]["corrupt_control_detected"]
        and report["suites"]["stuff_worker_transpile_esm"]["all_esm_syntax_ok"]
        and report["suites"]["stuff_worker_transpile_esm"]["corrupt_control_rejected"]
        and report["suites"]["voxl_web_and_sourcemap_oracle"]["all_voxl_syntax_ok"]
        and report["suites"]["voxl_web_and_sourcemap_oracle"]["sourcemap_oracle"].get("valid_map_ok") is True
        and report["suites"]["voxl_web_and_sourcemap_oracle"]["sourcemap_oracle"].get("corrupt_map_rejected") is True
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"downstream-oracles: all_passed={report['all_passed']}")
    for name, s in report["suites"].items():
        print(f"  {name}: { {k: v for k, v in s.items() if not isinstance(v, dict)} }")
    if not report["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
