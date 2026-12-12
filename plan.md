# Qwen4 on M1 Max: minimal local coding setup

## Objective

Get the fastest practically useful Qwen4-35B-A3B coding setup on my MacBook Pro (M1 Max, 24-core GPU, 64 GB unified memory), capable of nontrivial, multi-turn coding sessions with concurrent subagents. Execute on the Mac, not just in a research report. Accept a modest accuracy loss for a substantial improvement in useful throughput or responsiveness.

This supersedes the initial concurrency experiment. Its results, limitations and reproducibility material remain in [lab/REPORT.md](lab/REPORT.md), [lab/README.md](lab/README.md) and Git history. Do not repeat the entire experiment or expand the lab into a product.

## 1. Architecture: oMLX + Pi, nothing more

- One native arm64 oMLX server, one shared Qwen4 target model, loopback OpenAI-compatible endpoint. All agents use that endpoint; no cloud inference or fallback.
- Pi is the everyday entrypoint, owns tools, interactive sessions, continuation and compaction. Use an explicit local provider/model and standard Pi configuration. Preserve real repository instructions and appropriate tools; do not carry benchmark-only restrictions into everyday coding.
- Use a maintained existing Pi subagent extension (evaluate Pi's own parallel subagent example first). Independent Pi processes are fine. Reuse ordinary session facilities; do not invent a persistent worker pool, scheduler, RPC proxy or orchestration protocol. Parent waiting for children must not block inference capacity. Bound fan-out and active requests, support cancellation, give mechanics separate worktrees where needed, and keep scouts read-only.
- Do not re-enable pi-subagent-bridge or overwrite global Pi settings. Check existing usr conventions and use an opt-in local configuration. Verify that the extension selects the local model for every child and does not silently fall back to another provider.
- This repository should ultimately be little more than a short README, pinned versions, native oMLX/Pi configuration and, only where necessary, a small idempotent setup script. No qwen4 CLI, daemon of our own, dashboard, framework, elaborate configuration schema or custom inference kernels. Use oMLX and Pi commands directly. Historical lab tooling stays outside the normal execution path; reuse what is useful rather than expanding it.

## 2. Refresh upstream and establish a working baseline

Check actual current releases, source and CLI help before selecting anything:

- [oMLX](https://github.com/jundot/omlx) — investigate 0.8.6rc1 or newer and current upstream tip, DFlash, Lightning MTP, concurrent decode/prefill improvements and native Metal kernels. Determine whether the existing PR #5981 fork is still necessary. Prefer unmodified upstream and prebuilt distributions when equivalent.
- [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B), [oQ4e](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp), [oQ3e](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ3e-mtp), [DFlash candidate](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2). Verify availability, revisions, quant metadata, tokenizer/template compatibility, drafter format and actual M1 support. These are candidates, not validated defaults.
- [Pi](https://github.com/earendil-works/pi), current provider configuration and existing subagent implementations.
- Briefly check llama.cpp as an alternative if it has credible Qwen4 advantages on this hardware. Do not turn backend selection into a separate campaign; test a competing backend only if evidence suggests a material win.

Pin actual chosen software, checkpoints and extension revisions. Reuse existing artifacts and content-addressed downloads. Check available disk and adequate AC power before setup; measure on an idle GPU in High Power mode with a charger that sustains load. Avoid changing OS/Metal wired-memory or swap limits. Keep unrelated processes and working trees intact.

The December 3–5 measurements are a useful baseline, not proof of today's optimum. The original sweep actually used high reasoning effort: 1/2/4 lanes achieved 22.2/31.9/24.4 verified tasks/hour and accepted 15/16, 16/16, 12/16 respectively. A later two-lane native-low BF16 run achieved 46.7 tasks/hour (8/8 automatic acceptance); FP16 improved prefill but produced more tokens, essentially identical batch time and additional scout rubric failures across a small sample. Memory was not the limiting factor in those runs. Fresh prefill and compaction were expensive. The 48K comparison was power-confounded, and the old MTP result is not transferable to new speculative paths.

Bring up the updated stack and prove streamed tool calls, tool-result replay, real edits/tests, and native reasoning controls. Inspect actual request/template rendering: generic Pi thinking labels previously caused Qwen4 to run at high effort unintentionally. Start from native low effort, existing oQ4e/BF16 reference, 32K total context and 8K response ceiling; these are starting points only. Confirm all required kernels load and that reported settings are actually applied.

## 3. Find the performance/quality sweet spot

Use a bounded, staged search rather than a full Cartesian sweep. Reuse the existing lab speed probe or a small equivalent. Keep model/template/sampling/task inputs and host conditions comparable; record cold and warm cache behavior separately.

First screen these four target configurations, subject to availability and supported kernels:

| Weights | Activations | Purpose |
| --- | --- | --- |
| oQ4e | BF16 | Reference |
| oQ4e | FP16 | Faster arithmetic candidate |
| oQ3e | BF16 | Lower weight traffic candidate |
| oQ3e | FP16 | Combined candidate |

Weight quantization and activation precision are separate knobs. BF16 is not a requirement; the previous FP16 result is limited evidence, not a veto. Prefer sensitivity-aware mixed-precision checkpoints; do not assume fewer bits guarantees faster inference. Check correctness of tool calling and basic task behavior before spending time on a candidate. Screen prefill and decode at representative short/long prompts and cached tool continuations. Record actual resident memory and peak runtime footprint including drafter, PLE and cache, not active parameter count alone.

Next qualify current speculative decoding on the strongest candidates: no speculation, supported Lightning MTP and DFlash. Verify actual activation, draft acceptance, target verification, and batching at 1/2/3/4 concurrent requests. Do not infer concurrent performance from single-stream figures or M5 Ultra benchmarks. Retest a discarded precision candidate with the winning speculative path only if a credible interaction warrants it.

If needed, try one cheap bottleneck-driven adjustment: resident versus SSD-backed PLE, prefill scheduling, or supported cache precision. Do not prioritize M5-only native INT8 tensor paths on M1. Verify that Qwen4 cache quantization is actually implemented and active before testing; omit unsupported/no-op switches. Do not chase experimental features without a plausible payoff.

Shortlist at most two configurations for the real coding comparison, plus the reference when needed. Reuse existing checkpoints and avoid repeated large downloads where possible. No exhaustive sampler/quantization search.

## 4. Qualify real concurrent coding

The previous planted one-line fixes with already failing tests are smoke tests, not evidence of nontrivial agentic capability. Freeze a compact representative task set from real repositories: cross-module scout diagnosis with precise evidence, a historical bug, a multi-file mechanic change, and a change requiring new regression tests. Include actual code/tool history and several tool turns; keep reference patches and evaluator checks out of the agent workspace. Use disposable checkouts, independent verification, same prompts/snapshots/budgets, and matched runs. Do not rescue evaluated submissions.

- Compare the shortlisted settings at two and four active agents, with one-agent baseline and three if useful to find the knee. Verify actual simultaneous inference rather than just process counts. Select the best concurrency, not the largest number; two is the known reasonable starting point.
- Check 32K vs 48K context on the promising configuration; test 64K only if real long-history use and memory headroom justify it. Distinguish fresh prefix from cached continuation, including compaction costs and output headroom. Prefer concise stable tool schemas, targeted reads/search and bounded shell/test output. Keep scout reports concise (roughly 200–350 words, 3–6 useful file:line references, no repeated summary) without omitting required findings; test scout no-thinking only if it preserves usefulness.
- Run a genuine 30–60 minute interactive Pi session with concurrent delegated scouts/mechanics, multiple user turns, code changes, independent tests, cancellation and resume. Ordinary Pi commands must suffice. Do not claim success merely from launching four processes or completing a synthetic prompt.
- Count all attempts, failures, retries, compactions, timeouts and repair effort. Report verified tasks/hour from first dispatch through final external checks, first-attempt acceptance, per-role latency, first useful tool action, prefill/decode and cache reuse, actual overlap, memory pressure and new swap. Retain compact evidence and exact pins; distinguish raw throughput from useful work. Stop unstable conditions.

Decision rule: maximize verified useful work/hour subject to acceptable quality, responsiveness and stability. As an indicative tradeoff, a 25–30% improvement in useful throughput or responsiveness can justify a few percentage points lower first-attempt success, provided correctness under independent verification, tool reliability and repair burden remain acceptable. This is a preference, not a statistical claim or rigid threshold; a tiny sample cannot resolve a few percentage points. Inspect failures and rerun meaningful ambiguous comparisons; reject systematic correctness regressions, invalid tool calls or persistent pressure/starvation. Do not manufacture certainty or tune indefinitely. Freeze the decision criteria and task rubric before scoring, and report limitations.

## 5. Deliver and stop

Choose one everyday configuration: exact target quant, activation dtype, speculation mode/drafter, reasoning effort, context/output limits, cache settings and concurrency ceiling. Keep a known-working reference/rollback pin without exposing a menu of tuning profiles to the user.

Document the shortest reproducible install/configure/start sequence using oMLX and Pi directly, followed by ordinary Pi invocation and a subagent delegation example. No new CLI. Verify fresh setup, local-only provider routing, continued sessions and the nontrivial concurrent coding workflow. Record why the winner was chosen, actual measured tradeoffs, unresolved constraints and any unsupported features. Keep historical evidence intact and update TODO as work closes.

If the machine cannot meet the desired throughput or quality, ship the simplest stable setup and report the limitation rather than building more infrastructure. The deliverable is a useful local coding environment, not another benchmark platform.
