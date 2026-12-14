---
name: upstream-pr-omlx
description: "Prepare a narrowly scoped, reproducible oMLX contribution from a verified local fix; adapt upstream-pr practice to native Apple Silicon inference."
disable-model-invocation: true
metadata:
  opencode/autoinvoke: "false"
---

# Upstream PR: oMLX

Read current upstream [CONTRIBUTING.md](https://github.com/jundot/omlx/blob/main/docs/CONTRIBUTING.md), AGENTS.md, TESTING.md, relevant issue/PR history and native build instructions before any contribution. If usr's upstream-pr skill is available, read it and apply its general principles; this file supplies the hardware-specific procedure and is self-contained. Upstream rules take precedence. Do not invent a Docker reproduction for Metal/MLX hardware behavior.

- Confirm the defect or improvement still exists on current upstream main, search existing issues/PRs and discuss substantial work as upstream requires. Avoid duplicate work; prefer collaborating with an existing contributor. Do not resubmit another contributor's PR as ours.
- Create a topic branch from current upstream main, not the lab integration branch. Extract only the coherent fix and necessary tests/docs, preserve licenses and authorship. No lab settings, unrelated patches, broad refactors or benchmark dumps. Review every line; explain mechanism and tradeoffs.
- Reproduce on native Apple Silicon: exact upstream and patch SHAs, macOS/chip/GPU/RAM, Python/MLX versions, model/drafter revisions, quant and effective sampling, context, kernel/acceleration, cache and concurrency settings. Use upstream make dev (full Xcode/Metal when needed) or documented equivalent. Separate portable unit checks from actual hardware proof.
- Provide the smallest runnable command or self-contained Python/API/MLX reproducer using public fixtures or a public model; no private source or session data. A synthetic allocation test can be the first oracle but cache/scheduler/inference changes also need representative real-model checks. Show red before / green after for bugs; test ownership, lifetime, numerical or token parity as appropriate, multi-row/continuation/restore and cancellation where affected. Measure paired before/after against upstream main on identical hardware and inputs, including latency, throughput, memory, repetitions, cache/warmup and regressions; report limits. Rebuild changed kernels.
- Run targeted upstream tests first, then upstream's required default suite for code changes and other applicable contribution checks within authorization. Comprehensive/full workloads remain manual-only; if the required gate is not authorized or hardware unavailable, leave the PR packet unsubmitted and state what remains. Follow Black/Ruff and upstream UI/screenshot rules when relevant.
- Prepare a concise draft PR packet: issue, root cause, minimal diff, reproduction, table of measurements, exact test commands, failures/untested paths and related links. **Upstream explicitly requires the human contributor to personally write the 1–3 sentence TL;DR, and forbids AI-written TL;DRs.** Leave it blank/marked required in the local packet; never check the human-authorship box or publish a placeholder. Request the owner's own TL;DR and explicit publication authority before opening a PR; AI may translate only as upstream permits. No automated issue/PR posting or impersonating a human.
- After authorized submission, respond to reviews with evidence and preserve focus; no unrelated integration branch changes. Track upstream merge SHA and replace our equivalent local patch after verifying parity. A rejected/parked upstream proposal may remain in our accepted integration only if still justified and maintainable.

**Done:** clean upstream-main-based topic branch, independently reproducible native proof, truthful PR packet and clear publication status. Prefer few excellent contributions over many speculative PRs.
