# Qwen4 coding on an M1 Max

Local Qwen4-35B-A3B for coding with Pi, served by one oMLX process on this MacBook Pro (M1 Max, 24-core GPU, 64 GB). Nothing leaves the machine.

## Setup

```sh
./setup.sh
```

It installs the pinned oMLX 0.8.6rc1 formula from the `jundot/omlx` Homebrew tap with the custom kernels and grammar support, downloads the two pinned checkpoints into `~/.omlx/models`, and writes their entries in `~/.omlx/model_settings.json`. It also ensures the pinned Pi 1.10.0 runtime and its pi-subagents 0.90.0 dependency are installed through `sh sync tools pi` in `~/usr`; it never uses `pi install` or npm. Rerunning it changes nothing. It refuses to continue if `omlx --version` is not 0.8.6rc1, or if the Pi runtime is not 1.10.0 with pi-subagents 0.90.0. It needs about 34 GB of disk, Homebrew, `uv` (for `uvx`), `jaq` and, unless that Pi runtime is already installed, an `~/usr` checkout.

## Start the server

```sh
make serve
```

It starts `omlx serve` in the background on `127.0.0.1:8000` with the pinned serving settings, waits for the endpoint, and returns. Running it again is a no-op. The model loads on the first request, which takes about 20 seconds; the server then holds about 37 GB. `make status` reports it, `make stop` stops it, and `~/.omlx/logs/serve.log` has the server output. [bin/serve](bin/serve) holds the exact command.

## Use Pi

```sh
cd /path/to/project
/path/to/qwen4/bin/pi
```

`bin/pi` starts the server if it is not already up, points `PI_CODING_AGENT_DIR` at [pi/](pi/) instead of `~/.pi`, and runs the installed Pi 1.10.0. Global Pi settings are untouched. That directory sets the local model, low reasoning effort, a 48K context with an 8K reply limit, and no skills. Its subagent settings allow only `omlx/*` models, cap every child at low effort, and allow one asynchronous run of at most two children; the parent can keep generating alongside them, for three concurrent requests against the server's limit of four. `pi -c` continues the last session in a directory.

Two child agents are defined in [pi/agents/](pi/agents/): `scout` reads and reports, and `mechanic` edits and tests. [pi/AGENTS.md](pi/AGENTS.md) names those two to the parent, so it does not ask for the nonexistent `general` agent. Ask for them by name:

> Run two scout subagents in parallel: one traces how X is parsed, the other finds the tests for it. Then have a mechanic fix Y in a worktree and add a regression test.

A mechanic launched with `worktree: true` runs in a temporary Git worktree that pi-subagents removes when it finishes. The patch is kept at `worktree-diffs/step-0/task-0-mechanic.patch` under the run's async directory, and `handoff.json` names the same path. Apply it with `git apply <patch>` rather than looking for the removed worktree or copying files by hand.

## Pins

| Component | Version |
| --- | --- |
| oMLX | 0.8.6rc1, Homebrew `jundot/omlx/omlx --with-custom-kernel --with-grammar` |
| Target | [mlx-community/Qwen4-35B-A3B-oQ4e-mtp](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp) @ `b2ba2a33a33b9885ec2795ad418bcf54735499d1` |
| Drafter | [RadixArk/Qwen4-35B-A3B-Dflash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2) @ `162f0a55c9d0649a91eaf7d4514df15f6c5c95c8` |
| Pi | 1.10.0 from the usr pi-build runtime, with pi-subagents 0.90.0 |

Settings: FP16 activations, DFlash speculation, MTP off, low reasoning effort, 49,152-token context, 8,192-token replies, temperature 1.0, top-p 0.95, top-k 20, two concurrent agents.

**Rollback:** the same checkpoint with `activation_fp16_enabled: false` and `dflash_enabled: false` in `~/.omlx/model_settings.json`, which is the BF16 reference below.

## Why this configuration

Measured December 11–12, 2026 on AC power in High Power mode. Another project's tests kept the CPU busy throughout, so configurations were compared back to back.

**Coding.** Six frozen historical tasks from pytest-parallel ([lab/coding/](lab/coding/)). Four mechanics are judged by the hidden reference tests plus a check that the new tests fail on the old code. Two scouts are graded by hand against a rubric. Tasks/hour counts accepted tasks over agent time plus grading time.

| Configuration | Accepted | Tasks/hour | Compactions | Timeouts |
| --- | --- | --- | --- | --- |
| oQ4e FP16 + DFlash, low, 2 agents, 32K | 6/6 | 16.7 | 1 | 0 |
| **oQ4e FP16 + DFlash, low, 2 agents, 48K** (default) | 6/6 | 14.1 | 0 | 0 |
| oQ4e BF16, low, 2 agents, 32K | 6/6 | 14.6 | 1 | 0 |
| oQ4e BF16, low, 2 agents, 48K | 5/6 | 10.0 | 1 | 1 |
| oQ4e FP16 + DFlash, low, 1 agent | 6/6 | 11.7 | 2 | 0 |
| oQ4e FP16 + DFlash, low, 4 agents | 5/6 | 11.8 | 3 | 1 |
| oQ4e FP16 + DFlash, xhigh, 2 agents | 4/6 | 6.2 | 9 | 2 |
| Swift 4-bit FP16, low, 2 agents | 5/6 | 11.3 | 5 | 1 |
| Swift 4-bit FP16, xhigh, 2 agents | 5/6 | 7.4 | 10 | 1 |

- **Two agents** are the knee. One agent leaves the GPU idle between tool calls, and with four the multi-file task ran out of its 20-minute budget. In interactive use the generating parent is a third request, still under the server's four-request limit. A closure probe ran two scouts while the parent answered, and oMLX logged a three-sequence batch; both scouts reported `omlx/Qwen4-35B-A3B-oQ4e-mtp:low`. The subagent config allows one async run of two children, so a second batch waits for the first.
- **FP16 with DFlash** beat BF16 in both matched pairs. It finished the multi-file task every time in 773–788 seconds; BF16 took 982 seconds once and timed out once. Scout quality did not drop.
- **48K context** removed compaction at about the same agent time (1,044 s against 980 s), so it is the default for long interactive sessions.
- **xhigh effort** costs more than it returns: three to five times longer short tasks, many compactions, and more timeouts on both checkpoints.
- **Swift** ([ukisai/Swift-Qwen4-35B-A3B-MLX-4bit](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-MLX-4bit) @ `128dfe69b4d6847795f60bc70ebced8ba08907c9`) is the fastest raw checkpoint, at 75 tok/s single-stream, but never finished the multi-file task. It also needs two workarounds:
  - Its MTP shard does not load in oMLX, so it has to be served without that shard.
  - Under BF16 activations it misses the fused hyper-connection kernels and runs at about 15 tok/s. FP16 activations restore them.

**Serving.** [lab/serve_probe.py](lab/serve_probe.py) times concurrent short prompts and 768-token code generation, with the prefix cache cleared before each fresh-prefill measurement. Seconds for a batch of 1, 2 and 4 lanes:

| Configuration | 1 | 2 | 4 | Fresh prefill |
| --- | --- | --- | --- | --- |
| oQ4e BF16 | 22.6 | 36.7 | 57.3 | 520 tok/s |
| oQ4e FP16 | 25.1 | 33.0 | 49.2 | 680 tok/s |
| oQ4e FP16 + DFlash | 19.2 | 32.7 | 50.8 | 630 tok/s |
| oQ4e BF16 + MTP | 20.4 | 36.2 | 101.7 | — |
| oQ3e FP16 | 21.0 | 34.7 | 52.1 | 650 tok/s |

- **MTP** helps a single stream but collapses under concurrency, so it is off.
- **DFlash** helps a single stream, which is where the interactive parent agent spends its time, and is neutral at 2–4 lanes.
- **oQ3e** saves 6 GB but is not faster, so it is not used.

**Not pursued.**
- [mlx-serve](https://github.com/ddalcu/mlx-serve) 26.12.2 runs this oQ4e pack and its MTP head, and served Pi with two native subagents at 48K context. On the same code prompts it was slower than this oMLX setup: about 80 tok/s single-stream and 58 tok/s aggregate for two concurrent requests, against 90 and 95 tok/s. It serves the pack without the separate DFlash2 drafter, which needs its `qwen4_exp` plugin. Its 1M-token, eight-user numbers were measured on an M5 Max and do not say what an M1 Max can hold.
- The earlier oMLX fork carrying [jundot/omlx#5981](https://github.com/jundot/omlx/pull/5981) is unnecessary: the PR was closed, and upstream 0.8.6rc1 decodes at about 49 tok/s at 24K.
- llama.cpp still has Qwen4 DFlash and PLE support only in open pull requests.

**Interactive session.** On December 12, a 30-minute Pi session on this setup took on an open pytest-parallel ticket (PAR-17) in a scratch clone, over seven turns:
- Two parallel scouts found that an earlier merge had already fixed the bug, and the parent confirmed it with a reproduction.
- A mechanic wrote a regression test in a worktree. Asking Pi to stop it ended the child process and removed its worktree. After two Ctrl-C presses and `pi -c`, the session picked up with its context intact.
- A second mechanic run landed the test. The parent ran `make lint` (clean) and `make test` (214 passed). A scout then drafted the ticket closure.
- One auto-compaction, at 88% of 48K, went unnoticed in the work.
- An independent check in a fresh clone agreed: the new test passes on the fix and fails twice against the 0.4.0 sources.
- Friction found: the parent first asked for a nonexistent `general` agent before it switched to `scout`, and moving the mechanic's patch into the main tree took about five minutes. [pi/AGENTS.md](pi/AGENTS.md) now names the two agents, and the worktree patch is applied directly with `git apply`.

Raw run summaries and probe output are in [lab/evidence/2026-12/](lab/evidence/2026-12/). The December 3–5 experiment, its tooling and its report remain in [lab/](lab/).
