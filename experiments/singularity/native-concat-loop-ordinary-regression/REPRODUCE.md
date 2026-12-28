# Reproduction

Use the official archives and exact binaries in PINNED.json, never a current
unmatched release. For original concat, annotated concat, and scalar, copy the
frozen cohort to a fresh directory adjacent to the matching
xsh-release35e375a9-shared directory containing the archive and extracted
executables; preserve all original input manifests. The original run.py
requires no evidence directory and creates its own isolated HOME/TMPDIR.
Run `python3 run.py` once; the two original holds deliberately exit nonzero,
while the annotation-only amended concat is expected to pass. Preserve all
raw evidence on a mismatch. The original commands, env, limits and expected
fault checks are in the immutable controller and prereg, not edited to pass.

Loop: use the exact pinned4201 tools, clean environment with PATH=/usr/bin:/bin,
LC_ALL=C.UTF-8, XSH_PREPARED_CACHE=off, the frozen fixture cwd, AS1GiB, wall5s,
at most1MiB output per child. For values.xsh and fault.xsh, execute
xsht check --format json FILE, then xsh FILE; repeat with
XSH_INTERNAL_TEST_FORCE_FRAMES=1 on both. Stop on unexpected status, output
or first fault. The precise recorded commands/environments and original
stdout/stderr bytes (except the two local prefix aliases) are in receipts.json.
Expected values stdout exactly six loop checks passed followed by newline.
Expected fault is status3, empty stdout and source range 3:16–3:22. Checker
must status0 and report one file. This is a reproduction description, not a
recovered historical controller or new runtime execution.
