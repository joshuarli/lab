# LABS-17 sustained multi-agent coding workload: definition, grader and matched oMLX control

January 2, 2027 (UTC). Preparation record for LABS-17 (Xinfer captain request c052d195,
XINF-7). This window did **not** run inference: the workload harness, independent grader and
matched oMLX 0.8.8 control recipe are built and dry-run against a local mock HTTP server on
sentry; the actual xinfer and oMLX arms run later in a protected m1-max window. Files:

| File | Purpose |
| --- | --- |
| `2027-01-02-xinfer-workload-tasks.json` | sealed task set, prompts, initial fixtures, tool schemas, sampling and limits |
| `2027-01-02-xinfer-workload-run.py` | concurrent multi-turn streaming client (same script for both engines) |
| `2027-01-02-xinfer-workload-grade.py` | independent grader (reuses `xinfer/gate.py` + `xinfer/oracle.py`) and `--self-test` |
| `2027-01-02-xinfer-workload-xinfer.sh` | m1-max xinfer arm: `serve_glimmer` + harness + grader |
| `2027-01-02-xinfer-workload-omlx.sh` | m1-max matched oMLX 0.8.8 control arm: same flags as LABS-16 reference + same harness + grader |
| `2027-01-02-xinfer-workload-queue.sh` | serialized same-window pair queue (xinfer then oMLX), load logged |
| `2027-01-02-xinfer-workload-selftest.py` | no-GPU mock-server dry run of client + grader controls |
| `2027-01-02-xinfer-workload-selftest.log` | captured dry-run result (2027-01-02, sentry) |

No `xinfer/` source was edited; only these files and `work/tickets/LABS-17.json`.

## Corpus and independent acceptance procedure

**Chosen: the XINF-0 offline fixture gate in this repository (`xinfer/gate.py` +
`xinfer/oracle.py` + `xinfer/fixtures/*.xsh`).** It is the campaign's already-frozen
acceptance procedure for pure XSH coding tasks:

- `oracle.vectors(seed)` computes exact expected `List[Int]` rows in Python from an
  independent oracle (not the engine, not the candidate), for five units:
  `heads(queries, kv)`, `layout(rows, width, bits)`, `unpack(bits, octets)`,
  `visible(position, window)`, `layers(count, period, theta)`.
- `gate.corpus(PUBLIC)` is digest-frozen (public corpus digest and `glimmer.json` digest
  are checked); `gate.corpus(fresh_seed)` draws additional random rows from a 32-byte
  seed, the same ratchet used by `make xinfer-ratchet`.
- `gate.compare` compares program stdout byte-exactly; `gate.evaluate` runs
  `xsht check main.xsh` then `xsh main.xsh` in a throwaway kit (Docker + Alpine image +
  pinned Linux `xsh`/`xsht` digests, no network, read-only kit).
- The five `xinfer/fixtures/<unit>.xsh` modules are known-good accepted fixtures, and
  `xinfer/test_gate.py` already includes negative controls (a mutated `heads` module is
  rejected).

**Alternatives investigated and not reused:**

- `~/repos/laputa-systems/xsh/bench/codemode`: exposed splits (`dev`, `pre`, `pre2`,
  `pre3`, `pre4`) have real independent `fixture.py` judges and pinned containers, but
  the harness is tied to the Code Mode container images, a fixture service for shared
  tasks and TS/XSH comparison machinery; the held split stays sealed and was not opened.
  m1-max has no Docker, so its judges cannot run there.
- `lab/coding/tasks.json` + `lab/grading.py` (6 historical `pytest-parallel` defects) and
  `lab/tasks/fleet-tickets.json` + `lab/fleet_tickets.py` (20 real fleet XSH repairs):
  both have independent judges, but require Docker/pinned Linux toolchain and (for
  coding) a task venv/source repo; host execution of historical agents is disabled in
  `lab/coding.py`, and the ticket judge is a stateless patch judge, not a multi-turn
  tool-loop task.

The chosen gate is small (5 units), so the workload defines **10 tasks**: the 5
write-from-spec fixtures plus 5 repair variants whose initial workspace contains a
valid-XSH module with a deliberate defect (each still accepted only by the exact same
oracle rows). The model receives only its task brief and workspace; oracle rows, the
fresh seed, the grader and the accepted fixtures never enter the engine or the workspace.

| Task id | Unit | Kind | Initial workspace |
| --- | --- | --- | --- |
| `heads-write` | heads | write | `README.txt` |
| `layout-repair` | layout | repair | `README.txt` + defective `layout.xsh` (`groups * bits` instead of `groups * bits * 2`) |
| `unpack-write` | unpack | write | `README.txt` |
| `visible-repair` | visible | repair | `README.txt` + defective `visible.xsh` (`end - window + 1`) |
| `layers-write` | layers | write | `README.txt` |
| `heads-repair` | heads | repair | `README.txt` + defective `heads.xsh` (`i % group`) |
| `layout-write` | layout | write | `README.txt` |
| `unpack-repair` | unpack | repair | `README.txt` + defective `unpack.xsh` (`shift + bits < 8`) |
| `visible-write` | visible | write | `README.txt` |
| `layers-repair` | layers | repair | `README.txt` + defective `layers.xsh` (`i % period == 0`) |

## Workload definition

- **Engine surface:** OpenAI-compatible `POST /v1/chat/completions` with `stream: true`
  and SSE (`data: ...`, `[DONE]`), identical JSON body for xinfer and oMLX except the
  target URL: `model=Muse-Glimmer-1.5-30B-oQ4e`, `max_tokens=1024`, `temperature=0.0`,
  `seed=1`, `stream_options={"include_usage": true}`,
  `chat_template_kwargs={"enable_thinking": true, "preserve_thinking": true,
  "reasoning_effort": "low"}`, and the three tools below. `stream_options` is ignored by
  xinfer's wire parser (its `fx-exact` HTTP fixture already sends it) and is required by
  oMLX to emit usage; xinfer always emits its final usage frame.
- **Concurrency:** `N=4` independent session threads over a shared work queue of the 10
  tasks (work-conserving; a session claims the next task when its previous task ends),
  with a barrier so all four start together. `N`, wall budget and turn cap are CLI
  options.
- **Per-task fixture workspace:** `OUTDIR/workspaces/<task_id>/`, fresh from
  `initial_files`; conversation resets per task to the fixed system message plus the task
  brief (the fixed system + tools prefix is shared across tasks/sessions, giving a warm
  prefix on later tasks while each task starts a new task-specific suffix).
- **Tools** (`tools` in the tasks JSON, OpenAI nested function schema, also rendered by
  the Glimmer chat template in both engines):
  - `read_file(path, start_line?, line_count?)` — numbered lines, up to 400 lines /
    8000 chars, only paths resolving inside the workspace.
  - `write_file(path, content)` — create/overwrite inside the workspace, limit 65536
    bytes, path escapes and symlink escapes rejected.
  - `run(command, timeout_ms?)` — `/bin/sh -c` with cwd = workspace and `HOME`/`TMPDIR`
    inside the workspace, timeout default 10 s (max 30 s), output clipped to 8000 chars.
    On macOS it runs under `sandbox-exec`: network denied, all writes outside the
    workspace denied, reads of the real user home denied except the workspace and the
    XSH toolchain directories. If `/usr/bin/sandbox-exec` is unavailable the `run` tool
    fails closed (returns an error instead of executing unsandboxed). Attacker/asset:
    model-generated commands may attempt to read host files, the oracle/fixtures or
    network; the workspace sandbox confines reads to the workspace and toolchain, denies
    network, writes and real-home reads, and the grader's native backend fails closed
    without the same sandbox (use the Docker backend on hosts without it). `xsht`/`xsh` are exposed through wrapper scripts on
    `PATH` that set `DYLD_LIBRARY_PATH` (macOS `/bin/sh` strips `DYLD_*` from exec
    children; verified in the dry run — without the wrapper `run` of `xsht check` failed
    with `Library not loaded: @rpath/libmlx.dylib`, with it it exits 0). The wrapper is
    a workaround for the current native kit lacking an `@rpath` for `libmlx.dylib`; remove
    it when the XSH build embeds the toolchain rpath or `libmlx` is installed where dyld
    finds it directly, keeping the same PATH contract.
- **Turn loop:** up to 10 model requests per task. Each response is streamed to
  completion; if it has no `tool_calls`, the task is finalized (`done`). Otherwise the
  assistant message is echoed into history (content, `reasoning_content`, `tool_calls`
  with server ids; malformed/non-object arguments are normalized to `{}` for history and
  the tool returns an error, so the next request stays valid for both engines), each
  tool call executes in order (max 8/turn), and one `role="tool"` message per call with
  matching `tool_call_id` is appended, then the next turn is sent. Prefix grows across
  turns (cached-block hits are what the workload measures). Hitting 10 turns marks
  `max_turns` and the session moves on.
- **Budgets and interruption:** wall-clock budget 1200 s from barrier release;
  per-turn `max_tokens=1024`; per-request socket timeout 600 s but capped by remaining
  wall budget; when the deadline passes the active request is closed (server cancels on
  disconnect), remaining tasks are `not_started`. A first SIGINT/SIGTERM/SIGHUP sets a
  cooperative stop token: the active read loop notices within 0.5 s, no new turn or task
  starts, partial `run.json`/`turns.jsonl`/transcripts are written atomically, and the
  process restores the default disposition and re-raises the signal so the shell sees
  130 (a second signal is immediate). No retries: HTTP/transport errors are counted as
  reliability events and fail that task; the session continues to the next task.
- **Sealing:** the model never sees the oracle rows, fresh seed or grader; the fresh
  32-byte seed is drawn by the grader after the engine stops and recorded in `grade.json`.

## Primary and secondary metrics

**Primary: independently accepted tasks per machine-hour.**

`accepted_per_hour = accepted_tasks * 3600 / elapsed_s`, where `accepted_tasks` is the
number of task workspaces whose target module passes the independent grader (public +
fresh oracle rows; acceptance comes only from the oracle, not from client state or model
claims), and `elapsed_s` is the run wall time from the session barrier release to the
last session exit or budget expiry (`run.json` `elapsed_s`, copied into `grade.json`).
All turns, tool time, failed tasks, timeouts, boot/load outside the harness invocation
(server starts before the harness; the run count begins at the first request window) and
tool execution inside the run are included in `elapsed_s`. Task states
(`done`/`max_turns`/`failed`/`cancelled`/`not_started`) are reported beside acceptance.
A correct module left by a task that did not emit a final no-tool message still counts
as accepted by the independent oracle; state is reported separately.

**Secondary, recorded per turn in `turns.jsonl` and aggregated in `run.json` /
`grade.json`:**

- **Per-request TTFT:** milliseconds from request send to first non-empty delta
  (`content`, `reasoning_content`/`reasoning`, or `tool_calls` delta); median/p90/min/max
  overall and split first-turn vs continuation turns; plus `total_ms` and
  `decode_ms` (first-to-last delta).
- **Token accounting:** server `usage.completion_tokens` / `prompt_tokens` when present;
  otherwise a streamed-delta count, flagged `tokens_source: "deltas"` (never silently
  mixed; counts of both sources reported). Raw usage (including oMLX
  `prompt_tokens_details.cached_tokens`) is kept per turn; `reported_cached_tokens_total`
  is aggregated when the engine reports it (xinfer does not).
- **Aggregate decode tok/s:** `sum(max(completion_tokens - 1, 0)) /
  union_seconds([first_delta, end] across completed streaming requests)` — the union of
  decode intervals of concurrent streams so overlap counts wall time once and tool-turn
  gaps are excluded; also `effective.tps = completion_tokens / union([start, end])` and
  `wall_tps = completion_tokens_total / elapsed_s`.
- **Peak RSS:** `run.json` `metrics.peak_rss_kb/mb` from a 0.5 s `footprint -p <pid>`
  sampler on the server process (`ps -o rss=` fallback), and `grade.json`
  `run.peak_rss_kb/mb` taking the maximum of the sampler, any `peak_rss_file_kb` in
  `run.json`, and the `rss_guard.sh` peak file when the server stops; rss_guard cap
  24576 MB. Both arm scripts pass the server child pid and the peak file to the grader.
- **Reliability events:** `request_error`, `tool_error`, `invalid_tool_arguments`,
  `invalid_tool_name`, `too_many_tool_calls`, `synthesized_tool_call_id`,
  `missing_done_marker`, `malformed_sse_chunk`, `budget_abort`, `interrupted`,
  `request_aborted_budget`, `request_aborted_interrupt`, `max_turns_reached`,
  `session_exception` (closed `EventKind` enum; unknown strings are rejected at the
  boundary); counts by kind and the full event list are in `run.json` and copied into
  `grade.json`. Task states are the closed `TaskState` enum
  (`pending`/`running`/`done`/`max_turns`/`failed`/`cancelled`/`not_started`), and
  `run.json` records `interrupted` and `interrupt_signal`.

## Independent grader (`2027-01-02-xinfer-workload-grade.py`)

Runs as a separate process **after the engine/server is stopped**, over the produced
`workspaces/<task_id>/xinfer/fixtures/<unit>.xsh` files:

1. Checks the target is a regular file (not a symlink) and at most 16384 bytes.
2. Builds rows = `gate.corpus(PUBLIC)` + `gate.corpus(fresh_seed)` (one 32-byte seed per
   invocation, recorded in `grade.json`).
3. Runs `gate.harness(unit, inputs)` (`xsht check main.xsh`, then `xsh main.xsh`) in a
   throwaway kit and compares stdout exactly with `gate.compare` against the Python
   oracle answers.
4. Writes per-task `{id, unit, file, accepted, reason, checks}` plus totals,
   `accepted_per_hour` (when `--run run.json` is given) and the run metrics/reliability
   summary into `grade.json`.

Backends:

- `--backend docker`: calls `xinfer/gate.py` `gate.evaluate` unchanged (pinned Alpine
  image and Linux `xsh`/`xsht` SHA-256 in `.work/tmp/xinfer-tools`, `--pull=never`,
  network none, read-only kit). Available on sentry/any Docker host with the pinned
  tools; not available on m1-max (no Docker daemon/CLI).
- `--backend native`: macOS `sandbox-exec` wrapper around the local pinned XSH toolchain
  (`--toolbin DIR` with `xsht`/`xsh`, `--tool-lib DIR` for `DYLD_LIBRARY_PATH`), denying
  network, fork, writes (except `/dev/null`), and user-home reads except the kit and
  toolchain subpaths; this is the m1-max path using the hot-cache build in
  `xinfer-levers/.work/tmp/xinfer-native`. It still uses the same Python oracle and
  exact comparison as `gate.evaluate`; the engine does not grade itself.

`--self-test` runs the grader controls on committed tasks: for each of the five units
the accepted repository fixture must be accepted, an empty workspace rejected, and a
doc-commented broken module (`[-1]`) rejected at the oracle stage (not merely the
checker); every one of the 10 untouched task initial workspaces must be rejected. The
normal grading command exits 0 after producing `grade.json` regardless of how many tasks
passed (per-task results are in the JSON); `--self-test` exits 1 if any control fails.

## Matched oMLX 0.8.8 control recipe

Read-only m1-max probe on 2027-01-02 (no GPU run) confirmed:

- oMLX 0.8.8 build: `~/.omlx/builds/5a4b22628d5b209bab020c29ee951bf2add16c44/bin/omlx`
  (executable exists); model dir `~/.omlx/models/Muse-Glimmer-1.5-30B-oQ4e` (config,
  tokenizer, 5 shards); `~/.omlx/cache` exists with its persisted paged SSD cache
  (`0`,`1`,`2`); it is **not** deleted or cleaned.
- Hot-cache xinfer source and kit: `/Users/josh/repos/lab/.work/wt/xinfer-levers`
  (`serve_glimmer.xsh` has `argv.get(9)` `cache_hot_mb`, hot-cache `set_hot_budget`;
  native kit `xinfer-levers/.work/tmp/xinfer-native/xsh/target/release/{xsh,xsht}` and
  `mlx/lib`); checkpoint/metadata `xinfer-7/.work/tmp/x6/{model,hf}`; oracle venv
  `xinfer-7/.work/tmp/x6/venv-oracle/bin/python` present. (m1-max `xinfer-7` worktree is
  at `f77cb4c8` without `cache_hot_mb`; the arm scripts default `XINFER_WORKTREE` to
  `xinfer-levers`, matching the LABS-16 hot-cache scripts.)
- `serve_glimmer` argv order confirmed: `device model_dir port max_chats max_steps
  guard_floor_mb guard_sample_every cache_block cache_blocks cache_hot_mb` (10 args).

Both arms run the **same harness invocation**, differing only in `--base-url`/`--label`
and the server launch; ports follow the LABS-16 references (xinfer 8077, oMLX 8010).

**xinfer arm** (also encoded in `2027-01-02-xinfer-workload-xinfer.sh`; copies the
xinfer sources + `serve_glimmer.xsh` + `x6/hf/{config,tokenizer}.json` into a fresh
`.work/tmp/measure/workload-xinfer.*` directory, so its `cache-store` is fresh):

```sh
W=/Users/josh/repos/lab/.work/wt/xinfer-levers
K=$W/.work/tmp/xinfer-native
X6=/Users/josh/repos/lab/.work/wt/xinfer-7/.work/tmp/x6
# in the copied run dir, with DYLD_LIBRARY_PATH=$K/mlx/lib XSH_PREPARED_CACHE=off:
sh "$W/xinfer/native/rss_guard.sh" 24576 "$OUTDIR/server-peak.kb" \
  /usr/bin/env DYLD_LIBRARY_PATH="$K/mlx/lib" XSH_PREPARED_CACHE=off \
  "$K/xsh/target/release/xsh" serve_glimmer.xsh gpu "$X6/model" 8077 \
  100000000 100000000 2048 8 512 512 4096 4
```

(argv: max_chats, max_steps, guard_floor_mb, guard_sample_every, cache_block 512 =
the hot-cache default, cache_blocks 512, cache_hot_mb 4096, slots 4 matching oMLX
`--max-concurrent-requests 4`; `serve_glimmer` gained the optional slots argv 10 in
`e36402c6`. The earlier draft pinned block 64 and the server's one-slot default.)

**oMLX 0.8.8 control arm** (`2027-01-02-xinfer-workload-omlx.sh`, exact reference
flags):

```sh
STATE="$HOME/.omlx"
BIN="$STATE/builds/5a4b22628d5b209bab020c29ee951bf2add16c44/bin/omlx"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export TRANSFORMERS_OFFLINE=1 HF_HUB_OFFLINE=1 PYTHONNOUSERSITE=1
mkdir -p "$STATE/cache" "$STATE/logs"
cd "$STATE"
sh "$W/xinfer/native/rss_guard.sh" 24576 "$OUTDIR/server-peak.kb" \
  "$BIN" serve --base-path "$STATE" --model-dir "$STATE/models" \
  --host 127.0.0.1 --port 8010 --memory-guard-gb 64 \
  --max-concurrent-requests 4 --hot-cache-max-size 4GB \
  --paged-ssd-cache-dir "$STATE/cache" --paged-ssd-cache-max-size 32GB \
  --headless --no-hf-cache
```

Match note: the oMLX reference runs keep the persisted `~/.omlx/cache` SSD cache; xinfer
starts with a fresh temporary `cache-store` and its 4 GB hot cache. Report oMLX's
`cached_tokens` usage beside the comparison; do not clean `~/.omlx` to force coldness
(forbidden and it would break the reference setup). Run both arms sequentially in one
protected window (one GPU arm at a time) and record 1-min load.

**Exact harness invocation (both arms; server pid sampled, wrappers for `xsht`/`xsh`):**

```sh
/opt/homebrew/bin/python3 -B 2027-01-02-xinfer-workload-run.py \
  --base-url http://127.0.0.1:PORT \
  --model Muse-Glimmer-1.5-30B-oQ4e \
  --tasks-file /path/to/2027-01-02-xinfer-workload-tasks.json \
  --out "$OUTDIR" --label xinfer-hot4096-b512-s4 \
  --n 4 --wall-seconds 1200 \
  --server-pid "$SERVER_PID" --peak-rss-file "$OUTDIR/server-peak.kb" \
  --toolbin "$K/xsh/target/release" --tool-lib "$K/mlx/lib"
```

for oMLX use `--label omlx-0.8.8-hot4g` and `--base-url http://127.0.0.1:8010`; all
other flags are unchanged. Then after the server is stopped, both arms run the same
grader:

```sh
/opt/homebrew/bin/python3 -B 2027-01-02-xinfer-workload-grade.py \
  --tasks-file .../2027-01-02-xinfer-workload-tasks.json \
  --workspaces "$OUTDIR/workspaces" --run "$OUTDIR/run.json" \
  --out "$OUTDIR/grade.json" --backend native \
  --toolbin "$K/xsh/target/release" --tool-lib "$K/mlx/lib" \
  --scratch "$OUTDIR/grade-scratch"
```

Convenience for the protected window (serial xinfer then oMLX, logs `queue.log` and
per-arm `load.log`):

```sh
sh lab/evidence/refresh/2027-01-02-xinfer-workload-queue.sh OUTDIR 8077 8010
```

Run it on m1-max under the same CoS/agent-admit quiet-window coordination as LABS-16;
each arm expects ~20 min wall (`XINFER_WORKLOAD_WALL=1200`, `XINFER_WORKLOAD_N=4`) plus
model load, and the wall budget is enforced client-side. Override `XINFER_WORKTREE`,
`XINFER_KIT`, `XINFER_X6`, `XINFER_WORKLOAD_WALL`, `XINFER_WORKLOAD_N` only when the
host layout differs. `agent-admit` on m1-max is pass-through (documented in LABS-18);
record observed load instead.

## Dry-run validation (no GPU; sentry, 2027-01-02)

Run on sentry with the local native kit (no inference, no m1-max GPU work):

```sh
python3 -B lab/evidence/refresh/2027-01-02-xinfer-workload-selftest.py \
  --toolbin /Users/josh/repos/lab/.work/wt/xinfer-7/.work/tmp/xinfer-native/xsh/target/release \
  --tool-lib /Users/josh/repos/lab/.work/wt/xinfer-7/.work/tmp/xinfer-native/mlx/lib
```

Captured result: `2027-01-02-xinfer-workload-selftest.log` — **all 48 checks pass**
(6.9-11.4 s wall; `checks_failed: 0`). It starts a threaded local mock HTTP server and
drives the real `run.py` / `grade.py` CLIs:

- **SSE parsing and turn loop:** role chunks, split reasoning/content chunks, a tool
  call whose `function.arguments` is split across two chunks, usage in a separate
  `choices: []` chunk (oMLX shape), usage in the finish chunk (xinfer shape), a response
  with no usage (delta fallback flagged `tokens_source: deltas`), `data: [DONE]`
  detection (no `missing_done_marker` events), HTTP 400 error counted as
  `request_error` and failing only that task, multi-turn history echoed with
  `reasoning_content`, `tool_calls`, `tool_call_id`.
- **Concurrent sessions and tools:** 2 concurrent sessions over 5 tasks; `read_file`,
  `write_file`, `run`; `run` of `xsht check xinfer/fixtures/heads.xsh` exits 0 through
  the DYLD wrapper inside the workspace sandbox; `write_file ../escape.txt` rejected;
  `run touch ../escape2` denied by sandbox-exec (`Operation not permitted`) and no file
  created; path resolver rejects `../`, absolute, nested escape and empty paths.
- **Budgets and interruption:** slow mock stream with `--wall-seconds 1` aborts the
  active request at ~1.06 s (`budget_exhausted: true`, task `cancelled`, `budget_abort`
  event, `aborted_budget` turn); looping mock with `--max-turns 2` ends `max_turns`
  after 2 turns with `max_turns_reached`; a mock that delays its first frame by 0.9 s
  still succeeds (the read loop tolerates socket timeouts shorter than TTFT); SIGINT to
  a live slow-stream child dies by SIGINT (`returncode -2`), writes valid partial
  `run.json` (`interrupted: true`, task `cancelled`, `request_aborted_interrupt`), prints
  the interrupt notice to stderr and leaves no temp files.
- **Timing and usage records:** every turn has start/end/ttft/total/decode timings; run
  summary has token totals, TTFT stats (n>=5), aggregate decode metric, reliability
  event counts; request bodies observed by the mock all carry the matched sampling
  fields, `stream_options`, three tools and expected max_tokens/temperature/seed.
- **Grader end-to-end and controls:** grading the mock run's workspaces accepts exactly
  the two known-good tasks and rejects the broken module, empty/missing file and failed
  request workspace, with `accepted_per_hour` in `grade.json` and the
  `--peak-rss-file` merge in `grade.json` `run.peak_rss_kb`; `grade.py --self-test`
  reports 25/25 controls passing — all 5 known-good fixtures accepted; empty, broken
  (doc-commented `[-1]`, rejected at the oracle comparison rather than the checker) and
  all 10 untouched task fixtures rejected. The native backend fails closed without
  `sandbox-exec`; the Docker backend remains available on hosts with the pinned tools.
- **Static checks:** syntax compile checks, `sh -n`, and `shellcheck --shell=sh
  --enable=check-extra-masked-returns` on the three shell scripts pass.

Not validated in this window (by design): real xinfer/oMLX SSE and tool-call output,
real model behavior on the 10 prompts, actual throughput and memory, and the 1200 s
budget on GPUs. Those require the protected m1-max window; run the queue script there,
then read `OUTDIR/xinfer/grade.json`, `OUTDIR/omlx/grade.json`, `run.json`, `turns.jsonl`,
`load.log` and `server-peak.kb`, and report accepted tasks/machine-hour, decode tok/s,
TTFT, peak RSS and reliability events per arm.
