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

## Results on sentry

The seven samples followed [the frozen plan](https://github.com/joshuarli/qwen4/commit/9a19a72ed704149788bc32b0d4235daaca4b4f3f).
All seven delivered a program. Each case count is the number passed
by that final program. One sample per cell cannot establish a hint
effect. No tool output or hidden case was returned from the judge to FX.

| Queue | Ticket | Hints | Cases | Distinct observed edits | First observed pass | Calls | Output | Reasoning |
| --- | --- | --- | ---: | ---: | --- | ---: | ---: | ---: |
| 1 | write_json | None | 6/6 | 2 | 40.90 s | 5 | 831 | 433 |
| 1 | publish | None | 4/6 | 5 | None | 11 | 3,025 | 1,682 |
| 1 | run_gate | None | 3/4 | 1 | None | 3 | 1,089 | 744 |
| 2 | write_json | Both | 6/6 | 1 | 36.57 s | 4 | 794 | 343 |
| 3 | write_json | Path | 5/6 | 2 | None | 5 | 1,116 | 584 |
| 3 | publish | Path | 4/6 | 3 | None | 7 | 1,913 | 1,021 |
| 4 | write_json | Mkdir | 6/6 | 1 | 73.76 s | 6 | 1,208 | 669 |

Three of seven submissions passed. They represent one distinct port
out of three. Recorded totals were 9,976 output tokens and 5,476
reasoning tokens with no missing call usage. The four queue wall times
were 201.50, 58.53, 143.34 and 101.46 seconds including setup and
teardown. The third preflight observed 21% GPU use, and the host had
substantial other work throughout. These are diagnostic observations.

## Mechanisms and replays

- The [first JSON proposal](2026-12-22-proposals/write_json.patch)
  uses a typed Path argument. The first observed edit had an invented
  recursive argument to mkdir. The agent removed it after checking.
  Both correct proposals with the mkdir hint used the right call on
  the first observed edit. The path-only failure came from error handling.
- The path-only JSON submission ended a try block with
  `target.write_atomic(...)`. It reported success when the target was
  a directory. Appending only `?` made all six cases pass in an offline
  copy. Check reported no error. Lint flagged the redundant mkdir
  argument but missed the discarded inner failure. The paired
  SAVE_TRY control reproduces this difference on the frozen toolchain.
- Both publish submissions used the default rename behavior. Each
  failed to replace an existing file and a symlink. In each offline
  copy adding only `overwrite: true` to the rename passed all six.
  The corresponding control removes that argument and fails only those
  two cases. A spelling hint for paths cannot teach replacement semantics.
- The supervisor used run.capture with a timeout. It returned 124 and
  the worker was gone, but both partial logs had been replaced with empty
  files. The passing independent control redirects both streams to files
  when spawning the child, then waits with a deadline.

Keep these diagnostic edits out of model scores. No solution was applied
to a live checkout.

## Wider JSON replay

The first accepted JSON source has SHA-256
`962a992e8cd5d4ee343eb8a8e427e184212e92ebbd2685c18c5f766c20c88410`.
The test above now also applies its inert patch in a private directory,
checks the digest and replays it offline across four destination types.
All 80 additional in-contract cases passed, including signed 64-bit
limits, nested values, control characters and non-BMP Unicode.

Only 16/24 extra floating-point cases matched Python byte for byte.
XSH emitted `1e-7` and `0.00001` where Python wrote `1e-07` and `1e-05`.
All eight different documents decoded to the expected values. Floats
were outside the frozen prompt. Keep the Python writer for telemetry.
