# LAB-186 bounded source-token reuse

This is the narrow continuation of the existing LAB-118 common compiler; it is not a second compiler or a product optimization. Baseline anchor `3c6cdecb6aca12a5df4953a96a2e4d95ab67af91` has the same convergence XSH bytes as merge #171 `ff1c53bb6eeadddf250bb59a54a3158da38ea423`. The previous LAB186 implementation and raw baseline were not found in accessible authorized workspace or matching remote branches; no original work was reset. This reconstructs the registered factor against the exact common baseline, not the prior coordinator's unavailable raw receipts.

## Reproduce

Get the ordinary official Linux x86-64 Crabc XSH release for `4201fdd5ccafb958839a81aa25558a671ed31d9c`, and verify the two SHA-256s in `prepare.py` against its official checksums. These are the same pinned tool identities used by #171. No build is needed. The replay fixture generator uses only existing Lab tracked archives and must have access to Git object `3c6cdecb...`.

```
python3 prepare.py /path/to/lab /new/private/work /path/to/pinned/bin
cd /new/private/work
python3 run_compare.py  # all 1,567 prior programs, exact Program and runtime summaries
python3 run_selected.py # 77 real-case source cohorts, explicit 7 refusals, four mode result/fuel rows, both routes
python3 run_alloc.py    # 24 serial plain allocation measurements, compile-only and compile+cert execution
python3 run_views.py    # direct parser trees and private-view negative controls
python3 run_profile.py  # separate observation arm; only complete, non-dropped site reports count
```

Run serially, no overlap with a different heavy process, on authorized owned fixtures only. The replay enforces per-process 2 GiB address-space limit and 180 s duration. The prepare script verifies exact base and case bytes, patches only a fresh local candidate copy, and uses a separate test-only source copy exposing the private view to drive negative controls. Production `compile(source)` never accepts a foreign stream or a serialized token/authority. `parse_local_tokens` is an ordinary syntax helper, not an externally authenticated Program constructor. No cache/host/source state outside the new directory changes.

The exact completed raw receipts are stored in `receipts.tar.gz` (deterministically archived, paths relative to `evidence/`). The experiment's immutable fixture digest manifests, raw receipts, and plain run scripts are included. The raw baseline and candidate stdout gzip streams hold actual full emitted Programs for all prior cases and Program/physical-mode-result/fuel rows for the selected cases. The archived profile JSON and runtime-stat reports also include raw instrumented CPU/wall and thread-attributed peak balance; neither is a qualified wall latency, process RSS or retained-heap metric. A/A and B/B allocation observations are deterministic attribution rather than a quiet-host speed trial. The hold count and first two harness-check failures are preserved. Absolute private work paths in command and diagnostic logs are normalized to `$WORKDIR` or `$PINNED_BIN`; the actual stdout, Program/fuel gzip streams, runtime-stat/profile JSON, hashes, and all measured values are unchanged.
