# Local engineering evaluations

## Active XSH evaluation

Choose one row for a development run. The [control](evidence/refresh/2026-12-22-transfer.md)
preserves earlier results. The [guidance candidate](evidence/refresh/2026-12-22-guidance.md)
adds advice about private comments, nested errors and path defaults.
The [binding candidate](evidence/refresh/2026-12-22-binding.md)
extends the checker to an error matched through a local `let`.

| Track | Clean XSH checkout for CODEMODE_ROOT | Linux pair and CODEMODE_MODULE_REVISION |
| --- | --- | --- |
| Control | `aadc9cab8a6330712048ff75741599877cec728c` | `61a68cd9f4e18931cd198e584bf93bf8f06a10f1` |
| Guidance | `5c0abaf4a9b504b2652282c23b03820ea9ee052f` | `b5a8b69a29b1f8e3aa75ed0c177e92cccfe6a808` |
| Binding | `0f3e2d89418541f4f89400f3fb8b79508b53693f` | `bcdf9b71c45a7617005ab7ddee4e40a87d749646` |
| Paired edits | `c0c57e85ab45ef6f301e60360e0037e45a520442` | `bcdf9b71c45a7617005ab7ddee4e40a87d749646` |
| Read-only imports | `7c99d4a59ca1ee77392682c5a91c2aa22f8c44df` | `bcdf9b71c45a7617005ab7ddee4e40a87d749646` |
| Package pair | `5cbc5dcfff4fc23d504f5dfc888b1a51a606d6c1` | `bcdf9b71c45a7617005ab7ddee4e40a87d749646` |

For the VM pair use the paired checkout and set
`CODEMODE_HARNESS_REVISION=c0c57e85ab45ef6f301e60360e0037e45a520442`.
Set `LAPUTA_ROOT` to the local Laputa repository when running
`watch_lines`. For `mold_lock` and `relock` select the imports checkout and set
`CODEMODE_HARNESS_REVISION=7c99d4a59ca1ee77392682c5a91c2aa22f8c44df`.
For [`rootfs`](evidence/refresh/2026-12-22-rootfs.md) set `LAPUTA_ROOT`
and select the package pair checkout and its exact harness revision.
Omit the harness variable to reproduce the earlier
tracks. The paired harness keeps the binding tools, guide and signatures.

Use the [arm64 build recipe](evidence/refresh/2026-12-22-guidance.md#reproduce)
for the selected pair. `xsh_port.py` and `autonomy.py` require Python 3.11+.
Before authoring they check the harness commit, local changes to the
harness and guides, the generated context digest, the two Linux
executables and a live API probe in the offline judge. The [original
comparison](evidence/refresh/2026-12-22-xsh.md) is historical.

### Stateless ports

`xsh_port.py` takes the clean checkout as `--xsh`.
It runs pure telemetry ports by default.
`--cli base` and `--cli guided` grade event parsing and process logging.
`--tree` grades a filesystem overlay against the entire resulting tree.
`--transfer base` and `--transfer guided` grade a failure parser and a fence fix.
For a static failure, repeat the same options with a new output directory
and `--repair-from PREVIOUS`. Matching passes are skipped. A mismatched track,
model, effort, prompt or fixture stops repair. Older results without
the harness commit remain evidence only.
`--maintenance` runs a reduced historical scoring bug. Only public text goes
to the local author. Compile and run submissions in the offline container.
The loopback adapter expects port 8000. Do not substitute the host FX commands
below or run submissions on the host.

For [guest replay](evidence/refresh/2026-12-22-guest.md) use the matched
track and supply a completed, bounded console capture on stdin. Choose
`inference_intervals`, `returncode`, `overlay`, `write_json`, `publish`,
`run_gate`, [`save_server_log` or `replace_once`](evidence/refresh/2026-12-22-log-files.md)
or a [Buildlib maintenance ticket](evidence/refresh/2026-12-22-buildlib.md).
This mode cannot call
the model. It writes the source digest and verdict to the task result.
Exit 0 means parity, 1 means a failed submission and 2 covers malformed
input or CLI usage. A missing result is a harness failure.

Each offline caller emits one JSON value per case on its own line.
The judge preserves types and Unicode within strings, ignores object key
order, and rejects duplicate keys, nonfinite numbers and extra records.
The interval CLI must end its single JSON result with one newline.

```sh
python3 lab/xsh_port.py "$OUT" --xsh "$CODEMODE_ROOT" --guest overlay < "$CONSOLE"
```

### Guide comparison

[`guide_screen.py`](guide_screen.py) runs every XSH guide in a directory on an
exposed Code Mode split. The stateless author is Glimmer INT4 with its assistant.
The [first comparison](evidence/refresh/2026-12-22-guides.md) names the XSH
revision, toolchain and rule. Point `CODEMODE_ROOT` at the XSH checkout,
`CODEMODE_XSH` at an `xsh` this host can run and `CODEMODE_TOOLCHAIN` at the
pinned Linux pair. Programs run only in the offline Code Mode container.

```sh
python3 lab/guide_screen.py "$OUT" --int4 "$ARCHIVE" --guides "$GUIDES" --split pre3
```

The guide order reverses on every other task. A memory-pressure stop keeps the
finished records. Finish the rest with `--tasks` in a new directory.

## Python references from Git history

Buildlib no longer ships Python. The judges still compare XSH with the
original Python behaviour by reading it from pinned commits:
`REVISION` in `xsh/buildlib_reference.py` and the `*_BASE` constants in
`xsh_history.py`. `BUILDLIB_VM` only locates a Buildlib clone with full
history, so any current checkout works and a shallow one does not. Those
commits are ancestors of Buildlib's `main`. Moving a pin changes the oracle.

## Manual guest queue

`autonomy.py` runs one disposable Linux guest for each FX ticket on arm64
macOS. The [fleet fixture](https://github.com/laputa-systems/xsh/tree/aadc9cab8a6330712048ff75741599877cec728c/bench/codemode/guest)
owns the VM. Follow its preparation instructions for the exact FX build,
Buildlib, kernel and local Docker images. Use one [matched pair](#active-xsh-evaluation).
Provide absolute paths and a private socket directory at `~/.s`.
This example selects the control.

```sh
export CODEMODE_ROOT="$XSH_CANDIDATE" CODEMODE_XSH="$NATIVE_XSH"
export CODEMODE_TOOLCHAIN="$ARM64_VERIFICATION_DIR"
export CODEMODE_MODULE_REVISION=61a68cd9f4e18931cd198e584bf93bf8f06a10f1
export BUILDLIB_VM="$BUILDLIB_ROOT/src/buildlib/xsh/vm.xsh"
export GUEST_KERNEL="$HOME/.local/share/ctrs/guest/Image"
export FX_GUEST_BIN="$FX_CANDIDATE/zig-out/bin/fx"
python3 lab/autonomy.py .work/tmp/check-guest --fixture
```

The fixture uses scripted replies only. For a live run stop the idle daily
server first. The Mac side of the serial bridge uses a dedicated loopback
port, `127.0.0.1:18124`. An occupied port or a daily server PID file stops
startup. The runner checks ownership and build before each inference call.
The guest still directs FX to its own port 8000. It cannot select the host
endpoint. See the [cancellation replay](evidence/refresh/2026-12-22-native.md#dedicated-listener).

For live runs the Mac checks memory before launching oMLX and about
once per second until the dedicated server exits. The private
`pressure.jsonl` records elapsed seconds `t`, the system pressure level
`pressure` and the host's cumulative page count `swapouts`. Level 1 is
normal. Any other level, four consecutive swapout increases, a counter
reset or an unreadable sample stops the run. Earlier ticket files stay
available for diagnosis. There is no `complete.json` or throughput
credit. These counters include other workloads. Leave enough room
before launching, even when pressure is normal.

[`lab/role_guest.py`](role_guest.py) runs the scout and mechanic tasks in the same
guest and grades them in an offline container. `--profiles` uses the profiles in
[`fx/agents`](../fx/agents). It was built for [Neutrino-2](evidence/refresh/2026-12-24-neutrino.md).

The weights for both routes were deleted on 2026-12-23. The
[roadmap](../docs/roadmap.md#local-inference-parked) lists their revisions.
A live run needs a free dedicated listener
port, the pinned oMLX build and the selected weights. The default matches
the [daily Glimmer oQ4e target](evidence/refresh/2026-12-22-glimmer.md)
under `~/.omlx/models`. This guest uses one lane and private caches.
For the earlier native speculative configuration, add `--dflash`.
Two native assistant loads reached pressure level 2 on the shared Mac.
Wait for headroom before trying that option. The plan records the context,
speculation setting and only the checkpoints in use. A one-entry model
inventory in a report means native oQ4e alone.

To use [official Glimmer INT4](evidence/refresh/2026-12-22-int4.md#server-protocol)
and its own assistant under `~/.omlx/r8-models`, omit `--dflash` and
add `--int4 PATH_TO_ARCHIVE` to a named queue. Supply the verified
Splash 1.9.1 arm64 macOS 26 tarball. The runner checks its digest before
extracting it into private per-run storage. This route defaults to one 32K lane
with INT8 KV. Its engine logs remain under the private output directory.
FX can request only the selected checkpoint.

For the [reasoning comparison](evidence/refresh/2026-12-22-effort.md),
add `--no-thinking` to `--int4`. The guest and its FX request stay at
low effort. The bridge replaces the template settings with
`enable_thinking=false` on every request, including summaries.
Confirm the engine effort and returned usage before interpreting a run.
The default and daily settings are unchanged.

For the [budget comparison](evidence/refresh/2026-12-22-budget.md),
add `--adaptive` to `--int4`. Each call may use 4,096 output tokens
instead of 2,048. After 12 calls the bridge allows up to 12 more, each
only if the submitted files changed within the last three calls.
The guest deadline, prompts and judges stay the same. The report
adds `config.budget`. It cannot be combined with `--no-thinking`.

For the [concurrency experiment](evidence/refresh/2026-12-22-lanes.md)
use `--lanes 2` or `--lanes 4` with `--fixture` or a live `--int4`
queue. Supply at least one distinct ticket per lane for a live run.
One server shares its model across the guests. Every ticket gets
its own VM, temporary storage, tools and serial socket. A lane picks
up the next ticket after grading. A harness failure cancels the
remaining guests. Confirm memory headroom before a live run.

By default the bridge allows 12 inference calls per ticket, including compaction.
After the initial tool request, FX can also send its pinned summary
instruction and one text transcript without tools. The bridge records
that form as `compaction` and uses the same model and output limit.
If FX sends a thirteenth valid request, the bridge closes without
forwarding it, tears down that guest and records `call_limit`.
Earlier snapshots remain available for
grading but earn no delivery credit. An invalid frame, request or
snapshot still stops the whole queue, including at the boundary.

Each manual queue also runs the fixture before starting a dedicated server.
The server has temporary settings and caches. Tickets share the warm model
in dispatch order. Select each ticket at most once. Use `--aid none`
(default), `path`, `mkdir` or `both` to control the two porting guide rows.
Use `--aid module` for a separate reminder about exports and documentation.
Use `--tools check` (default) for the original checking instruction.
`--tools discover` asks for on-demand `xsht api` lookups inside the same
guest. On guidance and binding, `--tools lint` asks for
`xsht lint --only lint.try-result-match solution.xsh`. The rule warns
about discarding a call's error inside `match try`. Notes alone exit 0.
These choices change the prompt. They grant no additional access.
The scripted preflight checks the API on every track. It verifies
the direct match note on guidance and the bound match note on binding. Shell observations
record `nested_result_note` only as true, false or null for unavailable
evidence. The [guidance receipt](evidence/refresh/2026-12-22-guidance.md)
describes what this measures.
The [discovery screen](evidence/refresh/2026-12-22-discovery.md)
defines how to interpret its shell observations.
See the [lab operation contracts](evidence/refresh/2026-12-22-operations.md)
for JSON, symlink and process supervision tasks.
The [binary log and text replacement ports](evidence/refresh/2026-12-22-log-files.md)
use synthetic files, byte-level comparisons and the original Python functions.
The [Buildlib ports and dependency feature](evidence/refresh/2026-12-22-fleet.md)
and the [manifest](evidence/refresh/2026-12-22-manifest.md) and
[diagnostic repairs](evidence/refresh/2026-12-22-diagnostics.md)
require Python 3.15 for their pinned Python references. The Buildlib checkout
must include the named historical Git objects. Other tickets keep the
Python 3.11 minimum.
The [telemetry ports](evidence/refresh/2026-12-22-telemetry.md)
use synthetic records and two handwritten controls. The Python lab
remains the reference for the results.
The [release and readiness set](evidence/refresh/2026-12-22-release.md)
adds three Buildlib ports, two historical repairs and a feature.
The [settle feature](evidence/refresh/2026-12-22-integration.md#editing-a-complete-module)
gives FX the entire graph module. The [settle_tests ticket](evidence/refresh/2026-12-22-fleet-tests.md)
asks for a new regression in the live graph test suite. It also supplies
the graph module so the guest can check its import. The `python_json`
repair uses the full renderer and an independent caller in the release
module. The `quoted` and `lock_numbers` repairs give the agent a full
caller for context and grade both direct and caller behavior.
The [watch_lines ticket](evidence/refresh/2026-12-22-watch.md) edits
the complete VM module and its test together. It requires paired edits,
the default aid and the default checking instruction. The
[lock tickets](evidence/refresh/2026-12-22-locks.md) use the same
limits with read-only Buildlib imports and callers. The Laputa
`rootfs` task edits two modules in separate packages. All 31
named tasks are for development. Run a small named subset.

```sh
python3 lab/autonomy.py .work/tmp/queue --tasks returncode overlay --aid both
```

The output directory must be new. Keep it private. Each ticket writes a
`result.json`. Accepted tickets also produce a `proposal.patch`. For
`settle`, `settle_tests`, `python_json`, `quoted` and `lock_numbers` this
edits the original Buildlib path against its frozen parent.
For `watch_lines` it edits only `src/buildlib/xsh/vm.xsh` and
`src/buildlib/xsh/vm_test.xsh`. For `mold_lock` it edits `tool_cache.xsh`
and `tool_cache_test.xsh` in the same directory. For `relock` it edits
`tool_lock.xsh` and `tool_lock_test.xsh`. For `rootfs` it edits Laputa's
`system/image.xsh` and `installer/rootfs_size.xsh`. The `solution.xsh` file for a paired
task stores the ordered JSON pair of UTF-8 texts, up to 32 KiB each.
Other tickets add one standalone file under `proposals/`.
The runner verifies the first user message against the task with
terminal newlines stripped by the guest shell. `prompt_sha256` covers
the task file and `fx_prompt_sha256` covers the message.
Review source before use. No patch
is applied to a checkout. For historical edits, check the entire affected
module and the original regressions before calling an edit reviewable.
See [six parent diffs and the replay command](evidence/refresh/2026-12-22-integration.md).
The [queue evidence](evidence/refresh/2026-12-22-autonomy.md)
explains coverage and the limits of edit observations. Each stdout line
is JSON. Exit 0 means the queue finished, including failed tickets. Exit
1 means a harness failure and 2 means bad arguments. Ctrl-C cancels active guests
and allows bounded offline judges to finish cleanup. Treat any run missing
`complete.json` as incomplete and rerun
in a new directory. Never use partial results to claim throughput.

### Review a completed queue

```sh
CODEMODE_XSH="$NATIVE_XSH" python3 lab/autonomy.py .work/tmp/queue --report
```

Use this only on your own saved ticket queues. The [XSH reader](xsh/queue_report.xsh)
needs the trusted native interpreter alone. It reads records, hashes delivered
files and never executes a submission. It starts no guest or inference process.
Use [guest replay](#active-xsh-evaluation) to grade again.

On success stdout contains one JSON object. `config` identifies the recorded
pins and guidance. `summary.verified_per_hour` counts accepted final submissions
over the whole elapsed queue, including setup, model start, failures and teardown.
It describes this run only. Check host load separately before comparing rates.
`tasks` follows plan order. Each entry includes edit and call counts, first
observed pass, first correct time in seconds, acceptance and token totals.
Missing usage makes the totals lower bounds. A correct intermediate edit earns
no delivery credit. An unobserved first edit is unknown.

Queues with `config.lanes` include a `timing` object. When the plan includes
sampling, `config.enable_thinking` reports the setting sent by the bridge.
It does not prove how the backend handled it. The timing object gives recorded
output tokens per wall second and per second with at least one active
agent. The per-ticket rows in `timing.agents` show lane, start time
relative to queue launch, effective output rate and seconds to first
nonempty output for calls with observations. These are end-to-end
measurements. A guest can be active while waiting for tools or a model.
The reader checks that each lane is sequential and fits the queue
clock. Older serial queues retain the original report shape.

`source` and `patch` are relative to the queue and appear as paths only for
accepted results with matching digests. Older results without a patch digest
show `patch: null`. These checks detect inconsistent records. They cannot
authenticate a queue supplied by another party. Exit 1 with diagnostics on
stderr means the report could not be verified. Preserve the original records
and inspect the named discrepancy. A fixture alone has no ticket report.

## Serving and manual FX lanes

These host commands have workspace access. Use them only for trusted
interactive work. Keep evaluations in the [guest queue](#manual-guest-queue).

Runs Muse Glimmer 1.5 oQ4e on a pinned oMLX build and drives it with independent FX processes. Historical M1 Max/Pi results and the original recommendation are in [REPORT.md](REPORT.md); exact revisions are in [config/pins.json](config/pins.json). The current host is an Apple M5 Max (40-core GPU, 48 GB unified memory, macOS 27.3) and rebaselines separately from the historical M1 Max numbers.

Run every command below from the repository root. Nothing here changes global oMLX or FX settings.

**Power first.** Use a charger that can hold the battery level during inference. The original sweep's 30 W adapter could not.

**Profiles.** `--profile` selects every serving and lane setting that experiments vary: reasoning effort, scout thinking, context, DFlash and scheduler policy. They are defined in `PROFILES` in `lab.py`; `benchmark` records the full profile and `config/pins.json` with each result. `lab start` rewrites the isolated oMLX settings under `lab/omlx-state` from the profile, so change settings there, not in the oMLX admin page. `pool`, `lane` and `probe` use the profile the running server was started with.

| Profile | Differs from `baseline` |
| --- | --- |
| `baseline` | Thinking on, no explicit effort sent, DFlash2 off |
| `low` | sends `reasoning_effort: "low"` for scout/mechanic; worker stays high |
| `low-scout-nothink` | `low`, scouts request thinking off. Verify actual usage before drawing conclusions |
| `low-dflash` | `low` with the pinned Glimmer assistant. Check available memory first |
| `low-chunked-prefill` | `low`, chunked prefill |
| `low-decode-priority` | `low`, scheduler gives decode priority over prefill |

**Pinned stack.** Lanes run the FX release named in `config/pins.json` from `~/.local/share/qwen4/fx/releases/`, never a mutable `fx` on `PATH`. `start` refuses to run when that FX binary or the installed oMLX build in `~/.omlx/current` does not match the pins. The isolated lab server uses the host-built oMLX binary and the host model checkpoints in `~/.omlx/models`, with its own settings/cache state under `lab/omlx-state` on `127.0.0.1:18123`.

## Everyday use

```sh
lab/bin/lab start --profile low --wait 600     # one server on 127.0.0.1:18123
lab/bin/lab status
lab/bin/lab stop
```

One scout or one mechanic, run from the directory it should work on. A mechanic edits that directory in place, so use a clean or disposable checkout.

```sh
cd /path/to/checkout
~/repos/lab/lab/bin/fx-scout "Where is X configured? Cite files and lines."
~/repos/lab/lab/bin/fx-mechanic "Reject empty names in Y, add a test, run it."
```

A pool at the recommended concurrency of two. The job file has one `role<TAB>directory<TAB>prompt` line per job. Give each mechanic its own directory.

```sh
printf 'scout\t%s\t%s\n' /path/to/a "Trace the --foo option." >  jobs.tsv
printf 'mechanic\t%s\t%s\n' /path/to/b "Fix the off-by-one in bar()." >> jobs.tsv
lab/bin/lab pool jobs.tsv --concurrency 2
```

The pool does not verify answers. Check them yourself. Ctrl-C stops the running agents and leaves the server up.

## Setup and task venv

`./setup.sh` builds or reuses the pinned oMLX integration build, downloads both pinned checkpoints into `~/.omlx/models`, writes `~/.omlx/model_settings.json`, and builds/installs the pinned FX fork release. It needs Xcode with the Metal toolchain, `python3.11`, `rustc`/`cargo`, `uv`, `jaq`, `git`, and `zig` unless the FX release is already installed. The task venv used by `lab.py`, `coding.py` and the unit tests needs pytest:

```sh
uv venv --relocatable --python 3.15 .work/venv-task
uv pip install --python .work/venv-task/bin/python pytest==9.2.0 coverage==7.17.3
lab/bin/lab setup
python3 lab/coding.py prepare
```

If the checkout moves, run `lab/bin/lab prepare-tasks` to refresh the interpreter path in the generated manifest. Rebuild older virtual environments with `--relocatable` before retiring the old checkout path.

`lab setup` registers the task repository's pytest plugin in `.work/venv-task`. The frozen worker coverage test also needs the task repository's `coverage` pin. Check the output of `prepare` for four clean base suites and hidden tests that fail on each base and pass on its reference. The command can exit successfully even when a base suite fails.

`lab start` uses the isolated server state under `lab/omlx-state`. The daily `bin/fx` launcher uses `bin/serve` and `~/.omlx`.

## Historical controls

The host FX evaluation commands are disabled. Use `coding.py summary`,
`shck_coding.py summary` and `lab analyze` for saved evidence. The everyday
`lane` and `pool` commands have host access and must stay out of evaluations.
Use [XSH qualification](../docs/roadmap.md#xsh-qualification) for active work.

```sh
lab/bin/lab longctx --concurrency 1
lab/bin/lab longctx --concurrency 2
lab/bin/lab analyze
lab/bin/lab stop
```

`analyze` reports historical run IDs separately in `lab/analysis/`.

## Fast checks

`lab/bin/lab speed --profile PROFILE` measures serving speed alone in about six minutes. It covers prefill, cached follow-up and decode at one and two lanes, from an empty cache.

Other GPU work, such as a game, cuts decode speed by half or more. Run measurements on an otherwise idle machine.

## Refresh gates (`lab/gate.py`)

`lab/gate.py` selects and runs bounded Edit, Change, Scenario and Full gates against the shipped stack (`fx/settings.json`, `127.0.0.1:8000`) using only the Python standard library and existing probes (`serve_probe.py`, `c2_probe.py`, `coding.py`).

```sh
python3 lab/gate.py list
python3 lab/gate.py plan edit serve-2k
python3 lab/gate.py run edit
python3 lab/gate.py run serve-2k c2-8k --label RF-01
```

- **Ownership and side effects:** `list` and `plan` have no side effects. `run` writes per-gate stdout/stderr logs under `.work/tmp/gate/<UTC>/` and prints JSONL (`preflight`, one row per gate, `summary`) to stdout. Change/Scenario/Full gates require an already-running server serving the target model; `gate.py` never starts or stops oMLX.
- **Safety and cleanup:** empty or unknown selectors exit `2` before running anything. The `full` tier cannot be selected as a group or alias; each Full gate requires `--authorize-full NAME`. Each gate runs in its own process group under its time ceiling; nonzero exit (`fail`), timeout (`timeout`), leftover child processes (`leaked`), or an unreachable/mismatched server (`blocked`) all count as nonpass and exit `1`.
- **Ceilings vs. measured costs:** historical M1 Max costs are recorded in prior receipts; measure again on the M5 Max host before treating timings as current.

| Gate | Tier | Proposed ceiling | What it runs |
| --- | --- | --- | --- |
| `shell-syntax` | `edit` | 60 s | `sh -n` on `setup.sh` and `bin/*` |
| `lab-unit` | `edit` | 60 s | `test_gate.py`, `test_omlx_build.py`, `test_runner.py`, `test_telemetry.py` |
| `grading-unit` | `edit` | 60 s | `test_grading.py` (needs the task venv and task fixture) |
| `serve-2k` | `change` | 180 s | `serve_probe.py --lanes 1 --tokens 2000 --decode-tokens 128` |
| `c2-8k` | `change` | 180 s | `c2_probe.py --tokens 8000 --sample-interval 1` |
| `scheduler-8k` | `change` | 180 s | `serve_probe.py --scheduler` |
| `c2-64k-mixed` | `scenario` | 1200 s | `c2_probe.py --tokens 64000 --concurrent-short --sample-interval 1` |
| `coding-all` | `full` | 14400 s | Historical only. Execution disabled pending agent and patch isolation. |

Use each server gate’s `perf_valid` for timing decisions. Preflight is provisional. Before and after samples require ≥60 W AC, no discharge or battery percentage loss, clear thermal and performance warnings, and ≤5% GPU utilization. This conservative idle threshold screens for competing work. Missing signals invalidate timings. Snapshots can miss transient contention, so keep the host quiet. Functional outcomes remain separate.

Run `python3 lab/gate.py run scheduler-8k --label ID` to compare a short code stream alone and 500 ms into an approximately 8K prompt. Fresh identifiers discourage cache hits. Inspect actual prompt and cached tokens, arrival offset, first-output ordering, short TTFT delta and p95/max gaps between nonempty SSE chunks. A chunk may bundle tokens. The client uses the interval before first output as a prefill proxy and rejects missed overlaps or insufficient chunks. Repeat paired trials before attributing delays to scheduling.

Both coding runners use the FX result for token counts. If FX exits before reporting output usage, the runner reads the last cumulative usage saved in that attempt's private FX session. The summary lists affected tasks in `partial_usage_tasks`. Treat totals as lower bounds when this list is nonempty. An interrupted call may have no saved usage, and recovering earlier calls does not change the grade.

## Layout

| Path | Contents |
| --- | --- |
| `gate.py`, `test_gate.py` | Bounded refresh gate selector, preflight, process-group timeout/cleanup, and unit tests |
| `serve_probe.py`, `c2_probe.py` | Serving, needle-retrieval, continuous-footprint, and cancel probes |
| `lab.py` | Server control, FX lanes, benchmark, pool, long-context probe, analysis |
| `grading.py`, `mechanic_check.py` | External evaluators |
| `telemetry.py` | Memory, battery and request-overlap summaries |
| `tasks/` | Frozen manifest and base snapshot of the task repository |
| `analysis/` | `summary.json`, `results.csv`, and per-condition result files |
| `evidence/` | Host record, model checksums, preflights, integration probe, MTP calibration |
| `results/` (not in Git) | Raw FX JSONL, server logs, monitor samples, patches, evaluator logs |

Tests: `cd lab && ../.work/venv-task/bin/python -m pytest -q`.
