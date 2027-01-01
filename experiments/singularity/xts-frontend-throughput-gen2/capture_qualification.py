#!/usr/bin/env python3
"""Capture final Gen-2 qualification gates from a clean disposable exact clone.

This is intentionally separate from performance timing. It runs the unchanged
Buildlib profile and normal check/commonjs, then a one-entry temporary negative
scanner control restored in finally. Never use a developer's active checkout.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

from gen2_matrix import need, proc, digest, provenance, read_json, write_json

GIT="/usr/bin/git"
HASH="/usr/bin/sha256sum"
EXPECTED_CONFIG="2e27311842d95ad0ecd4a4e00bafade4f5b8f7dfd412845731df87cde71e58c5"
EXPECTED_BUILDLIB="65b2a8b1b42695d7bc80947ad930e3c74df08329f95f098834dce8cc55f624fe"
EXPECTED_SCANNER="480acd19bbbc6da2cdfe61d0ce731794ed9f9ba8bad194d7c16ed930d0d83ff9"
EXPECTED_MUTANT="644005564a2178888435207fd2e1654e1838d85d14e2097d7b687418c699739a"

def source_commands(checkout, xsh, xsht, entrypoint):
    return {
        "head":[GIT,"rev-parse","HEAD"],
        "tree":[GIT,"rev-parse","HEAD^{tree}"],
        "status":[GIT,"status","--porcelain","--untracked-files=all"],
        "ignored":[GIT,"ls-files","--others","--ignored","--exclude-standard"],
        "config":[GIT,"show","HEAD:buildlib.toml"],
        "scanner":[GIT,"show","HEAD:src/scanner/scanner.xsh"],
        "buildlib":[HASH,str(entrypoint)],
        "xsh":[HASH,str(xsh)],
        "xsht":[HASH,str(xsht)],
    }

def capture_source(checkout,xsh,xsht,entrypoint,env,output):
    result={}
    for k,argv in source_commands(checkout,xsh,xsht,entrypoint).items():
        result[k]=proc(argv,checkout,env,output/k,timeout=30)
        need(result[k]["exit"]==0 and not result[k]["timed_out"],f"source identity command {k} failed")
    return result

def mutate_scanner(original):
    lut=re.search(rb"const fast_class = \[\n(.*?)\n\]",original,flags=re.S)
    need(lut is not None,"scanner LUT missing")
    nums=list(re.finditer(rb"\d+",lut.group(1)))
    need(len(nums)==128 and nums[97].group()==b"2","scanner LUT witness changed")
    off=lut.start(1)+nums[97].start()
    return original[:off]+b"1"+original[off+1:]

def main():
    ap=argparse.ArgumentParser()
    for k in ("checkout","xsh","xsht","out"):
        ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--expected-head",required=True)
    ap.add_argument("--expected-tree",required=True)
    ap.add_argument("--disposable-checkout",action="store_true",required=True)
    a=ap.parse_args()
    for k in ("checkout","xsh","xsht","out"):
        setattr(a,k,getattr(a,k).resolve())
    need(a.disposable_checkout and (a.checkout/".git").exists(),"disposable exact checkout required")
    ident={"head":a.expected_head,"tree":a.expected_tree}
    need(provenance(a.checkout)==ident,"wrong or dirty qualification checkout")
    entry=a.xsh.parent/"buildlib/buildlib.xsh"
    need(digest(entry)["sha256"]==EXPECTED_BUILDLIB,"Buildlib entrypoint mismatch")
    a.out.mkdir(parents=True,exist_ok=False)
    tmp=a.checkout/".work/tmp"
    tmp.mkdir(parents=True,exist_ok=True)
    env={"PATH":f"{a.xsh.parent}:/usr/bin:/bin","XSH_MODULE_PATH":".","TMPDIR":str(tmp)}
    g={"identity":ident,"tested_checkout":str(a.checkout),"buildlib_entrypoint":str(entry),"environment":env}
    g["source_before"]=capture_source(a.checkout,a.xsh,a.xsht,entry,env,a.out/"source-before")
    config=a.checkout/"buildlib.toml"
    need(digest(config)["sha256"]==EXPECTED_CONFIG,"candidate profile changed")
    shutil.copyfile(config,a.out/"buildlib.toml")
    shutil.copyfile(entry,a.out/"buildlib.xsh")
    # Use unchanged profile internal timeouts and a 1000s whole-run bound.
    g["conformance"]=proc([a.xsh,entry,"check","conformance","--json"],a.checkout,env,a.out/"conformance-process",timeout=1000)
    shutil.copyfile(a.out/"conformance-process/stdout",a.out/"conformance.json")
    g["check"]=proc([a.xsht,"check","src","dev","tests","bench"],a.checkout,env,a.out/"check",timeout=120)
    g["commonjs"]=proc([a.xsh,"tests/commonjs.xsh"],a.checkout,env,a.out/"commonjs",timeout=120)
    scanner=a.checkout/"src/scanner/scanner.xsh"
    original=scanner.read_bytes()
    need(hashlib.sha256(original).hexdigest()==EXPECTED_SCANNER,"scanner witness preimage mismatch")
    mutant=mutate_scanner(original)
    need(hashlib.sha256(mutant).hexdigest()==EXPECTED_MUTANT,"scanner witness mutant mismatch")
    (a.out/"scanner-original.xsh").write_bytes(original)
    try:
        scanner.write_bytes(mutant)
        shutil.copyfile(scanner,a.out/"scanner-mutated.xsh")
        g["scanner_negative"]=proc([a.xsh,"tests/frontend_throughput.xsh"],a.checkout,env,a.out/"scanner_negative",timeout=120)
    finally:
        scanner.write_bytes(original)
    shutil.copyfile(scanner,a.out/"scanner-restored.xsh")
    g["scanner_restored"]=proc([a.xsh,"tests/frontend_throughput.xsh"],a.checkout,env,a.out/"scanner_restored",timeout=120)
    need(provenance(a.checkout)==ident,"source dirty/drifted after qualification")
    g["source_after"]=capture_source(a.checkout,a.xsh,a.xsht,entry,env,a.out/"source-after")
    try:
        conf=read_json(a.out/"conformance.json")
        ready=conf["ready"] is True and len(conf["results"])==48 and all(r["state"]=="passed" for r in conf["results"])
    except (ValueError,KeyError):
        ready=False
    failure=(a.out/"scanner_negative/stderr").read_text(errors="replace")+"\n"+(a.out/"scanner_negative/stdout").read_text(errors="replace")
    g["all_passed"]=ready and all(g[k]["exit"]==0 and not g[k]["timed_out"] for k in ("conformance","check","commonjs","scanner_restored")) and g["scanner_negative"]["exit"]==3 and not g["scanner_negative"]["timed_out"] and all(v in failure for v in ("line-separators: tape/bytewise token streams diverge","punct|0|1|a","word|0|1|a"))
    write_json(a.out/"gates.json",g)
    print("Qualification raw receipts complete:",g["all_passed"])
    return 0 if g["all_passed"] else 2

if __name__=="__main__":
    sys.exit(main())
