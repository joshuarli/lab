# Roadmap

This is the single plan for this repository: all current and future work, and the handoff for resuming it. Campaigns are sections below, and their items interleave in **Sequence**. "Resume the roadmap" means continue from **Status**.

## Status

**Resume at the [agent handoff](#agent-handoff) from 2026-12-22 23:18 UTC.**

**Active campaign — [XSH Autonomy](#xsh-autonomy)** on the 48 GB M5 Max.
Start with the [Buildlib repairs](../lab/evidence/refresh/2026-12-22-buildlib.md),
[lab ports](../lab/evidence/refresh/2026-12-22-operations.md) and
[repeatable guest queue](../lab/evidence/refresh/2026-12-22-autonomy.md).
Keep the [original X0 and X1 results](../lab/evidence/refresh/2026-12-22-xsh.md)
as history. The [matched development track](../lab/evidence/refresh/2026-12-22-transfer.md)
pins language binaries, generated context and API signatures together. On four development tasks
Glimmer passed 1/4 base and 3/4 guided. Qwen4 passed 0/4 and 1/4.
Each cell is a single sample. [Glimmer oQ4e](../lab/evidence/refresh/2026-12-22-glimmer.md)
is now the daily model following the decision to remove Qwen4. Leave
native DFlash2 off. The two assistant starts reached pressure level 2.
The Python and Rust benchmarks remain historical controls. R8-04 is parked.


**Development** — The [offline XSH report](../lab/README.md#review-a-completed-queue)
covers 32 completed queues through BLIB-15. Twenty-one of 30 distinct
tickets passed at least once across different conditions. Of 78 attempts
including repeats, 30 delivered passing programs and 12 passed on the
first observed edit. This includes assisted work. The incomplete
two-lane effort run and scripted Laputa fixture earn no credit.
The [six new Buildlib tickets](../lab/evidence/refresh/2026-12-22-release.md)
yielded three verified deliveries in 571 s. One further edit passed
without a final submission. Neither the mixed development set nor these
standalone proposals satisfy the overnight demonstration. Keep
the [JSON writer](../lab/evidence/refresh/2026-12-22-operations.md) in Python
because some floats differ. [Discovery](../lab/evidence/refresh/2026-12-22-discovery.md)
rescued replacement once and failed the reverse pair. Keep it optional.
The [graph feature](../lab/evidence/refresh/2026-12-22-fleet.md) passed but
can revisit nodes. The module reminder helped both Buildlib ports in
both orders. It did not transfer to [lab telemetry](../lab/evidence/refresh/2026-12-22-telemetry.md),
where both conditions scored 0/2.

**Tooling** — The [second matched pair](../lab/evidence/refresh/2026-12-22-guidance.md)
passed the scripted FX guest and 114 offline checks. The new XSH lint
located both known discarded errors and flagged neither passing example.
Broad lint exited 1 on all four. In [two new file ports](../lab/evidence/refresh/2026-12-22-log-files.md#results),
the check prompt yielded 2/2 and focused lint 1/2. No confirmed advisory
reached the agent. Keep the single rule optional.

**Integration** — [Five of six archived historical edits](../lab/evidence/refresh/2026-12-22-integration.md)
passed in their parent files with the original regression tests. The
QMP repair passed all 77 excerpt cases but broke a caller the author
could neither see nor edit. [Ticket 21](../lab/evidence/refresh/2026-12-22-integration.md#editing-a-complete-module)
now exercises a complete module, its old callers and an independent
new caller. [Ticket 22](../lab/evidence/refresh/2026-12-22-fleet-tests.md#proposal)
produced a live regression test. The model edit and the revised proposal
both passed all 18 graph and task runner tests and detected seven mutations.

**Next** — Resolve the [lock integration](../lab/evidence/refresh/2026-12-22-locks.md)
and resume the [Laputa image repair](../lab/evidence/refresh/2026-12-22-rootfs.md).
Joshua merged the handwritten [manifest repair](../lab/evidence/refresh/2026-12-22-manifest.md#independently-merged-repair)
in [Buildlib #148](https://github.com/laputa-systems/buildlib/pull/148).
Keep ticket 25 as an independent replay.
Tickets 26 and 27 cover [target and budget diagnostics](../lab/evidence/refresh/2026-12-22-diagnostics.md)
in the original modules with callers. Ticket 28 covers
[BLIB-22 and its DHCP caller](../lab/evidence/refresh/2026-12-22-watch.md).
Its two-file route passed scripted guests and independent replay.
[Cancellation and recovery](../lab/evidence/refresh/2026-12-22-lanes.md#live-cancellation-on-the-paired-route)
passed with one, two and four guests sharing a resident model.
The [low-effort runs](../lab/evidence/refresh/2026-12-22-lanes.md#completed-low-effort-runs)
scored 2/8, 1/8 and 1/8. Extra printable-symbol cases rejected one
serial pass. Keep one lane and low effort as the control. The
[effort comparison](../lab/evidence/refresh/2026-12-22-effort.md#delivery-result)
scored 0/4 on one lane and stopped on pressure at two.
The [third pair](../lab/evidence/refresh/2026-12-22-binding.md) detected
the missed immutable binding. Test actual use on fresh development work.
Keep the held-out split sealed.
[Official Glimmer INT4 and DFlash2](../lab/evidence/refresh/2026-12-22-int4.md#guest-deliveries)
passed three development tasks and live guest cancellation on a single
32K lane. On two repeated tickets [native Glimmer alone](../lab/evidence/refresh/2026-12-22-native.md#guest-deliveries)
passed 1/2 against 2/2 for INT4. A duplicate newline cost one delivery.
Use native oQ4e for interactive work. Prioritize official INT4 with its
assistant for autonomous work. Keep native speculation, other models
and new kernels parked until the development comparison finishes.
INT8 projection prefill remains unproven for official INT4.
[DoSA++](../lab/evidence/refresh/2026-12-22-indexing.md) needs a compatible
indexer and a measured bottleneck.

**Containment comes first.** Never run eval agents, generated code or
generated tests directly on this host. The macOS sandbox allowed broad
discovery and left children alive. The Buildlib guest passed scoped live
requests, host canary checks, coordinated streaming cancellation and
bounded return to an independent judge. The pinned XSH guest and fixed
serial client cover one text-only FX ask per boot. Keep other routes paused.
Keep VM lifecycle outside this repository.
Preserve private sessions and caches.

[R8-06](../lab/evidence/refresh/2026-12-22.md#glimmer-coding) on the current FX pin scored Glimmer 2/3 and Qwen 0/3. Qwen's late m3 patch passed all six checks and handled PYTEST_ADDOPTS, which Glimmer missed. Both timed out on Rust without editing source. Both wrote fixtures outside the task checkout. Prioritize write isolation before wider model trials. [R8-09](../lab/evidence/refresh/2026-12-22.md#r8-09-checkpoint-screen) screened Swift and oQ3h, dropped NemoChonk and kept the daily model.

Both scouts missed pytest's per-path hook proxy. In a [separate diagnostic](../lab/evidence/refresh/2026-12-22.md#dependency-context-diagnostic), the same Qwen scout found it in 46 seconds with access to the installed dependency source and a pointer to that file.

[R8-07](../lab/evidence/refresh/2026-12-22.md#r8-07-edit-comparison) reduced verification cycles on greedy edits with both PRs. Neither established a reliable gain on sampled FX edits. [R8-08](../lab/evidence/refresh/2026-12-22.md#r8-08-oxil) confirmed concurrent Qwen4 decode on Oxil. oMLX completed both pairs sooner. Keep 5a4b2262 and uncompressed FP16 KV.

R8-05 [screened both QSA changes](../lab/evidence/refresh/2026-12-22.md#r8-05-isolated-qsa-screens). #6798 restored singleton dispatch but showed no consistent speed gain. #6809 failed SSD serialization. No pin changes. The [draft checks](../lab/evidence/refresh/2026-12-22.md#r8-05-draft-regression-checks) reproduced #6812 and #6278. Both need live model validation. #6278 currently contains only its test.

Shipped stack: oMLX 0.8.8 from laputa-systems/omlx `qwen4-integration` @ `5a4b22628d5b209bab020c29ee951bf2add16c44` (v0.8.8 plus [#6419](https://github.com/jundot/omlx/pull/6419) at 7f449705), Glimmer 1.5 30B oQ4e with DFlash2 off, trust_remote_code off, FX 0.0.20 @ `d09ab5f8daabb1f184bda180aca6ce6f4b62edb7`, 128K context, 16K replies, two children.

Complete: RF-01 to RF-04 and RF-06 (RF-05 not warranted), MX-01 and MX-02. Receipts: [2026-12-14](../lab/evidence/refresh/2026-12-14.md) (M1 Max, Pi, historical) and [2026-12-16](../lab/evidence/refresh/2026-12-16.md) (M5 Max, FX, pre-R8 baseline). DM-01 to DM-05 stay optional and deferred; earlier Clef-Flash results are in [clef-flash-oQ4e.md](../lab/evidence/decision/clef-flash-oQ4e.md).

Historical Qwen4 result from MX-02 — the coding matrix accepted 3/6 tasks, against 6/6 for the earlier Pi configuration on the M1 Max. Harness, context settings, timeouts, host load and swap all differed, so the cause is not isolated. Near-128K contexts are accurate (3/3 needles) but reach pressure level 2 and grow swap on 48 GB; run them one lane at a time.

## Agent handoff

Take ownership of the lab and its active fleet proposals. Work from
`~/repos/lab` on sentry. The outcome is independently accepted XSH
tickets per machine-hour. The [overnight goal](#xsh-autonomy) remains
15 review-ready changes from 20 genuine tickets. The sealed evaluation
has not run. Prefer useful unclaimed small P3 work in any tier, including
real ports, regressions and repairs with independent checks. Keep human
review and merge decisions separate from guest acceptance. Joshua
merged Buildlib #148 independently. None of the six PRs below had
merged at handoff.

### Take over the open changes

First refresh GitHub, the fleet claim service and actual branches.
The previous agent released Buildlib #114, #115 and Laputa #54. Use
the existing PR branches and obtain a fresh claim before resuming issue
work. Run `fleet/fleet claim --help` from `~/repos/laputa-systems/stuff`.
Check local instructions, active agents and other owners before editing.
Avoid the primary checkout of another active campaign. Each worktree
below is under its repository's `.work/wt/` and is reproducible from Git.
Check `pr-watch OWNER/REPO#N` for changes since the handoff.

| PR and worktree | Branch and verified revision | State at handoff and next check |
| --- | --- | --- |
| [Buildlib #150](https://github.com/laputa-systems/buildlib/pull/150) · `lab-mold` | `fix/mold-lock-assets` · `8e398ed27fa9` | **First priority.** Both Linux differential jobs failed. Python rejects the legacy gzip pin that XSH installs. See [reproduction](../lab/evidence/refresh/2026-12-22-locks.md#result). |
| [Buildlib #151](https://github.com/laputa-systems/buildlib/pull/151) · `lab-relock` | `fix/replace-tool-lock` · `0dce1be18364` | Assisted INT4 writer and tests. 40/40 locally. Check the same Python boundary and pending jobs. |
| [Buildlib #149](https://github.com/laputa-systems/buildlib/pull/149) · `quoted` | `fix/target-repr` · `27ed81ce19c2` | INT4-derived quoting repair. Follow pending and cancelled jobs. |
| [Buildlib #152](https://github.com/laputa-systems/buildlib/pull/152) · `lock-numbers` | `fix/json-number-diagnostics` · `c64b617470b5` | Separately written numeric repair. 836 comparisons, 89 release tests. Follow pending jobs and check integration with #149. |
| [Buildlib #142](https://github.com/laputa-systems/buildlib/pull/142) · `settlement-causes` | `test/settlement-causes` · `e650045b262a` | Glimmer-derived regression tests. 18 caller tests and seven mutations. Five cancelled jobs. |
| [XSH #1029](https://github.com/laputa-systems/xsh/pull/1029) · `try-result-binding` | `feat/try-match-result` · `0c8200a3484f` | Diagnostic for discarded nested Results. Three failed checks, including a prior registry fetch timeout. Recheck actual logs and coordinate with XSH owners. |

For #150 check [Buildlib #145](https://github.com/laputa-systems/buildlib/pull/145)
first. If Python still ships, align the live validators and test
`make test-xsh` including `tools install mold`. If removal has landed,
rebase and prove both archive paths on the remaining implementation.
Keep the behavioral differential intact while it applies. Do not count
hosted failures as passed because focused checks passed. Refresh all
affected contracts before proposing a merge. No CI changes or merges
were authorized by this handoff.

### Resume the next real ticket

[Laputa #54](https://github.com/laputa-systems/laputa/issues/54) is
reproduced. The clean local `qemu-tail` worktree on `fix/qemu-rootfs-tail`
is at `23734a5e9dc0`. No product edits, model run or PR yet. Use the
[complete fixture, commands and integration plan](../lab/evidence/refresh/2026-12-22-rootfs.md).
The XSH harness branch `feat/codemode-module-pairs` at `5cbc5dcfff4f`
is pushed as an experimental pin. It has no PR. The scripted guest
passed. Check the actual installer layout as well as the real formatter
and e2fsck. Look for overlap with Laputa #105. After this ticket repeat
fleet triage for fresh P3 work, retaining independently tested proposals
and recording failures as well as successes.

### Operating constraints

- Use **ctrs** for Docker on sentry. Leave Colima stopped. Keep every
  FX author inside the disposable, diskless Buildlib guest with its
  fixed serial inference link. No host agent runs or unrestricted
  checkouts. Grade offline, then review changes before integration.
- No lab inference or guest was left running. At handoff `make status`
  reported an unrelated SSH listener on port 8000. Preserve it. Check
  ownership and current status before any daily service operation.
  Use the dedicated INT4 route for research. Keep native oQ4e daily
  with speculation off. Qwen4 weights were retired.
- Serialize GPU measurements. Keep pressure, swap and power stops.
  Sentry is shared. The [width study](../lab/evidence/refresh/2026-12-22-lanes.md#completed-low-effort-runs)
  already saturated most active samples. Prioritize useful completions
  over synthetic utilization. Defer new kernels and model changes.
  Do not schedule unattended workloads until stability is proved.

## Charter

The lab measures how much autonomous software engineering locally owned
machines can complete and verify. XSH and Laputa fleet work are the primary
domain. This repository owns the task contracts, independent judges,
qualification evidence and deployment pins. Keep inference implementations
in their upstream projects where possible. Models, engines, hosts and
agents can change independently.

Follow [refresh](../.agents/skills/refresh/SKILL.md), [procedure](refresh.md) and [upstream contribution adaptation](../.agents/skills/upstream-pr-omlx/SKILL.md). Parity before optimization. Parallel read-only research/disjoint CPU preparation, serial GPU measurements, separate worktrees and caches. Within actual execution grant proceed without repetitive approval; park missing authority or hardware. Full manual-only. Conventional commits scoped to workstream, item ID in body. Fix reachable correctness/rollback defects separately; preserve evidence. No bespoke engine/scheduler/CLI, paid inference or source upload. Maintaining a small accepted fork delta and original improvements is expressly in scope.

## Sequence

### XSH Autonomy

The 90-day demonstration is a queue of 20 genuine fleet tickets submitted
before bed and at least 15 independently verified patches ready for review
in the morning. The queue runs locally, without human intervention. A human
still decides what to merge. Keep unreviewed code out of live workspaces.

| Milestone | Evidence required |
| --- | --- |
| A1 · Repeatable execution | Rebuild a disposable guest from pinned tools, run FX with local inference, recover a bounded proposal, then destroy it. Prove cancellation, no host data or general network access, and independent replay before using a new route. |
| A2 · Development queue | Real ports, historical maintenance and feature work. One task per fresh guest. Preserve failures, attempt costs and reviewable patches. Compare first-pass and final grades. Recheck the grader with correct and incorrect controls. |
| A3 · Tooling | Isolate recurring XSH and FX mistakes. Test remedies on fresh development cases. Restore the control between comparisons. Only promote improvements with repeat evidence. |
| A4 · Qualification | Preregister 100 fresh tasks, split by workload, budgets, judge, prompt and tool pins. Keep existing held-out data sealed. Aim for 80% ports, 70% defects, 60% new features, at least 50% first-attempt acceptance and six verified tickets/hour. |
| A5 · Fleet adoption | Review proposals, track 25 actual merged contributions and port suitable lab utilities behind their existing Python behavior tests. Run the overnight demonstration on a distinct queue. |

Prioritize open fleet defects with executable oracles. Supply complete
modules, their required imports and affected callers for new interface
changes. Bound exactly which files can be proposed. Never mount a
checkout. Run [one, two and four fresh guests](../lab/evidence/refresh/2026-12-22-lanes.md) against a single resident
official INT4 model per queue. Keep the tasks, budgets and pins matched.
Record actual overlap, scheduling delay, aggregate and per-agent output
rates, pressure and swapouts. Treat the number of agents as a hypothesis
about throughput until the measurements establish a safe choice.

The primary measure is accepted XSH tasks per machine-hour. Use the number
of independently verified final submissions divided by the whole queue's
elapsed hours on one machine. Count each ticket once. A passing tool check
or model claim earns no credit.
Count a first pass only when the first complete proposed implementation
passes the independent judge. Report missing first-attempt evidence as
unknown. Include boot, all retries, timeouts, failed work, grading and
teardown in elapsed queue time. Separately report cold setup and model
loading. Distinguish a verified submission, a review-ready patch and an
actual merge. Incomplete queues cannot establish throughput. Zero cloud
inference and zero unauthorized host access are hard gates. If containment
fails, stop the queue and quarantine the results.

### XSH qualification

| Phase | Work and acceptance |
| --- | --- |
| X0 | Qualify the stateless loopback author in XSH Code Mode. Verify pinned references, deliberately wrong programs, isolation, model identity and usage. |
| X1 | Freeze a small development split and compare matched first programs and repairs. Keep prompts identical and hidden failures terminal. |
| X2 | Make Python → pure XSH the flagship. Freeze historical parent sources, contracts and inputs. Use independent Python results, exit status, streams, error cases and filesystem effects. Start with pure telemetry. Add realistic CLI and filesystem ports, then historical XSH maintenance defects with failing-before and passing-after tests. |
| X3 | Vary one factor on development work. Guide and feedback comparisons follow the [fluency campaign](#xsh-agent-fluency). A uses the generated guide, B adds the porting guide, C uses compact guidance plus on-demand API discovery, D changes checker feedback, E adds verified relevant examples. Compare requested and effective effort, low versus off where supported, then bounded reasoning and decomposition inside a qualified agent guest. Keep dependency-source discovery a separate diagnostic. |
| X4 | Preregister fresh held-out ports and maintenance tasks with matched budgets, order, hardware and independent grading. Score accepted tasks per elapsed hour, first correct edit by replay, attempts, failures, reasoning and output per solve, cache and memory. Count timeouts and record incomplete usage as a lower bound. Require repeats before changing defaults or roles. |
| X5 | Port real fleet utilities and suitable lab data processing with parity tests. Retain Python oracles until demonstrated parity. Leave MLX alone. |
| X6 | Route repeatable failures to syntax docs, API discovery, checker diagnostics, libraries, FX or runtime. Require a reproducer and fresh transfer test before adopting changes. |

Keep the refresh pyramid. Spend inference time first on Glimmer's official INT4 QAD compatibility, M5 INT8 prefill, DFlash2 and mixed long contexts once useful work is measurable. Qualify affine8 with bounded XSH coding parity and a mixed session including SSD restoration before adoption. Defer Qwen-specific kernels. Preserve the accepted oMLX branch and rollback.

### XSH agent fluency

Joshua asked on 2026-12-22 to fold this into the lab and the wider fleet work.
The aim is that an agent writes correct XSH the first time, in any repository,
from guidance that matches its installed `xsht`. The
[first failure count](../lab/evidence/refresh/2026-12-22-fluency.md) sets the
order: the checker rejected 41 of 61 first edits, and 35 of 61 attempts never
compiled.

| Owner | Responsibility |
| --- | --- |
| XSH | Language truth, diagnostics, fixes, API discovery and the guide shipped inside `xsht` |
| XSH Code Mode | Controlled language and guide comparisons on small tasks |
| This lab | Failure counts from real tickets, guide selection and guest confirmation |
| usr | The skill that points agents at the installed `xsht`, and the runtime pin |

| Item | Work and acceptance |
| --- | --- |
| F1 | **Repair before advice (XSH).** Apply exact parse fixes from `xsht`, add one for prefix `not`, and give text repetition, slicing, characters and `Str` or `Bytes` indexing a help line. Each needs a regression test. Then give agents one command that applies only exact checker fixes and touches nothing else. |
| F2 | **Guide in the binary (XSH).** `xsht guide` prints the existing generated [agent context](https://github.com/laputa-systems/xsh/blob/master/docs/agent-context.md), so the text always matches the checker. Its examples are already checked. Add topic cards only when repeated failures justify one. |
| F3 | **Correctness findings agents can see (XSH).** Guests run `check`, so they never see lints such as `missing-f-prefix` or discarded nested Results. Offer the few that find wrong programs, without the style rules. |
| F4 | **Guide selection (lab).** Follow the staged comparison below. |
| F5 | **Fleet adoption (usr).** Replace the handwritten `xsh.md` with a short skill that runs `xsht guide`. It currently contradicts the checker. Wait for a pinned release that has F2. |

Compare in two stages. First screen on the exposed Code Mode tasks with the
stateless local author and isolated grading: the pinned guide, then one
changed guide at a time, on the 24 `pre3` tasks. Move a candidate forward if
it solves at least three more first programs, or matches the control with at
least 20% fewer tokens. Then confirm the winner in the guest on at least eight
fresh development tickets, alternating the order. Adopt it only if more
tickets are accepted. After each adoption, remove one section at a time and
keep the removal when the score holds. The guide should improve without
growing.

Report first-program and within-three correctness, tokens per accepted task
and accepted tasks per machine-hour. Repeat the failure count after each
toolchain change. Send each repeated failure to a fix, a diagnostic, API
discovery, the guide or the language, in that order. Exposed tasks can only
screen. Claims need fresh ones, and the held-out split stays sealed.

Glimmer INT4 is the only local author. The Qwen4 weights are retired, so there
is no second local model to test transfer. The paid Code Mode matrix is still
paused in XSH until Joshua reopens it. Fine-tuning a model on XSH stays parked
until these cheaper steps stop helping.

### Infrastructure and historical controls

| ID | Owns / work | Prerequisite | Acceptance |
| --- | --- | --- | --- |
| RF-01 | lab/, Makefile as needed: preflight, selection, cheap measurement gates | none | Edit tests and one short real Change probe; unknown/empty selectors, failure/timeout, cleanup, no accidental Full |
| RF-02 | fork integration branch, setup.sh, build pins, README | RF-01 minimal gate | Reproduce known-good source/native kernels, exact artifact/commit attestation, clean rollback and ordinary FX smoke; establish accepted tip |
| MX-01 | FX fork extensions, qwen4 FX profiles/config, setup.sh/launcher, lab runners | current accepted oMLX build | `setup.sh` installs pinned FX; local-only profiles/roles; headless ask parity; concurrency cap and worktree patch; no active Pi dependency |
| MX-02 | new-host rebaseline, lab evidence, README/roadmap | MX-01 | M5 Max serving probes and matched coding baseline recorded; historical M1 Max numbers not claimed as current |
| RF-03 | docs/refresh.md radar, receipts | read-only discovery may start now; RF-02 for ranking | Complete source window, contributor activity, prioritized exact PRs/issues and falsifiers |
| RF-04 | fork candidate branches, lab/evidence/refresh/ | RF-02/03 | Safe upstream refresh first; one actual PR A/B pilot (start #6419 if relevant), several cheap screens; integrate only proven winners |
| RF-05 | original oMLX topic fix and local PR packet if warranted | RF-04 identifies real bottleneck | Focused reproducer/old-new oracle and native evidence; upstream-main-based clean branch, no unapproved publication |
| RF-06 | qwen4 pins/README, accepted fork, receipt | RF-04; RF-05 optional | Shipped stack reproduces, affected checks, rollback and handoff; record all dispositions |
| R8-01 | fork candidate branch, build, `omlx.lock`, pins | host handoff | 0.8.8 built natively with the #6419 delta reconciled; matched serving gates against `d476a3ab`; frozen as the new reference, or rejected with evidence |
| R8-02 | KV settings, long-context probes | R8-01 | BF16 against affine8 at 64K and 128K, one lane then two; memory, needles, decode and SSD restore recorded |
| R8-03 | FX pin, `setup.sh`, `fx/`, lab runners | R8-01 for live checks | Qualified fork release artifact adopted, or blocked with the failing contract named |
| R8-04 | `lab/coding.py` runs | before and after R8-03 | `m3-json-plan`, `m4-hook-errors` and `s2-hook-scope` rerun with matched time budgets on both FX versions; cause of the 3/6 result narrowed |
| R8-05 | fork candidate branches | R8-01, R8-02 | #6798 and #6809 each screened alone against the frozen reference |
| R8-06 | model spike, isolated settings | R8-01, R8-04 | Muse Glimmer 1.5 against Qwen4 on the same selected coding tasks and budgets |
| R8-07 | fork candidate branch, FX edit traces | R8-01 | #6161 and #5958 screened on real edits, with novel code as the control |
| R8-08 | isolated Oxil install | R8-01 | Short same-checkpoint comparison against the frozen oMLX reference |
| R8-09 | model spikes | results of R8-02 and R8-06 | Swift oQ4e, oQ3h and NemoChonk each run or dropped with a reason |
| DM-01 | lab/ evidence, source/manifest inspection: native decision-model selection | current accepted fork | model/API/license/head compatibility and cost shortlist |
| DM-02 | lab/ probe and isolated serving configuration | DM-01 | native typed endpoint smoke, latency/throughput and memory screen |
| DM-03 | lab/ labeled fixtures, mixed-load probes | DM-02 | matched semantic and co-residency evidence; coding baseline preserved |
| DM-04 | isolated fork topic branch / feasibility evidence | DM-01; after DM-02 for comparison | Clef 2 compatibility and budget verdict; conditional native parity |
| DM-05 | README, lab/evidence/decision/, optional config | DM-02/03/04 dispositions | characteristics table, qualified recommendation and opt-in/rollback proof |

Shared foundation RF-01 serial; RF-03 read-only and disjoint preparation overlap. No large infrastructure prerequisite before first real PR pilot. Fork accepted tip advances only after qualification.

## Host handoff

Work moved from the M1 Max to `sentry` (M5 Max, 48 GB) on 2026-12-21. Resume there in `~/repos/lab` with "Resume the roadmap". The M1 Max copy is no longer needed.

Present on sentry:

| Item | State |
| --- | --- |
| Native Glimmer oQ4e and assistant | Pinned under `~/.omlx/models`. DFlash2 off. Existing R8 paths are symlinks |
| Official Glimmer INT4 pair | Experimental checkpoints in `~/.omlx/r8-models` for the dedicated Splash guest route |
| oMLX 5a4b2262 and historical d476a3ab | Both verified live with Qwen4 on macOS 27.3. Glimmer passed on 5a4b2262. Server stopped |
| FX release `d09ab5f8` | Installed, reports `0.0.20` |
| `.work/m1-max-archive` (139 MB) | raw M1 Max Pi sessions, run logs and patches. Disposable; conclusions are in `lab/evidence/2026-12/` |

All local oMLX Qwen4 checkpoints and the Swift alias were retired on
December 22. Reproducing those results requires a fresh download with the
corresponding historical lab pin.


Not copied, because it is obsolete or can be rebuilt: prefix caches, Cargo targets, PR virtual environments, older oMLX builds, source clones, the rejected 8-bit drafter and M1 Max server state.

R8-01 host setup completed on Dec 22 UTC.
- The [task venv](../lab/README.md#setup-and-task-venv) and snapshots are ready. Repeat setup if disposable state is removed.
- `setup.sh` reuses the installed FX release. The FX checkout in `~/repos/laputa-systems/fx` is on current `main`, so rebuilding the old pin needs a separate checkout passed as `FX_REPO`.

## Campaign: oMLX 0.8.8 and memory-efficient concurrency

**Goal / state:** R8-01, R8-02 and R8-05 through R8-09 complete on d09ab5f8. R8-03 blocks the second half of R8-04. Raise verified coding outcomes on the 48 GB M5 Max. The target is two substantial concurrent coding sessions that run without sustained pressure or swap growth.

**Decisions:** owner direction, 2026-12-21. Adopt 0.8.8 first and freeze it as the reference before any experiment. Prioritize memory-efficient concurrency over M1-specific kernels. Treat Muse Glimmer 1.5 as a serious alternative to Qwen4. Run the refresh (R8-01 to R8-05, R8-07) and the capability comparison (R8-06, R8-09) as separate cycles.

**Baseline:** the 2026-12-16 receipt. It was measured on macOS 27.2.1 with other host work active; sentry has since moved to Darwin 27.3.0. The [matched rerun](../lab/evidence/refresh/2026-12-22.md) qualified reuse and tokenizer loading. Absolute timing remains open.

**Evidence status:** PR states, heads, releases and checkpoint revisions below were checked against GitHub and Hugging Face on 2026-12-22 UTC. Every speed, memory and benchmark figure is reported by its author and has not been reproduced here. Do not add the figures together. Recheck heads before fetching.

**R8-01 — 0.8.8 baseline (20–30 min active testing).** [v0.8.8](https://github.com/jundot/omlx/releases/tag/v0.8.8) is `9e7ef0703f902d0bbcdd5e61f707aef590cc9359`, 162 commits ahead of the current upstream base.
- Merged changes that matter here: [#6465](https://github.com/jundot/omlx/pull/6465) shared prefixes between concurrent requests, [#6015](https://github.com/jundot/omlx/pull/6015) affine4/affine8 KV on QSA layers, [#6079](https://github.com/jundot/omlx/pull/6079) one-pass affine8 QSA, [#6491](https://github.com/jundot/omlx/pull/6491) lower peak KV memory for concurrent long requests, [#6527](https://github.com/jundot/omlx/pull/6527) long batched QSA, [#6479](https://github.com/jundot/omlx/pull/6479) Qwen4 tool-call recovery, [#6458](https://github.com/jundot/omlx/pull/6458) pinned tokenizer code, [#6399](https://github.com/jundot/omlx/pull/6399) pricing a cached prefix before restoring it.
- #6419 is still open and has moved to `7f449705` since we carried `ef4a2519` and `5535493e`. Compare it with the 0.8.8 batching changes, then re-carry the new head or drop it.
- Test shared-prefix reuse with the two-scout prompt that gave #6377 zero cached tokens.
- Test `trust_remote_code: false`. Change the shipped setting only if the pinned checkpoint loads and tool calls still pass.
- Regenerate `omlx.lock` under the [procedure](refresh.md), and keep `d476a3ab` as rollback.

**R8-02 — affine8 KV (15–20 min).** This was blocked upstream when Campaign 2 tried it. Confirm quantization is active from measured KV memory: 0.8.6rc1 logged affine8 as enabled while still storing BF16. Repeat the two-lane ~105K case, which peaked at 36 GB with 10.6 GiB of swap in use.

**R8-03 — FX fleet artifact (bounded integration checks).** The fork's `main` is 94 commits past our pin. Its newest release is `release-a76258a91544ca8a627c618bcf41e2ae4a772a77` (2026-12-19). The fork roadmap says the fleet profile admits the loopback `omlx` connection, and lists live qwen4 qualification as open. Verify reasoning controls, tool schemas, session resume, worktree isolation, context accounting, cache reuse and the two-child ceiling. Prove that flags, config overrides, picker, login, sessions and children cannot reach a non-local provider. Prefer installing the release artifact to building in `setup.sh`.

**R8-04 — coding regression.** Historical control only. Preserve the three failed tasks and matched budgets for possible future analysis inside a qualified guest.

R8-03 blocked on a76258a9. The [offline probe](../lab/evidence/refresh/2026-12-22.md#r8-03-offline-rejection) selected opencode-go through a config addition and an explicit agent flag despite FX_PROVIDER=omlx. Require a consumer-specific provider restriction before live qualification. Keep d09ab5f8. The old arm scored 0/3 with two lanes and 600 seconds per task.

**R8-05 — open QSA PRs (15–20 min).**
- [#6798](https://github.com/jundot/omlx/pull/6798) (`6b34308f`) returns a request to the singleton QSA cache after a short neighbor finishes. Measure a long parent's decode rate before a short child joins and after it leaves.
- [#6809](https://github.com/jundot/omlx/pull/6809) (`3c2fe89e`) adds NVFP4 QSA KV, reported as 20.0 to 5.625 GiB of K/V at 1M context. SSD persistence is reported unfinished. Compare BF16, affine8, affine4 and NVFP4 in that order on memory, retrieval, coding quality and cache restore.
- Inexpensive regression screens: drafts [#6812](https://github.com/jundot/omlx/pull/6812) (`be2f628c`, uninitialized recurrent cache state) and [#6278](https://github.com/jundot/omlx/pull/6278) (`6ab66900`, queue stall behind a deferred request).
- Only if profiling the new reference shows large transient allocations: [#6666](https://github.com/jundot/omlx/pull/6666), then drafts [#6708](https://github.com/jundot/omlx/pull/6708) and [#6712](https://github.com/jundot/omlx/pull/6712).

**R8-06 — Muse Glimmer 1.5 30B.** Use [oQ4e](https://huggingface.co/mlx-community/Muse-Glimmer-1.5-30B-oQ4e) @ `a1db109ecb5c61a0d95db69aa093311d5c7a0165` (19.2 GiB) and the [assistant drafter](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-assistant) @ `f8417c127ef82fd30337acd210ea2a89c9f9f65c` (5.2 GiB). Both downloads verified on sentry. Meta reports higher agentic coding scores than Qwen4 and about a third of the output tokens per task, at xhigh effort and not for this quantization. Run the three R8-04 tasks and `shck-2-minified-heredoc`; compare accepted tasks, wall time and total tokens, not tokens per second.

**R8-07 — wide verification and prompt copying.** [#6161](https://github.com/jundot/omlx/pull/6161) (`5bb6c008`) reports 247 to 1,751–2,119 tok/s on a favorable oQ8e code-edit workload. [#5958](https://github.com/jundot/omlx/pull/5958) (`ece6a32c`, draft) is narrower. Check numerical parity, peak memory and verified wall-clock completion.

**R8-08 — Oxil.** [v0.2.1](https://github.com/zach0028/oxil/releases/tag/v0.2.1) is `f97baaa2b870a22893d4b86356fe1a7b015cf784`. PLE offload and continuous batching, the two gaps that parked it, are now advertised. The v0.2.0 notes list batching for a universal engine and quote B=8 for Swift-Qwen4; confirm the Qwen4 batching path before measuring anything else.

**R8-09 — conditional models.**
- [Swift oQ4e](https://huggingface.co/mlx-community/Swift-Qwen4-35B-A3B-oQ4e-mtp) @ `9e870f37c2a12ca9614cad69a071d5d2a458e824` (32.8 GiB) at high and xhigh effort. Earlier Swift results used another engine or an incompatible checkpoint.
- [oQ3h](https://huggingface.co/Jundot/Qwen4-35B-A3B-oQ3h-mtp) @ `b49f164c381951e82854b686da6a29563378a23d` with the best KV format from R8-02 and R8-05. The [0.8.7 notes](https://github.com/jundot/omlx/releases/tag/v0.8.7) give 28.86 GiB and code KL 0.050, against 32.80 GiB and 0.034 for oQ4e and 28.74 GiB and 0.080 for oQ3e.
- [NemoChonk Nano Q2.5 FITQ](https://huggingface.co/oxil-engine/NemoChonk-Nano-95B-A7B-OXIL-Q2.5-FITQ-MTP) @ `7ce174a05db4df2ed7340d397c855e7fd0a709f4` (35.0 GiB, license `other`) comes last. It leaves little memory headroom and needs Oxil.

**Execution boundary:** the [Charter](#charter) and [procedure](refresh.md) apply. Budgets exclude downloads and builds. Change one factor at a time. Full gates stay manual-only.

## Campaign: rapid upstream refresh and integration

**Goal / state:** ready for execution after local preflight; make each cycle fast enough to evaluate many promising improvements, track cutting-edge sources, and safely advance our actual working stack.

**Decisions:** owner: two passes (safe baseline then experiments), explicit refresh skill, contributor tracking, maintained accepted oMLX fork, original tightly scoped improvements and potential upstream contributions. Prescribed: dedicated `qwen4-integration` branch rather than overwrite main; exact SHA/artifact pins; initial 60-minute active experiment budget and per-tier ceilings in procedure, adjust with evidence. Full only manual. Upstream publication separately authorized and human-authored TL;DR required.

**Baseline:** shipped 0.8.6rc1, oQ4e FP16 + DFlash2, SSD PLE offload, 128K/16K, low scout/mechanic high worker, two children. 22GB idle, 31GB continuously sampled 128K peak, ~640 tok/s cold prefill at 118K, ~3s cached TTFT, cold long prefill blocks short requests for minutes. Oxil faster warm TTFT but worse cold prefill/memory/no batching; decomposed delegation solved 1/2 previously failed Rust tasks under same budget. See README and lab/evidence. Existing probes have help/selectors but no unified bounded refresh gate; actual cheap gate costs unmeasured.

**Acceptance:**
- RF-01: use existing lab/serve_probe.py, c2_probe.py, coding.py, shck_coding.py and upstream tests; add only minimal native/standard-library selection/preflight needed. Document exact commands, ownership, time ceilings and run output in lab/README.md. Provide side-effect-free plan/list, reject unknown/empty selectors and timeouts as nonpass, verify cleanup with cheap fixtures and run one selected short probe end-to-end. Full requires explicit named authority even through aliases. Measure gate costs, distinguish actual vs proposed. No giant runner rewrite.
- RF-02: inspect fork and preserve existing branches. Build exact accepted upstream base with documented native tooling, prove current coding-client API/tool routing and short cold/warm behavior, reproduce rollback; record native kernel/artifact identity. Establish qwen4-integration and qwen4 exact pin under execution grant. Existing launcher unchanged in intent.
- RF-03/04: run refresh with source radar, rank candidates, first incorporate safe baseline fixes, then isolated PRs/technologies. Explicitly test or defer #6419 with reason; verify issue/PR status at time of run. Aim for 5–10 cheap screens only if valuable; stop early when falsified. At least one real A/B pilot; no unconditional adoption. Measure affected real contracts with same prompts/host, reverse close results. Record actual costs and coverage. 
- RF-05: where profiling identifies high-payoff local improvement, reproduce on upstream main, build minimal fix, focused tests and representative native before/after. Follow upstream-pr-omlx, leave packet ready for human TL;DR/approval if excellent; optional if no compelling fix. Do not manufacture a PR to meet quota.
- RF-06: one accepted fork tip, exact qwen4 pin, tested rollback/launch/resume and concise receipt. No loss of local-only routing, role boundaries, session or cache history. Revisit only changed risks, not all historical matrices.

**Needs environment:** native Apple Silicon (M5 Max host)/Xcode/Metal, sufficient disk/power and installed FX. Run documented selected probes with actual model ID and native build; until hardware proof, performance promotions blocked. No fabricated benchmark results.

**Execution boundary:** future explicit refresh authorizes scoped local experiments and repo changes; pushes only within grant, preserve external sessions and existing fork refs, no force pushes or external submissions without approval. Upstream contribution must meet current maintainer requirements. Existing TODO hardware/upstream watches remain valid until resolved, radar owns recurring discovery.

## Campaign: FX migration and M5 Max rebaseline

**Goal / state:** replace qwen4's active Pi dependency with the native FX CLI (laputa-systems/fx) before measuring the new Apple M5 Max host (40-core GPU, 48 GB unified memory, macOS 27.2.1). qwen4 remains local-oMLX-only with no external inference. FX fork provider specialization stays three routes: usr's OpenCode Go + OpenRouter ZDR and qwen4's local-only configured `omlx` provider.

**Decisions:** native FX CLI only, no FX SDK/libfx unless proven necessary. Preserve the qwen4 inference contract (`http://127.0.0.1:8000/v1`, 131072 context with 262144 opt-in, 16384 max output, temperature 1.0, top_p 0.95, top_k 20, `preserve_thinking: true`, roles scout/mechanic low and worker high, 900 s timeouts, max two concurrent children). FX profiles/configured provider own local routing; `bin/fx` sets `FX_HOME=<repo>/fx` and `FX_MAX_CONCURRENT_SUBAGENTS=2`.

**Acceptance:**
- **MX-01 — migration spike.** FX fork supports `fx --profile <name> ask` with profile model/effort/permission/prompt/tool narrowing and explicit flag precedence, profile `max_concurrent_subagents`/`FX_MAX_CONCURRENT_SUBAGENTS` admission ceiling, and `subagent` `worktree: true` temporary Git worktree isolation writing `$FX_HOME/worktree-diffs/<agent>.patch`. qwen4 `fx/` carries three profiles and local-only settings; `setup.sh` builds/installs an exact FX release; lab runners parse `fx ask --json --stream-events`; `pi/`, `bin/pi` and active Pi references are removed. Verify request body contract for low/high effort, read-only scout tool narrowing, session resume, concurrency refusal, worktree patch application, and `no active Pi dependency`.
- **MX-02 — new-host rebaseline.** Start from `./setup.sh`, the pinned oMLX build/models and installed FX release. Record host facts, serving probes (`serve-2k`, `c2-8k`, scheduler) and matched coding baseline on the M5 Max host in `lab/evidence/` and README; label M1 Max results historical and do not mix hosts.

**Needs environment:** Apple M5 Max host, Xcode/Metal, enough disk for checkpoints, pinned FX fork checkout at `~/repos/laputa-systems/fx`. Native qualification required before performance claims.

## Campaign: native decision-model feasibility and performance

**Goal / state:** ready; immediate next spike. Piggyback on the existing oMLX server and its native SystemOne/Decisions engine to serve fast typed decisions alongside Qwen4 coding agents on the current Apple M5 Max host (40-core GPU / 48 GB). Characterize actual latency, memory, quality, throughput and coexistence; choose the best practical model, not necessarily the newest or largest. No requirement to deploy a winner if the economics are poor.

**Decisions:** owner: reuse existing infrastructure, prioritize decision-model performance and feasibility now. Prescribed: start with quantized Clef-Flash; use one compact native alternative as the speed floor, Qwen4 low as the semantic baseline, and Clef 2 as the capability frontier. No automatic agent routing or usr changes during this spike. No new server, proxy, paid inference, PyTorch serving stack or bespoke orchestration. A minimal local HTTP probe is sufficient. A focused missing-backbone fix in our oMLX fork is in scope if economically justified; upstream contribution follows upstream-pr-omlx. Never assume two separate checkpoints share backbone weights.

**Baseline:** accepted oMLX `5a4b22628d5b209bab020c29ee951bf2add16c44`, Qwen4 oQ4e FP16/DFlash2, SSD PLE, 128K default, 48 GB server guard, historical idle 22–25 GB, sampled 128K peak 31 GB and 64K peak 25 GB after #6419. Confirm actual current pins and matched performance before drawing conclusions. Existing `omlx/engine/decision.py`, `omlx/models/decision.py`, `omlx/models/clef.py`, model discovery and `/v1/systemone` / `/v1/decisions` support native decision inference, but Clef 2's Qwen4 compatibility and simultaneous residency are unproven. The old Clef backbone code directly invokes text model internals, so successful weight loading alone is insufficient.

**Acceptance:**

- **DM-01 — inspect and select.** Inspect current accepted fork and latest upstream releases/PRs/issues for native Clef 2 and decision-engine changes. Read endpoint schemas, engine pool/admission, executor sharing, model discovery, quantization/head handling and reference implementation. Inspect exact checkpoint manifests, license, architecture, supported typed question kinds/modalities/context, parameter vs active size, disk and estimated resident bytes; distinguish model card claims from runtime facts. Candidates: [Jundot/clef-flash-oQ4e](https://huggingface.co/Jundot/clef-flash-oQ4e) (9B, first choice); one compatible small D3 variant such as [d3-lite-oQ8e](https://huggingface.co/Jundot/d3-lite-oQ8e) or [d3-mini-oQ8e](https://huggingface.co/Jundot/d3-mini-oQ8e) (choose based on actual supported question semantics, license and size); [Cloudflare/clef-2](https://huggingface.co/Cloudflare/clef-2) (Qwen4 frontier). Optional original Clef 27B only if cheap and adds a meaningful quality point. Look for newer native-compatible quantizations. Pin exact revisions; do not download the full Clef 2 BF16 checkpoint blindly. Verify the joint head/auxiliary tensors and tokenizer are included and preserved; inspect before running remote code. Document the cheapest decisive test for each. Use the existing refresh preflight and adequate AC, disk and idle GPU.
- **DM-02 — real native serving screen.** Use current oMLX binary and native endpoint, explicit model ID, no chat fallback masquerading as native decisions. Stage candidate settings/models separately from the daily profile. Add only a small reusable stdlib HTTP probe under lab/ if no existing equivalent, with explicit model, endpoint, fixture, timeout, repetition and JSONL output, tested with deterministic fixtures; expose a bounded Change gate if useful. First serve Clef-Flash alone, then one small challenger; validate against pinned API schema and known/reference answers (types, choice/boolean/score or other actually supported kinds, option probability normalization, finite values, labels/order, malformed request and context-limit behavior). Test multi-question single-state requests; prove actual decision engine selected and zero autoregressive output where applicable. Report cold load, first request, warm p50/p95/max end-to-end latency, requests/s and decisions/s (not decode tok/s), sample counts, actual input tokens, question count, output size, peak footprint/pressure/swap, startup/eviction and GPU conditions. Screen short ~256-token and realistic ~2K state, 1 vs 4–8 questions, one request then small bursts; only extend to ~8K or batch/concurrency if justified. Warm-up excluded and failures counted. Use 10–20 warm repeats for the selected fast cases within the tier ceiling; report smaller denominators honestly. No claim of native request batching unless demonstrated.
- **DM-03 — semantic utility and coexistence.** Freeze a small independently labeled public/synthetic task set (about 30–50 states, with multiple typed questions where useful): scout/mechanic/worker delegation, low/high/escalate, file/context relevance and review/verification triage. Include ambiguous and out-of-distribution cases and label uncertainty before evaluating. Compare same state/options against Qwen4 low with constrained structured response, using identical outcome oracle; use independent review for subjective labels. Record per-class accuracy, confusion, abstention coverage/error, confidence reliability (Brier or log loss where compatible), option-order sensitivity and actual wall time, tokens and failures. Do not equate probabilities with calibrated correctness or use a learned score as an acceptance/permission gate. Compare native models on common supported semantics; unsupported question kinds stay visible rather than being silently dropped. If a model is not meaningfully better than a cheap deterministic rule for a task, say so. Next measure same-server co-residency: coding-only reference, decision-only, Qwen4 with cached ~8K then realistic 64K/128K active context and decision requests during decode and during fresh prefill. Use `lab/gate.py run serve-2k scheduler-8k --label ID` and existing c2/footprint probes as appropriate, plus the new small probe; compare paired runs, verify actual overlap and model IDs, queue delay, p95 decision latency, coding TTFT/inter-chunk gaps, total useful work, memory, eviction/reload/cache preservation and cancellation. Keep server guard unchanged; stop on pressure, new sustained paging, OOM, starvation or unwanted coding eviction. Never use separate simultaneous large servers for benchmark convenience.
- **DM-04 — Clef 2 feasibility, then conditional depth.** Compare upstream Qwen4 decision implementation (if any) with the reference Clef 2 forward/head, hidden-state normalization, lexical readout, QSA/GDN/PLE, tokenization/positions, supported modalities, head dimensions/precision and output contract. Identify whether oMLX can load a converted checkpoint and execute faithfully, not merely discover it as a chat model. Estimate disk and memory from manifests including PLE/n-gram and quantization overhead; do not extrapolate from active parameter count. Prefer an existing licensed quant or upstream conversion preserving the trained head and reference semantics. If missing, try a narrow portable fixture/native MLX parity test and isolate a minimal fork patch only if credible on M1; verify reference outputs on public examples, exact supported path and model/quant pins before expensive conversion. Only download/convert/load the large model with sufficient measured headroom, disk and explicit cost scope; test alone first, then coexist only if safe. If it cannot coexist, report standalone/on-demand tradeoffs without evicting the everyday coding model or introducing a separate service. Compare to Flash only when real results warrant the extra cost. Upstream unsupported or resource-blocked is a useful result, not a mandate for a port or cloud job.
- **DM-05 — verdict and handoff.** Record exact commands, model/build pins, fixture and labels, raw JSONL/summary and source links under `lab/evidence/decision/`; distinguish measured versus estimated, cold versus warm, standalone versus shared, and skipped/failed cases. Publish a concise characteristics table: architecture, quant, disk, incremental resident and sampled peak memory, supported schema/modalities/context, latency vs input/questions, decisions/s, accuracy/calibration and coding interference. Recommend best small co-resident model, optional larger on-demand candidate, or no adoption. Proposed decision heuristic, not a claimed result: short warm state p95 around 1s or less and at least 3x faster than Qwen4 low on comparable correct decisions, no material quality regression for selected use cases, no model thrash, normal pressure and no new sustained swap, coding decode/TTFT degradation ideally within 10% under representative light decision traffic; quantify deviations and decide by useful work rather than rigid thresholds. Small sample cannot certify small accuracy gaps. If a promising model qualifies, document minimal opt-in install/pin and native HTTP invocation on the same server, plus safe removal/rollback; retain Qwen4 defaults, no mandatory extra download or automatic policy integration. Prove a subsequent ordinary FX smoke/serving gate passes. If no winner, preserve current stack and record retry triggers.

**Budget / sequence:** Edit <=60s and Change <=3min per condition; one named Scenario <=20min for the most promising candidate. Initial active Mac spike budget ~60 minutes excluding approved downloads/builds; stop early on clear rejection. Clef 2 conversion/port and comprehensive benchmark suites are separate explicit workloads if beyond budget. Track actual experiment cost; do not turn this into a general decision-model benchmark project.

**Needs environment:** native Apple Silicon M5 Max host, adequate charger, disk for pinned checkpoints and isolated caches, verified locked oMLX build. Current repo can inspect source/manifest and build portable probes; no hardware claims until native runs. Preserve user sessions and accepted fork tip; rollback restores original model settings and cache compatibility. No external publication without approval.

## Later

Repeat refresh as explicitly requested, using latest receipt and actual shipped pins. Revisit 256K/full-context or sustained density only when actual workload or upstream improvements justify named Scenario/Full authorization.
