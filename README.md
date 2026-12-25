# lab

How well can an agent program in XSH, and what stops it?
The lab finds the mistakes agents make, fixes the language and its tools, and
measures again by **independently accepted XSH tasks per elapsed hour**. It also
[studies](docs/studies.md) what the language should become. The [current goal](docs/roadmap.md#xsh-autonomy)
is to leave 20 Laputa fleet tickets overnight and wake up to 15 verified patches
ready for human review.

- **Research** uses Python-to-XSH ports, historical repairs and new features.
  The author is GPT-6 Luna through the API, judged independently. The [goal](docs/roadmap.md#the-moonshot) is that it writes XSH better than TypeScript.
  See the [evidence](docs/roadmap.md#status) and the [manual queue](lab/README.md#manual-guest-queue).
  Use stateless authors or disposable Buildlib guests. Keep evaluation agents
  and generated code off the host.
- **Local inference is parked.** It is allowed, but no active work needs it. The model weights and `~/.omlx` were deleted on
  2026-12-23, so nothing below serves until setup restores them. The
  stack was Muse Glimmer 1.5 30B oQ4e, native FX and one oMLX process on the
  M5 Max (40-core GPU, 48 GB unified memory, macOS 27.3).
  [Startup and retrieval checks](lab/evidence/refresh/2026-12-22-glimmer.md)
  support that configuration. [Neutrino-2](lab/evidence/refresh/2026-12-24-neutrino.md)
  was tried on 2026-12-24 and not adopted. `make neutrino-setup`, `neutrino-serve`
  and `neutrino-stop` run it for small, tested repairs only.

This repository moved from `joshuarli/qwen4` to [joshuarli/lab](https://github.com/joshuarli/lab).
The FX release directory, sessions and oMLX integration branch kept their
names.


## Setup

This downloads about 25 GiB of weights. Run it only when a task
needs local inference.

```sh
./setup.sh
```

Setup builds or verifies [the pinned oMLX runtime](#pins) with native Metal
kernels and `xgrammar` via [bin/build-omlx](bin/build-omlx). Reuse requires
a clean build record, executable version, kernel hashes and the exact Python
environment in [omlx.lock](omlx.lock). Xcode and build tools remain host inputs.

Setup uses the runtime's pinned Hugging Face CLI to fetch the target and
assistant under `~/.omlx/models`. It checks file inventories, download revision
metadata and nonempty weight shards against the index. It does not rehash
every checkpoint. It writes the Glimmer entries in `~/.omlx/model_settings.json`
and unpins the previous managed Qwen4 default. Setup never deletes weights.

FX comes from `~/repos/laputa-systems/fx` (override with `FX_REPO`). A fresh
install requires a clean checkout at the pinned commit and `zig build
-Doptimize=ReleaseSafe`. Setup verifies the release version before switching
`~/.local/share/qwen4/fx/current` and `~/.omlx/current`. Builds stay in
place so their console scripts keep working.

Allow about 25 GiB for the checkpoints and up to 32 GB for the SSD prefix
cache. Install Xcode with the Metal toolchain, `python3.11`, `rustc`/`cargo`,
`uv`, `jaq`, `git` and `zig` unless the pinned FX release is already installed.


## Start the server

```sh
make serve
```

[bin/serve](bin/serve) starts `~/.omlx/current/bin/omlx serve` on
`127.0.0.1:8000` with four request slots, a 48 GB memory guard, a 4 GB hot
cache and a 32 GB SSD cache. Both the launcher and `make status` check
that the listener belongs to the recorded server PID before using HTTP.
If another process owns the port, both refuse it. The launcher also
checks that the endpoint offers the FX
model, including when reusing a listener. `make status` reports the live
commit from the mapped native libraries or `live build unknown` when it
cannot identify the build. Use `make stop` to stop this installation.
Server output goes to `~/.omlx/logs/serve.log`.


## Use FX

```sh
cd /path/to/project
/path/to/lab/bin/fx
```

`bin/fx` starts the server if it is not already up, points `FX_HOME` at [fx/](fx/) instead of `~/.fx`, sets `FX_MAX_CONCURRENT_SUBAGENTS=2`, and runs the pinned FX 0.0.20 release. Global FX settings are untouched. That directory sets the local `omlx` provider only (`http://127.0.0.1:8000/v1`), `low` default parent reasoning effort (selectable `low`/`high`; never `xhigh`), a **128K context** (`131,072`) with a **16K reply limit** (`16,384`), temperature 1.0, top-p 0.95, top-k 20, `preserve_thinking: true`, 900 s timeouts, no automatic upgrades, session titles or cache warming, and 80% auto-compaction. Its subagent settings allow only local `omlx` profiles, cap delegated effort at `high`, and allow at most two running children via `FX_MAX_CONCURRENT_SUBAGENTS=2`; the parent can keep generating alongside them, for three concurrent requests against the server's limit of four. Saved FX sessions resume interactively with `fx session resume last` (or an explicit id/folder); `fx ask --resume last` resumes the last session headlessly.

Three child profiles are defined in [fx/agents/](fx/agents/):
- `scout` (`low` effort, `read_file`/`glob_files`/`grep_files` only) reads and reports; it cannot edit or run shell commands.
- `mechanic` (`low` effort, bounded edits and shell) makes scoped changes, adds tests, and runs them.
- `worker` (`high` effort, bounded edits and shell) handles independently verifiable, reasonably scoped multi-file fixes and difficult diagnosis (avoid unattended architectural rewrites).

For harder bugs, prefer decomposing work across roles rather than handing one large open-ended task to `worker`: `scout` (`low`) to locate root cause and tests → `worker` (`high`) for a precisely scoped fix → `mechanic` (`low`) for regression coverage → `scout` (`low`) for independent review → deterministic verification.

[fx/AGENTS.md](fx/AGENTS.md) names all three profiles to the parent, so it does not ask for the nonexistent `general` agent. Ask for them by name:

> Run two scout subagents in parallel: one traces how X is parsed, the other finds the tests for it. Then have a worker fix Y in a worktree and add a regression test.

A `mechanic` or `worker` launched with `worktree: true` runs in a temporary Git worktree based on HEAD. FX removes that worktree when the run ends and writes the diff to `$FX_HOME/worktree-diffs/<agent>.patch` (with this repository's `bin/fx`, `fx/worktree-diffs/<agent>.patch`). Apply it with `git apply <patch>` rather than looking for the removed worktree or copying files by hand.

**Context and containment.** The 128K setting is a ceiling. On the shared
48 GB Mac, Glimmer retrieved three distant values at 66,281 tokens. Keep
long requests to one lane until mixed-context memory pressure and latency
are measured. The older Qwen4 128K and 256K probes do not qualify Glimmer.
Interactive FX has host access. A Git worktree does not contain an agent.
Use the [guest queue](lab/README.md#manual-guest-queue) for evaluations.


## Pins

| Component | Version |
| --- | --- |
| oMLX | 0.8.8, [laputa-systems/omlx](https://github.com/laputa-systems/omlx) `qwen4-integration` @ `5a4b22628d5b209bab020c29ee951bf2add16c44` (upstream `v0.8.8` @ `9e7ef0703f90` + [#6419](https://github.com/jundot/omlx/pull/6419)), native custom kernels + `xgrammar==0.2.9` |
| Target | [mlx-community/Muse-Glimmer-1.5-30B-oQ4e](https://huggingface.co/mlx-community/Muse-Glimmer-1.5-30B-oQ4e) @ `a1db109ecb5c61a0d95db69aa093311d5c7a0165` |
| Assistant (off by default) | [meta-models/Muse-Glimmer-1.5-30B-assistant](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-assistant) @ `f8417c127ef82fd30337acd210ea2a89c9f9f65c` |
| FX | 0.0.20 from the `laputa-systems/fx` fork at `d09ab5f8daabb1f184bda180aca6ce6f4b62edb7` |

The daily text profile skips the vision encoder and disables remote code,
MTP and DFlash2. Two native assistant launches reached memory pressure
level 2. Official INT4 with its own assistant uses a separate experimental
route. See [the cutover record](lab/evidence/refresh/2026-12-22-glimmer.md).

**Rollback** requires downloading the retired Qwen4 pair again on sentry.
Use the previous [lab revision](https://github.com/joshuarli/lab/tree/0cbad9d74106eddb4b55f004c9f4924b823adee2)
with its settings, setup script and lock together. Stop the idle server,
save `~/.omlx/model_settings.json`, clear `is_default` and `is_pinned` on the
Glimmer target and run the previous setup. Verify a single pinned default,
then start with that revision's launcher and verify the model and live build.
The engine stays at 0.8.8. This rollback has not been exercised after removal.


## December 16 Qwen4 baseline on M5 Max (historical)

Measured December 16, 2026 on this host (Apple M5 Max, 40-core GPU, 48 GB unified memory, macOS 27.2.1), oMLX `0.8.6rc2` (`d476a3ab8590`) and FX `0.0.20` (`d09ab5f8daab`). Receipt and full methods: [lab/evidence/refresh/2026-12-16.md](lab/evidence/refresh/2026-12-16.md). The host was shared with other CPU work and pre-existing swap was in use, so these are shared-host baseline numbers, not an isolated sweep.

| Probe | Result |
| --- | --- |
| `serve-2k` fresh (1,850 tokens, 0 cached) | TTFT 0.89 s, 2,076 tok/s prefill, 132.7 tok/s decode |
| `serve-2k` cached follow-up (2,048 cached) | TTFT 0.25 s, 126.5 tok/s decode |
| `serve-2k` code decode (128 tokens) | 161.4 tok/s decode |
| `c2-8k` cold (7,361 tokens) | TTFT 2.04 s, 3,611 tok/s prefill, 114.7 tok/s decode, 3/3 needles |
| `c2-8k` warm (7,356 cached) | TTFT 0.25 s, 30,531 effective prefill tok/s, 97.9 tok/s decode |
| `c2-8k` footprint | 22–23 GB sampled peak, pressure level 1, no new swap |
| `scheduler-8k` | idle TTFT 0.187 s; 7,081-token request TTFT 1.881 s; short request during prefill TTFT 1.746 s (delta 1.558 s, max gap 0.680 s) |
| `c2-64k-mixed` (54,762 tokens) | cold TTFT 19.73 s, 2,776 tok/s prefill, 3/3 needles; peak 29 GB, pressure 2; concurrent short TTFT 18.83 s |
| 128K-class long context (125,771 tokens, 1 lane) | cold TTFT 58.44 s, 2,152 tok/s prefill, 54.7 tok/s decode, 3/3 needles; warm TTFT 4.43 s; peak 32 GB, pressure 2, swap grew |
| Two lanes, ~105K tokens each | both completed (batch 125.9 s); queued second TTFT 116.4 s, overlapped decode 10.7–22 tok/s; peak 36 GB, pressure 2, swap used peaked 10.6 GiB |

Coding matrix (shipped 131,072 context / 16,384 reply limit, low effort, 2 lanes, all 6 frozen tasks): 3/6 accepted — `m1-utf8-events` (172 s, 20 turns) and `m2-empty-bind` (304 s, 19 turns) mechanics accepted, `s1-subtests` scout accepted by manual rubric (213 s, 19 turns); `m3-json-plan` timed out at 600 s with no changes, `m4-hook-errors` rejected for removing/merging an existing test, and `s2-hook-scope` scout rejected by manual rubric for missing the per-path hook-proxy mechanism. 985.1 s agent wall, 9.4 accepted tasks/hour, 117 turns, 67,286 output tokens, 0 compactions/retries, 1 timeout, 10 tool errors; 22–33 GB sampled server footprint, max pressure level 2, swap used 7,042 → 8,576 → 5,262 MiB (m3 token usage uncounted because it timed out before emitting a result).

Long-context guidance: near-128K single-lane retrieval is reliable (3/3 needles), but even one such request pushes this 48 GB shared host to pressure level 2 and grows swap; two concurrent ~105K lanes still complete but queue the second prefill for ~2 minutes and cut overlapped decode to ~11–22 tok/s. Keep the shipped two-child cap for ordinary coding, and run contexts near 128K one lane at a time on 48 GB.

## Historical M1 Max results (Pi stack, superseded)

The Qwen4 Campaign 2 and Oxil/Campaign 1 measurements below were recorded on the previous M1 Max host using Pi. They are retained as historical evidence only; the new M5 Max/FX host rebaselines separately (see [lab/README.md](lab/README.md)).

### Campaign 2 results (long context, high-effort worker)

Measured December 12, 2026 on AC power in High Power mode. Raw and compact evidence is in [lab/evidence/2026-12/c2/](lab/evidence/2026-12/c2/).

- **SSD-backed PLE offload (`qwen4_ple_ssd_offload: true`)** is the single largest enabler: it cut idle server footprint by **12 GB** (`34 GB → 22 GB`), peak 64K footprint from `38 GB → 26 GB`, and model load time by **2.15×** (`18.7s → 8.7s`), while keeping cold 64K prefill essentially identical (`664.2` vs `665.6 tok/s`, -0.2%), 32K decode `55.2` vs `53.1 tok/s`, and 100% distant needle retrieval.
- **High-effort `worker` (`thinking: high`, 16K replies):** verified via `workflow-receipt.json` that `scout` routes to `:low`, `worker` routes to `:high`, `:xhigh` is rejected by `maxThinking: "high"`, and only one target model instance loads. On three frozen multi-module Rust bugfix tasks from `shck` ([lab/coding/shck-tasks.json](lab/coding/shck-tasks.json)) at 48K context / 16K replies / 900s timeout:
  - `low`: **0/3 accepted** (3 timeouts, 142 turns, 84,556 output tokens, 6 compactions, 4 tool errors, 2 `length` truncations).
  - `high`: **1/3 accepted** (`shck-3-heredoc-replay` passed hidden tests + heredoc suite in 873s; 107 turns, 63,325 output tokens, 4 compactions, 2 tool errors, **0 `length` truncations**). 16K output ceiling was sufficient without needing 32K.
  - Re-running the two remaining multi-crate `shck` tasks at 128K `high` (40 min total, 85 turns, 4.22M cached tokens) eliminated all compactions (`0`), tool errors (`0`), and truncations (`0`) at `29 GB` footprint and pressure level `1`, though both still hit the 1200s wall limit.
  - **Decomposed delegation (`scout` low → `worker` high → `mechanic` low → `scout` low → bounded `worker` remediate, matched 1200s/task budget at 128K, [c2-11-shck-128k-decomposed.json](lab/evidence/2026-12/c2/c2-11-shck-128k-decomposed.json)):** solved **`shck-1-transitive-cache`** (`1/2` accepted, hidden tests + `source_closure` suite passing, 3 Rust modules + `docs/contracts.md` updated, `0` compactions, `29 GB` footprint, pressure `1`), bringing total solved hard Rust tasks to **2/3** (`shck-1` + `shck-3`). `shck-2-minified-heredoc` still did not converge within 1200s (`scout-diagnose` timed out at 241s).
- **Long-context ladder (PLE offload on, real repository code, distant E/M/L needles + warm continuation; footprints are max of before/mid/after `footprint` snapshots, not continuously sampled peaks):**

| Target | Actual tokens | Cold TTFT / prefill | Cold decode | Warm TTFT / decode | Needles | Max snapshot footprint | Pressure / new swap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 64K (1 lane) | 59,838 | 91.7 s / 652.7 tok/s | 40.6 tok/s | 1.39 s / 41.1 tok/s | 4/4 | 27 GB | 1 / 0 MB |
| 128K (1 lane) | 118,399 | 185.0 s / 639.9 tok/s | 40.3 tok/s | 3.07 s / 38.4 tok/s | 4/4 | 30 GB | 1 / 0 MB |
| 128K + short child | 114,961 + 36 | 178.8 s / 643.1 tok/s | 21.2 + 25.6 | 3.65 s / 20.6 tok/s | 4/4 | 30 GB | 1 / 0 MB |
| 192K (1 lane) | 170,181 | 271.8 s / 626.1 tok/s | 37.0 tok/s | 4.32 s / 37.1 tok/s | 4/4 | 33 GB | 1 / 0 MB |
| 256K (1 lane) | 214,720 | 352.2 s / 609.7 tok/s | 36.2 tok/s | 6.71 s / 27.6 tok/s | 4/4 | 35 GB | 1 / 0 MB |
| 256K + short child | 218,903 + 36 | 358.4 s / 610.7 tok/s | 13.4 + 18.5 | 4.74 s / 23.4 tok/s | 4/4 | 31 GB | 1 / 0 MB |

- **SSD resume, continuous peak memory, & active cancellation:** after a full `make stop && make serve` (cold RAM), replaying a 118,707-token prompt restored **118,702 tokens (99.996%)** from SSD in **2.32 s** (51,157 tok/s effective prefill, 47.5 tok/s decode, 27 GB snapshot footprint). A follow-up 128K probe with 1-second continuous `footprint` sampling (152 samples across 119,085 tokens, [c2-11-continuous-128k.jsonl](lab/evidence/2026-12/c2/c2-11-continuous-128k.jsonl)) measured **31.0 GB** true peak vs 30 GB max snapshot (`27.0 GB` peak IOAccelerator, pressure `1`, `0 MB` new swap). Active mid-inference cancellation ([c2-11-active-cancel.jsonl](lab/evidence/2026-12/c2/c2-11-active-cancel.jsonl)) aborted a cold ~45K prefill at `5.02 s` (`0` tokens received) with **`0.21 s`** follow-up recovery, and aborted mid-decode after 15 streaming chunks (`finish_reason: null`) with **`0.41 s`** recovery.
- **Prefix reuse & cache sizing:** shared prefixes across independent lanes hit exact 4096-token blocks (24,576 / 28,190 tokens, 6.9× faster TTFT: `42.5s → 6.2s`). `preserve_thinking: true` kept 98.5% cache hits and was 2× faster on turn 2 than `false` (`3.3s` vs `6.7s`). Upgraded cache limits to **4 GB hot / 32 GB SSD** (100 GiB free on disk).
- **Concurrency:** 4 concurrent requests (64K cached parent + 1 high worker + 2 low scouts) fit in 30 GB, but dropped interactive decode to `6.0 tok/s` and queued TTFT to `129–137s` because oMLX runs `prefill_batch_size=1`. Retaining the **2-child cap** (up to 3 concurrent requests including parent).
- **Longer-session & interactive runs on the shipped config:**
  - *40-minute 128K high-effort `shck` stress run:* the two remaining multi-crate tasks hit the 1200s wall limit without acceptance, but ran with `0` compactions, `0` tool errors, and `0` truncations at `29 GB` footprint and pressure level `1`.
  - *27-minute interactive workflow (`bin/pi` + `pi -c`):* a separate 3-turn session on `shck-3-heredoc-replay` (2 parallel `low` scouts → `high` worker in `worktree: true` → `git apply` → `cargo test`) succeeded end-to-end; independent verification confirmed `2 files changed, 22 insertions(+), 1 deletion(-)` and `23 passed; 0 failed` (including new regression test `test_heredoc_replay_leftover_keeps_resume_offset`), with `0` compactions, `0` tool errors, `26 → 28 GB` footprint, pressure level `1`, and `0 MB` new swap.
  - *Power caveat (diagnosed):* under 4+ hours of continuous full GPU + concurrent CPU builds, the Mac's battery drained from 93% → 6% while on AC because the machine was connected to a **30W USB-C Power Adapter** (`ioreg -rn AppleSmartBattery`), well below the M1 Max's ~60–90W sustained GPU+CPU draw. Use a ≥96W/140W charger for unattended multi-hour GPU+CPU runs.

### Oxil conservative spike (`zach0028/oxil` @ `4ae4c1f`, Dec 13 2026)

Evaluated [zach0028/oxil](https://github.com/zach0028/oxil) (`4ae4c1f`, Apache 2.0, `libmlx 0.32.5`, TQ4 KV + DFlash2 + native MTP) on the same M1 Max against the shipped `oMLX 0.8.6rc1` setup ([lab/evidence/2026-12/c3-oxil-spike/](lab/evidence/2026-12/c3-oxil-spike/)).

| Metric | oMLX 0.8.6rc1 + oQ4e (shipped) | Oxil + oQ4e (TQ4 + DFlash2) | Oxil + Swift (TQ4 + MTP + DFlash2) |
| --- | --- | --- | --- |
| Cold boot / idle footprint | **8.7 s** / **22 GB** | 16.1 s / 33 GB | 10.9 s / 32 GB |
| 64K cold prefill / decode | **652.7** / 40.6 tok/s | 504.5 / 45.7 tok/s | 509.6 / **51.1 tok/s** |
| 64K warm TTFT / 1 s peak | 1.39 s / **~27 GB** | **0.20 s** / 37.0 GB | **0.20 s** / 35.0 GB |
| 128K cold prefill / decode | **637.4** / 39.4 tok/s | 507.8 / **47.4 tok/s** | — |
| 128K warm TTFT / 1 s peak | 2.25 s / **31.0 GB** | **0.22 s** / 38.0 GB | — |
| 128K + short child (wait / decode) | **176.6 s** / 21.2 + 25.6 tok/s | 235.3 s / **55.3 + 76.7 tok/s** | — |
| `shck-1-transitive-cache` (128K, 1200s) | **Accepted** (decomposed) / 0/1 (monolithic) | — | 0/1 (`xhigh`: 975s, 40,838 out tok, 1 compaction, `length` truncation, 0 edits) |

- **Pi compatibility:** streamed tool calls and prompt caching work cleanly, but `oxil-server` reads top-level OpenAI `reasoning_effort` / `enable_thinking` (`thinkingFormat: "openai"`) and silently ignores `chat_template_kwargs` (`thinkingFormat: "qwen-chat-template"`).
- **Decision:** keep `oMLX 0.8.6rc1 + oQ4e` + decomposed delegation as the shipped setup. Oxil's warm TTFT (`0.20–0.22 s`, 7–10× faster), decode throughput (`46–69 tok/s` through 98K context), and tiny TQ4 KV cache (`635 MB` at 98K) are compelling, but it lacks continuous batching and PLE SSD offload (+7–11 GB RAM, 26–29% slower cold prefill), and `Oxil + Swift (xhigh)` did not improve on `shck-1`. Revisit once continuous batching lands upstream or if single-lane >256K sessions become a real need.

**Primary remaining bottleneck & rejected/blocked items in Campaign 2:**
- **Serial prefill scheduling (`jundot/omlx#6271`) — primary remaining serving bottleneck:** oMLX 0.8.6rc1 runs `prefill_batch_size=1` with no user-facing chunked/decode-priority scheduling knobs, so a cold 64–219K prefill blocks arriving short requests (`85–93s` in mixed-role worker/scout runs, `177s` at 115K, `357s` at 219K). With PLE offload relieving memory pressure, this is higher priority to track upstream than KV quantization. Lossy `specprefill_enabled` was not adopted because exact prefix caching already delivers 98.5–99.996% hit rates on continuing sessions.
- **ANE prefill (`qwen35_ane_prefill_enabled`):** compiles and runs on M1 Max (70 procedures, 40 MLPs, 30 GDN layers, `dual_ane=False`), but was **2.4–5.3% slower** than GPU-only (`642.7` vs `678.9 tok/s` at 32K, `649.6` vs `665.6 tok/s` at 64K), cost `+2 GB` peak footprint (`+1.12 GB IOSurface`), and added `+5–8s` startup compile time. Left off.
- **QSA KV quantization:** 0.8.6rc1 logged affine8 but skipped QSA compression. In [0.8.8 on M5 Max](lab/evidence/refresh/2026-12-22.md#r8-02-observations), affine8 packed nine of ten attention layers and reduced K/V storage from 40 to 23.125 MiB per 2,048-token block. SSD restore passed. Daily settings retain uncompressed FP16 KV. Coding quality with affine8 remains unverified.
- **Quantized DFlash2 drafter (`dflash_draft_quant_enabled`):** oMLX built-in 8-bit and 4-bit drafter quantization saved <0.5 GB (on a 754 MB drafter); 4-bit slightly slowed decode (`83.4` vs `85.9 tok/s` L1), and 8-bit was within noise (`88.8` vs `85.9 tok/s`). Retained the simpler official FP16 drafter.

### Campaign 1 baseline (historical reference, `b37ebe6`)

Measured December 11–12, 2026 on AC power in High Power mode. Six frozen historical tasks from pytest-parallel ([lab/coding/](lab/coding/)). Four mechanics are judged by the hidden reference tests plus a check that the new tests fail on the old code. Two scouts are graded by hand against a rubric.

| Configuration | Accepted | Tasks/hour | Compactions | Timeouts |
| --- | --- | --- | --- | --- |
| oQ4e FP16 + DFlash, low, 2 agents, 32K | 6/6 | 16.7 | 1 | 0 |
| **oQ4e FP16 + DFlash, low, 2 agents, 48K** (Campaign 1 default) | 6/6 | 14.1 | 0 | 0 |
| oQ4e BF16, low, 2 agents, 32K | 6/6 | 14.6 | 1 | 0 |
| oQ4e BF16, low, 2 agents, 48K | 5/6 | 10.0 | 1 | 1 |
| oQ4e FP16 + DFlash, low, 1 agent | 6/6 | 11.7 | 2 | 0 |
| oQ4e FP16 + DFlash, low, 4 agents | 5/6 | 11.8 | 3 | 1 |
| oQ4e FP16 + DFlash, xhigh, 2 agents | 4/6 | 6.2 | 9 | 2 |
| Swift 4-bit FP16, low, 2 agents | 5/6 | 11.3 | 5 | 1 |
| Swift 4-bit FP16, xhigh, 2 agents | 5/6 | 7.4 | 10 | 1 |

Raw run summaries and probe output remain in [lab/evidence/2026-12/](lab/evidence/2026-12/). The December 3–5 experiment, its tooling and its report remain in [lab/](lab/).
