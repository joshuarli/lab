# Roadmap

This is the single plan for this repository: all current and future work, and the handoff for resuming it. Campaigns are sections below, and their items interleave in **Sequence**. "Resume the roadmap" means continue from **Status**.

## Status

State: RF-01 through RF-04 and RF-06 complete (RF-05 not warranted: no unaddressed local defect beyond upstream `main` and `#6419`/`#6271`). Accepted oMLX integration branch `laputa-systems/omlx` `qwen4-integration` advanced to `d476a3ab85904461777f78ad92d289ea9ae9f8dd` (upstream `main` @ `56c40681e21f` — `0.8.6rc2` + `#6410`/`#6203`/`#6417`/`#6430`/12-row GDN tuning — plus cherry-picked [jundot/omlx#6419](https://github.com/jundot/omlx/pull/6419)), source-built into `~/.omlx/builds/d476a3ab85904461777f78ad92d289ea9ae9f8dd` with all 5 native custom kernels + `xgrammar==0.2.9` attested, verified via `lab/gate.py`, Pi `read`-tool smoke, and clean rollback round-trip to `9f86abb63f5c`. Receipt: [lab/evidence/refresh/2026-12-14.md](../lab/evidence/refresh/2026-12-14.md). On the next requested refresh, start with #6383 and #6381, then use `scheduler-8k` for #6391/#6278. Prioritize Swift oQ4e and Adaptive-Looped Qwen4 for the next capability cycle. The locked rebuild and scheduler probe still need native qualification.

## Charter

Follow [refresh](../.agents/skills/refresh/SKILL.md), [procedure](refresh.md) and [upstream contribution adaptation](../.agents/skills/upstream-pr-omlx/SKILL.md). Parity before optimization. Parallel read-only research/disjoint CPU preparation, serial GPU measurements, separate worktrees and caches. Within actual execution grant proceed without repetitive approval; park missing authority or hardware. Full manual-only. Conventional commits scoped to workstream, item ID in body. Fix reachable correctness/rollback defects separately; preserve evidence. No bespoke engine/scheduler/CLI, paid inference or source upload. Maintaining a small accepted fork delta and original improvements is expressly in scope.

## Sequence

| ID | Owns / work | Prerequisite | Acceptance |
| --- | --- | --- | --- |
| RF-01 | lab/, Makefile as needed: preflight, selection, cheap measurement gates | none | Edit tests and one short real Change probe; unknown/empty selectors, failure/timeout, cleanup, no accidental Full |
| RF-02 | fork integration branch, setup.sh, build pins, README | RF-01 minimal gate | Reproduce known-good source/native kernels, exact artifact/commit attestation, clean rollback and ordinary Pi smoke; establish accepted tip |
| RF-03 | docs/refresh.md radar, receipts | read-only discovery may start now; RF-02 for ranking | Complete source window, contributor activity, prioritized exact PRs/issues and falsifiers |
| RF-04 | fork candidate branches, lab/evidence/refresh/ | RF-02/03 | Safe upstream refresh first; one actual PR A/B pilot (start #6419 if relevant), several cheap screens; integrate only proven winners |
| RF-05 | original oMLX topic fix and local PR packet if warranted | RF-04 identifies real bottleneck | Focused reproducer/old-new oracle and native evidence; upstream-main-based clean branch, no unapproved publication |
| RF-06 | qwen4 pins/README, accepted fork, receipt | RF-04; RF-05 optional | Shipped stack reproduces, affected checks, rollback and handoff; record all dispositions |

Shared foundation RF-01 serial; RF-03 read-only and disjoint preparation overlap. No large infrastructure prerequisite before first real PR pilot. Fork accepted tip advances only after qualification.

## Campaign: rapid upstream refresh and integration

**Goal / state:** ready for execution after local preflight; make each cycle fast enough to evaluate many promising improvements, track cutting-edge sources, and safely advance our actual working stack.

**Decisions:** owner: two passes (safe baseline then experiments), explicit refresh skill, contributor tracking, maintained accepted oMLX fork, original tightly scoped improvements and potential upstream contributions. Prescribed: dedicated `qwen4-integration` branch rather than overwrite main; exact SHA/artifact pins; initial 60-minute active experiment budget and per-tier ceilings in procedure, adjust with evidence. Full only manual. Upstream publication separately authorized and human-authored TL;DR required.

**Baseline:** shipped 0.8.6rc1, oQ4e FP16 + DFlash2, SSD PLE offload, 128K/16K, low scout/mechanic high worker, two children. 22GB idle, 31GB continuously sampled 128K peak, ~640 tok/s cold prefill at 118K, ~3s cached TTFT, cold long prefill blocks short requests for minutes. Oxil faster warm TTFT but worse cold prefill/memory/no batching; decomposed delegation solved 1/2 previously failed Rust tasks under same budget. See README and lab/evidence. Existing probes have help/selectors but no unified bounded refresh gate; actual cheap gate costs unmeasured.

**Acceptance:**
- RF-01: use existing lab/serve_probe.py, c2_probe.py, coding.py, shck_coding.py and upstream tests; add only minimal native/standard-library selection/preflight needed. Document exact commands, ownership, time ceilings and run output in lab/README.md. Provide side-effect-free plan/list, reject unknown/empty selectors and timeouts as nonpass, verify cleanup with cheap fixtures and run one selected short probe end-to-end. Full requires explicit named authority even through aliases. Measure gate costs, distinguish actual vs proposed. No giant runner rewrite.
- RF-02: inspect fork and preserve existing branches. Build exact accepted upstream base with documented native tooling, prove current Pi API/tool routing and short cold/warm behavior, reproduce rollback; record native kernel/artifact identity. Establish qwen4-integration and qwen4 exact pin under execution grant. Existing launcher unchanged in intent.
- RF-03/04: run refresh with source radar, rank candidates, first incorporate safe baseline fixes, then isolated PRs/technologies. Explicitly test or defer #6419 with reason; verify issue/PR status at time of run. Aim for 5–10 cheap screens only if valuable; stop early when falsified. At least one real A/B pilot; no unconditional adoption. Measure affected real contracts with same prompts/host, reverse close results. Record actual costs and coverage. 
- RF-05: where profiling identifies high-payoff local improvement, reproduce on upstream main, build minimal fix, focused tests and representative native before/after. Follow upstream-pr-omlx, leave packet ready for human TL;DR/approval if excellent; optional if no compelling fix. Do not manufacture a PR to meet quota.
- RF-06: one accepted fork tip, exact qwen4 pin, tested rollback/launch/resume and concise receipt. No loss of local-only routing, role boundaries, session or cache history. Revisit only changed risks, not all historical matrices.

**Needs environment:** native M1 Max/Xcode/Metal, sufficient disk/power and installed usr Pi. Run documented selected probes with actual model ID and native build; until hardware proof, performance promotions blocked. No fabricated benchmark results.

**Execution boundary:** future explicit refresh authorizes scoped local experiments and repo changes; pushes only within grant, preserve external sessions and existing fork refs, no force pushes or external submissions without approval. Upstream contribution must meet current maintainer requirements. Existing TODO hardware/upstream watches remain valid until resolved, radar owns recurring discovery.

## Later

Repeat refresh as explicitly requested, using latest receipt and actual shipped pins. Revisit 256K/full-context or sustained density only when actual workload or upstream improvements justify named Scenario/Full authorization.
