#!/usr/bin/env python3
"""Reconstruct the exact historical donor trees in a disposable detached XTS clone."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent

def require(ok, message):
    if not ok:
        raise SystemExit(message)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout", type=Path)
    p.add_argument("--through", choices=("donor252", "gen2"), default="gen2")
    p.add_argument("--disposable-checkout", action="store_true", required=True)
    args = p.parse_args()
    root = args.checkout.resolve()
    manifest = json.loads((HERE / "reconstruction.json").read_bytes())
    require(manifest["schema"] == "xts-gen2-reconstruction-v1", "unknown reconstruction")
    def git(*argv, data=None):
        return subprocess.run(["git", "-C", str(root), *argv], input=data,
                              check=True, stdout=subprocess.PIPE).stdout
    def detached():
        return subprocess.run(["git", "-C", str(root), "symbolic-ref", "-q", "HEAD"],
                              stdout=subprocess.DEVNULL).returncode == 1
    def clean():
        return not git("status", "--porcelain", "--untracked-files=all")
    def head():
        return git("rev-parse", "HEAD").decode().strip()
    def tree():
        return git("rev-parse", "HEAD^{tree}").decode().strip()
    require(detached() and clean() and head() == manifest["base"]
            and tree() == manifest["base_tree"], "requires fresh clean detached exact XTS base")
    rows = manifest["commits"]
    count = 6 if args.through == "donor252" else 14
    require(len(rows) == 14, "wrong patch geometry")
    # Verify every intended patch and raw commit before applying anything.
    for row in rows:
        path = HERE / row["patch"]["path"]
        require(path.resolve().is_relative_to(HERE) and path.is_file()
                and not path.is_symlink(), "invalid patch path")
        require(hashlib.sha256(path.read_bytes()).hexdigest() == row["patch"]["sha256"],
                "patch digest mismatch: " + row["patch"]["path"])
        raw = row["commit_object"].encode()
        require(hashlib.sha1(f"commit {len(raw)}\0".encode() + raw).hexdigest() == row["commit"],
                "raw reconstructed commit digest mismatch")
        require(raw.startswith(f"tree {row['tree']}\nparent {row['parent']}\n".encode()),
                "raw commit tree or parent mismatch")
    for row in rows[:count]:
        require(detached() and clean() and head() == row["parent"], "source drift before patch")
        git("apply", "--index", str(HERE / row["patch"]["path"]))
        require(git("write-tree").decode().strip() == row["tree"], "reconstructed tree mismatch")
        actual = git("hash-object", "-t", "commit", "-w", "--stdin",
                     data=row["commit_object"].encode()).decode().strip()
        require(actual == row["commit"], "Git commit identity mismatch")
        # Detached HEAD only. Keep the index/worktree already at the checked tree.
        require(detached(), "HEAD unexpectedly attached")
        git("update-ref", "--no-deref", "HEAD", actual, row["parent"])
        require(detached() and clean() and head() == actual and tree() == row["tree"],
                "source drift after reconstruction")
    if args.through == "gen2":
        for f in manifest["final_files"]:
            data = (root / f["path"]).read_bytes()
            require(len(data) == f["bytes"] and hashlib.sha256(data).hexdigest() == f["sha256"]
                    and git("rev-parse", head() + ":" + f["path"]).decode().strip() == f["git_blob"],
                    "final changed file mismatch: " + f["path"])
    print(json.dumps({"head":head(), "tree":tree(), "through":args.through},sort_keys=True))

if __name__ == "__main__":
    main()
