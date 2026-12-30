# Refresh and optimize

Invoke [refresh](../.agents/skills/refresh/SKILL.md) explicitly. Each cycle first improves the known-good baseline, then explores promising technologies and our own optimizations. The roadmap establishes the small reusable gates; this document owns durable procedure. No scheduled monitor or automatic release promotion.

## Accepted oMLX integration

Use the existing [laputa-systems/omlx](https://github.com/laputa-systems/omlx) fork of [jundot/omlx](https://github.com/jundot/omlx). Establish a dedicated branch named `qwen4-integration` as the canonical accepted tip for this lab. Preserve existing branches and other consumers; do not repurpose fork main blindly. The fork is an integration surface we maintain, not a prohibition on divergence. Aim for a small, reviewable delta over upstream and upstream the best original work.

- Start from the exact accepted commit in [the pins](../lab/config/pins.json) and reproduce the existing native build including kernels and grammar. Record upstream base, local commits, dependency/artifact hashes and baseline metrics. Verify the fork is writable and branch ownership before pushing; don't overwrite an existing branch or force-push.
- Each cycle stage upstream release/main refresh, merged changes and safe fixes on a separate candidate branch/worktree. Review upstream changes against the carried patch set; avoid double-applying squash merges (compare patch equivalence and behavior). Preserve authorship, review conflicts and retire redundant patches. Compare to the previous accepted artifact. Only qualified changes fast-forward the accepted branch; use a merge/revert when necessary rather than rewriting its public history. Keep experimental refs off integration. Reference/candidate runtime and cache namespaces isolated; only one target loaded at a time.
- For unmerged PRs fetch exact head and dependencies, inspect tests and diff, apply on isolated baseline. Keep source PR URL, commit, patch provenance, rationale, acceptance proof and upstream/removal trigger in receipts. Review interactions before combining winners. For our fixes use topic branches; integration is not the branch to submit upstream. See [upstream-pr-omlx](../.agents/skills/upstream-pr-omlx/SKILL.md).
- The lab pins the exact accepted integration SHA and reproducible native build artifact. Establish minimal source-build path using upstream tooling; reuse cached build artifacts and existing setup/launcher. Support checkout of an earlier accepted SHA/artifact and settings, including cache compatibility, without losing sessions. A failed candidate cannot change the accepted tip. Qualify the artifact, push the accepted fork commit, update the lab pin and verify the shipped launch. Retain the prior working pin on failure and report the discrepancy. Do not make an alternative engine the default without actual superiority.
- For dependency changes, resolve the candidate in isolation and review the full runtime delta. Regenerate `omlx.lock` with `uv pip freeze --python VENV/bin/python` excluding only the local `omlx @ file:` line. Keep all Git revisions exact. Rebuild from the lock before promotion.
- Native build/hardware proof is required for performance promotion; if unavailable, prepare changes and mark unqualified. No custom CI platform, package manager, scheduler or benchmark database. A maintained fork and small lab-owned upstream patches are explicitly in scope.

## Source radar

Date events/updates and record exact commits or revisions, including coverage limits (X indexing is incomplete). Search since previous receipt, and changes since current pins. Paginate GitHub results or narrow windows; revisit relevant old issue comments. Check actual ancestry and linked PRs, source diff, tests, hardware, sampling and license. Social claims are discovery, not proof.

| Source | Focus |
| --- | --- |
| [oMLX](https://github.com/jundot/omlx) [issues](https://github.com/jundot/omlx/issues) [PRs](https://github.com/jundot/omlx/pulls) [discussions](https://github.com/jundot/omlx/discussions) [releases](https://github.com/jundot/omlx/releases) | Muse Glimmer, Qwen4/qwen4_exp, QSA/GDN, PLE/n-gram, DFlash/MTP, scheduling/prefill/batching, prefix/SSD cache, allocation/copy/restore, quantization, grammar/tool streaming, Apple Silicon/Metal |
| [MLX](https://github.com/ml-explore/mlx), [mlx-lm](https://github.com/ml-explore/mlx-lm), [mlx-vlm](https://github.com/Blaizzy/mlx-vlm) | Kernels, cache semantics, compatibility; trace vendored implementations |
| [Meta](https://huggingface.co/meta-models), [Qwen](https://huggingface.co/Qwen), [MLX Community](https://huggingface.co/mlx-community), [ukisai](https://huggingface.co/ukisai), [RadixArk](https://huggingface.co/RadixArk), [Inco](https://huggingface.co/incoai) | Model/drafter revisions, quant fidelity, efficient reasoning |
| [Oxil](https://github.com/zach0028/oxil), [Rapid-MLX](https://github.com/raullenchai/Rapid-MLX), [Splash-M1](https://github.com/timlikesai/splash-m1), [mlx-serve](https://github.com/ddalcu/mlx-serve), [llama.cpp](https://github.com/ggml-org/llama.cpp) | Alternative implementations addressing a measured bottleneck/capability gap |
| [FX](https://github.com/laputa-systems/fx) (upstream [fazxes](https://github.com/vercel-labs/fazxes)), profiles/subagents | Native roles, templates, session/resume, worktree handoff, headless ask, local-only provider specialization |
| [DoSA++](https://www.alphaxiv.org/abs/2612.dosa-plus-plus-sparse-attention) and native sparse indexers | [Screen](../lab/evidence/refresh/2026-12-22-indexing.md). Revisit for an XSH-competitive local model with compatible scoring and a measured indexing bottleneck. |
| X/Twitter, Reddit r/LocalLLaMA, technical blogs/papers | Find emerging work, verify with primary source |

Each cycle search both X and Reddit over the receipt window for the daily model and leading challenger with oMLX, `DFlash MLX`, and the leading bottleneck (for example `Apple Silicon QSA prefill`). Check recent posts and technical replies in r/LocalLLaMA and r/LocalLLM, and verified contributor accounts on X. If direct search is blocked, try dated `site:x.com` and `site:reddit.com` searches. Record queries, dates, links and leads or explicit gaps separately for each source. Trace leads to code, model revisions or reproducible measurements before screening.

### Contributor radar

Follow authors, maintainers and reviewers, including public technical posts, cross-repo commits, PRs, issue diagnoses and model work. For example `gh search prs --author joshuaswarren --updated '>=YYYY-MM-DD' --limit 100` and `gh search prs --repo jundot/omlx --updated '>=YYYY-MM-DD' --limit 100`; paginate or narrow windows as needed. Expand the small roster on repeated substantive contributions, prune stale entries, and verify public account links rather than infer identities. Reputation increases discovery priority, not acceptance.

| Handle | Why follow |
| --- | --- |
| [jundot](https://github.com/jundot) | oMLX maintainer; design, implementation, review and release decisions |
| [joshuaswarren](https://github.com/joshuaswarren) | Owner-identified high-signal local AI contributor; cache/memory work with targeted measurements/tests; [#6419](https://github.com/jundot/omlx/pull/6419) |
| [zach0028](https://github.com/zach0028) | Oxil specialized Qwen4 kernels, TQ4 and batching evolution |
| [Ryuchen](https://github.com/Ryuchen) | Provisional, track Apple Silicon kernel work |
| [tc3oliver](https://github.com/tc3oliver) | Provisional, track cache and scheduling work |
| [DT-HJ](https://github.com/DT-HJ) | affine8 QSA kernels ([#6079](https://github.com/jundot/omlx/pull/6079)), NVFP4 KV ([#6809](https://github.com/jundot/omlx/pull/6809)), M5 INT8 prefill |
| [suntp](https://github.com/suntp) | Long-context and concurrent QSA memory ([#6491](https://github.com/jundot/omlx/pull/6491), [#6527](https://github.com/jundot/omlx/pull/6527)) |
| [avifenesh](https://github.com/avifenesh) | Batch cache memory and DFlash verification ([#6666](https://github.com/jundot/omlx/pull/6666), [#5958](https://github.com/jundot/omlx/pull/5958)) |
| [siloar](https://github.com/siloar) | Wide speculative verification and ContextCopy ([#6161](https://github.com/jundot/omlx/pull/6161)) |
| [parasew](https://github.com/parasew) | Singleton QSA recovery ([#6798](https://github.com/jundot/omlx/pull/6798)) |
| [ukisai](https://huggingface.co/ukisai) | Swift-Qwen4 efficient reasoning/checkpoints |

### Initial discovery seeds

Revalidate status and exact revisions at execution; not promises or a static backlog. Do not rerun rejected experiments absent new evidence.

| Seed | Status / cheapest decisive question |
| --- | --- |
| [#6419](https://github.com/jundot/omlx/pull/6419), [#6325](https://github.com/jundot/omlx/issues/6325) | **Integrated** (`d476a3ab`, cherry-picked `ef4a2519` + `5535493e`) on `qwen4-integration`: 16/16 unit tests pass, -1.0 GB continuous peak footprint at 64K (`26.0 → 25.0 GB`), 4/4 needles, 2-lane multi-row safe. R8-01 re-carried `7f449705` over 0.8.8 at `5a4b2262` with identical stable patch ID and 16 passing extraction tests. Drop local cherry-pick once merged upstream. Watch remaining #6325 decode-growth copy item. |
| [v0.8.6rc2](https://github.com/jundot/omlx/releases/tag/v0.8.6rc2) / `main` | **Integrated** via `main @ 56c40681e21f` (skips raw `rc2` which had 4-lane DFlash `KeyError: 2` [#6410](https://github.com/jundot/omlx/issues/6410)). Delivered +22% short/cached decode, +13–18% 64K decode, +5% 8K prefill. Superseded by `v0.8.8` (`9e7ef070`); see R8-01. |
| [#6271](https://github.com/jundot/omlx/discussions/6271), [#6391](https://github.com/jundot/omlx/pull/6391), [#6278](https://github.com/jundot/omlx/pull/6278), [#6377](https://github.com/jundot/omlx/pull/6377), [#6399](https://github.com/jundot/omlx/pull/6399) | `#6391` (`ea5ce503`) and `#6278` (`df84c82b`) passed unit tests / 2-lane safety; deferred to upstream merge to keep fork delta minimal. `#6377` (`a93dc2e9`) **rejected** for Qwen4-35B-A3B (`0` cached tokens on 9.8K shared 2-scout prompt; retry if hybrid GDN/QSA boundary reuse lands). `#6377`'s goal is now met upstream by the maintainer's [#6465](https://github.com/jundot/omlx/pull/6465), verified on 0.8.8 with 8,192 cached tokens on the second 9,064-token scout request. `#6399` merged Dec 15 and is in `v0.8.8`. `#6278` is a draft with a new head (`6ab66900`). Use `scheduler-8k` to revisit delivery gaps and short-request blocking before a long mixed run. `#6271` remains primary serving bottleneck. |
| [#6383](https://github.com/jundot/omlx/pull/6383), [#6381](https://github.com/jundot/omlx/pull/6381) | Auto-closed by upstream TL;DR bot (not technical rejection); `#6383` skips masked QSA prefill tiles on M1 Max (verify applicability on the current M5 Max host). Screen first next cycle even if closed. Check applicability and numerical parity separately for QSA tiles and #6381 GDN FP16 decay, then compare matched `c2-8k` cold prefill and needle accuracy. Stop on divergence or inactive paths. |
| [#5986](https://github.com/jundot/omlx/issues/5986) | QSA KV quantization: affine4/affine8 merged in [#6015](https://github.com/jundot/omlx/pull/6015) and [#6079](https://github.com/jundot/omlx/pull/6079), both in `v0.8.8`. Test in R8-02. |
| [Swift oQ4e](https://huggingface.co/mlx-community/Swift-Qwen4-35B-A3B-oQ4e-mtp) (`9e870f37`), [Adaptive-Looped Qwen4](https://huggingface.co/rapid-mlx/Adaptive-Looped-Qwen4-35B-A3B-4bit-MLX) (`83f77bb0`) | Both updated Dec 13. Prioritize in the next coding/capability Scenario cycle (need ~20 GB download + multi-task `shck` grading). |
| [Oxil](https://github.com/zach0028/oxil) (`0.1.3` @ `5ee1555`) | Landed Qwen4 PLE NVMe offload (`fb9b3a8`, -10.7 GiB RAM) on Dec 13. v0.2.x advertises continuous batching; confirm the Qwen4 path in R8-08. |

### Decision-model radar

Track [Cloudflare Clef releases](https://huggingface.co/Cloudflare), Jundot's native decision-model quantizations, oMLX SystemOne/Decisions discovery, engine and scheduler changes, Clef 2 Qwen4 compatibility, and compact D3/native alternatives. Watch for head-preserving quantization, calibrated typed outputs, low warm latency and shared-server residency without disturbing coding agents. See the immediate decision-model spike in [roadmap.md](roadmap.md); re-screen only on meaningful new evidence, not every new quant upload. Native decisions must never be mistaken for chat fallback or used as deterministic verification.

### Upstream watches

- **oMLX:** [jundot/omlx#6271](https://github.com/jundot/omlx/discussions/6271) matters while overlapping decode is slow. Archive the Qwen4 affine8 result with its original model.
- **FX:** follow upstream releases and keep the `laputa-systems/fx` delta small.
- **Oxil:** look again when batched speculative decoding or prefix reuse improves. [R8-08](../lab/evidence/refresh/2026-12-22.md#r8-08-oxil) confirmed batching but lost both pairs.
- **Neutrino:** [Neutrino-2](../lab/evidence/refresh/2026-12-24-neutrino.md) was not adopted. Repeat its two role runs only for a version that sends valid FX shell calls.

## Experiment pyramid and economics

Adapt usr test-pyramid/bench-pyramid: cheap, relevant gates by default; costly proof deliberate. Rank impact, confidence, cost-to-decision, regression risk and maintainability. Prefer direct bottleneck fixes and independent oracle over raw speed. Reuse immutable downloads/builds and matched reference observations within a session; invalidate when inputs/host drift. Change one factor until interactions matter. Batch compatible tests; serialize GPU trials. Distinguish build/setup/teardown and inference cost.

Proposed ceilings, not measured costs or compulsory runs:

| Tier | Purpose | Ceiling per condition | Existing primitives (check help and select only affected work) |
| --- | --- | --- | --- |
| Edit | Static, focused unit/contract, patch applicability, allocation or selector oracle | 60s excluding initial build | `sh -n setup.sh`, `python3 -m pytest -q lab/test_grading.py lab/test_runner.py lab/test_telemetry.py` with dependencies; targeted upstream tests |
| Change | Real small API/tool round-trip, cold/warm prefill/decode, cache/alloc, cancel or mixed request | 3 min | `python3 lab/serve_probe.py MODEL --lanes 1 --tokens 2000 --decode-tokens 128 --label ID`; `python3 lab/c2_probe.py MODEL --tokens 8000 --label ID --sample-interval 1` |
| Scenario | Named difficult task, long context, concurrency or sustained integration needed to decide promotion | 20 min, longer only explicit | `python3 lab/c2_probe.py MODEL --tokens 64000 --concurrent-short --sample-interval 1` or isolated [XSH qualification](roadmap.md#xsh-qualification) |
| Full | Exhaustive matrices, multi-hour soak, comprehensive qualification | Manual-only explicit named request | Existing full workloads; never default, alias or fallback |

Proposed normal cycle budget: 60 minutes active Mac experiment time, excluding explicitly approved initial downloads/builds. Aim for 5–10 cheap screens if enough valuable hypotheses; no quota. Reserve Scenario time for best 1–2 candidates/required promotion checks. Stop on budget or definitive result; park expensive proofs. Do not silently spend 20 min per candidate because a runner defaults to it. Use short targeted upstream default tests when appropriate; if a required upstream gate exceeds authority, mark contribution not ready.

Attest actual process/build, model/drafter, native kernels/effort, settings and cache identity. Use same prompts, actual token counts, cache state, tool budgets and host. Adequate AC (≥60W, not diagnosed 30W), High Power, idle GPU, bounded CPU loads, free disk. Use paired/reversed comparisons for noise; absolute contaminated timings don't pass. Measure cold/warm TTFT, decode/inter-token and aggregate useful work, short request during long prefill, actual contexts, cache hits/draft acceptance, sampled peak footprint/pressure/swap and SSD traffic where relevant. Distinguish snapshots from peak. Record setup cost and all attempts, timeouts, compactions, retries, repair and independent grading.

Promotion: affected behavior and safety gates pass; speed-only change needs reproducible material gain (initial heuristic ≥5% or meaningful absolute latency/headroom reduction beyond noise), no material regression elsewhere. Correctness fixes need not be faster. Lossy/model/capability change requires independently verified representative coding; previous 25–30% useful throughput for modest quality loss is a preference, not a universal threshold. Small samples cannot prove small accuracy deltas. Reject systemic wrong code, invalid tool calls, corrupt cache, sustained pressure/new swap or starvation. A promising micro result earns real workload evidence, not automatic promotion. No hardware → research/portable checks only.

## Evidence and handoff

Write a short dated receipt `lab/evidence/refresh/YYYY-MM-DD[-N].md` with scan window UTC, coverage limits, source events/SHAs, contributor findings, reference fork/upstream/lab/artifact pins and environment; candidate hypothesis, exact commands, tier/budget, actual timings and metrics, validity, failures/skip, disposition (promoted/rejected/blocked/deferred/inconclusive/promising) and retry trigger; separate baseline and winner commits, rollback proof and remaining gaps. Use existing JSON/JSONL formats for raw metrics. Keep raw bulk logs untracked where appropriate; commit sufficient compact evidence. Update roadmap Status in place, README only for shipped behavior; durable watchlist here, not duplicate logs/tickets. No prior chat needed.
