#!/usr/bin/env python3
"""Reproduce previously verified B native-lex bin link without invoking Cargo/core.

Requires coordinator's exclusive build slot. Default is plan-only; exact B
library, original compiler argv, isolated source files and existing deps checked.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess


def digest(path):
    return hashlib.file_digest(path.open("rb"), "sha256").hexdigest()


def main():
    p = argparse.ArgumentParser()
    for name in ("original_log", "preserved_b_rlib", "rustc", "source_root", "outdir"):
        p.add_argument(name, type=Path)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    lines = [line for line in a.original_log.read_text().splitlines() if "Running `rustc --crate-name native_lex " in line]
    assert len(lines) == 1
    original = shlex.split(lines[0].split("`", 1)[1].rsplit("`", 1)[0])
    assert original[:4] == ["rustc", "--crate-name", "native_lex", "--edition=2024"]
    assert digest(a.preserved_b_rlib) == "0ae606653a718df23f8d1666346411fe65d12925d0a0ae3a987554952370dbd0"
    assert a.rustc.is_file() and (a.source_root / "experiments/native-lex/main.rs").is_file()
    assert a.outdir.is_absolute() and not a.outdir.exists()
    change = {"rustc": str(a.rustc), "--out-dir": str(a.outdir), "xsh_rlib": str(a.preserved_b_rlib)}
    argv = [str(a.rustc)]
    i = 1; replaced_lib = removed_meta = replaced_out = 0
    while i < len(original):
        option = original[i]
        if option == "--out-dir":
            argv.extend([option, str(a.outdir)]); i += 2; replaced_out += 1
        elif option == "--extern":
            external = original[i + 1]
            if external.startswith("xsh="):
                if external.endswith(".rlib"):
                    argv.extend([option, "xsh=" + str(a.preserved_b_rlib)]); replaced_lib += 1
                elif external.endswith(".rmeta"):
                    # Removed stale sidecar: exact rlib contains its own metadata.
                    removed_meta += 1
                else:
                    raise AssertionError(external)
            else:
                assert Path(external.split("=", 1)[1]).is_file(), external
                argv.extend([option, external])
            i += 2
        elif option == "-L":
            path = original[i + 1]
            if "=" in path and not Path(path.split("=", 1)[1]).is_dir():
                # The stale host-side *bin* output directory has no library;
                # redirect only that exact old path, not any dependency crate.
                assert path.endswith("/target/verification/build/xsh/34cc67a637f81326/out"), path
                change["missing_bin_search_path"] = path
                path = "dependency=" + str(a.outdir)
            argv.extend([option, path]); i += 2
        else:
            argv.append(option); i += 1
    assert replaced_lib == removed_meta == replaced_out == 1
    print(json.dumps({"argv_count": len(argv), "original_argv_sha256": hashlib.sha256(json.dumps(original).encode()).hexdigest(), "changes": change, "source_root": str(a.source_root)}, indent=2))
    if not a.execute:
        return
    a.outdir.mkdir()
    (a.outdir / "argv.json").write_text(json.dumps(argv, indent=2) + "\n")
    # No shell evaluation and no Cargo. Existing exact binary crate only.
    with (a.outdir / "rustc.stdout").open("wb") as out, (a.outdir / "rustc.stderr").open("wb") as err:
        subprocess.run(argv, cwd=a.source_root, stdout=out, stderr=err, timeout=300, check=True)
    assert digest(a.preserved_b_rlib) == "0ae606653a718df23f8d1666346411fe65d12925d0a0ae3a987554952370dbd0"
    binary = a.outdir / "native_lex"
    assert binary.is_file() and os.access(binary, os.X_OK)
    print("bin", digest(binary))


if __name__ == "__main__":
    main()
