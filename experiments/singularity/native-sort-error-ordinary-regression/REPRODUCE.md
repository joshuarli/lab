# Replay ordinary references (not part of this archive run)

Preserve the archived files; use an isolated scratch directory outside
the checkout under the owner's approved test environment. The pinned
official XSH release 4201fdd5ccafb958839a81aa25558a671ed31d9c Linux x86_64
pair is required. Verify both executable SHA256 values in RESULTS.md;
no substitutes and no automatic download. The original run.py controllers
are stored exactly, including their bounds and expected manifests.

With existing locally authorized binaries, arrange the three original
fixture folders sort/, error/ and intrinsic/ (copy their files, retaining exact
names) beside the exact pinned directory:
```
scratch/
  xsh-release4201fdd5-shared/
    xsh
    xsht
  sort/
    run.py
    INPUTS.sha256
    EXPECTED.json
    ...
  error/
    run.py
    INPUTS.sha256
    EXPECTED.json
    ...
  intrinsic/
    run.py
    INPUTS.sha256
    EXPECTED.json
    ...
```

From the scratch parent, after verifying source/input manifests and
that no evidence/ directories exist, run the original controllers
individually, only if specifically authorized:
```sh
(cd sort && python3 run.py)
(cd error && python3 run.py)
(cd intrinsic && python3 run.py)
```
Each child has 1 GiB address-space cap, 1 MiB file-stream limit, 5-second
timeout, >=1.5GiB MemAvailable check, cache off and clean explicit env.
Both modes use exact PATH=/usr/bin:/bin, forced adds
XSH_INTERNAL_TEST_FORCE_FRAMES=1; ErrorTest and intrinsic add XSH_MODULE_PATH to its own
fixture path. For each source the checker precedes ordinary runtime; the
result is validated against frozen independently authored expected JSON.
Exact normalized receipt replay is not guaranteed for diagnostic timing,
so compare stable checker success, runtime status/values, diagnostic
primary spans, exact source lines, executable identity, and both routes.
No native compiler or owner work, no external code, no trust/authority
change. A rerun is not necessary to validate the completed evidence.

Metadata-only `python3 verify.py` from this archived packet validates the
frozen manifests, original hash bindings, normalized embedded raw receipt
hashes, checker/runtime route/status/content and both fault markers. It
does not execute run.py, import XSH, or use a network.
