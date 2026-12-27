# Retained frontend memory: stage-separated observation

Add-only evidence report; no new research mechanism or source change.
This packet measures the unchanged host XSH frontend with its existing
official frontend-stats instrumentation on one explicit common compiler
driver entry and its imported module closure. It does not execute any
of the Lab workloads or a native benchmark.

Two deterministic gzip tar archives are encoded in ordered base64 parts
(ARCHIVES.json): 61 frozen files (45 exact source files, closure and
remote source identity manifests, preregistration and frozen controller);
25 raw files (eight actual process stdout/stderr/receipt sets and
aggregate summary). The official executable hashes and source identity
anchors are recorded; binaries not redistributed. Precisely eight JSON
receipt files contain private paths: normalized only command executable,
working directory, and HOME/TMPDIR path prefixes to neutral aliases;
original hashes and exact path substitution counts preserved. Actual
tool stdout/stderr, stages and aggregate summary byte-exact. No private
directory paths included. Captured host aggregate ticks, resource limits
and load metadata are diagnostic only; no process/user workload values.

Run python3 verify.py for offline archive validation, source identity,
receipt data and independently recomputed per-pair summary/AST table
delta comparison. No target runtime, compiler or original controller
execution; original controller archived only for provenance. See
RESULT.md for actual observations and explicit memory ownership/timing
limits, and AST-TABLE-DELTAS.json for exact reported table shifts.
