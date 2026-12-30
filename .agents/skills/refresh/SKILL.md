---
name: refresh
description: "Use for /refresh: update the accepted local coding stack, track upstream and contributors, and rapidly qualify high-value local inference improvements."
disable-model-invocation: true
metadata:
  opencode/slash: "true"
  opencode/autoinvoke: "false"
---

# Refresh

Execute a bounded refresh-and-optimize cycle for the lab. Maximize independently accepted XSH tasks per machine-hour on the current host. Track interactive responsiveness, sustainable context and concurrency. Keep the qualified reference separate from research candidates. Use only the pinned disposable guest for agent evaluations and keep the held-out split sealed. Keep daily use simple: one local oMLX service and the native FX CLI with its profiles/subagents. Read [AGENTS.md](../../../AGENTS.md), [README.md](../../../README.md), [roadmap](../../../docs/roadmap.md), [procedure](../../../docs/refresh.md), the open tickets in [work/tickets](../../../work/tickets) and recent lab evidence. No chat context is required. Actual runtime/model pins come from setup.sh, bin/serve, fx/ and observed execution.

## 1. Refresh the accepted baseline

- Inventory the lab revision and host configuration, accepted oMLX fork tip and upstream base, installed artifact identity, target/drafter, templates, kernel paths, FX profiles/roles/subagents, context, cache and PLE settings. Check dirty trees, other jobs, disk and AC power. Keep a working rollback. Establish scan window from the last completed refresh receipt; first cycle covers seven days, all unresolved relevant items and changes since installed pins.
- Inspect oMLX releases, commits, open/merged/closed PRs, issues, discussions and linked fixes, including updated older threads. Follow issue → PR → merge → release. Follow high-signal contributors and relevant model/engine researchers as specified in the procedure. Verify primary code, tests, license and event dates; no popularity-based promotion.
- Separate obvious safe improvements (correctness, compatibility, supported fixes, retirement of workarounds) from experimental ones. Stage in the fork, run the smallest affected Edit/Change gates, qualify and integrate safe improvements. A release or merged PR alone is not proof of safety on Apple Silicon. Freeze the improved baseline before speculative comparisons. No unqualified pin bumps.

## 2. Optimize against the refreshed reference

Rank by expected real payoff, evidence, Apple Silicon portability, cost to falsify, risk and ongoing maintenance. For each candidate write exact source revision, hypothesis, one changed factor, cheapest decisive oracle, time cap and promotion gate. Try many cheap screens; reject quickly; spend deeper effort only on survivors. Prefer a 90-second real reproducer over a 20-minute coding run when it resolves the same question. Reuse fixtures, immutable artifacts, baseline observations and existing lab tools. Do not construct a Cartesian matrix.

Test upstream PRs, forks, new models/drafters, and our own tightly scoped improvements. For code optimization, first attribute a bottleneck to a concrete allocation, kernel, scheduler or cache path. Make the smallest fix that can be measured, verify old/new behavior, and keep it on an isolated branch until qualified. Apply [upstream-pr-omlx](../upstream-pr-omlx/SKILL.md) for contribution candidates. Do not submit speculative or duplicate PRs.

## 3. Verify by the experiment pyramid

Follow [procedure](../../../docs/refresh.md)'s Edit, Change, Scenario and Full ceilings (adapted from usr test-pyramid/bench-pyramid). Edit/Change are defaults; Scenario must name the unresolved risk and cost; Full is manual-only including indirect calls. Do not run all coding tasks for a serving fix. A microbenchmark or needle retrieval can reject a candidate but cannot establish agentic quality. Lossy cache/model/decoding/effort changes need independent coding oracles; scheduling changes need real mixed-lane latency; cache changes need lifetime/parity/restore checks. Use paired same-host reference/candidate runs; repeat reverse order if near noise. Separate cold and warm cache, startup/build and inference. Record actual settings and token counts, pressure/swap/power, failed/skipped attempts and timing validity.

Research and isolated CPU preparation may parallelize; serialize measured GPU work on the M5 Max. Never load competing large targets to parallelize benchmarking. Preserve reference cache/session history. No source upload, paid inference, cloud fallback, unrelated process termination, global FX or oMLX settings, OS/Metal limits or new orchestration platform. No destructive or outside-scope action. Audit-only and plan-only requests stop at those boundaries; commits/pushes require current execution authority.

## 4. Integrate and report

Maintain laputa-systems/omlx's dedicated accepted integration branch; see procedure for exact promotion/rollback rules. Only verified changes reach its tip. Preserve upstream attribution and drop local patches once upstream equivalents qualify. Keep rejected trials on scratch refs or evidence, not in the integration branch. Pin the lab to the exact accepted source and artifact. Verify the shipped path. Separate safe baseline and experimental winner commits. Combine winners only with affected regression checks. Update README for shipped behavior, durable radar for meaningful source changes, and one dated receipt under lab/evidence/refresh/. Defer blocked/expensive items with exact retry triggers; avoid duplicate tickets and stale conclusions.

**The test:** a fresh agent can discover the current baseline and relevant frontier work, screen several ideas cheaply, integrate justified improvements and restore the prior setup without a marathon suite or conversation history.

**Report:** scan window and gaps, baseline changes and pins, ranked candidates and measured costs/gains, dispositions, quality/latency/memory evidence, fork and lab commits, rollback proof, upstream-ready fixes or blockers, smallest next action. Never claim unrun verification.
