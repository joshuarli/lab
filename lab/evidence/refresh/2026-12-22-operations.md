# Lab operations development split

Freeze before local sampling. This is a small mechanism screen on
development tasks. No access to the held-out split, production data or
actual build symlinks. Use the [pinned guest queue](../../README.md#manual-guest-queue)
with the same guided FX prompt, low effort, 12 calls per guest, separate
server and cache per queue, fixed order below. The reference functions
come from 32bfda0. The harness checks their source digests. Only the
contract, reference function, matched guide and selected guidance enter
the guest. Cases, expected values and controls stay outside it.

## Independent checks

- `write_json` ports lab.write_json as PATH JSON_TEXT. Compare exact UTF-8
  bytes including sorted keys, indentation, ASCII escaping, embedded
  newlines and trailing newline. Include a new nested path, an existing
  parent, a file to replace, a symlink to replace, a blocked parent and
  a directory destination.
- `publish` ports omlx_build.publish as ROOT DEST. Compare canonical
  absolute targets for new and replaced entries, including a symlink
  source, existing link and regular file. Require clean failure on
  missing source, directory destination and missing parent.
- Both filesystem judges compare status, stdout, presence of a diagnostic
  on error and the complete final tree including empty directories,
  hidden entries, regular file contents and raw link targets. Runtime
  errors map to XSH exit 3. A final tree cannot establish atomicity,
  uniqueness under contention or crash safety. Review code separately.
- `run_gate` ports the normal and deadline paths of gate.run_gate as
  LOG_DIR EXECUTABLE ARG... with a fixed one-second limit. Compare
  successful exit, two nonzero exits and a child that waits on its own
  worker. Check labels, status, separate logs, literal arguments, one
  start, preserved input, remaining files and a dead worker on timeout.
  Observe the worker in the private container with process.list.
  Require the timeout path to last 0.9 to under 6 seconds including
  XSH startup and cleanup. Exclude reporting, controller interruption
  and already-exited leaders with surviving children.

With the matched track exported, run the following before inference.

```sh
.work/venv-task/bin/python -m pytest -q lab/test_xsh_operations.py
```

The positive controls must pass all 16 cases. Negative controls change
one behavior each. Writing through a symlink must fail case 4, leaving
a temporary symlink must fail case 5, and cancelling only the process
leader must fail case 4. A 200 ms deadline must fail the timing check
even if all output and cleanup checks pass.

## Sampling order

Use fresh OUT paths. One sample per cell. Keep all attempts including
timeouts. Count accepted final proposals, observed correct edits and
completed-call usage. Record any missing usage separately. Do not infer
a speed advantage or choose a default from these trials.

```sh
python3 lab/autonomy.py "$OUT-1" --tasks write_json publish run_gate --aid none
python3 lab/autonomy.py "$OUT-2" --tasks write_json --aid both
python3 lab/autonomy.py "$OUT-3" --tasks write_json publish --aid path
python3 lab/autonomy.py "$OUT-4" --tasks write_json --aid mkdir
```

The JSON port is always first and crosses both hints. The publish port
is second and varies only path guidance. Both receive the same set of
API signatures from the matched probe. The deadline port has just the
agent guide and runs once to diagnose the process API. Only change one
factor on follow-up trials and label all follow-ups exploratory.
