# Roadmap

This is the single plan for this repository: all current and future work, and the handoff for resuming it. Campaigns are sections below, and their items interleave in **Sequence**. "Resume the roadmap" means continue from **Status**.

## Status

**Resume at the [agent handoff](#agent-handoff), updated 2026-12-25. Start with [resume here](#resume-here).**

**2026-12-27.** XSH has lifted its general feature freeze. Follow
[breakthrough research](#breakthrough-research) for the current priorities
and the path from an experiment to a production proposal.

**Joshua changed the lab's direction on 2026-12-23.** The lab now improves how
well agents program in XSH, not how fast this Mac serves a model. The active
campaign is [agent-first XSH](#agent-first-xsh).

- **Goal:** GPT-6 Luna writes XSH [better than TypeScript](#the-moonshot).
- **Author:** GPT-6 Luna (`gpt-6-luna`) through the API, and only Luna (Joshua,
  2026-12-25). Muse has no quota, so work on Ember is parked until Luna is
  really good.
- **Neutrino-2 is not a local replacement.** Joshua allowed one local
  experiment. It failed as a scout and as an XSH author, and repaired 9 of 16
  small Python defects ([results](../lab/evidence/refresh/2026-12-24-neutrino.md)).
- **Local inference is allowed again** (Joshua, 2026-12-25). Routine work does
  not need it; the xinfer campaign uses it only for explicit qualification. The Glimmer weights and the oMLX install were deleted to free disk space. The
  code and pins stay, so setup can [restore them](#local-inference-parked).
- **XSH Singularity delivery is the Lab priority** (Joshua, 2026-12-25). The first Phase III batch is [published and adopted](../lab/evidence/refresh/2026-12-25-singularity-delivery.md) by XTS and Buildlib. Continue with the existing native-program delivery lane after coordinating ownership. Resume at [Singularity delivery](#xsh-singularity-delivery).
- **Breakthrough research runs alongside delivery** (Joshua, 2026-12-26). One research generation no longer has to ship before the next begins. XSH mainline stays stable; the lab explores what XSH could become, in a substrate track and a language track. See [breakthrough research](#breakthrough-research).
- **xinfer is the primary engineering investment; XINF-7 is authorized** (Joshua, 2027-01-01): resumed after the 2026-12-26 pause, to make xinfer the engine rather than restore the old oMLX installation. Owner steering (2027-01-01 22:00Z) trimmed the scope: (1) lane B is the core work — XINF-7 on xinfer+MLX: hard gates are real 128K context and the three Metal equivalence obligations (`4/metal/multi-turn`, `5/metal/hot-equivalence`, `5/metal/ssd-equivalence`; delivered 2027-01-01 on the GPU stream), XSH pin refresh (`ba7e3f2c` -> release-252324ac, 2027-01-01 -> release-088cdca9, 2027-01-02; done, CPU gates green on sentry), and profiling/fixing the decode bottleneck (2.0 vs plain MLX BF16 14.6 tok/s at 16K); (2) lane A minimal — restore pinned Glimmer oQ4e + oMLX 0.8.8 on m1-max as working setup/rollback/control, only a quick look at oMLX 0.8.10rc1; (3) lane C bounded — Marrow via Transfusion behind the generic tensor interface, one op path first, measure before a full port; (4) lane D trimmed — Glimmer oQ4e incumbent + Loyal Puli 1.5 ternary as the one bounded challenger; (5) lane E trimmed — plain MLX and refreshed oMLX as references with xinfer+MLX as the candidate. Parked as noted options (not work): Cascade-3, Mistral 5 Nano, Sage-NCP, Glimmer INT4 QAT retest, llama.cpp, WarpGrid 1.0, Oxil. Hosts: sentry (M5 Max 48 GB) and m1-max (64 GB). Registered plan, criteria and targets: [XINF-7 plan](../lab/evidence/refresh/2027-01-01-xinfer-xinf7-plan.md); state and handoff: [LAB-2 / xinfer](research/LAB-2-xinfer.md).
- **Parallel research (XLD substrate):** [LAB-9 / xld substrate](research/LAB-9-xld-substrate.md) characterized the XLD runtime-fixture link in XSH (68.2 GB allocated for 36.7 MB input, 73% in three leaf read functions, XSH preparation 209-218 MB peak before the link, reduced XSH/Rust kernels 15-31x fewer Rust allocation bytes and up to 250x wall on a quiet x86_64 host, x86_64 fixture parameterization on threadripper; [evidence](../lab/evidence/refresh/2026-12-25-xld-substrate.md), harness `xld-perf/`).
- **Parallel research (XLD substrate prototype):** [LAB-10 / xld P0 prototype](research/LAB-10-xld-substrate-prototype.md) froze comprehension- and literal-built lists as copy-on-write shared lists; on the xld fixture this cut execution allocation bytes 68.2 -> 16.4 GB (-75.9%), CPU 50.3 -> 36.7 s (-27%, emit -49.6%) and wall mean -23% with bytes-identical output and peak RSS unchanged; upstream draft PR laputa-systems/xsh#1669 ([evidence](../lab/evidence/refresh/2026-12-25-xld-p0-prototype.md), harness `xld-perf/p0/`).
- **Parked:** upstream oMLX work, quantization research, speculative decoding, other engines,
  fine-tuning and the paid Code Mode matrix.

**What we know.** The checker rejected 41 of 61 first edits on real tickets,
and 35 of 61 attempts never compiled ([failure count](../lab/evidence/refresh/2026-12-22-fluency.md)).
Repairing exact spellings before the check did as much for a weak author's
first programs as a better guide ([guide screen](../lab/evidence/refresh/2026-12-22-guides.md)).
Those results are from Glimmer. [Ember](../lab/evidence/refresh/2026-12-23-ember.md)
writes 25 of 48 exposed tasks correctly with its first program and 47 within
three. The checker rejected 21 of the 23 that missed. Exact repair alone takes
25 to 31. The guide text that helped Glimmer does not help Ember. On 24 other
tasks, two samples each, better diagnostics with exact repair took first
programs from 17 to 24 of 48, and lessons written from Ember's own failures
took them to 28. Only the two together are a clear gain.

**Containment comes first.** Never run eval agents, generated code or
generated tests directly on this host. An author runs here only as a text author:
no tools, one model step, an empty room and its own configuration. Judge its
programs in the offline container or the disposable Buildlib guest. Keep the
held-out split sealed. Preserve private sessions and caches.

## Agent handoff

Take ownership of the lab and its open fleet proposals. Work from
`~/repos/lab` on sentry. The outcome is XSH that agents write correctly, shown
by independently accepted tasks. Keep human review and merge decisions
separate from acceptance by a judge.

### Resume here

State on 2026-12-25, 06:40 Pacific. No lab process, container or claim is
active. All lab work is on master. Joshua approved everything below on
2026-12-25 and then stopped the session, so start without asking again. Item 3
can start now. Items 2 and 4 wait for the condition each one names.

1. **Map iteration: done.** The [study](../lab/evidence/refresh/2026-12-25-map-iteration.md)
   rejects any change to the language, the message or the guide. Next, decide
   whether `check.destructure-field` on a map loop should carry a machine
   repair. No XSH change is approved for that.
2. **Parked with Ember (Joshua, 2026-12-25): the second-reader run.** It is
   paused after 6 of its 20 trials and can resume unchanged later. E5 in
   [agent-first XSH](#agent-first-xsh) has the steps. The worktree
   `.work/wt/reader` is on its branch, one docs commit ahead of `b46fe8c`, so
   detach it at `b46fe8c` first. Change nothing in the design. The
   [design](../lab/evidence/refresh/2026-12-24-fleet-reader.md) holds the rule.
   `.work/tmp/fr` holds the finished trials; `.work/tmp/fr-owntests.py` and
   `fr-review.py` run the agents' own tests and prepare the blind review. All
   of `.work` is disposable: write them again if they are gone.
   - **Record the review effort.** Note when the review of each patch starts and
     ends, and the same for any correction. Report merge-ready patches per
     elapsed hour with that time included, and dollars separately. This is an
     extra measure: it changes no mark and no rule. At 10 to 14 patches the
     rule asks what a queue with a correcting reviewer would cost, and earlier
     runs did not record it.
3. **Prove [Laputa #156](https://github.com/laputa-systems/laputa/pull/156)
   with an install, or leave it a draft.** It sends installer phase reports
   through `/dev/kmsg` and needs `make installer-qemu-test` on aarch64 and
   x86_64. Look at the aarch64 console log for a `complete` report that comes
   after, or inside, the final success marker.
   - The test needs a full [local bootstrap](https://github.com/laputa-systems/laputa/blob/master/docs/DEVELOPMENT.md#local-bootstrap):
     `make host-xsh fetch seed`, `build`, `mirror`, `publish`, then the test.
     That compiles XSH and builds the packages and the kernel. Prefer a Linux
     machine that already has them.
   - On sentry the first attempt reached `seed`. Its compile was not done after
     20 minutes at a load of 30 to 70, and Joshua stopped it. On
     2026-12-25 he approved trying again here. Check the load first.
     Whether to merge #156 after it passes is still his decision.
   - `XSH_ROOT` must be an XSH checkout at the commit in
     `infra/asterinas/inputs.lock`. In Laputa's `.work/wt/phase-report` that is
     `.work/xsh`, a linked worktree of the XSH clone. The same worktree has
     1.6 GB of fetched sources and an unpushed merge of master into the PR
     branch. All of it can be made again.
4. **Count agents' first XSH errors again** once enough sessions have used the
   new shell guide. Its pin merged only on 2026-12-24. Publish totals only, and never send transcripts to a model.

Stuff #599 and Laputa #207 merged on 2026-12-25. The fleet policy and the tools
image keep Buildlib `98694998`: approving release `a32b3f13` there opens a pull
request in every consumer, and it makes archive extraction stricter. Still open
from the fixes of 2026-12-24: the x86_64 host half of the scrub drill and the
KVM backup proofs were not run, and the Cargo checker ignores a legacy
`.cargo/config`, which Cargo prefers over `config.toml`.
[XSH #1583](https://github.com/laputa-systems/xsh/issues/1583) reports the
`Map.set` failure. It is open, nobody is assigned, and it has simple workarounds.

The [first live queue](../lab/evidence/refresh/2026-12-24-fleet-live.md#results)
is closed: Buildlib #175, Stuff #570 and Laputa #155, #157 and #158 are merged,
and Luna goes back to replays only.

### Take over the open changes

First refresh GitHub, the fleet claim service and actual branches.
Run `fleet/fleet claim --help` from `~/repos/laputa-systems/stuff` and
obtain a fresh claim before resuming issue work. Check local instructions,
active agents and other owners before editing. Avoid the primary checkout
of another active campaign. Each worktree below is under its repository's
`.work/wt/` and is reproducible from Git. Check `pr-watch OWNER/REPO#N`
for changes. On 2026-12-23 Joshua asked for the checker changes to be
consolidated, qualified and deployed. #1336, #1345 and #1358 are merged,
the last through #1393 (`f0c706485`). #1360, #1379, #1367, #1272,
#1317, #1320, #1366, #1388 and #1391 merged on 2026-12-24, as did the work in
#1439 and #1477. #1476 was dropped for a ticket (XSH-626).
XSH #1561, #1563, #1569, #1570 and #1571, Buildlib #171, xts #35, Laputa #145, Stuff #546 and #556 and usr #318, #325 and #330 merged the same day. XSH
#1560 was closed because #1559 fixes the same defect. Another campaign owns
the Buildlib #168 rollout to graviola, tansu and asterinas.
The next release that has macOS files goes into the usr, Stuff and Buildlib
pins (`xsh-pin-next` in each).

XSH #1187, #1188 and #1229 are in
`release-57ee69f9bdeb07a658e228eddb1e6d3410e7a7f4`, which usr pins for both
the runtime and the checker since usr #306 (F5). Exact repair in the lab's author loop can now use it. Buildlib #145
removed its Python implementation. The lab's
[differential references](../lab/README.md#python-references-from-git-history)
read the old Python from pinned commits. Do not return Python to Buildlib.
No CI changes and no other merges are authorized.

### Pick the next ticket

Refresh `work/tickets/`, claims and open PRs in each repository first. The campaign
items above come first. LAP-115, the last ticket named here, is done, so
choose the next one from the current lists. Another session said on 2026-12-24
that it is taking LAP-142, 171, 178, 185 to 190 and STUF-239 and 240. Keep independently tested proposals and record
failures as well as successes.

### Operating constraints

- Any agent with tools runs only in the pinned Buildlib guest. Requalify a changed
  route before live use, and keep the [host memory stops](../lab/README.md#manual-guest-queue)
  active for every model.
- When changing types, include the [affected callers](../lab/evidence/refresh/2026-12-22-integration.md).
- Local model inference is allowed, with the weights that setup downloads
  (Joshua, 2026-12-25). Run one GPU job at a time and keep the host memory stops.
- Use **ctrs** for Docker on sentry. Leave Colima stopped.
- Ember runs on the host only as the text author described in
  [Status](#status). Any agent with tools stays inside the disposable,
  diskless Buildlib guest. No host agent runs or unrestricted checkouts.
  Grade offline, then review changes before integration.
- Ember calls on Joshua's included subscription need no further permission
  (Joshua, 2026-12-24). Each design still states its own budget. This does not
  cover paid routes.
- API credits may be spent on cheap OpenAI models such as `gpt-6-luna` (Joshua, 2026-12-24),
  and on `gpt-6.2-sol` to write the moonshot's fresh tasks (Joshua, 2026-12-25).
  `gpt-6.2-sol` was allowed for the [reader replay](../lab/evidence/refresh/2026-12-25-fleet-sol-reader.md), up to 5 dollars, and for remarks in the
  [first live queue](../lab/evidence/refresh/2026-12-24-fleet-live.md), whose limit of 5 dollars covers both models.
  `lab/fleet_agent.py --author luna` calls the Responses API without tools and reads the
  key from vault. Each design states its limit in dollars. The `codex-api` and
  `pi-codex-api` launchers run tools on the host, so never use them for evals.
- Never print or copy the files in `~/.config/muse`. The harness links the
  login. Set `MUSE_NO_AUTO_UPDATE=1`, because the `muse` launcher otherwise
  updates itself in the background.
- An unrelated SSH listener may hold port 8000. Preserve it.
- Sentry is shared. Do not schedule unattended workloads until stability is
  proved.

## Charter

The lab measures and improves how effectively agents program in XSH. XSH and
Laputa fleet work are the domain. Since 2026-12-23 the lab also studies what
XSH's language and standard library should become, including ideas it expects
to reject. [Studies](studies.md) sets the limits and the format. The lab also
prototypes compiler and runtime designs under
[breakthrough research](#breakthrough-research). Shipping compiler, runtime and
systems work stays on the XSH and Stuff roadmaps.

This repository owns the task contracts, independent judges, study designs,
qualification evidence and pins. XSH owns the language, its tools and its
guide, and decides whether a prototype meets its
[promotion criteria](https://github.com/laputa-systems/xsh/blob/master/docs/roadmap.md#continuous-qualified-evolution).
Models, hosts and agents can change independently. Changing the author never changes how its work is judged.

Follow [refresh](../.agents/skills/refresh/SKILL.md), [procedure](refresh.md) and [upstream contribution adaptation](../.agents/skills/upstream-pr-omlx/SKILL.md). Parity before optimization. Parallel read-only research/disjoint CPU preparation, serial GPU measurements, separate worktrees and caches. Within actual execution grant proceed without repetitive approval; park missing authority or hardware. Full manual-only. Conventional commits scoped to workstream, item ID in body. Fix reachable correctness/rollback defects separately; preserve evidence. No bespoke engine/scheduler/CLI outside the explicitly scoped xinfer experiment; no new metered inference routes. Ember on Joshua's included Muse subscription is the approved hosted author: send it Code Mode tasks and code from joshuarli and laputa-systems repositories only. Maintaining a small accepted fork delta and original improvements is expressly in scope.

## Sequence

### XSH Singularity delivery

[Phase III evidence and patch triage](research/PHASE-3-CONVERGENCE.md) is the
research record, not shipping qualification. Retain the original patches and
receipts. **Singularity LAB-2** is the validation harness, not **LAB-2 / xinfer**;
use the qualified name and task link to distinguish the two historical IDs.

1. **Published and adopted.** [Delivery receipt](../lab/evidence/refresh/2026-12-25-singularity-delivery.md) records
   [Singularity LAB-2 semantic regressions](research/LAB-2-transformation-validation-harness.md),
   [LAB-5 proved remainder optimization](research/LAB-5-optimization-discovery.md),
   and [LAB-8 prepared-cache hardening](research/LAB-8-preparation-cost-reattribution.md).
   XSH #1635 merged, exact release gates passed, and all source issues closed.
   [XTS #44](https://github.com/laputa-systems/xts/pull/44) and
   [Buildlib #183](https://github.com/laputa-systems/buildlib/pull/183) adopted
   the exact release; their native post-merge gates passed. The original seven
   timings remain inconclusive; a 10× amplified branch fixture independently
   showed 10.5% lower CPU, not a general performance claim.
2. **Next delivery stage.** [XSH #1655](https://github.com/laputa-systems/xsh/issues/1655)
   tracks general native record layouts; leave it unclaimed pending the
   existing native-program owner's handoff. [XSH #1656](https://github.com/laputa-systems/xsh/issues/1656)
   is a claimed, disjoint polling lane: reduce checkpoint cost without changing
   cadence, ordering, or observable semantics. [XTS #45](https://github.com/laputa-systems/xts/issues/45)
   remains unclaimed and blocked on the stabilized whole-program native
   boundary and qualified record layouts. In production, no competing
   implementation or revived rejected interpreter patch; retain
   evidence-backed production integration decisions.
3. **Phase IV research disposition.** [LAB-12](research/LAB-12-unified-native-substrate.md)
   and its [reviewed ledger](research/PHASE-4-NATIVE-CONVERGENCE.md) preserve
   historical GNU prototype observations. The donor is not shipping
   qualification. Advance only independently qualified, disjoint production
   fixes through the existing native owner; preserve Full verification.
   Hold embedded Trust, real layouts/ownership, complete native coverage and
   incremental compiler adoption pending exact source/toolchain/input
   provenance, native semantic/interrupt gates and matched product results.
   The XLD input pin and original generated XTS artifacts are missing.
   These holds apply to production adoption, not to
   [breakthrough research](#breakthrough-research).

Neon closes each successful research cycle with an evidence-backed production
integration decision: **advance**, **hold**, or **reject**. Other research does
not wait for that decision, or for publication and adoption.

### Breakthrough research

XSH completed stabilization on 2026-12-25. On 2026-12-27 Joshua lifted the
general feature freeze. Research can run several generations ahead of production.
Start a language study when it has a testable question, even if no consumer is blocked.

- **XSH mainline** owns stability, correctness, compatibility, predictable
  performance and downstream adoption.
- **The lab** owns competing designs, executable prototypes and differential
  testing, including deliberately breaking changes.
- **Promotion** starts with independent evidence against criteria fixed before
  the run. Send the candidate, controls, negative results and remaining limits
  through [XSH's production gates](https://github.com/laputa-systems/xsh/blob/master/docs/roadmap.md#continuous-qualified-evolution).
  Keep experiments, qualified implementations, releases and downstream adoption
  distinct. Breaking changes require Joshua's explicit approval and a tested fleet migration.

Spend about 80% of this research capacity on exploration and 20% on reproducing
and qualifying promising results. Do not interrupt production delivery, and do
not revive a rejected design without new evidence.

This is the research side of XSH Singularity. It has two tracks that share
toolchains, workloads and evidence. Neither waits for the other, and each has
its own bar for production. A question that crosses both, such as ownership or
effects, may change the language and the compiler together.

**Substrate track:** what XSH costs to compile and run.

| Lane | Question | Priority | Start from |
| --- | --- | --- | --- |
| Inferred ownership | Can Perceus-style counting, FBIP and uniqueness inference reuse storage without a borrow checker? | P0 | [LAB-4](research/LAB-4-ownership-attribution.md) |
| Native representations | What do unboxed values, compact unions, allocation-free records and typed collections save? | P0 | [LAB-11](research/LAB-11-xld-dense-arrays.md), [LAB-12](research/LAB-12-unified-native-substrate.md) |
| Zero-cost abstractions | Can fusion, specialization, escape analysis and monomorphization reduce a pipeline to one loop? | P0 | [LAB-7](research/LAB-7-stream-fusion.md) |
| Compiler effect algebra | Which fine-grained inferred effects make aggressive transformations sound? | P0 | [LAB-5](research/LAB-5-optimization-discovery.md) |
| Incremental compilation | Which prepared artifacts can move across worktrees while preserving invalidation? | P0 | [LAB-28](research/LAB-28-worktree-cache.md), [LAB-20](research/LAB-20-native-package-invalidation.md), [LAB-8](research/LAB-8-preparation-cost-reattribution.md) |
| Self-hosting | Can the lexer, parser and compiler components be written in XSH? | P1 | [LAB-3](research/LAB-3-native-backend-lexer-slice.md) |

**Language track:** what XSH means and how much of it there is.

| Lane | Question | Priority | Start from |
| --- | --- | --- | --- |
| Agent-native semantics | Do simpler error handling, type inference and API semantics close the [gap to TypeScript](#the-moonshot)? | P0 | [LAB-13](research/LAB-13-typed-failure-sets.md) first, then the [`pre5` failures](../lab/evidence/refresh/2026-12-26-pre5.md#why-first-programs-failed) |
| Subtraction | Which syntax, types, special cases, runtime mechanisms and APIs can go entirely? | P0 | [Guide study](../lab/evidence/refresh/2026-12-25-guide-rules.md) |
| Capability-oriented design | Can authority be explicit and resource lifetimes inferred, with safe concurrency? | P1 | New |
| Frontend architecture | Are reactive computation, typed HTML, incremental rendering and native browser compilation feasible? | P1 | New |

Subtraction is P0 because the guide is most of the token gap to TypeScript, and
a construct that is gone needs no guide text. Remove the construct, not only its
explanation: a guide cut by a third, without `and` and `or`, got 22 of 96
first programs right.

| | Substrate | Language |
| --- | --- | --- |
| Measured by | Compile time, run time and memory on real workloads | Luna's correct first programs and tokens per solved task |
| Must hold | Same results as production XSH, by differential runs, and by proof where a model exists | Exact meaning written down; every effect on the mistake corpus and fleet programs listed |
| To enter production | Differential and performance qualification on real workloads | Gain over production XSH on fresh tasks, an XSH RFC, formal semantics and compatibility checks. Test migration for breaking changes. |

Trying a language idea needs little: start [on paper](studies.md#order-of-work).
Shipping one needs more than a substrate change, because the whole fleet
has to follow.

**Order.** Test inferred ownership, compact representations and effect-aware
optimization together in native code. On XLD, use [packed records](research/LAB-14-packed-record-collections.md)
and [specialized ELF reads](research/LAB-42-validated-elf-header-load.md) to check
when storage can be reused while preserving evaluation order and failures.
Compare with [frame reuse](https://github.com/joshuarli/lab/pull/120) on XSQLite.
In parallel, qualify portable preparation on XTS, including edits that must invalidate
cached work. Keep whole-program timings separate from allocation measurements.

Take [typed failures](research/LAB-13-typed-failure-sets.md) and captured effects
to RFCs and consumer trials. Keep radical approaches to composing errors and
control flow in Lab until independently qualified. Self-hosting proceeds
independently of production compiler replacement. Revisit syntax subtraction
selectively when new evidence warrants it.

Measure each idea alone before combining it, so that a gain can be traced to its
cause. Where two only make sense together,
measure each alone, then both. Neon periodically runs such combinations of
successful results. Use XLD, XTS, XSQLite and
XGit as workloads; xinfer runs on sentry and m1-max. XSH's
[design questions](https://github.com/laputa-systems/xsh/blob/master/docs/roadmap.md#design-questions)
give the background.

**Current checkpoint (2026-12-27 UTC).** Work on independent experimental arms.
Verify actual native execution and measure the product before claiming a speedup.

- **Representations:** [LAB-14](research/LAB-14-packed-record-collections.md) has an exhaustive 64-object GNU parser cohort with 45,828 real relocation rows. The isolated packed-layout mirror saves 69.8% retained requested bytes and 83.0% allocation requests; the integrated opt-in interpreter candidate stopped twice at the cloud memory guard and has no runtime result. [Larger-host handoff](../lab/lab14-integrated-layout/LARGER-HOST.md) preserves exact baseline/candidate patches, independent gates, input manifest and the required matching full compiler metadata. Do not retry on the constrained cloud or stack experiments. The [full-cohort relocatable link refusal](../lab/evidence/refresh/2026-12-27-lab14-relocatable-link.md) is a separate linker defect. [LAB-18](research/LAB-18-native-workload-provenance.md) found the original full-workload artifacts missing; current pinned regeneration is documented. [LAB-22](https://github.com/joshuarli/lab/pull/37) has actual typed reference controls but its physical observation build remains held. [LAB-29](research/LAB-29-xsqlite-representation.md) reproduced exact cold construction allocation traffic 6.24 GB versus execution 615 MB on a strictly matched XSQLite replay, no physical layout attribution or product tuning. [LAB-34](research/LAB-34-preparation-allocation-attribution.md) holds phase-specific attribution pending a published runtime containing already-merged telemetry. [Supplementary release gate](../lab/evidence/refresh/2026-12-27-lab34-phase-93645.md) found the workflow's displayed revision was not the actual shipped revision; no substituted measurement. Concrete future checker fact publication and effect summary observers remain held.
- **Ownership and abstractions:** [LAB-15 and LAB-16](https://github.com/joshuarli/lab/pull/26) are distinct arms. Narrow ownership transfer saved 1.3% requested allocation bytes in a real donor loop; eager count-sink elimination removed measured list allocation events in two isolated typed donor loops, not full surrounding functions. [LAB-23](research/LAB-23-native-consuming-forwarders.md) records guarded source-only forwarder alternatives and 18 reference controls; matching B metadata must be rebuilt before emitted candidate execution, no native or performance claim. The [full XTS eager filter study](https://github.com/joshuarli/lab/pull/43) measured only ~0.01% root traffic saving; park that target. [LAB-30](research/LAB-30-dominated-operator-recognition.md) removes two dominated calls on an isolated real XTS source twin: −1.54% observed root allocation events and −2.44% requested bytes, timing inconclusive, checkpoint legality held. [LAB-37](research/LAB-37-union-singleton-reconstruction.md) separately observed −2.61% allocation events, −0.272% bytes on actual XTS; timing inconclusive. [LAB-42](research/LAB-42-validated-elf-header-load.md) is a larger real allocation opportunity: guarded repeated ELF header reads, entire 64-object typed result parity, all 450 smaller test executions; −16.61% execution requests, −6.96% requested bytes, unchanged peak, no native/whole-link or speed claim. Independent symbol/relocation screen LAB-51 finds existing direct scalar reads already allocation-free; do not duplicate them.
- **Effect algebra and incrementality:** [LAB-19](https://github.com/joshuarli/lab/pull/30) established four exact scanner streams and a finite modeled legality screen; no compiler or speed proof. [LAB-31](research/LAB-31-record-evaluation-effects.md) completed 68 exact controls: storage liveness does not imply operand erasability, and current scalar materialization already preserves source order. [LAB-35](research/LAB-35-guard-call.md) holds narrow guard rewrite due low actual share; [LAB-39](research/LAB-39-typed-call-entry.md) ordinary source-level allocation slopes distinguish fieldless enum vs wide Cursor, not exclusive frame attribution. [LAB-44](research/LAB-44-scalar-tag-entry.md) records actual computed Bool and nested integer route refusal; no standalone enum plan. LAB-49 tests bound Bool shape independently before any compiler proposal. [LAB-20](https://github.com/joshuarli/lab/pull/29) measured actual XTS package invalidation before shard reuse. [LAB-28](research/LAB-28-worktree-cache.md) qualified a major cross-worktree cold preparation cost on fixed products: median 6.924s excess in otherwise-identical XTS and 3.510s in XLD, much greater than A/A timing spread, duplicate cache storage. [LAB-36](research/LAB-36-portable-prepared-unit.md) and [LAB-41](research/LAB-41-path-codec-census.md) classify formerly unknown path-bearing roles in actual images (XTS24/24, XLD122/142); actual mixed literal/metadata interned string counterexample requires typed role partition or refusal. LAB-48 investigates held20 XLD roles and remaining descriptive field identity; neither old-proof reuse nor blind rewriting. [LAB-46](research/LAB-46-cross-selector.md) confirmed existing same-checkout whole-entry reuse across actual different selectors, reject redundant optimization. Keep Full verification.
- **Self-hosting:** [LAB-24](https://github.com/joshuarli/lab/pull/34) verified an XSH-written numeric lexer subroutine against 4,158 actual token/span/diagnostic comparisons, with effective broken-rule controls. [LAB-27](research/LAB-27-flat-lexer.md) advanced source-start boundaries: 20,807 admitted sources, 4,111 explicitly refused, 51,907 exact tokens, no differences. Most rows were token pairs, only 20 whole ordinary/mutated sources. [LAB-33](research/LAB-33-raw-quotes.md) adds raw quote family and UTF-8 comment controls. [LAB-40](research/LAB-40-escaped-strings.md) extends ordinary escaped lexical strings: 57,755 token records, 1,164 independently decoded text values exactly match; LAB-47 advances ordinary triple margin. Explicit refused cases remain; not a full lexer or self-hosted compiler.
- **Language:** [LAB-13](research/LAB-13-typed-failure-sets.md) retains open-error widening, no global statement-exhaustiveness change; [LAB-32](research/LAB-32-closed-failure-coverage.md) confirms nested nominal family matches already enforce future-variant coverage; a separate typed union capture Full verifier rejection is [XSH #1714](https://github.com/laputa-systems/xsh/issues/1714), unclaimed. [LAB-38](research/LAB-38-print-spelling.md) rejects print grammar reduction; [XSH #1715](https://github.com/laputa-systems/xsh/issues/1715) separately reports wrong dotted literal diagnostic suggestion. LAB-50 tests actual assign-let mistake concentration, not blanket implicit mutability. [LAB-43](research/LAB-43-typed-html.md) renders eight real golden Stuff rows with existing typed pure code, no new syntax. [LAB-45](research/LAB-45-private-provenance.md) finds private nominal shape can be constructed through documented conversions; use actual raw-input context serialization and real property validation, not nominal authority. [LAB-17](research/LAB-17-language-subtraction.md) found postfix guards the sole first-screen prototype candidate; [LAB-21](https://github.com/joshuarli/lab/pull/33) freezes the isolated candidate, guide and exact larger-host gates, not candidate qualification. [LAB-26](research/LAB-26-command-splice.md) classified 217 command syntax and 1,276 noncommand sites with parser-backed equality; 42 unresolved sites plus direct AST and checked-argument qualification block a command-splice proposal. [LAB-25](research/LAB-25-capability-lifetime.md) completed 58 actual interpreter controls: existing ownership suffices for tested cases, unchecked versus checked release matters, and cached-path cleanup can target a replacement. The redundant-close autofix can erase a temporary-root release failure ([XSH #1712](https://github.com/laputa-systems/xsh/issues/1712)); unclaimed owner-facing bug report, no product change. No Luna evaluation yet; do not claim agent gain.
- **Delivery boundary:** [LAB-12 B evidence](../lab/evidence/refresh/2026-12-27-lab12-native-b-4201.md) records 110/110 actual linked GNU comparisons including failed direct scalar dispatch and corrected wrapper witness. Product qualification and Joshua's decision still hold. Separate ordinary native feature compiler repair [XSH #1711](https://github.com/laputa-systems/xsh/pull/1711) merged at `3aa4dcb9`; exact default Test and Lint passed, but actual Crabc warning-deny packaging failed on four pre-existing unused coverage bindings. Existing owner [XSH #1713](https://github.com/laputa-systems/xsh/pull/1713) repaired the exact release blocker, merged at `ff1c5833`; exact postmerge Test 52053264351 and Lint 52053264646 green. Automatic Release 52054742342 queued after superseding 52051928354; verify the actual published `RELEASE_SHA` and complete platform artifacts before claiming shipment. No duplicate writer or manual release. [MIR #1709](https://github.com/laputa-systems/xsh/pull/1709) merged at `75b97387` after exact current native qualification (1,350 inputs, 388 expected failures, zero differences; snapshots/cleanup/interrupt verified) and all Test/Lint checks. Landed tree matches tested preview; default Test/Lint green, #1708 closed and own claim released. Automatic publication remains pending behind the serialized release. No performance or release claim. The previous native-program owner remains the integration writer for their work.

**04:13 UTC follow-up:** archived independent research LAB-48/49/50/52–64 on master. The next wave should favor architectural experiments over additional narrow source-level tweaks.
- [LAB-61](research/LAB-61-xld-name-direct-route.md): direct validated UTF-8 on the real 64-object parser cohort eliminates 25,648 ordinary decoder calls, but reduces whole allocation events only 1.35% and requested bytes 0.814%; peak unchanged. All typed objects, 450 test executions and tiny link controls match; no timing/native claim. [LAB-52](https://github.com/joshuarli/lab/pull/76) falsifies moving the cold decoder body alone. Do not stack these with LAB-42 before independent qualification.
- [LAB-60](research/LAB-60-physical-slot-high-water.md): controlled wide-vs-compact cold branch deep recursion adds 43,536 B peak thread allocation balance with identical per-call slope. Logical slot identity and physical storage/ownership must be separate; hold implementation pending real slot-pressure/consumer qualification.
- [LAB-48](https://github.com/joshuarli/lab/pull/71), [LAB-57](https://github.com/joshuarli/lab/pull/77), and [LAB-64](research/LAB-64-semantic-symbol-roles.md): actual XTS/XLD image body root roles and canonical shipping symbol prefix (2,099) qualified; four immutable images decode exactly through final byte. New semantic positions 506/421; mixed metadata/literal provenance must be partitioned, not globally rewritten. Full verifier, general role exclusivity and portable artifact execution remain held.
- [LAB-58](https://github.com/joshuarli/lab/pull/81): actual safe Laputa PM selected CLI commands share identical static input closures (33 source and seven embedded modules) yet cold command images are separate; no checker-cost claim. Phase counters are still waiting for an exact published runtime. [LAB-54](https://github.com/joshuarli/lab/pull/72) verifies same-path comment/semantic invalidation and restoration without reuse shortcut.
- [LAB-55](https://github.com/joshuarli/lab/pull/70), [LAB-59](https://github.com/joshuarli/lab/pull/74), [LAB-63](research/LAB-63-glob-literals.md): XSH lexical component now compares 61,094 tokens, 279 diagnostics, 1,545 text, 279 byte, 290 path, 215 glob payload records; all match, 1,589 rows explicitly refused. Glob coverage has only seven distinct patterns; no runtime or full parser qualification.
- [LAB-50](https://github.com/joshuarli/lab/pull/69), [LAB-56](https://github.com/joshuarli/lab/pull/75) and [LAB-62](research/LAB-62-value-discard.md): retain explicit binding/discard and initializer boundaries; existing structured repair matches two historical accepted whole programs. XSH #1716 tracks the distinct assignment diagnostic, unclaimed. Do not infer current Luna success from older exposed evidence.
- Next independent preregistered studies: LAB-65 portable dependency/typed relocation partition; LAB-66 larger compact record/arena architecture on real data; LAB-67 effect/ownership translation validator; LAB-68 typed reactive frontend; LAB-69 checked-unit dependency invalidation; LAB-70 callable bounded self-host parser. Hold core builds on this memory-constrained host. No speculative mainline/product or consumer changes, no Luna substitution, no xinfer.

**04:26 UTC architectural wave:** all six next-wave studies archived; results below are experimental, not product promotion.
- [LAB-66](research/LAB-66-xld-symbol-columns.md): genuine source-level column representation of 19,850 symbols across the real 64-object cohort. Complete typed Object reconstruction and ordered name/rank controls passed; fresh ABBA incremental retained PSS/private decreased 22.36%, absolute retained PSS 7.42%, tracked execution peak 9.35%; requests grew 2.83% and bytes 2.76%. Direct producer integration still unproven; not a compiler, whole-link or speed result.
- [LAB-65](research/LAB-65-portable-dependency-plan.md): all three actual artifact A/B canonical dependency plans matched (XTS 9,701 typed edges, XLD 8,216, fixture 16). Mixed literal/nominal row must split, original literal bytes preserved. 21 model controls pass; explicit activation hold until exhaustive codec, live resolver/source identity and fresh Full proof. No altered artifact loaded.
- [LAB-67](research/LAB-67-ordered-ownership-validator.md): restricted ordered effect and ownership validator 3,027 model cases, 800 admitted exact, 12 refused families with 1,311 counterexamples, seven malformed certificate refusals; 36 direct interpreter controls, 18 traces, six actual signal readiness checks and three original XTS predicates. No authenticated compiler IR proof or generic fusion claim.
- [LAB-69](research/LAB-69-checked-unit-invalidation.md) and [LAB-71](research/LAB-71-checker-context-boundary.md): true PM/XTS dependency graphs (34/25 user sources), 19/19 model comparisons; actual checker counterexample to graph-only identity: identical imported closure, root args Str→Bytes changes imported type judgment. Current ArgsDomain already protects it. Bound owner/source/semantic facts; global constructor cache sharing is not proof of semantic leakage. Phase allocation still awaits exact published runtime.
- [LAB-68](research/LAB-68-fleet-reactive.md): typed XSH reactive keyed-list model grounded in current Stats source matches independent 35-event full oracle, effects, identity and patches, catches all five deliberate mutants. 58/175 stage recomputations and 98/369 fragment serializations, equal input/key scans; operation counts only, not actual browser/Stats/runtime speed.
- [LAB-70](research/LAB-70-expression-frontend.md): callable typed XSH expression parser over lexer, 53 complete structural trees (254 nodes, 30 independently observed CST groups), independently selected 72 official fragments and actual 228 Rust structural queries. 16 refusals, three CLI-oracle holds; two precedence/associativity mutants caught. Not raw arena-span or whole frontend parity.
- Next independent work: LAB-72 direct symbol-column production without conversion; LAB-73 actual unequal-length prepared-root controls; LAB-74 XSQLite library preparation allocation; LAB-75 XSQLite runtime page assembly; LAB-76 event-driven typed frontend dependency tracking; LAB-77 complete bounded statement-body parser. Existing source owner and production holds unchanged. Replacement release 52054742342 still queued as of 04:26, waiting for prior Darwin package. No manual release.

**04:40 UTC follow-up:** next studies are archived with independent evidence; research still does not authorize production merges.
- [LAB-72](research/LAB-72-xld-direct-symbol-columns.md): direct private symbol-column construction on the original 64 inputs reduces incremental retained PSS/private 24.19%, tracked execution peak 10.42%, allocation events 4.65%, requested bytes 1.21% vs pristine. Direct vs transpose requested bytes 3.86% lower misses its separate 5% criterion. 450 restored-adapter tests and tiny actual links exact. Sustained representation through real resolution is LAB-79; no compiler/full closure/speed claim.
- [LAB-73](research/LAB-73-unequal-origin.md), [LAB-80](research/LAB-80-portable-envelope.md): 64 real published-product controls across unequal roots and unmodified XTS scanner, independently decoded typed plans equal across genuine artifacts. Ten exact original capsule reconstructions and ten standalone destination-semantic projections, no executable image produced. Actual aliases distinguish lexical source labels from canonical module owners; manifest unavailable so alias support held. Four opaque-body pairs match, mixed literal/nominal fixture has ten genuine differing opaque bytes. Cause unclassified; exhaustive source-defined codec, live resolver and fresh Full verification must precede portable activation.
- [LAB-74](research/LAB-74-xsqlite-preparation-shape.md), [LAB-78](research/LAB-78-owned-fact-views.md): eight exact pinned aef library allocation reports, requested totals 10.48/102.8/75.43/34.23 MB; full CLI topology only 73 nodes/544 edges. Repeated fact assembly is source-supported hypothesis, not attributed cost. 146 scoped and 146 prefix model comparisons plus 32 adverse refusal controls preserve entry-specific publication ordering, but universal shared global-index enumeration costly; reject that representation. Actual phase counters still awaited before compiler optimization.
- [LAB-75](research/LAB-75-page-assembly.md) actual five XSQLite btree pages: private byte-image chunk assembly requested bytes −77.88%/−81.78%, peak thread balance ~−40%, all 32 existing codec test executions exact. No RSS, SQL throughput, native or allocator/checkpoint legality conclusion. [LAB-81](research/LAB-81-builder-transfer-screen.md) rejects duplicate XLD builder (already chunked) and bounded tiny XTS emission rewrite (<0.5% local residual upper bound); use generic proof instead.
- [LAB-76](research/LAB-76-event-invalidation.md) 109-event typed reactive workload: 50,810 encoded key items eliminated, 11,492 rebuilt index entries to 313 updates; all 12 normal and 20 adverse runs exact. Root-membership specialization trims redundant sorting but increases counted work proxy; actual allocation comparisons in LAB-82. No browser/CPU/actual Stats equivalence.
- [LAB-77](research/LAB-77-function-frontend.md) 27 complete original simple functions, 37 ordered source-framed statements, 90 independently matched expression nodes, 476 tokens/61 Rust CST groups; 11 refusals, nine ambiguous holds, both mutants caught and LAB70 regression exact. No raw statement-arena parity. LAB-83 evaluates a restricted executable pipeline only on independently authored owned programs.
- Active questions LAB-79 sustained real symbol resolution, LAB-82 actual reactive allocations, LAB-83 restricted typed program execution, LAB-84 generic private-byte builder proof, LAB-85 concrete schema-instantiation observer, LAB-86 exact remaining typed codec roles. No production or consumer edits; actual published release remains held by existing serialized package workflow.

**04:57 UTC follow-up:** real architecture work has advanced; the XLD, frontend and portable cache implementation gates are now explicit.
- [LAB-79](research/LAB-79-xld-column-resolution.md) and [LAB-87](research/LAB-87-xld-selective-symbol-rows.md): sustained actual resolution columns cut incremental retained PSS/private 30.20%, tracked peak 10.46%; unconditional full-plan escape worsens both. At the actual later version/export site only 2,830/19,850 rows are demanded, 85.74% fewer logical reconstructions, G vs full escape −19.36% tracked peak/−13.63% absolute RSS, G vs projected E +0.007% peak. Both 666 adapter-test sets exact. Shared mapping confound limits E/G PSS conclusion. This closes the source-level design series; use larger-host single-owner compiler integration with full original runtime closure, actual static product, observed representation and failure/interrupt/observer equivalence. No whole-link speed or native qualification.
- [LAB-86](research/LAB-86-opaque-string-roles.md): all ten LAB80 opaque mixed-fixture differences source-defined typed String fields (structured error, variant, method names, driver slot/sync/binding). 21,764 actual selected visits, all five remaining opaque streams exactly equal and 12 adverse controls pass. No inference that unvisited roles are portable; LAB-94 generates a full source-indexed visitation contract, exhaustive codec/actual destination Full approval still held.
- [LAB-83](research/LAB-83-mini-pipeline.md) and [LAB-89](research/LAB-89-control-flow.md): actual XSH-authored frontend, restricted typed stack compiler and VM matches 652 owned programs, then adds if/else/while, lexical scopes and early return with 35 new independent programs. All 687 frozen outcomes match within explicit scope/step limits; typed branch joins and wrong implementation controls detect differences. No arbitrary bytecode admission, historical author execution or full self-hosting proof. LAB-95 advances exact real pure-library code.
- [LAB-82](research/LAB-82-reactive-allocations.md), [LAB-88](research/LAB-88-lean-reactive-library.md): on 109-event trace actual compact execution requests −54.1%/bytes −45.6%; lean typed library reduces matching total cold requested bytes 23.04% on large, still increases small cold 24.23%. Six actual Full prepared hits, warm allocation probe no receipt => hold. [LAB-93](research/LAB-93-stats-component-handoff.md) actual Stats prerequisites fail exact Node and offline namespace; no browser tests, preserve prepared-host protocol rather than simulate.
- [LAB-84](research/LAB-84-private-byte-builder-proof.md) exact interval validator approves 963 model plans without byte difference, overlap/descriptor/owner faults and all seven modeled schedule mutants refused/detected; 38 actual controls, 18 same-shape traces, six owned external signal outcomes. Cross-shape observer traces differ: allocation/failure/checkpoint/IR proof remains held. [LAB-92](https://github.com/joshuarli/lab/pull/115) exact immutable whole-frame aggregate result reuse: −81.85%/−78.32% requested execution bytes whole/collation; same 26,657 SQLite comparisons across all four reference arms, independent controls, original nonaggregate/frame calls intact; overhead on unaffected paths, no checkpoint/observer/allocator proof. LAB-98 independently tests identical consecutive RANGE/GROUPS frames.
- [LAB-85](research/LAB-85-schema-instantiation.md) actual checker counters cannot isolate concrete schema-cache costs. [LAB-90](research/LAB-90-context-batched-update-result.md) actual COW batching failed prereg execution economics, stop; preparation decrease not ownership result. [LAB-91](https://github.com/joshuarli/lab/pull/109) real window-index screen below 5% threshold, reject. Phase-specific attribution still depends on actual qualifying release; newer Release 52057569859 has Linux packaging underway behind cancelled prior run, no intervention.
- Current bounded independent next questions: LAB-94 generated codec visitation; LAB-95 useful exact pure-library subset; LAB-96 XSQLite retained typed rows; LAB-97 formal interval byte equality; LAB-98 repeated validated frames; LAB-99 concrete capability lifetime ergonomics. Production still held; no xinfer and no substitute Luna.

**05:08 UTC follow-up:** executable and formal prototypes now provide stronger qualification foundations; none is a production compiler change.
- [LAB-94](research/LAB-94-generated-codec-contract.md): generated source-linked schema covers all 669,972 observed packed rows and all 2,226,458 physical extra words across ten immutable images, plus 116 raw/9 semantic section boundaries per image. Source-defined function body owner verification resolved 37,796 remaining words. 243 declared tags, 135 observed; unobserved tags, four declaration joins, 110 recursive context fields, custom codec semantics and dependent identities/order remain hard gates. LAB-101 targets source-defined direct/context role closure, not a runnable image.
- [LAB-95](https://github.com/joshuarli/lab/pull/114): actual unchanged 1,310-byte WC UTF-8 helper family executes in the XSH-authored compiler/VM with immutable Bytes, optional byte lookup and lazy fallback, 320 complete owned programs and 640 actual published reference invocations, representative 136 candidate CLI runs, all 687 prior regressions, eight adverse verifier controls and four mutants. Not full WC/self-hosted compiler. LAB-103 targets exact pinned wide-limb helper named record/list operations; LAB-104 formal typed-stack invariant is independent.
- [LAB-97](research/LAB-97-interval-lean-proof-result.md), [LAB-100](research/LAB-100-column-lean-proof-result.md), [LAB-102](https://github.com/joshuarli/lab/pull/124): actual pinned Lean 4.37.1 kernel proofs checked warnings-denied, standard trusted axioms only, no unfinished proofs/custom axioms. Disjoint byte-image equality; arbitrary heterogeneous table transpose/read/projection/append/ordered-demand equality with negative ragged/order examples; exact prior successful reduction reuse preserves finite ordered output and first semantic error/complete publication prefix. These are abstract mathematical components, not authenticated XSH IR, runtime alias/atomicity, allocator, interruption or observer proofs. Preserve original source validation and independent actual product gates.
- [LAB-98](https://github.com/joshuarli/lab/pull/120): independently from LAB92, actual consecutive exact frame reuse for RANGE/GROUPS, 13 original frame witnesses matching observed routes, all 26 complete profiles and 52 repeated actual allocation runs exact, default/real/filter requested bytes fall 38.28/22.66/40.27%; small peak increase and unaffected cases below 5% overhead. GROUPS no material win. Full original SQLite comparison suite exact both execution routes. No release or runtime checkpoint proof.
- [LAB-99](research/LAB-99-jobserver-scope.md): 10 actual private FIFO/child controls show lexical worker cleanup preserves token conservation only when already-consuming reader remains outer-owned/borrowed and explicitly drained. Blind co-owned cancellation reaps both but loses one consumed token, primary error/defer/timeout/foreign-handle cases tested. No actual Buildlib scheduler changes or new language rules.
- Ongoing: LAB-96 XSQLite mixed actual row representation (original real semantic gates passed, retained memory measurement confounded; no adoption); LAB-101 direct/context codec closure; LAB-103 pure collection/record library execution; LAB-104 narrow Lean typed stack safety; LAB-105 nominal error-pattern refinements separate from rejected inference/subtraction; LAB-106 formal exclusive-owner update noninterference. Latest XSH release52057569859 all three package jobs active; do not infer published source from displayed SHA. No new production edits or xinfer.

**05:21 UTC follow-up:** source-level research has matured into concrete implementation and formal certificate boundaries. Continue independent exploration rather than product changes.
- [LAB-103](https://github.com/joshuarli/lab/pull/122) executes exact original shuf wide-limb functions (deterministic, no random): typed List[Int], indexed write/read, checked index/RHS ordering, value snapshots, named WideSum record, bounded range. 278 owned programs with 252 full BigInt comparisons, 556 actual reference calls and 100 representative candidate CLI calls. All 1,007 prior fixtures replay; one predeclared literal List.len scope promotion matches original reference success2, never concealed. No full shuf/self-host/native proof.
- [LAB-104](research/LAB-104-typed-stack-lean-proof-result.md) and [LAB-109](research/LAB-109-initialized-slot-lean-proof-result.md): actual Lean kernel proofs of restricted typed stack local/bounded transitions, then definite initialized-set refinement on prior unchanged model. Branch/loop joins preserve required initialized slots, actual load lemma and typed args-only initialization; fake Bool/Int0, one-branch store and zero-iteration loop controls reject. Actual compiler must still authenticate source/IR and generation of certificates, real call/type/cleanup/interrupt semantics. LAB-116 independent actual emitted IR audit next, not compiler replacement.
- [LAB-106](https://github.com/joshuarli/lab/pull/129), [LAB-110](https://github.com/joshuarli/lab/pull/132), [LAB-111](research/LAB-111-column-ownership-contract-result.md): checked Lean formal exclusive last-use update noninterference and first failure, full finite eager predicate scan to total private fold with state/events/error, and composition of unchanged LAB100+106 table/owner models. Actual retained/deferred observations and demanded rows preserved under mathematical assumptions, exact failure leaves original heap unpublished, counterexamples for alias/short-circuit/late error/misaligned columns. No actual compiler/physical allocator/observer/interrupt proof or speed claim.
- [LAB-101](research/LAB-101-direct-context-contract.md) completes source-indexed 110 context/54 custom/4 direct declaration dispositions, actual 561,250 direct String/optional fields, 461,586 ID checks and 15,190 owner visits, no selected mismatches. [LAB-107](research/LAB-107-generic-image-branches.md) genuine 8 fresh original published-product images, 60 invocations, actual previously absent sealed generic TargetVariant, RecordOverride, materialization and UnionMember branches; same physical pool row literal + five nominal refs splits under actual source-root change with exact typed role/source and output. This closes another major branch gap, not every declared role. One larger-host macro-owned typed emitter/decoder and fresh destination proof is next; no more broad numeric-site census, no activation here.
- [LAB-96](research/LAB-96-xsqlite-variant-row-arena.md) exact original SQLite walk 25,457 entries, 7,637 mixed rows/26,548 typed cells and ordered consumer parity, tracked peak −7.56%, alloc bytes +3.39%, both retained measurements confounded/noisy. Reject tested mixed variant arena; do not extrapolate XLD column win. [LAB-108](research/LAB-108-xts-token-retention-screen.md) real published XTS parser scanner active but no shipping retained token table dispatch; genuine observed binder table too small. Larger pin-qualified checker workload needed, not a synthetic transcript.
- [LAB-105](research/LAB-105-nominal-error-patterns.md) recommends narrow P2 closed nominal Result value-match RFC after 24 real checker controls and two existing runtime routes; 18 src/22 test lexical candidate first arms, only three inspected actual value-tail examples. P4 held (canonical family+variant needed, no actual closed-union demand observed), no statement/inference change. LAB-112 isolated patch/experimental guide only, awaiting actual compiler and Luna, product unchanged.
- Active next: LAB-112 narrow P2 patch/guide; LAB-113 genuine larger XTS text emitter profile; LAB-114 actual checked Result/error library; LAB-115 genuine larger XTS checker candidate gate; LAB-116 independent actual typed IR certificate audit; LAB-117 read-only actual emitted native source compilation economics. XSH Release52057569859 still packaging, verify actual published source and product separately. No speculation merges, no xinfer.

### Convergence and radical language lane (owner steering, 2026-12-26 21:22 PT)

The two independent tracks above remain active. The owner now wants a continuously executable common experimental substrate, not a growing collection of disconnected reports, and an independent language experiment that challenges the current Result/error/control model. These are additional research priorities, not approval for production changes.

**Convergence (LAB-118).** Reuse the already-executable XSH-authored compiler/VM (LAB-103, incorporating the checked Result extension from LAB-114 once qualified), not a new harness. A single convergence writer owns its reusable common entry, typed IR and selectable experimental arms; independent lanes continue to produce qualified artifacts. Begin with authenticated typed stack/definite initialization (LAB-104/109 and independent actual IR audit LAB-116), then combine actually supported representation, ownership, effect/fusion and selective materialization rules (LAB-100/102/106/110/111 and the measured XLD series). Freeze independent baseline and single-factor arms before combinations, exact outputs/errors and refusal behavior, measured runtime allocation/retention, generated code and preparation costs. Use real unchanged library routines and actual pinned fleet fixtures within supported scope; prove what is executed, not simply admitted. Actual full XSH/XTS/XLD and static shipping integration remain distinct larger-host gates because this cloud has twice hit the core-build memory guard. Where semantics cannot yet be authenticated, refuse the experimental arm, retain the concrete missing proof and keep a runnable baseline. Do not claim mini-VM gains as native or whole-product results.

**Radical compositional nonlocal control (LAB-119).** LAB-13's negative result applies to its restricted current-API inference hypothesis only. It does not reject the more ambitious Blood-inspired language direction. Compare the primary Blood, Koka and Zig designs with production XSH, then choose a small competing executable calculus rather than bolt features onto today's Result. Explore arbitrary typed payloads, exact canonical tagged outcome rows, union/subtraction, principal inference with row-polymorphic callbacks, precise experimental host contracts, typed handlers, and unifying existing Result/error families/unions/propagation where that actually subtracts concepts. Explicitly investigate non-failure alternative control transfer separate from failure-triggered cleanup/retry/diagnostics and cancellation. Build actual executable typed prototype and substantial greenfield agent orchestration, build scheduling and OS reconciliation examples under owned/private simulation only. Qualify independent semantics, mutation and type/handler/cleanup/ordering controls; compare guide size, grammar and concepts removed, not just token counts. Freeze candidate toolchain and matching guide with digests and hypothesis; compare to production XSH and TypeScript through the existing exposed author-screen methodology when qualified Luna API access is available. Do not substitute another model or open the sealed exam. This lane may fail; don't dilute it into incremental error diagnostics.

**Separate incremental delivery:** complete LAB-112's focused P2 closed nominal Result value-match isolated source RFC/patch and matching guide, no speculative production merge. Independently qualify reported XSH #1714 (LAB-120): refresh exact issue/claims and current source, reproduce on actual published product, ordinary precise repair only if no competing owner, existing Fleet claim/CI and qualified normal product gates; preserve source correction and unresolved cases, never merge a broader change as a bug fix. P4 and broad inference remain separate from the radical experiment, with no blanket conclusion from prior current-API studies.

Continue the other independent experiments (actual pure library Result/checked propagation, typed IR audit, real workload/source economics and formal shared components) while the two new architecture lanes proceed. Maintain actual release verification, don't manually intervene in existing serialized release, no xinfer work. No speculative product, consumer or larger-host execution without the established authorization and capabilities.

**06:42 UTC convergence/language milestone.** [LAB-118 #150](https://github.com/joshuarli/lab/pull/150) shared actual XSH-authored compiler/VM 1,285 cases/3,744 comparisons, actual independent slot/certificate audit [#149](https://github.com/joshuarli/lab/pull/149) and bounded Lean slot value relation. Actual banked mini-VM allocation overhead on unchanged WC/XTS531B, not native gain. [#157](https://github.com/joshuarli/lab/pull/157) checked Result/guarded break1424/4143, [#155](https://github.com/joshuarli/lab/pull/155) independent actual typed/slot audit. [#166](https://github.com/joshuarli/lab/pull/166) private same immutable Program admission reuse full1424/4143 and1,680 selected actual each-vs-once; repeat8 cert allocation events −27.4%/bytes−10.74% (161.6MB), combined −25.52/−9.85%, one repeat near zero. Actual prepare_mode calls30→10, attributed−46.17MB at repeat3, VM execution unchanged; direct scalar rebox0.267% root cannot close observed ~58.66MB bank VM gap, park. No CPU, retained or native performance claim.

[LAB-123 #144](https://github.com/joshuarli/lab/pull/144) finite source-local named schemas/mixed typed payloads exact Count donor. [#171](https://github.com/joshuarli/lab/pull/171) integrated common compiler all1,567 cases and4,476 exact comparisons (11 original explicit holds), prior1,424 exact, selected35+8 both routes, prepared authority and44 controls7/37 closing18 original unsafe accepts. [LAB-143 #163](https://github.com/joshuarli/lab/pull/163)/[#170](https://github.com/joshuarli/lab/pull/170) independent actual source→Program including ordered schema/observer, 118 functions/1,007PCs/862 init bits/76 logical slots,39 Err terminals incl2 genuine nonempty prefixes; no malformed execution or hostile-loader/native proof. [LAB-140 #161](https://github.com/joshuarli/lab/pull/161)150 actual emitted sources/188 dedup units,8,442 liveness queries/24,029 bounded path states,17 caps explicitly separated, no demonstrated real-library nonescaping update (93/94 local singles and102/107 demand singles may escape; zero physical-modeled single list-set). Better narrow non-mutating representation lead85 static direct projection-only callsites (83 same Count.add donor,2 other,65 success). [LAB-151 #168](https://github.com/joshuarli/lab/pull/168) strict source/callee/nominal/field/order/lossless signed literal certificate plus89 windows/2,307 original steps/69,004 virtual prefix controls and85 BigInt reference cases,30 malformed/forged check-only rejects,41 unsafe literal occurrences re-audited188 exact units no collision. Independent PASS bounded certificate not actual optimized execution. Current sole writer's exact projection source a8b3911 passes all156 actual plan rows/89 independent sites including full signed literal/nominal/span/PC. Actual normal+forced budget receipts byte-identical: 8,464 original and1,920 real XLD-size data triplets, plus separate120 mixed Int/Bool controls (14 actual processes, exact overflow PC8 budget13); five long zero-eligible source controls/route deliberately incomplete all-budget bound but full4096 parity. Six actual SIGTERM process-boundary controls, no poll-cadence proof. Private scalar bundle side binding and exact parsed source AST/call identity; actual original opcode/fuel/first error and prior observation unchanged. [Projection #185](https://github.com/joshuarli/lab/pull/185) full prior1,567/4,476 exact, six matched allocator controls **negative**. Repeat8 replacement vs same-source probe +0.721% events/+0.223% bytes; vs same-source cert +90.277% events/+94.137% bytes. Even with shared plan cost the replacement loses; no extra old-baseline comparison justified. Exact patch +493 raw receipts/8,029,273B and independent remote verification archived, canonical #171 pipeline byte-identically restored; no forward overhead. Checker passed; extra lint22 warnings retained, no suppressions or green claim. Next LAB186 measured source compiler/preparation attribution on canonical #171: prior source profile suggests outer lex and duplicated per-function lex dominate actual compiler allocations; confirm canonical A/A before isolated original-token-slice reuse factor, preserve exact parse/canonical Program/fuel/refusal/spans. No native/time claim. Real XLD-size operands only, not full-link.

[LAB-119](https://github.com/joshuarli/lab/pull/145) pure textual calculus69/69+5/5; [LAB-124](https://github.com/joshuarli/lab/pull/151) bounded ordinary/callback inference194/194+5/5 and guide476→417, actual seven matched pure outputs. [LAB-127](https://github.com/joshuarli/lab/pull/156) fixed syntactic finite row algebra proof. [LAB-134 #158](https://github.com/joshuarli/lab/pull/158) actual classless local selector S vs handler/rethrow H724/8, both runtime160/160, H81/160 minimal vs S160/160, class-report adapter cost real. [#159](https://github.com/joshuarli/lab/pull/159) Pure total hygienic cleanup observation proof. [LAB-142 #162](https://github.com/joshuarli/lab/pull/162) conditional DNF1997/5, H restores160/160, guarded128 and nested1024 concrete exact, explicit complexity refusal, signatures851→2013B and guide396→428; selector still useful. [#164](https://github.com/joshuarli/lab/pull/164) bounded DNF accepted semantics Lean17 proofs13 controls, not actual solver correctness. [LAB-150 #165](https://github.com/joshuarli/lab/pull/165) 276 substantial fictional graph fixtures/2211 checks, five actual wires exact independent Kahn oracle (V4 H, V3 S, V2, published XSH, Node TS erasure). H/S precise callback vs V2; source S3443/H3539 +1051 class adapter totals4494/4590 exceed XSH4045 and TS2977. TypeScript static check unavailable; task guides H428/S383/V2 417/XSH253/TS192, no equal-full-language or model claim. [LAB-158 #169](https://github.com/joshuarli/lab/pull/169) closed typed captured outcome stored value with capture/resume builtins,152/152+5 mutants+separate malformed mutation, first harness failure preserved and test-only corrected, source983 vs1594B (−38.3%) in matched Result-like task, guide435. [#172](https://github.com/joshuarli/lab/pull/172) bounded pure capture/resume membership/trace theorem, no source solver or real effect proof. [LAB-166 #174](https://github.com/joshuarli/lab/pull/174) rank1 symbolic captured rows and safe joins597/597+4 mutants, exact generic gather/replay latent rows and bounded monomorphic runtime, cap refusal, V5→V6 guide435→467 and source837→906 lines, no added runtime primitive. [LAB-174 #178](https://github.com/joshuarli/lab/pull/178) pure fictional catalog55 batches/273 requests,357 checks, V6 precise/broad and XSH broad/family exact independent reports; leaf2/8, prepare6/8, recovery1/7, full pipeline8 both, broad nominal payload preserved. Actual XSH family match exhaustive, broad requires else. [LAB-182 #181](https://github.com/joshuarli/lab/pull/181) stronger current published3e030ded incumbent works explicit closed multi-family unions, direct ? and generic captured Result batch + lexical immutable callback, all55 wires exact and separate typed TS runtime. Direct variant patterns over union refuse, explicit nested family type-pattern + exhaustive variants works, no catchall; separate expected Result literal annotation correction preserved. V6 authored3647B vs traced XSH union4481, TS3412 runtime only, XSH generic batch77B vs V6 thunk capture134; direct+generic proof duplicate714B not comparable author cost. XSH task guide403 vs V6 467, narrow scope not equal full coverage. Do not justify language replacement merely from broad existing APIs; strongest XSH is future Luna baseline. [LAB-184 #184](https://github.com/joshuarli/lab/pull/184) competing typed Captured case replaces handle 1:1, first1841/1842 mutant activation gap retained then one harness index correction, actual1842/1842 incl graph/catalog/64 callback pairs, exact conditional residual/trace/cleanup. Negative subtraction: core906→932 lines (+1797B), guide467→507 words, graph3539→3746B, catalog3647→3704B direct/3785 mechanical; retain handle, no extra primitive justified by direct stored classification. Next LAB187 actual source/guide subtraction screen on pinned XTS/XLD/Buildlib and approved exposed checker-only mistake corpus, prior subtraction/keep decisions excluded; exact owned adaptation for strongest genuinely removable meaning/syntax, no sealed/Luna substitution or untrusted execution. Separate LAB185 focused closed explicit union variant-pattern RFC/possible detached test-only/source patch (observed strongest-incumbent nested report overhead313B) preserve exact nominal family/variant coverage, no production or unchecked inference. Qualified Luna route still unavailable, no substitute/sealed/model claims.

**Actual checker allocation phase result.** Full release52057569859 Darwin failed trusted-cache receipt expects [1,1,0,1], actual [1,1,1,0], 17,610 pass/1 fail; [XSH #1721](https://github.com/laputa-systems/xsh/issues/1721) existing release owner follow-up, no assertion weakening. Both Linux package and normal pre-release publication exact RELEASE_SHA35e375a971999a07faafd7267932d69277ee4d91; published checksum+both archives+four static PIE Crabc ELF members and source phase telemetry verified. [LAB34 supplemental #173](https://github.com/joshuarli/lab/pull/173) separate research-only prerelease x86 arm exact real cold XTS296bb334 --help and XLDa18d27b6 --version 2+2, all exact old oracle and strict phase conservation, A/A allocation count/byte variation zero. XTS construction3,818,171,674B, checker3,333,059,868 (87.295%) /84.159% request count; lower11.362%, declaration0.539%. XLD construction1,768,569,218B, checker1,118,089,275 (63.220%) /56.839% request count; lower34.087%, declarations1.065%. Coarse bucket, no causal site/retained/speed proof. Prioritize finer checker observation, not standalone declaration packing. [LAB-168 #177](https://github.com/joshuarli/lab/pull/177) real XLD table 352 options exact controlled inferred-vs-typed helper 32/256, corrected12/12 after preserved doc-placement failure. Failed predeclared quantified-resolution gate (all0 and same scheme count), but actual annotated source high-N checker count +121.26%, bytes+55.45% when inferred; no specific Rust allocation interpretation. [LAB-176 #179](https://github.com/joshuarli/lab/pull/179) exact existing imported root identity witness actual quantified resolutions1→8 with body1. [LAB-178 #180](https://github.com/joshuarli/lab/pull/180) admitted matched root32/256 quantified vs typed both logical counter gate and 8 cold allocation controls pass; mono0/0 vs generic32/256 counted, body constant1 and A/A exact. At256 generic checker requests+259.908%, bytes+116.415%, difference-in-differences15,352 requests/2,073,776B; lower D10,666/2,750,456B. Inherent mono instance reuse/fresh evidence and distinct diagnostic route, not individual allocator site or actual XLD fraction. [LAB-175 #176](https://github.com/joshuarli/lab/pull/176) controlled monomorphic pure owner-count/fact distribution 40 actual processes pass after two preserved parse/docs stops, all phase A/A exact. Split/packed bytes3.64→5.52×, split/repeat3.49→4.78× while repeat/packed same2 bodies1.04→1.15×; same many-owner S/C distribution near/opposite (.982/.947), all fresh/constraints/unifications/quantified resolutions0. Module split1→8 check bytes1.284× with same33 entries/import/namespace confounds. Checker includes finalize declarations, compact-publication bucket distinct. [LAB-180 #182](https://github.com/joshuarli/lab/pull/182) actual all48 processes, 144 A/A phase+total count/byte metrics identical; check-byte width×owner D_I +2,790,412/+11,225,036 at W64/256, count−23/−31; D_M +3,061,060/+12,320,228 count+292/+410; triple conditional +270,648/+1,095,192 bytes, count+315/+441. Immutable interaction ~10.3× conditional, actual I/M logical counters equal. Source-driven possibility: before-callers hidden-name removal invokes Arc::make_mut after shallow shared snapshot even if absent, distinct from conditional flatten when mutable visible; not site/path proof. Rough unparsed pinned XTS/XLD scan suggests global mutable trigger uncommon. Prioritize actual hidden-name/width/path observation, not speculative patch. LAB188 final narrow hidden later inert binding before/after all defs at matched scope/owner/source shape, exact plain gate first. LAB181 detached larger-host diagnostic patch (apply-check only; uncompiled) exclusive nested checker traffic categories/actual remove-present-vs-absent and prospective A/A conservation real XTS/XLD/root witness. No core build or production changes.

**Separate ordinary delivery.** [LAB-112](research/LAB-112-closed-result-coverage.md) isolated narrow P2 RFC not compiled/merged. [LAB-120 #154](https://github.com/joshuarli/lab/pull/154) actual #1714 repro. [XSH #1720](https://github.com/laputa-systems/xsh/pull/1720) exact ordinary qualified ground Capture verifier repair merged494ac3fd (head cf71c476, fresh PR Test52065774554 and Lint52065774429 green all required Rust/XSH interpreter shards, actual normal/forced cleanup diagnostic, negative checks), #1714 closed. Master advanced disjoint #1719 test suite during merge; first parent59e337bb, combined tree differs from tested preview but exact three touched blobs identical; [LAB120 final #186](https://github.com/joshuarli/lab/pull/186) fresh combined-tree default Test52067756449 and Lint52067756470 all success; exact claimed lease released and issue closed. Exact merger automatic release52067799987 superseded (no tag); descendant a09c358d includes #1722 owner Darwin receipt correction (PR reports2 actual macOS tests passed); normal automatic Release52069911038 pending, no published full release yet. #1721 original release failure preserved. No AOT or shipped claim, no manual release/repin, no speculative language/ownership/compiler changes to XSH.

**06:49 UTC measured mechanism checkpoint.** [LAB-188 #189](https://github.com/joshuarli/lab/pull/189) merged e7a70478: all48 first-try actual runs,144 A/B phase/total comparisons,242 raw files independently verified. Moving one inert immutable binding before→after all function bodies leaves all logical checker counters identical (actual2/65 bodies, zero fresh/constraints/unify/generic), yet D_E scope-width×owner +33,992/−71,976B vs D_L +2,792,164/+11,225,156B at W64/256; difference +2,758,172/+11,297,132B, +1/−1 request. S256 checker bytes 3,517,858→15,270,602, +193 requests. This isolates source placement, not the exact COW allocation or real-donor impact. [LAB-181 #188](https://github.com/joshuarli/lab/pull/188) merged 0f519dea: detached instrumentation 12 paths, exact SHA4d254fcf83d9ae104ba9fd49a7fc62212a9be41f8b22ea9fd424da97a05a8fe5, apply-check only; no compiled/core or perturbation claim. LAB189 is the detached minimal current-map contains_key guard hypothesis; preserve ordered removal/shadowing, no pointer-identity semantic change, qualify real donors and instrumentation separately on larger host. Stop further synthetic scope-only studies.

LAB186 actual canonical 12 A/A passed: complete77 Program/fuel rows; all raw baseline independently verified. Per-function redundant relex accounts for 535,324,304/184B (47.396% compiler,45.072% whole) in WC10 and 344,501,352B (41.937% compiler,41.095% whole) in Count32; schema35 ~487.354MB (39.629% compiler). Whole traffic A/A variation <0.0001%; narrow token-slice prototype admitted, freeze actual full parser AST/spans/EOF/error order and all prior Program/fuel controls first. Not native, CPU or wall-speed evidence. LAB187 first source screen443 files/900 exposed texts and owned nullable-hop controls: 67 direct Result call rewrites +134B, no checker diagnostic changes; guide2041→2055 words, genuine generic Optional/Result polymorphic operation loses unified abstraction. No production change. LAB185 published checker20/20 expected and nested normal/forced exact, two mechanically corrected negative controls separately retained; detached narrow nominal-family-union direct pattern patch underway. Separate LAB190/191 source-grounded effect/fusion and representation/ownership questions next. No sealed tests, Luna substitute, xinfer or speculative promotion.

**16:41 UTC recovery checkpoint (2026-12-27).** The interrupted research is being resumed on the existing substrate and V6, not restarted. [LAB-192 #197](https://github.com/joshuarli/lab/pull/197) merged `853d4902`: the registered 780-check prototype comparison is preserved, and two independent actual corrected XSH `3e030ded` comparator runs pass the checker and match all 256/62,790 B frozen oracle outputs. Original 15-diagnostic failure retained. **Reject subtraction of ensure:** 44 fewer core lines/2,250 B but +586 authored bytes and +71 guide words; finite pure policy, no real cancellation/resource or author trial. [LAB-193 #195](https://github.com/joshuarli/lab/pull/195) merged `9166a6df`: independent schema35 permissive upper bound 9/519 PCs (1.734%) is below fixed 5% gate, irrespective of unavailable owner-local WC10/Count32 original receipts. Archive negative, no literal tape implementation. [LAB-191 #194](https://github.com/joshuarli/lab/pull/194) merged `fe65e2a7`: five real DWARF and eight other valid inputs × four source/frame arms exact independent zlib, 173 malformed donor diagnostics exact, separate cap refusal and 28 native donor outcomes. Supplemental four rows × four arms exact trailing bytes, negative-size precedence and 65,536-byte positive. Three prescribed derived real-object inputs remain held. [Maximum-distance supplement #200](https://github.com/joshuarli/lab/pull/200) merged `ee82ed3b`: actual valid source back-reference exactly 32,768, independently confirmed by structural oracle and Python zlib; 32,771 decoded bytes match across four source/frame arms, twice independently. Closes that synthetic source witness only, not the three missing actual object inputs. Bounded preallocated source analogue only, no growable runtime builder, allocator/interruption or performance claim.

[LAB-186 #199](https://github.com/joshuarli/lab/pull/199) merged `fb65d094` on canonical #171-restored source. Previous private candidate/raw output unavailable; reconstructed narrow single-factor fresh outer-token stream with exact bounded function views, not an externally reusable cache. All 1,567 prior cases/4,476 original mode comparisons, 11 holds unchanged, full Program and behavior exact; 1,574 source cases/4,668 AST comparisons and 77 donor + seven refusal full Program/fuel rows across normal/forced, independent small source replay and 302 archived receipts. Twenty-four serial A/A+B/B actual allocation runs (not interleaved speed trial): WC10/Count32/schema35 whole requested bytes −44.983%/−41.019%/−38.845%, requests −39.152%/−38.099%/−36.434%. Tracked peak balance +3.437%/+1.058%/+0.522%, not RSS; no native, product or latency claim. Twelve complete source profiles remove 50/64/128 redundant function lexes; compile-only bytes approximately −47.27%/−41.84%/−39.56%. Pinned checker two files clean; narrow lint 12→13 warnings solely retained standalone parser reference, no suppressed or green lint claim. Continue the existing common compiler.

[LAB-194 #198](https://github.com/joshuarli/lab/pull/198) merged `a986875d`: select the complete seven unchanged shuf wide-unsigned helper family with both declarations, source pin `4201fdd5`. Original census 18/35 exact admitted (four of seven entry families), all 34 complete-family ordinary wrappers plus four deliberate false observer controls currently refused empty; 176 archived production observations independently typed and hash reviewed. This registers the next target, not an extension or native/speed claim. One common compiler writer after LAB186; full previous 1,567 cases/11 holds and all four execution modes, independent new controls and exact donor unchanged.

Production boundary refresh: [XSH #1722](https://github.com/laputa-systems/xsh/pull/1722) merged `a09c358d`; actual Darwin [release job](https://github.com/laputa-systems/xsh/actions/runs/52115216647/job/161147274578) on RELEASE_SHA `d28896cb865121c78ebd4ab4c7abd9d88d752997` passed the named receipt test (17,618 passed, zero failed, 1,482 skipped), and [all three platform assets](https://github.com/laputa-systems/xsh/releases/tag/release-d28896cb865121c78ebd4ab4c7abd9d88d752997) published. Original #1721 release blocker is superseded; leave issue and production integration to existing owner, no independent broader verification-policy claim. Current XTS harness still lacks a wired precompiled arm and full shipped native runtime; do not substitute release/interpreter timing. LAB181/LAB189 exact patch/source preimages remain applicable but no built observer or guard qualification on cloud: 96/270 registry archive name misses, installed GNU-only Rust target, no full Crabc toolchain. Preserve exact larger-host handoff and no causal attribution. LAB190 post-treatment materiality now clears its preregistered threshold: WC10 quote_at inclusive 179,367,012 B / 652,976,077 B = 27.469%; Count32 141,037,572 B / 494,189,900–494,191,916 B = 28.539%, repeated-byte spread at most 0.000408%; both exceed 15%. Revalidate integrated LAB186 exact pins and prospectively declare receipt reuse before the single isolated quote-prefix factor, with original ≥10% whole-byte and ≤5% peak-change gate. No candidate gain assumed. Keep one writer per module; LAB194 separate from lexer-only LAB190. Historical exact Tinyspy7 XTS complete-profile exported_meaning plus script-classifier inclusive upper bound <4.8% allocation bytes/<1.7% time, actual repeated-key opportunity smaller and current parser differs; no new memo optimization. Current environment scan owner-active, do not duplicate. No sealed exam, new Luna or local model trials, or xinfer work.

**17:30 UTC continuation checkpoint (2026-12-27).** [LAB-196 #201](https://github.com/joshuarli/lab/pull/201) merged `04a65698`: unchanged XLD fill_table across three exact installed GNU archive groups (not matched musl link), 49,152 slots independently exact; after subtracting direct hash children residual 447,538 B/194 requests, ~2.31%/0.25% of reduced root totals below 5% gate. Reject private slot-table optimizer now, no whole-link claim. [LAB-195 #203](https://github.com/joshuarli/lab/pull/203) merged `042c8ce3`: 8,192 finite scope-ledger cases, 16,384 A/B oracle comparisons, 256 actual unchanged V6 ordinary controls and eight mutants independently reproduced. Authored 867→412 B and guide 208→199 words, but normal core 2,044→4,541 B (+122.16%) fails fixed complexity conjunction. Retain ensure; abstract cancellation only. [LAB-197 #205](https://github.com/joshuarli/lab/pull/205) merged `46d53ba1`: finite same-payload nominal label grouping with display-only witness; 2,397 checks, eight mutants, independent actual repeated V6/XSH comparators and 3,072 symbolic/768 closed expected row checks exact. Strong ordinary factored incumbent 4,257→4,040 B (−5.10%, ~4 B beyond threshold), adapter 814→597 B, core +1.55%, guide +11.56%; only 8/276 actual graph cases group, only five bytes below prior XSH source. TypeScript runtime both attempts fail before parsing in bounded JITless environment; overall comparative gate incomplete, retain V6, no syntax adoption or model-author claim.

[LAB-190 #204](https://github.com/joshuarli/lab/pull/204) merged `286e8278`: sole private quote_at predicate, 819 finite cases/1,638 direct and 60+13 lexical witnesses both routes, full 1,567/4,476/11 holds, 168 selected Program/fuel outputs and matched owned interruption. Original post-LAB186 A/A explicitly reused after materiality gate. Conservative whole requested bytes −27.309%/−28.373%/−29.547% for WC10/Count32/schema35; tracked peak +0.0244%/+0.0172%/+0.0180%, exact separate profile/data counts. The two sequential factors reduce measured whole allocation traffic approximately 60.0%/57.8%/56.9% versus reconstructed original cohort baseline (not latency/native/product or RSS).

[LAB-194 #206](https://github.com/joshuarli/lab/pull/206) merged `f840fb3a`: complete unchanged seven-function shuf wide-helper source region + declarations admitted, all 38 cases exact at explicit **bounded 16,384** in all four modes/default+forced; unchanged 4,096 default 32/38 complete and six step-limit holds. No schema padding, silent fuel scaling or universal acceptance. 24/35 standalone donor census exact (11 inherited no-schema holds), 12/13 feature probes (two-argument range hold), 43 additional exact source controls. Typed Str/Optional List[Int], bounded methods, single raw Regex direct calls/pipe/Str-return conditional in general bounded compiler scope. Exact combined LAB190 source/candidate old 35 batches: 1,567/4,476/11, 5,968 explicit-default equalities; 20 family arms/516 observations raw equal separately tested candidate, independent actual typed worklist 105 distinct Programs/430 functions/22,440 PCs/140,849 definite-init facts. The original flat/no-schema/range holds remain. Pinned relevant checker seven files clean, no production/native/speed or full XSH claim.

[LAB-198 #207](https://github.com/joshuarli/lab/pull/207) merged `5e5d1e9f`: sole numeric.prefix_at cached-length indexed loop. Independent 4,784 direct byte-prefix observations, old lexical and historic/selected/fuel/owned interruption exact. Original isolated **post-LAB190** matched conservative whole requested bytes −12.859%/−14.950%/−14.924%, tracked peak effectively unchanged. Separate actual composed LAB194 proof on exact 21 matching source/harness/fixture/archive identities: all 35 historical and 20 family arms/516 rows, explicit default parity/type/fuel and lexical controls exact. No combined allocation measurement or latency/RSS/native/product claim. Keep the original isolation and composition raw receipts distinct.

Next independent research: [LAB-199 #208](https://github.com/joshuarli/lab/pull/208) merged `8bb824e4`, exact unchanged TR Count/Run six-helper closure plus declarations/ZERO (37 lines/1,088 B). All 69 independent actual product family cases exact both routes; post-LAB194 mini baseline refuses all at early record-fields. Initial26 + supplemental15 ordinary controls, 220 actual product route observations; supplement 7 exact model successes, one admitted runtime intentionally unexecuted, seven distinct early refusals. This selects the target, not downstream blocker proof or full-library admission. The sole common writer is beginning bounded nested-record Stage1; typed record-list/traversal/constant/conditional work follows only as actual donor needs. Preserve old flat Program encoding and already supported Count equality/addition, Int-list indexing; do not add unrelated typed-local or alias behavior merely to admit a fixture. LAB200 new pure fictional dependency-resolution workload, independently frozen 452-case recursive trace/Cartesian feasibility oracle. Actual unchanged V6 919 checks and nine mutants exact; after one narrow preregistered detached-else finder/spelling correction, pinned XSH checker/run matches the full 452-line wire independently. Durable baseline PR under review, not a language replacement or real solver/TS/author-speed claim. LAB201 separate prospective first-byte fixed_at partition is investigating still-material impossible prefix checks measured on post198 isolated profiles; fresh matched current-source baseline required before any claim. No new production native author work: owner [XSH #1739](https://github.com/laputa-systems/xsh/pull/1739) merged four unchanged XLD word helpers translating in feature-only native path, owner 1,406 comparisons zero differences; pinned old weighted 5.40% coverage is not current. The exact Crabc lock archive tag `d783a643` has matching published size/digest for both musl targets; LAB181/189 still require exact matched static-PIE XSH builds and donor runs, not recreating the sysroot. Keep owner gates and no release/deploy.

**18:35 UTC continuity and owner steering checkpoint (2026-12-27).** Preserve
all preceding research decisions and the single common compiler/VM, and
measure progress against the original endpoint rather than multiplying
isolated improvements. The owner has made profile-weighted native coverage
the canonical optimization objective across XLD, XTS and ratchets; this is
a prioritization change, not a new architecture or permission to bypass
production gates.

[LAB-200 #209](https://github.com/joshuarli/lab/pull/209) merged
`d9b9b027`: substantive pure fictional resolver baseline, actual unchanged V6
919/919 checks and nine deliberate wrong models detected. After one retained
checker refusal and the sole prospectively allowed detached-else spelling
correction, actual pinned XSH matched the complete 452-line/223,441 B
independent wire and V6 (341 feasible, 101 unresolved, ten malformed).
Independent replay and Cartesian feasibility/priority/row audit passed.
Authored V6 5,678 B vs corrected XSH 7,334 B; guides have unequal coverage,
the ordinary factoring alternative is only an unexecuted sketch. Retain
existing V6 semantics; no real solver, TypeScript comparison, agent-author,
resource/cancellation or production claim.

[LAB-201 #211](https://github.com/joshuarli/lab/pull/211) merged
`8e9b3d8f`: single ordered `fixed_at` leading-byte filter; unchanged declarative
tables, prefix implementation and precedence, empty spelling still matches.
Fresh matched current ABBA whole requested bytes −43.426%/−58.277%/−57.338%
for WC10/Count32/schema35, peak +0.0219%/+0.0689%/+0.0733%, all A/A pass.
Actual nonnested fixed→prefix calls 44,390→2,170 / 42,912→1,952 /
64,949→3,548; all filter costs included, separate plain and profile
denominators. Two initial private test-wrapper checker refusals preserved,
only prospective syntax/docs correction. Independent 4,402 direct cases
both arms/routes, old lexical/numeric observations, historical 1,567/4,476/11,
all 516 LAB194 observations and fuel/type/selected/owned signal controls
exact. Not native/CPU/wall/RSS evidence on its own.

[LAB-199 Stage1 #212](https://github.com/joshuarli/lab/pull/212) merged
`740ceb6d`: ordered nonrecursive nested record DAG, depth≤4/expanded
field rows≤256, same flat encoding, typed internal flow/equality, no nested
observer/list/constant/foreach/conditional/alias extension. Actual 29×4
budget/route arms, 12 typed positives in all four modes, five checker-only
refusals and 12 explicit holds, independent Program/CFG/init review and
20+legacy check-only controls. Precisely one prospective superseding old
valid scope refusal `scope-nested-type` becomes a pinned actual positive;
original refusal retained, 1,566 other original rows exact, all 11 historical
holds unchanged. New 1,302 success/189 runtime/2 budget/63 refusals,
4,479 mode comparisons and 5,972 explicit-default equalities per replay.
All 516 LAB194 arms and inherited lexical/numeric controls exact. Still
69/69 whole unchanged TR compile-only refusals at later entry boundary;
not full TR admission or production representation. Keep the named
historical superseding gate, not a new baseline reset.

[LAB-202 #213](https://github.com/joshuarli/lab/pull/213) merged
`360b0527`: only three existing b/p/g direct literal guards, all surviving
prefix tests and phase/order/decoding/refusal unchanged. Exact Stage1
composed source and landed inputs; fresh actual whole ABBA requested bytes
−21.523%/−31.259%/−33.369% with slightly lower tracked peak, all prescribed
repeatability/materiality gates pass. Direct prefix call counts
12,230→220 / 9,600→192 / 15,735→326. All 498 independent complete Lexed,
669 prefix, prior 60+13/4,784/4,402, both historic routes
1,567/4,479/11+5,972 default parity each, 516 LAB194 and four type/fuel
controls, Stage1 116+4 scope, both 69 compile-only and 20+legacy check-only,
336 selected full Program/fuel rows, four ordinary/four matched owned
interruptions, all exact; 205 completed subprocess check/run receipts
and independent raw review. Frozen digest clerical erratum add-only.
No native/production/RSS/latency claim from this isolated factor.
Post-LAB202 read-only residual screen is negative for a new disjoint
≥10%-both-cohorts allocation mechanism: the remaining numeric prefix
region overlaps prior studied work (suffix-only ceiling 12.945% WC /
9.239% Count), parser/VM currently owner-active, and the lexer residual
mixes necessary output and shared work. Do not reopen a prefix, literal,
projection, or ownership negative without new source-grounded evidence.

**Principal longitudinal common-compiler benchmark.** Direct compare
exact reconstructed original common A `3c6cdecb` against landed current
B `360b0527` on the same official Linux x86_64 Crabc XSH
`4201fdd5`, all 15 committed XSH source blobs each, same unchanged
harnesses. This original reconstruction is not unavailable earlier
private owner raw evidence. Old full schema35 stays a semantic control;
only its already-authorized Stage1 scope-nested-type positive is omitted
prospectively from same-work **schema34**, never from the historical
gate. All 336 selected Program/fuel rows exact except that paired
intended extension. Fresh direct ABBA witnessed exact aggregate output.
All A/A count/byte gates pass (max 0.003296%); conservative min(A)
vs worst(B) statistics:

| Same-work whole compile+cert workload | Allocation requests A→B | Requested bytes A→B | Tracked execution peak A→B |
| --- | ---: | ---: | ---: |
| WC10 | 5,431,147→1,501,929 (−72.35%) | 1,186,869,772→188,122,705 (−84.15%) | 918,692→989,372 (+7.69%) |
| Count32 | 3,567,502→607,916 (−82.96%) | 837,877,923→88,893,734 (−89.39%) | 551,924→597,148 (+8.19%) |
| Schema34 common scope | 5,270,401→827,223 (−84.30%) | 1,248,421,236→131,632,961 (−89.46%) | 791,420→854,412 (+7.96%) |

Separate fresh 24-child instrumented shared-cloud ABBA timing/RSS extension,
same exact pins, two workloads (compile-only and whole compile+cert).
Whole observed process wall time qualified WC10 2.23558→1.05640 s
(−52.75%, 2.12×), Count32 1.58394→0.64587 s (−59.22%, 2.45×),
schema34 2.15981→0.85433 s (−60.44%, 2.53×). Qualified process CPU
reductions WC compile-only −62.56%, WC whole −52.88%, schema34 whole
−60.20%; Count32 compile-only/whole and schema34 compile-only CPU
observations inconclusive under preregistered noise gates. Compile-only
wall qualified WC −62.74%, schema34 −64.04%; Count32 compile-only wall
inconclusive (B/B spread 20.28%). Retain those failed noise observations;
no retest or relaxed thresholds. Compile-only requested bytes
−88.88%/−91.43%/−91.21%, count −85.54%/−88.78%/−88.99%.
Observed process max RSS increased: compile-only +6.85%/+6.07%/+6.06%,
whole +6.61%/+5.82%/+6.85%; tracked execution peak also increased,
end tracked live bytes zero. RSS is actual instrumented xsht process
max RSS, distinct from allocation requests and tracked peak. Timing is
measured shared-cloud process CPU (wait4 user+system) and wall, not quiet
native/product speed. Host preparation counter is XSH driver preparation,
execution-exclusive is the Lab workload plus driver, not isolated Lab
function execution. Keep compile-only and whole distinct; no unpaired
subtraction, native or full35 economy claim. Independent exact raw audits
passed both trials. [Longitudinal benchmark #214](https://github.com/joshuarli/lab/pull/214)
merged `cf86680a`; the [report and reproducible archives](../experiments/singularity/longitudinal-3c6cdecb-to-360b0527/RESULTS.md)
retain both independent matched trials, exact inputs and noise failures. Re-run this exact endpoint as the primary
longitudinal measure on future qualified common revisions, same work and
oracles; preserve allocation, end-to-end timing, RSS and tracked peak
tradeoffs and prospective scope changes.

**Native coverage and separate delivery.** Canonical objective is
actual profile-weighted exclusive execution coverage, not admitted
function count: for a pinned real workload, report covered exclusive
time divided by total comparable attributable exclusive time, alongside
raw count, whole end-to-end timing/RSS, and measured execution-boundary
costs. Rank single constructs and *combinations* by the real exclusive
time unlocked; retain complete simultaneous blocker sets and
dependencies, no inclusive double counting or predicted sums from
incomplete first-blocker labels. Strict exact source/profile identities,
complete status and no dropped/omitted/unmatched sites; refresh actual
qualified workload matrix after each change. Existing native coverage
tool reports only own-body first blocker plus refused callees, greedy
singleton ranking can stop before combinations, and source-site matching
has overly loose fallback. Treat current incomplete sets as known
lower bounds, not measured unlock forecasts; coordinate a complete-set
and bounded coalition report with native owner, not a competing
translator.

Owner [XSH #1745](https://github.com/laputa-systems/xsh/pull/1745) reported
same XLD fixture 584/1,459 functions (40% raw, 51% weighted exclusive),
wall 54.6→29.6 s, user 54.1→29.3 s, RSS 436→307 MB;
2,001,173 boundary crossings, measured 0.591/0.629 s interval includes
compiled body, not pure crossing overhead. These are owner measured
same-fixture observations, not our quiet/shipped/native ratchet gate.
The ten current distinct uncovered exclusive demands total
18.317211 s on that pinned profile; inflate build/zlib group 7.073873 s,
relocated/amd64 encode 5.499262 s, record traversal/pattern/spread group
4.394127 s, arrange address_of 0.700854 s and read_symbol_columns
0.649094 s. Current blocker combinations are hypotheses, not predicted
gain; owner #1747 reports 594 raw admitted after five Bytes operations,
no new weighted/time evidence. XTS lacks contemporary equivalent
full evidence, do not reuse old 5.40% or substitute interpreter timing.
Continue the prebuilt native runtime delivery and production ratchets
independently of research/admission: #1672 remains open; #1673
superseded, #1675 builder and #1677 parity integrated, #1678 historical
ratchets remain historical. Actual end-to-end cold + unchanged runs
must count runtime build/package/setup, compare against interpreter
with exact toolchain/tree/output/status/diagnostics and planted-failure
controls. Owner ≥2× total gate includes the ~11-minute runtime build
CPU; no prebuilt cache/pinned digest key demonstrated by current
dev/native.xsh. No release/deployment or competing captain work.

**Native nominal error identity correctness, source-only review.**
At reviewed XSH `5ee71329` and unchanged translator in #1747
`ed487878`, the checked nominal error Name and constructor's exact
family identity already exist, and the checker and actual interpreter
and native value/raise paths retain them. The native translator's
`Expr::Error` derivation uses display family instead and fits/join
compare final name segments. This confirms a type-model weakness,
not an observed wrong valid-source native result or actual runtime
conflation; no hostile/external input or native run was attempted.
Recommend existing owner preserve canonical resolved identity in
`Ty::Error` across constructor/signature and exact fit/join; display
names only diagnostic; add ordinary same-named cross-module distinct
family, same-family and qualified positive controls. Existing interpreter
module test establishes only interpreter distinction. Keep correction,
native build/actual witness and adoption with existing owner; no
production source changes or actual native acceptance here.

**Next independent source research.** Stage2 record-list/foreach
retains exact Stage1 physical row recurrence (fixed record R≤256,
fields≤16 and depth≤4, same schema-derived layout), concatenated
canonical homogeneous list≤16, up to 4,096 field rows, not payload
bytes/RSS. Immutable snapshot foreach, contextual typed records/empty,
bounded typed-list-only parser fallback, old Int-list/non-list holds
retain original scope. Frozen 53 ordinary source cases (original
46 + parser4 + maxshape1 + schema-bearing2); independent actual pinned
product references and exact baseline census. Original maxshape
independent positive still hits prior non-list expression limit,
separate add-only immutable-child maxshape15 reaches the new route.
Two initial checker errors retained with narrow named-constructor and
arithmetic-spacing corrections, combined LAB202 smoke all six checker
calls and 53 source rows pass (37 successes, two runtime index faults,
six malformed and eight model scope holds), no candidate promotion.
Full qualification is in progress: 35 historical chunks in both outer
routes are exact, including the named Stage1 superseding case and all
11 holds. Additional source families, LAB194/LAB202 controls, ordinary
interruption and independent Program/CFG/init audit are still separate
required gates; no full Stage2 acceptance yet.
No changed source outside the one common writer, no full TR claim.

Keep structural row composition independent, grounded in real Buildlib
IaC rather than synthetic syntax churn. Read-only donor scout:
`d2cf4d149` release_assets.xsh has six fixed typed members plus dynamic
Map[Any] extras, explicit runtime clash checks and six writes;
stage_xsh_release.xsh independently supplies source and staged artifact
receipt rows (source revision/tag/archive URL, bytes/sha/library lock).
Existing hetero nested/list/null/float extras/clash and small deterministic
local package fixtures provide actual incumbent shape/evaluation
witnesses. The privately approved detached prospective LAB203 question
is inferred exact row union and forwarding with fresh independent
row variables and disjointness/lacks obligations, bounded model/oracle
and real typed consumer witness, existing spread right-wins/evaluation
order preserved for known overlap. Unknown dynamic extras remain
incumbent validator, no false inference of absence, qualification row
only from actual local independently recomputed/bound receipt. Compare
strongest incumbent named record/dynamic validation, ordinary rejects
and typed heterogeneous traversal. Exact historical Buildlib tool pin `1e120b4f` restored by checksum, not
invoked; no substituted toolchain or external release/host/deploy. This is a scoped prospective
donor/model investigation, not a tested experiment, optimized runtime
or production proposal. Reserved Buildlib reliability and lock
migration remain excluded.

**Experimental arms in Luna's tests.** An experimental toolchain may run beside
production XSH and TypeScript, under these rules:

- It never counts towards [the moonshot](#the-moonshot), whose conditions need
  the guide of a published release. A change counts once it has shipped.
- It gets a guide that matches it. Record both digests. To tell the effect of
  the language from that of the guide, vary them separately where possible.
- Screen on exposed tasks. Spend fresh tasks only on finalists, and never use
  the sealed exam tasks.

**How to run a lane.** File it as a [research task](research/README.md) before
its first run. Build the experimental toolchain from a pinned production
revision, with each transformation selectable on its own, in its own worktree.
Give it an executable contract, a competing baseline, exposed or fresh
tasks as above where agents are measured, and an isolated benchmark run. Keep a failed
experiment reproducible in the lab, never as code in XSH. No production consumer
may depend on an experimental toolchain. Containment, spending limits and the
xinfer host rules still apply.

### Fleet research tasks

Use the [research task format](research/README.md) for independent questions.
Research proposals do not change the existing execution or merge authorization.

[LAB-2: xinfer](research/LAB-2-xinfer.md) has XINF-0 through XINF-5 closed (see [XINF-5 closing set](../lab/evidence/refresh/2026-12-25-xinfer-xinf5.md)); XINF-6 is authorized and its offline and real qualification evidence is recorded in the [XINF-6 closing set](../lab/evidence/refresh/2026-12-25-xinfer-xinf6.md), [offline stage](../lab/evidence/refresh/2026-12-25-xinfer-stage6-offline.md) and [real stage](../lab/evidence/refresh/2026-12-25-xinfer-stage6-real.md), with independent review approved after all findings were resolved. The release follow-up closed the real-model FX gap and resolved the precision discrepancy for full-graph forwards with donor-equivalent BF16 semantics (the chunked sliding-window path still differs); 8K real context and plain MLX speeds are recorded in the [release record](../lab/evidence/refresh/2026-12-26-xinfer-release.md). XINF-6 is closed: the [windowed-causal, guard and 16K record](../lab/evidence/refresh/2026-12-28-xinfer-windowed-guard.md) (m1-max, 2026-12-28) delivers the windowed-causal `tensor.sdpa_windowed` (sliding window 2048 and unbounded causal `-1`, no mask lists), the in-server memory guard (`xinfer/policy/memory.xsh`, `server.tick_guarded`, guarded HTTP listener), the harness RSS guard (`xinfer/native/rss_guard.sh`), the real tool-result follow-up turn (`tools_followup`), the SSD pending-token assertion (`prefill_tokens=180`), the 131072 ceiling checks and the 16K real-context qualification (2K/8K/16K chunked probes exact against same-host MLX BF16; 16361-token real run). Remaining gaps are listed there: no 131072-token real run (the daily profile ceilings context 131072 and reply 16384 are enforced and unit-tested), host-paired donor receipts, single-run speed arms, and the original ledger obligations `4/metal/multi-turn`, `5/metal/hot-equivalence` and `5/metal/ssd-equivalence` still open as `6 pending`, and smaller notes (the `real_short` chunked branch has no committed transcript). XINF-7 is proposed in [the XINF-7 proposal](../lab/evidence/refresh/2026-12-26-xinfer-xinf7-proposal.md) and not started. XINF-0 closed with
the five recorded fixture units, the [contained rehearsal](../lab/evidence/refresh/2026-12-25-xinfer-rehearsal.md)
and the approved [native boundary](research/LAB-2-xinfer.md#native-boundary-proposal)
review. XINF-1 closed with the [registered closing set](../lab/evidence/refresh/2026-12-25-xinfer-xinf1.md)
and [stage1 results](../lab/evidence/refresh/2026-12-25-xinfer-stage1.md): both
independent reviews approved after the findings were resolved. XINF-2 closed
with the [closing set](../lab/evidence/refresh/2026-12-25-xinfer-xinf2.md) and
[stage2 results](../lab/evidence/refresh/2026-12-25-xinfer-stage2.md) after its
independent review approved with all findings resolved. The
XINF-3 closed with the [closing set](../lab/evidence/refresh/2026-12-25-xinfer-xinf3.md)
and [stage3 results](../lab/evidence/refresh/2026-12-25-xinfer-stage3.md)
after its independent review approved with all findings resolved. XINF-4
closed with the [closing set](../lab/evidence/refresh/2026-12-25-xinfer-xinf4.md)
and [stage4 results](../lab/evidence/refresh/2026-12-25-xinfer-stage4.md)
after its independent review approved with all findings resolved. The
XINF-5 closed with the [closing set](../lab/evidence/refresh/2026-12-25-xinfer-xinf5.md)
and [stage5 results](../lab/evidence/refresh/2026-12-25-xinfer-stage5.md)
after its independent review approved with all findings resolved. The
2026-12-25 principal decision authorizes XINF-6 through functional
qualification, stopping before XINF-7 optimization; earlier handoff authorized
XINF-1 through XINF-5 without per-milestone approval. XINF-6 independent review approved the resolved
findings, and the 2026-12-26 release follow-up ([record](../lab/evidence/refresh/2026-12-26-xinfer-release.md))
closed the real-model FX turn, resolved the precision discrepancy for
full-graph forwards with donor-equivalent BF16 semantics (full-forward logits bit-exact; oracles back
at `max(2e-2, 2e-2*abs)`), qualified an 8261-token real prompt and measured
plain MLX BF16/FP32 speeds: xinfer decode is about one third of FP32 MLX, so
the loss is in the XSH graph and its calls; BF16 MLX reads ~329 GB/s, so
custom Metal kernels are not indicated. Full-graph forwards are bit-exact
with the donor, but the chunked prefill sliding-window truncation path
differs from the donor chunked path by 0.5625 on the 2261-token prompt, so
the 8K probe-logit criterion is not met under the restored tolerance. XINF-6 closed on 2026-12-28 with the [windowed-causal, guard and 16K record](../lab/evidence/refresh/2026-12-28-xinfer-windowed-guard.md): chunked sliding-window attention is exact against same-host MLX BF16 at 2K, 8K and 16K, the in-server guard, RSS guard, tool-result follow-up turn, SSD pending assertion and 131072 ceiling checks are delivered, and 16K real context is qualified; the remaining gaps are the untried 131072-token real run (profile ceilings 131072/16384 enforced and unit-tested), host-paired donor receipts, single-run speed arms and the open ledger obligations `4/metal/multi-turn`, `5/metal/hot-equivalence`, `5/metal/ssd-equivalence`. XINF-7 (proposal recorded) is not started. Keep existing active commitments and disjoint CPU
lanes. Reserve real Glimmer for milestone proofs. Full functional correctness
precedes all performance gates.

### XINF-7: xinfer optimization campaign (authorized 2027-01-01)

XINF-7 is authorized (Joshua, 2027-01-01) with xinfer as the primary engineering investment. The
[registered plan](../lab/evidence/refresh/2027-01-01-xinfer-xinf7-plan.md) holds the trimmed lane
list, benchmark criteria and targets; the [proposal](2026-12-26-xinfer-xinf7-proposal.md) holds
the named hypotheses (per-op stream wrapper, XSH dispatch per tensor op, handle allocation, mask
construction, graph fusion, unnecessary sync). Owner steering (2027-01-01 22:00Z) trimmed the
scope to: lane B first and fully (XINF-7 on xinfer+MLX: real 128K context and the three Metal
equivalence identities `4/metal/multi-turn`, `5/metal/hot-equivalence`, `5/metal/ssd-equivalence`
as hard gates — delivered 2027-01-01 on the GPU stream; XSH pin refreshed `ba7e3f2c` ->
release-252324ac and `make xinfer-native-check` green on sentry; decode-bottleneck profile and fix
against 2.0 vs 14.6 tok/s remains open); lane A minimal (restore pinned Glimmer oQ4e + oMLX 0.8.8 on m1-max as
control and rollback; quick look whether oMLX 0.8.10rc1 is a drop-in); lane C bounded (adapt
Marrow `SyedMuzamilM/marrow` @ `a2be33a9` via Transfusion behind xinfer's generic tensor
interface, one op path first, measure before a full port); lane D trimmed (Glimmer oQ4e incumbent
plus Loyal Puli 1.5 ternary as the one bounded challenger); lane E trimmed (plain MLX and refreshed
oMLX as references with xinfer+MLX as the candidate). Parked as noted options, not work:
Cascade-3, Mistral 5 Nano, Sage-NCP, Glimmer INT4 QAT retest, llama.cpp, WarpGrid 1.0, Oxil.
Targets (principal steering 2027-01-01 23:25Z): the primary milestone is **oMLX 0.8.8 parity on
every measured front** — xinfer must at least match the pinned oMLX 0.8.8 stack (external
control, rebuilt on sentry) on the admitted Glimmer oQ4e profile: prefill/TTFT (cold + warm),
decode tok/s at 2K/8K/16K/32K/64K/128K, concurrency 1/2/4, footprint/wired memory/swap,
reliability (multi-turn tools, cancellation, cache restore) and numerical correctness. The
per-front target table (oMLX reference measured same-host) is in the XINF-7 plan. Checkpoint
on the way: at least 90% of same-host plain MLX throughput. Then beat oMLX in accepted XSH
tasks/hour or memory efficiency without correctness regressions; long term an MLX-independent
substrate for macOS arm64 and Linux musl.
Hosts: sentry (M5 Max 48 GB) and m1-max (64 GB), heavy GPU runs one at a time per host. Do not
weaken correctness gates; no live provider calls; weights downloads explicit, digest-verified and
license-checked; keep oMLX 0.8.8 as rollback. Host policy (2027-01-02 01:24Z): sentry is not an
inference host — it keeps builds, CPU gates, weight-free synthetic probes and docs; all local
inference (xinfer arms, MLX BF16 reference, oMLX server) runs on m1-max, where its oMLX install
and model clone were removed on sentry and the oMLX 0.8.8 rebuild recipe is snapshotted in the
evidence dir.

**Status (2027-01-02, sentry M5 Max 48 GB, same-host, Glimmer oQ4e, short runs):** hard gates
delivered — real 128K context exact against same-host MLX BF16 (32/32 tokens, 0.000 diff), the
three Metal equivalence identities green, XSH pin refreshed. Decode at 16K improved 10.5 -> 17.2
tok/s (in-graph GPU argmax, compiled centered and q/k RMSNorm closures; exact 32/32) against
plain MLX BF16 21.1 and oMLX 0.8.8 23.9 cold / 27.2 warm; 32K 14.1 vs MLX 19.9; 64K 14.1 vs
23.8. Prefill 16K 444-457 tok/s against MLX BF16 420 and oMLX cold 503 (shared-host noisy); 32K
376 vs 486; 64K 297 vs 380 (host load 21-26). Concurrency 1/2/4 (2K prompt, 8 tokens): batched
decode (d576ad70) gives aggregate decode 12.6 / 17.3 / 31.0 tok/s (was flat ~11-18); oMLX
~43.6 / 60.5 / 99.9 with warm cache. Warm TTFT through the in-process prefix cache: 2K 0.80-0.96
s (2048 of 2261 restored) vs oMLX 0.37 s; 16K 8.27 s (15872 of 16361) vs oMLX 1.31 s — the
block payload (164 MB f32 sliding tail per block at 16K) is the next lever;
`tensor.to_le_bytes` cut capture from 3-10 s to 174-267 ms. A real-model decode token splits
~16-17 ms host XSH graph build + ~43 ms MLX GPU eval + ~1 ms read; plain MLX BF16 runs the same
packed weights, so eval is at plain-MLX parity and oMLX's edge is its custom Metal kernels.
128K re-measured on the new build: prefill 438.0, decode 7.05 tok/s (128K token ~142 ms: the 13
full-attention layers concat+transpose the whole KV cache every step), exact 32/32. Graph build
is 14-16 ms spread thinly over ~35 ops/layer. **Host policy (2027-01-02 01:24Z): sentry is no
longer an inference host** — all inference (xinfer arms, MLX BF16 reference, oMLX server) runs
on m1-max; sentry keeps builds, CPU gates, weight-free probes and docs, and its oMLX install,
model clone and MLX venv were removed (the oMLX 0.8.8 build was rebuilt on sentry, copied to
m1-max as an artifact and smoke-tested there: `/v1/models` lists the model).
**m1-max same-host (2027-01-02, 16K c64), after the KV-cache work:** in-place appendable
full-attention KV buffers (75a99e6c: `tensor.zeros`/`kv_append`/`same`; probe 13 layers per step
at 128K: concat 155 ms vs in-place 1.5 ms) lifted xinfer from 60.7 prefill / 2.78 decode to
**67.3 prefill / 11.27 decode tok/s** (32K: 65.5 / 10.55), against plain MLX BF16 73.5 / 10.0
and oMLX 0.8.8 (rebuilt on sentry, copied to m1-max as an artifact) **76.3 suffix-prefill /
16.4 decode (2K) / 16.1 (16K)** — the earlier ~19-20 tok/s oMLX decode was the coalesced
client delta estimate; oMLX's own `generation_duration` (61.9 ms/token at 16K) matches
stock-MLX pipelined 64.6-65.3 ms. Decode parity split (d56deea5, same window, load 7-10):
xinfer 82.9 ms/token (2K) / 85.0 (16K) = ~15 ms serial XSH graph build + ~5-6 ms sliding-KV
copies + ~4 ms norms + SDPA 1.36x on full layers at 16K; qmm at stock parity; oMLX runs no
custom Glimmer decode kernels. Ranked levers: async-eval pipeline + device token gather ~15 ms,
in-place rotating sliding KV ~6 ms, norm parity ~4-5 ms. Prefix-cache format
v2 (d28cdc89: native-dtype payloads, per-block own positions, sliding windows rebuilt on
restore) cut 16K cache files 5.43 GB -> 0.87 GB; warm TTFT on m1-max is suffix-dominated and
block size is the lever (block 512: 2K 3.64 s / 16K 8.28 s; block 64: 2K 1.03 s; oMLX 0.54 s /
0.98 s). XSH native-lex PR #1958 admits Tensor handles as compiled values: `glimmer.xsh` went
4/36 -> 18/36 procs compiled; remaining gates (Float params/results, map.empty/set, rest params,
typed matches) are the XSH side's next lane. Marrow stays bounded; Glimmer default. **Lane D (model tournament) parked again (principal
2027-01-02 03:30Z): Glimmer 1.5 30B oQ4e only while xinfer focuses on oMLX parity.** HTTP
serve path wired to the prefix cache (0c5d20de) with block 64 default (`cache_block`,
`cache_blocks` argv). m1-max disk cleanup done (oMLX cache/src, kit build tree, scratch;
oMLX model symlinked to the worktree model; ~1.3 GiB freed, only Glimmer weights remain).
Open fronts: decode parity levers (async pipeline, rotating sliding KV and norm parity delivered),
hot device-resident block cache, clean concurrency table on m1-max, 128K arm on m1-max,
reliability re-run. **Decode lever 1 delivered**
(2027-01-02 05:20-05:42Z, m1-max, load 9-12, 3 interleaved rounds): async-eval decode
pipeline + device-side token gather (`decode_pipelined`/`forward_step_device`/`tensor.take`,
`async_eval`, `wait`; [evidence](../lab/evidence/refresh/2027-01-02-xinfer-lever1-async-pipeline.md))
cut decode **85.0 -> 72.5 ms/token at 2K (12.1 -> 13.8 tok/s) and 87.3 -> 77.0 ms/token at 16K
(11.5 -> 13.0 tok/s)** against stock-MLX pipelined 61.3 / 64.2 ms in the same window, greedy
tokens and logits bit-identical (max diff 0.0); all stage GPU gates green on m1-max and CPU
gates on sentry. **Decode lever 2 delivered** (2027-01-02 05:46-05:58Z, m1-max, load 5.6-7.5,
3 interleaved rounds): sliding caches as head-first rings `[kv_heads, 2048, dim]` written in
place with `tensor.kv_append` (`sliding_step`; chunked prefill keeps temporal-order attention
and `ring_write`; prefix-cache ring capture/restore; [evidence](../lab/evidence/refresh/2027-01-02-xinfer-lever2-rotating-kv.md))
cut the pipelined decode **72.3 -> 70.0 ms/token at 2K (-3.2%) and 75.3 -> 74.1 ms/token at 16K
(-1.6%)**; ring-window SDPA differs from the temporal-order window only in softmax reduction
order after wraparound (in-process serial vs pipeline bit-identical, stage3/4/5 CPU + Metal
green, real_short decode/server/warm equivalence pass; real_short's `logits.*` rows fail only on
the documented sentry-receipt host drift). **Decode lever 3 delivered** (2027-01-02
06:15-06:20Z, m1-max, load 4.9-6.5, 3 interleaved rounds): `tensor.rms_norm_fast` /
`rms_norm_fast_weighted` (`mlx_fast_rms_norm`) for the weightless q/k/embedding and final
norms, compiled `tensor.prepare_mlp_input` / `tensor.finish_mlp` closures mirroring oMLX's
`_prepare_mlp_input` / `_finish_mlp` ([evidence](../lab/evidence/refresh/2027-01-02-xinfer-lever3-norm-parity.md))
cut the pipelined decode **70.0 -> 66.8 ms/token at 2K (-4.6%) and 73.9 -> 71.6 ms/token at
16K (-3.2%)** against stock-MLX pipelined 60.6 / 64.2 ms; real-weight 16K decode logits
bit-identical to lever 2, all stage CPU + Metal gates and real_short decode/server/warm
equivalence green. **Principal steering (2027-01-02 06:45Z, after review of 998bb768):**
P0 = device-resident hot prefix cache + matched concurrent inference (subsecond continuation
latency and multi-agent throughput over the last 10% of single-stream decode); P1 = protected
inference capacity on m1-max (coordinate exclusive windows through the fleet's existing
agent-admit resource admission, move eligible non-Mac workloads to threadripper; no separate
inference orchestration system). Marrow stays bounded; MLX independence is a longer-term goal,
not a prerequisite. Next meaningful milestone = a sustained multi-agent coding workload through
the real HTTP server, independently graded, with matched oMLX 0.8.8 controls in a protected
window. Tickets: LABS-16 (P0 hot cache + concurrency), LABS-17 (P0 sustained workload milestone),
LABS-18 (P1 protected capacity). **Three-way re-measure with lever 3** (2027-01-02 06:34-08:12Z,
m1-max, quiet window load 3.0-5.9, [evidence](../lab/evidence/refresh/2027-01-02-xinfer-threeway-lever3-m1max.md)):
prefill 2K 62.7/76.3 (c64/c512), 16K 68.4, 32K 65.5, 128K 60.1 tok/s (2150 s, peak RSS 21.5
GB) vs stock MLX BF16 73.4/81.8, 75.2, 72.3 and oMLX 16K 76.4 suffix-prefill; decode lever 3
pipelined 66.8/71.6 ms (harness `generation.resume` after real prefill 2K 67.5 ms = 14.82
tok/s) vs oMLX same-window `generation_duration` 62.7/66.0 ms (15.96/15.15 tok/s) = ~94%/92%
of oMLX; warm TTFT HTTP (SSD block store) block 64 **2K 1.34 s / 16K 3.74 s** (block 512 4.12
/ 9.37) vs oMLX 0.617 / 1.030 s from its 4 GB hot cache; concurrency partial: xinfer cold
in-process 11.9/14.3/20.0 agg decode tok/s vs oMLX warm HTTP 25.8/17.1/42.5 (matched
re-measure in LABS-16); memory 19.5 GB (21.5 GB at 128K) vs oMLX 22.0 GB; reliability stage4/5
GPU + http_transport + real_short decode/server/cancel/warm equivalence green. agent-admit
(LABS-18): present on sentry/m1-max but on macOS there is no cgroup tree and no registry
limits, so it `exec`s directly and grants no quiet window; the quiet window was observed load
3.0-5.9, no grant. LABS-17 workload design noted in the evidence file. Sentry numbers
predate the in-place change and are not re-measured (sentry is non-inference). Evidence and the
per-front table are in the [XINF-7 plan](../lab/evidence/refresh/2027-01-01-xinfer-xinf7-plan.md);
the ticket is LABS-15. **LABS-16 device-resident hot cache landed** (2027-01-02, commits
`b48ad085`..`63e7461f`,
[evidence](../lab/evidence/refresh/2027-01-02-xinfer-hotcache-m1max.md)): a bounded LRU hot block
layer in `prefix_cache.Store` (resident GPU tensors in cache layouts, `cache_hot_mb` default
4096) plus a hot-only partial-block tail so a repeat prompt restores to `prompt_len - 1` and
leaves one token of suffix prefill; disk write-through and block format v2 unchanged; stage5
CPU/Metal `hot-cache` and `hot-tail` groups and the http_transport hub assertion pass. Same-window
warm TTFT HTTP (09:30-09:49Z, load 3.5-5.7): block 64 **2K 1.029 s** (warm2 0.739; matched
2260/2261), 16K 2.877 s (warm2 3.241); block 512 2K **0.707 s**, 16K **1.320 s** (warm2 1.032);
hot off 1.326 / 2.694 s; oMLX 0.8.8 same window 0.751 / 0.896 s (09:53 rerun 0.421 / 0.643,
earlier window 0.617 / 1.030) = 2K block 64 1.37x, block 512 0.94x, 16K block 512 1.47x, block 64
3.21x with the gap decomposed (1.05 s submit incl. lookup/restore build of 255 blocks, 0.47-0.68
s first tick, 3-4 server decode ticks 0.17-0.20 s each via host-logit `forward_cached`, hub/guard
~35 ms/tick; restore eval itself 0.08-0.14 s). Matched concurrency HTTP 2K/8 tokens (09:49-09:55Z,
load 3.1-7.2): xinfer hot streaming first-delta 930 ms n=1, 970/1729 n=2, 2270-3818 n=4,
non-streaming completion 7.22/7.56/7.54 agg tok/s vs hot off 4.85/4.89/4.73 and oMLX 12.01/12.38/
14.30 (55-63% of oMLX; first token 2.1-2.4x); hot cache+tail cuts xinfer latency 1.5x. Memory
with hot on at 16K: 20.0 GB peak footprint vs oMLX 21.0 GB, cap 24.6 GB. LABS-16 done_when met
(decomposition recorded). **Server-path follow-up** (2027-01-02 10:58-11:17Z, m1-max, load
1.5-5.2, commits `26ef4a5f`/`e8276ff2`/`ef34b3fc`,
[evidence](../lab/evidence/refresh/2027-01-02-xinfer-server-path-m1max.md)): block 512 is now
the `serve_glimmer` default when the hot cache is on (argv 7 still selects block 64; 16K b64
submit was tokenize 342 ms + restore 217 ms for 255 blocks; block 512 cuts to 31 blocks and
keeps the hot tail): warm TTFT HTTP **2K 0.679 s, 16K 1.176 s** (warm2 0.689/1.033), block 64
1.038/3.324, hot off b64 1.303/2.525; oMLX same window 0.399/0.552 (earlier 0.75/0.90,
0.42/0.64) = 1.70x/2.13x, 16K 1.15-1.47x vs the earlier oMLX window. Matched HTTP concurrency
2K/8 tokens: **7.70/7.95/8.16 agg tok/s** vs oMLX 11.57/11.29/12.19 = 66-67% (was 55-63%),
first delta 737 ms vs 402 (was 930). Pipelined device-step server decode (single greedy lane
keeps its step on the device, async_eval one step ahead, logits tensor in the slot) was exact
and faster in-tick (2K 83→67 ms) but slower to first delta end-to-end (A/B 971→1426 ms warm) and
was reverted. Hub/guard overhead measured: accept 1-2 ms, retire 0-1 ms, guard sampling 0 on
macOS (`system.memory` returns zeros, never limits). Memory 20.0 GB peak vs oMLX 21.0 GB, cap
24.6 GB. Sentry CPU gates (check, stage1-5, http 23, template 42, bf16, sdpa, memory_guard,
ceiling) and m1-max Metal stage3/4/5 green. Remaining gap: tokenize (~0.1-0.34 s), restore build,
first tick and hub framing. **LABS-17 sustained workload ran** (2027-01-02 11:24-12:06Z, m1-max
quiet window load 2.8-4.4, N=4 sessions, 10 XINF-0 oracle tasks, 1200 s budget per arm,
[evidence](../lab/evidence/refresh/2027-01-02-xinfer-workload-m1max.md)): run1 xinfer crashed on
a real UTF-8 byte-slice bug (`partial_suffix_len` on multi-byte output, fixed `bc690ab0` +
`f36181d4`, stage3/stage4 gate cases; siblings audited). Matched pair: xinfer (hot 4096, block
512, 4 slots) **1/10 accepted = 2.95 accepted/hour**, 24 turns, 3080 tokens, aggregate decode
2.65 tok/s, TTFT median 97.9 s, peak 24.0 GiB (cap 24 GiB); oMLX 0.8.8 **3/10 = 18.33/hour**
(run1 19.08), 40 turns, 4739 tokens, decode 11.23 tok/s, TTFT median 35.0 s, cached 79.7K tokens,
peak 25.0 GiB (over the 24 GiB rss guard cap, server killed at the end, last 3 tasks fail).
xinfer's gap is the concurrent server path: serialized per-lane 64-token prefill chunks
(first-turn TTFT 64.9 s for 4×1.1K prompts) and an expensive 4-lane `decode_batch` (2.65 agg vs
14-15 tok/s single stream); next LABS-15 lever. LABS-17 closed (definition, independent grader
with 25 self-test controls, matched run with accepted/hour reported).

**LABS-19 concurrent-path fixes ran** (2027-01-02 12:29-13:28Z, m1-max matched queue; load1
2.3-6.3 with an unrelated VM and metadata sync on the host; [evidence](../lab/evidence/refresh/2027-01-02-xinfer-concurrent-path-m1max.md)):
`37189165` commits hot blocks for `tool_calls` finishes (continuation submits now restore
1.1-1.2K matched tokens instead of re-prefilling the whole prompt: matched was 0 on every turn
2+), generalizes boundary capture to block-end ring snapshots for any offset (fixes
`boundary-missing` after tail-matched restores); `224dc6cc` adds greedy batched decode without
host logits rows (stage3 metal exactness). **24 GiB cap pair**: both servers hit 25.0 GiB and the
rss guard killed them — xinfer **2/10 accepted = 10.80/hour** (666.6 s, 37 turns, 4105 tokens,
decode 6.79 tok/s, TTFT median 25.5 s, continuation 22.9 s vs 115.4 s baseline) vs oMLX **1/10 =
6.81/hour** (528.6 s, 32 turns, 3613 tokens, decode 7.88, TTFT median 56.1 s). **32 GiB cap-free
pair** (same window, labelled): xinfer **4/10 = 11.87/hour** (1213 s wall, 58 turns, 8111 tokens,
decode 6.74, TTFT median 24.2 s, peak 29.0 GiB, 4 budget aborts) vs oMLX **8/10 = 25.95/hour**
(1109.7 s, 74 turns, 10357 tokens, decode 10.97, TTFT median 23.7 s, cached 223K, peak 26.0 GiB).
4x accepted/hour and 3x decode vs the LABS-17 xinfer baseline (2.95/h, 2.65 tok/s, 97.9 s TTFT).
Remaining gap: lockstep tick serializes prefill chunk and decode (oMLX continuous-batching mixes
them: 253 vs 177 combined tok/s); prefill throughput is flat 71-74 tok/s for chunk 64-256. Next
LABS-15 lever: mixed prefill+decode batched forward + trimming xinfer's ~3 GiB higher N=4 peak.

**LABS-20 continuous batching ran** (2027-01-02 13:49–15:28Z, three matched pairs on m1-max;
load1 4.1–16.7 with an unrelated VM + metadata sync on the host;
[evidence](../lab/evidence/refresh/2027-01-02-xinfer-continuous-batching-m1max.md)):
`b96577bf` runs one `forward_lanes` per tick over the prefilling lanes' chunk rows plus one
decode token per running lane, with the prefilling lanes sharing `k*chunk - r` rows so the
forward fills whole 32-row qmm tiles (probe: 32 rows 480 ms, 33 917, 64 890, 65 1353) and the
decode rows ride free (mixed tick 1 prefill + 3 decode 944 ms vs 1063 serial; 4-lane prefill
3374 vs 3560 ms); `session_accept` releases closed slots' KV caches; `44a76e88` keeps persisted
block payloads on disk only (`Store.entries` metadata, ~2.3 GiB saved). Stage3 CPU+metal
mixed-forward exactness gates. **32 GiB cap pair**: xinfer **5/10 = 14.73 accepted/hour** (62
requests, 8196 tokens, decode 7.09 tok/s, TTFT median 24.5 s, peak 29.0 GiB on the pre-trim
build) vs oMLX **8/10 = 26.02/hour** (76 requests, 11208 tokens, decode 10.97, TTFT 19.4 s,
peak 27.0 GiB); vs LABS-19 xinfer 11.87/hour = +24%, fresh+completion tok/s 44.0 vs 49.5
(gap 11%). **28 GiB cap pair** (trimmed build): xinfer 4/10 = 11.94/hour, peak 28.0 GiB at the
cap (no kill) vs oMLX 7/10 = 21.27/hour, peak 27.0 GiB. **24 GiB cap pair**: both guard-killed at
25.0 GiB (xinfer 16.11/h at 670 s, oMLX 21.60/h at 500 s) — 24 GiB is below xinfer's floor
(weights 19.1 + hot 4 GiB + slots + allocator 2). Remaining gap: oMLX finishes all 10 tasks vs
xinfer 6 because per slot-second its decode is 2x (4.37 vs 2.33 tok/s) and fresh prefill 1.28x
(33.0 vs 25.7) while other lanes prefill; next lever is a faster large-batch prefill/attention
path (or larger chunks at the same tile efficiency), not tick structure.

**XSH pin refresh** (2027-01-02, sentry; [evidence](../lab/evidence/refresh/2027-01-02-xinfer-xsh-pin-088cdca9.md)):
xinfer's native kit moved from XSH `252324ac` to `release-088cdca9` (carries #1958 Tensor
handles and #1967 Float values/parameters/results). `xsh.patch` was rebased by a three-way
merge (no textual conflicts): added `Type::Tensor` to the new `expanded_record_mismatch_label`
leaf inventory and `___cxa_atexit`/`_printf`/`_vsnprintf` to the new XSH macOS SDK
`libSystem.tbd` stub for static `libmlxc.a`; build.sh keeps the host kache rustc wrapper off
the new `zig cc` config and supplies the host SDK's libc++ stubs. `tensor.rs` is unchanged and
all ops are kept. New `xsh` sha256 `67a3226a...` (old `94535a88...`); sentry CPU gates all
pass (check, stage1-5 + sealed, glimmer-bf16, tensor-sdpa 536 values, memory guard, ceiling
21, http 23, template 42; protocol/tokenizer skipped, pinned metadata on m1-max).
`native-lex package --hybrid glimmer.xsh` compiles **28 of 35** functions (18/36 after #1958;
XSH captain estimated 26/36; remaining 7 refusals are map.empty/set and typed
patterns/Union). Pending: m1-max single-stream prefill A/B (2K/16K, c64/c512) and 64-row
chunk graph-build timing.

**Prefill-path profile and head/tail fixes** (2027-01-02 15:35-16:44Z, m1-max, load 2.9-8.1,
commits `b58903b6` (head trim) and `e4bd97ef` (per-parent hot tails), rebased on `f589dfd3`;
[evidence](../lab/evidence/refresh/2027-01-02-xinfer-prefill-path-m1max.md)): the chunk forward
is qmm-bound at the MLX kernel floor — quantized matmuls (8 linears + lm_head) are 90-95% of a
64-256-row forward at contexts 1K-8K, 12.45 ms/row at 2048 rows and linear in 32-row tiles with
no per-call overhead; attention is 2.6% net at 1K and 6.7% at 8K (sliding layers 75% of it),
elementwise ~3%, XSH graph build 15-16 ms (1.7%). Stock MLX BF16 at the same shapes is 12.9-13.6
ms/row and oMLX 0.8.8 single-stream prompt eval 82.85 tok/s (12.07 ms/row); oMLX's first-turn
TTFT advantage in the workload is prefix sharing across the four concurrent prompts (they share
~930 of ~1110 tokens; three unique concurrent cold prompts take oMLX 31-51 tok/s each), not
kernel speed. Head trim: `forward_core` slices the last hidden row before the final norm and
lm_head and `forward_lanes` gathers each lane's last row on the device, so `[rows, vocab]`
logits and softcap exist only for sampled rows (256-row forward 3409 -> ~3250 ms; 4-lane tick
3374 -> 3257-3292 ms; 12.5 ms/row at 512-2048 rows). Per-parent hot tails: the hot layer keeps
up to 8 partial-block tails (content-matched per parent chain) so concurrent sessions no longer
clobber each other (stage5 concurrent-tails gate CPU + metal); the 150 s probe shows no matched
change (6841 vs 6843 of ~16.3K) — a robustness fix. Instrumented 4-slot probe: ticks 94% of
wall (never idle), 52-53 rows/s; tick mix 29% decode-only (165 ms, bandwidth floor) / 31%
1-prefill+3-decode (934 ms) / 33% four prefill lanes (3266 ms). Matched 28 GiB pair `conc6`
(16:04-16:44Z, load 1-min 4.8-8.1): xinfer **5/10 = 15.02 accepted/hour** (63 requests, 8649
tokens, decode 7.54 tok/s, per-turn decode median 2.47, TTFT median 23.9 s (19.9/24.5), peak
29.0 GiB — the 28 GiB guard aborted the server on the last request) vs oMLX 0.8.8 **8/10 =
24.41/hour** (84 requests, 12364 tokens, cached 86.6%, decode 11.69, per-turn 4.46, TTFT 17.6 s,
peak 27.0 GiB) = 61.5% accepted/hour; vs LABS-20 conc3 (pre-trim) xinfer 14.73/h, decode 7.09,
per-turn 2.06, TTFT 24.5. Gates: sentry CPU check, stage1-5 (+sealed), http 23, bf16, template
42, sdpa 536, memory-guard, ceiling on the rebuilt release-088cdca9 kit; m1-max Metal stage3/4/5
green. LABS-21 opened for concurrent cold-start shared-prefix reuse (~2790 rows ~= 35 s/run);
the remaining concurrent gap is scheduling/cache-hit and cap headroom, not the prefill kernel.

[LAB-1: Agent Git fluency](research/LAB-1-agent-git-fluency.md)
closed on 2026-12-24 with **defer**: too few model calls run only Git.

### Agent-first XSH

**Mission.** Find what makes agents fail at XSH and remove it, first in the
language and tools, last in prose. The long-term aim is a model that is more
productive in XSH than in Python on real systems-glue tasks.

#### The moonshot

**GPT-6 Luna writes more tasks correctly with its first program in XSH than in
TypeScript, for no more tokens.** Joshua approved this goal on 2026-12-25. The
[win condition](../lab/evidence/refresh/2026-12-25-moonshot.md) is fixed: one exam
on tasks nobody has seen, without automatic repair, with a 95% interval above zero.

| Milestone | State |
| --- | --- |
| 1. At least 60% of first programs correct on a fresh batch | Not yet. [`pre5`](../lab/evidence/refresh/2026-12-26-pre5.md#verdict) gave 42 of 72 (58%), two short |
| 2. Not below TypeScript on a fresh batch, at no more than twice its tokens | Not yet. On `pre5` XSH had 42 correct and TypeScript 61, at 4 times the tokens |
| 3. The exam. It needs at least 40 sealed tasks beside the 8 of the held split, [10 of them by another company's model and 10 from fleet work](../lab/evidence/refresh/2026-12-25-moonshot.md#addition-to-the-exam-december-26-2026) | Open |

**The guide is the first lever.** The [guide study](../lab/evidence/refresh/2026-12-25-guide-rules.md)
led to a new `xsht guide`, merged on 2026-12-26 in [XSH #1668](https://github.com/laputa-systems/xsh/pull/1668).
On the fresh `pre5` tasks it got [42 of 72](../lab/evidence/refresh/2026-12-26-pre5.md#results) first programs
right, the previous guide 28 and TypeScript 61. It still uses 4 times the tokens of TypeScript per solved task.

**Next.** `pre5` is now practice material. Shorten the guide one section at a time: it is most
of the token gap. Beside that, the [language track](#breakthrough-research) tests larger changes in
experimental arms: the guide is one variable, not the presumed answer. Fix the [causes seen in `pre5`](../lab/evidence/refresh/2026-12-26-pre5.md#why-first-programs-failed).
Milestones 1 and 2 then need a new fresh batch.

| Priority | Work |
| --- | --- |
| Critical | XSH ergonomics, diagnostics and exact repairs, the guide and agent skills, real fleet tasks, XSH Code Mode |
| Parked | Ember, until Luna is really good |
| Maintenance only | The local Glimmer route |
| Active (primary) | xinfer, XINF-7 ([LAB-2](research/LAB-2-xinfer.md), [plan](../lab/evidence/refresh/2027-01-01-xinfer-xinf7-plan.md)) |
| Parked | oMLX, quantization, speculative decoding, other engines |

**Loop.** Generate programs from real tasks. Verify them with independent
tests in isolation. Sort each failure into syntax, semantics, API, guidance or
reasoning. Change XSH. Measure again on matched tasks, then on fresh ones.

| Item | Work and acceptance |
| --- | --- |
| E1 | **Qualify the Ember author.** No personal rules, skills or tools reach it. Each run records the CLI version, flags, guide digests, toolchain and images. The [record](../lab/evidence/refresh/2026-12-23-ember.md) lists what is proved and what is not. |
| E2 | **Mistake corpus.** [Built](../lab/mistakes/README.md): 450 programs that did not work, each beside one that did. The 175 by Neutrino-2, 38 by GPT-6 Luna and 3 by GPT-6.2 Sol are counted separately. Replay it on every change to the checker, a repair or the grammar, and add new mistakes from fresh tasks. It sits beside the functional conformance tests and does not replace them. |
| E3 | **Meaning before spelling.** Rank by what Ember gets wrong in its 122 corpus programs: a `Result` read as an optional or a plain value (17), map iteration (13), one character of a text (10), a caught error that is not the service's own family (6). These are API questions, so write a proposal for each with its evidence, and never add a silent conversion. The first proposal is #1367. Across both authors, 29 of the 234 programs read a `Result` as an optional: about 16 compare `m.get(k)` with `null` later, 11 write `?? null` and 4 compare inline. The rule accepts 4 more as written, and all 4 are right. Adding `?? null` at the binding would clear the checker for 17 to 19 of them, but it is never an exact repair: dropping an error is the author's decision. The first [study](../lab/evidence/refresh/2026-12-24-map-lookup.md) asked whether a map also needs a lookup that returns an optional value. It does not: #1367 is enough, and changing `get` would hide a stored `null`. The next question comes from the [queue](studies.md#queue). Spelling comes after, under the [policy](#language-policy): a type named like a standard record, an inline record type (first error in 1 Ember and 6 Glimmer programs) and `print name` (9 Glimmer programs, no Ember one, and the checker already names the fix). New syntax needs the grammar, the checker, the formatter, conformance tests and a Code Mode comparison. |
| E4 | **Diagnostics and guide.** Continue [XSH agent fluency](#xsh-agent-fluency). |
| E5 | **Fresh tasks.** Every exposed Code Mode split (`pre`, `pre2`, `pre3`) has shaped the tools, so stop tuning on them, and keep the held-out split sealed. The 24 `pre4` tasks have now been [used](../lab/evidence/refresh/2026-12-23-ember-fresh.md#results) and count as exposed: tools and lessons together took first programs from 29 to 40 of 48, tools alone reached 32, and the lessons text was dropped by its rule. The [fleet ticket run](../lab/evidence/refresh/2026-12-24-fleet-tickets.md#results) replayed 20 merged fixes: 19 accepted in the deciding sample, 14 of them fit to merge, one short of the bar. The lessons are dropped for good, and the author without tools is not tuned further. An [agent inside the disposable guest](../lab/evidence/refresh/2026-12-24-fleet-agent.md#results) then took the same tickets without being told the module: 20 of 20 accepted, each with a test of its own, and again 14 fit to merge. Three of the six others changed more than the ticket asked, and all six passed every test. The one repeat, with a [second reader](../lab/evidence/refresh/2026-12-24-fleet-reader.md) and 20 unused tickets, is **paused after 6 trials until the Muse allowance resets on 2026-12-27 at 16:00 Pacific**. **Next: finish it unchanged.** In a worktree at `b46fe8c`, run `lab/fleet_agent.py run` with the output directory `~/repos/lab/.work/tmp/fr`, which holds the finished trials (if it is gone, start again), then do the blind review and apply the rule. Later runs should keep the [session](../lab/evidence/refresh/2026-12-24-fleet-session.md), which uses about a third of the allowance. **[GPT-6 Luna](../lab/evidence/refresh/2026-12-24-fleet-luna.md#results), OpenAI's cheapest model, took the same 20 tickets for $0.70: 15 accepted, 13 fit to merge.** Its rule keeps it as the cheap author. As a reader of its own patches it gave nothing. [GPT-6.2 Sol as reader](../lab/evidence/refresh/2026-12-25-fleet-sol-reader.md#results) found 2 of 3 known defects twice, but also reported on 7 of 13 good patches, so its reports go to the reviewer and not to the author. A [first queue of ten open tickets](../lab/evidence/refresh/2026-12-24-fleet-live.md#results) then gave 5 patches that could be used, all after corrections and one still unproven by an install. The bar was 6, so **Luna goes back to replays only**. An independent review also refused three of the five corrected patches at first, so a corrected patch needs one too. Four pull requests are merged; [Laputa #156](https://github.com/laputa-systems/laputa/pull/156) stays a draft until `make installer-qemu-test` passes on both architectures. The runner now limits one answer to 32,000 tokens, because three answers of 128,000 took a third of Luna's run. The judge now keeps patched code out of the test runner's memory and runs [tests made from review findings](../lab/tasks/added-tests/). Two of those rules had no test in the fleet: [Stuff #567](https://github.com/laputa-systems/stuff/pull/567) and [Laputa #154](https://github.com/laputa-systems/laputa/pull/154) added them and are merged. The corpus is a regression screen, not a target. The [milestone](#xsh-autonomy) stays 15 verified patches from 20 unattended tickets. |
| E6 | **Transfer.** Repeat accepted gains on fresh tasks and one other model, then compare XSH with Python on the same tasks. The [second author comparison](../lab/evidence/refresh/2026-12-25-second-model.md#results) ran `pre4` with two models that had not seen it. **The gains do not transfer to GPT-6 Luna:** 37 of 72 first programs with today's XSH, guide and repair, 47 with those of December 13, and 62 in TypeScript. GPT-6.2 Sol closes the gap, 69 against 71, but only with exact repair: the guide never said how to negate. Two lines [fix that](../lab/evidence/refresh/2026-12-25-negation.md#results), merged in [XSH #1658](https://github.com/laputa-systems/xsh/pull/1658). The guide [explains at least part](../lab/evidence/refresh/2026-12-25-guide-rules.md#results) of Luna's drop. **Next:** [the moonshot](#the-moonshot). `pre4` is used up for these models, and there is still no Python arm. |

**Measures.** Independently accepted XSH tasks per elapsed hour, first-program
compile and acceptance rates, median time to the first correct program,
repairs, tokens and cost per accepted task, and transfer to unseen tasks and
other models. Count the queue's whole elapsed time and every failure.

### Language policy

Be liberal in spelling, canonical in representation and strict in meaning.

| Input | Response |
| --- | --- |
| `else` on its own line, redundant parentheses | Accept, and let the formatter write the one form |
| Another spelling with only one possible meaning | Consider accepting it |
| Unclear operator precedence | Reject with the exact repair |
| Wrong API name | Reject and name the right API |
| Implicit lossy conversion, unhandled error, unclear ownership or effects | Reject |

Every accepted form belongs in the XSH specification and its shared
conformance tests, never in one implementation only.

There is a limit. XSH tried this on the unmerged `lang/conventional` branch,
which also accepted `?` and `??` on plain values. Correct first programs rose
from 51% to 85% on one exposed split and did not move on another, where
programs the checker used to stop now ran and were wrong. So relax spelling
only. Do not relax a check that catches a wrong program, and judge every
relaxation by correct programs rather than by programs that compile.

### XSH Autonomy

The 90-day demonstration is a queue of 20 genuine fleet tickets submitted
before bed and at least 15 independently verified patches ready for review
in the morning. The queue runs without human intervention. A human
still decides what to merge. Keep unreviewed code out of live workspaces.

| Milestone | Evidence required |
| --- | --- |
| A1 · Repeatable execution | Rebuild a disposable guest from pinned tools, run the qualified author, recover a bounded proposal, then destroy it. Prove cancellation, no host data or general network access, and independent replay before using a new route. |
| A2 · Development queue | Real ports, historical maintenance and feature work. One task per fresh guest. Preserve failures, attempt costs and reviewable patches. Compare first-pass and final grades. Recheck the grader with correct and incorrect controls. |
| A3 · Tooling | Isolate recurring XSH and FX mistakes. Test remedies on fresh development cases. Restore the control between comparisons. Only promote improvements with repeat evidence. |
| A4 · Qualification | Preregister 100 fresh tasks, split by workload, budgets, judge, prompt and tool pins. Keep existing held-out data sealed. Aim for 80% ports, 70% defects, 60% new features, at least 50% first-attempt acceptance and six verified tickets/hour. |
| A5 · Fleet adoption | Review proposals, track 25 actual merged contributions and port suitable lab utilities behind their existing Python behavior tests. Run the overnight demonstration on a distinct queue. |

Prioritize open fleet defects with executable oracles. Supply complete
modules, their required imports and affected callers for new interface
changes. Bound exactly which files can be proposed. Never mount a
checkout. Keep the tasks, budgets and pins matched. Treat the number of
agents as a hypothesis about throughput until measurements establish a safe
choice.

The primary measure is accepted XSH tasks per elapsed hour. Use the number
of independently verified final submissions divided by the whole queue's
elapsed hours. Count each ticket once. A passing tool check
or model claim earns no credit.
Count a first pass only when the first complete proposed implementation
passes the independent judge. Report missing first-attempt evidence as
unknown. Include boot, all retries, timeouts, failed work, grading and
teardown in elapsed queue time. Separately report cold setup. Distinguish a verified submission, a review-ready patch and an
actual merge. Incomplete queues cannot establish throughput. Zero
unauthorized host access is a hard gate. If containment
fails, stop the queue and quarantine the results.

### XSH qualification

| Phase | Work and acceptance |
| --- | --- |
| X0 | Qualify the stateless author in XSH Code Mode (E1). Verify pinned references, deliberately wrong programs, isolation, model identity and usage. |
| X1 | Freeze a small development split and compare matched first programs and repairs. Keep prompts identical and hidden failures terminal. |
| X2 | Make Python → pure XSH the flagship. Freeze historical parent sources, contracts and inputs. Use independent Python results, exit status, streams, error cases and filesystem effects. Start with pure telemetry. Add realistic CLI and filesystem ports, then historical XSH maintenance defects with failing-before and passing-after tests. |
| X3 | Vary one factor on development work. Guide and feedback comparisons follow the [fluency campaign](#xsh-agent-fluency). A uses the generated guide, B adds the porting guide, C uses compact guidance plus on-demand API discovery, D changes checker feedback, E adds verified relevant examples. Compare requested and effective effort, low versus off where supported, then bounded reasoning and decomposition inside a qualified agent guest. Keep dependency-source discovery a separate diagnostic. |
| X4 | Preregister fresh held-out ports and maintenance tasks with matched budgets, order, hardware and independent grading. Score accepted tasks per elapsed hour, first correct edit by replay, attempts, failures, reasoning and output per solve, cache and memory. Count timeouts and record incomplete usage as a lower bound. Require repeats before changing defaults or roles. |
| X5 | Port real fleet utilities and suitable lab data processing with parity tests. Retain Python oracles until demonstrated parity. Leave MLX alone. |
| X6 | Route repeatable failures to syntax docs, API discovery, checker diagnostics, libraries, FX or runtime. Require a reproducer and fresh transfer test before adopting changes. |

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
| F1 | **Repair before advice (XSH).** `xsht lint --fix --only CODE,...` applies exact checker fixes and touches nothing else. #1187 and #1188 are on `master`, and so is the rest since #1336 merged on 2026-12-23. Three copies of the list had drifted apart: nine codes in usr, nine in Code Mode and fourteen in the corpus replay. #1345 gives `xsht` the one list, as `--only exact`. It leaves out repairs that choose for the author, such as discarding a result. Once a release has it, switch usr's `xsh.md`, Code Mode's `EXACT_REPAIRS` and `lab/mistakes/replay.xsh` to it. |
| F2 | **Guide in the binary (XSH).** `xsht guide` prints the existing generated [agent context](https://github.com/laputa-systems/xsh/blob/master/docs/agent-context.md), so the text always matches the checker. Released through #1229 on 2026-12-23. Its examples are already checked. Since XSH #1570 there is also `xsht guide shell`, and `xsht guide python` is a quarter of its old length; both reach agents with the next release and pin. Add topic cards only when repeated failures justify one. |
| F3 | **Correctness findings agents can see (XSH).** Guests run `check`, so they never see lints such as `missing-f-prefix` or discarded nested Results. Offer the few that find wrong programs, without the style rules. |
| F4 | **Guide selection (lab).** Follow the staged comparison below. |
| F5 | **Fleet adoption (usr).** [usr #306](https://github.com/joshuarli/usr/pull/306) replaced the handwritten `xsh.md` with a pointer to `xsht guide` and pins the checker with the runtime. [usr #330](https://github.com/joshuarli/usr/pull/330) puts the command itself in the working contract, because an agent in xts read `xsh.md` and still skipped the guide. Stuff and Buildlib pin `e48e6c54`. [usr #333](https://github.com/joshuarli/usr/pull/333), merged on 2026-12-24, pins `0701d5d2`, the first release with `xsht guide shell`. Once enough agent sessions have used it, count their first errors again. A static check of every buildlib, stuff, fx, laputa and usr source with #1358's checker found no file that it newly rejects. The usr branch `build/xsh-pin-next` repairs the 22 usr files that failed the checker and takes the new pin when it exists. Buildlib and Stuff need only the pin. Another agent moves Laputa's. On a Mac with the old `~/.local/bin/xsht`, remove that file before `sh sync`, which otherwise stops on the conflict. |

Compare in two stages. First screen on the exposed Code Mode tasks with the
stateless author and isolated grading: the pinned guide, then one
changed guide at a time, on the 24 `pre3` tasks. Move a candidate forward if
it solves at least three more first programs, or matches the control with at
least 20% fewer tokens. Then confirm the winner in the guest on at least eight
fresh development tickets, alternating the order. Adopt it only if more
tickets are accepted. After each adoption, remove one section at a time and
keep the removal when the score holds. The guide should improve without
growing.

Report first-program and within-three correctness, tokens per accepted task
and accepted tasks per elapsed hour. Repeat the failure count after each
toolchain change. Send each repeated failure to a fix, a diagnostic, API
discovery, the guide or the language, in that order. Exposed tasks can only
screen. Claims need fresh ones, and the held-out split stays sealed.

Luna is the author. The saved programs of Ember and Glimmer remain a second sample for static
replays. The paid Code Mode matrix stays paused until Joshua reopens it.
Fine-tuning a model on XSH stays parked until these cheaper steps stop helping.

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

## Local inference (parked)

Joshua stopped local inference and had the weights deleted on 2026-12-23. He
allowed it again on 2026-12-25. It stays parked only because the active work
comes first.
[Setup](../README.md#setup) downloads the daily pair again. The INT4 pair has
no setup step:

| Checkpoint | Hugging Face revision |
| --- | --- |
| `Muse-Glimmer-1.5-30B-oQ4e` | `a1db109ecb5c61a0d95db69aa093311d5c7a0165` |
| `Muse-Glimmer-1.5-30B-assistant` | `f8417c127ef82fd30337acd210ea2a89c9f9f65c` |
| `Muse-Glimmer-1.5-30B-INT4` | `a40eef960bfbb0afd41ced4ba1fc168f46d968bf` |
| `Muse-Glimmer-1.5-30B-INT4-assistant` | `1966a87abdb368b106ae19d1382667ecf6d0b928` |

Joshua removed `~/.omlx` from sentry the same day: oMLX builds, settings and
prefix cache. Setup rebuilds oMLX from the pins and writes new model settings.
FX release `d09ab5f8` (reports `0.0.20`) and the disposable
`.work/m1-max-archive` remain. The daily FX setup cannot answer until setup
has run again.

What the local work established:

- One INT4 worker lane at low effort was the best control. Extra lanes
  reached memory pressure and did not add accepted tickets
  ([lanes](../lab/evidence/refresh/2026-12-22-lanes.md),
  [effort](../lab/evidence/refresh/2026-12-22-effort.md)).
- 32 queues made 78 attempts at 30 tickets. 30 attempts delivered a passing
  program and 21 tickets passed at least once. Conditions were mixed
  ([review](../lab/README.md#review-a-completed-queue)).
- Wrong or uncompilable programs limited the result, not tokens per second
  ([budget](../lab/evidence/refresh/2026-12-22-budget.md)).
- Whole modules with their callers matter. An edit passed all 77 excerpt cases
  and broke a caller its author could not see
  ([integration](../lab/evidence/refresh/2026-12-22-integration.md)).
- Keep the lab's JSON writer in Python, because some floats differ
  ([operations](../lab/evidence/refresh/2026-12-22-operations.md)).

The campaigns below are the record of that work. They may be resumed, after the
items in [resume here](#resume-here).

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

**Execution boundary:** future explicit refresh authorizes scoped local experiments and repo changes; pushes only within grant, preserve external sessions and existing fork refs, no force pushes or external submissions without approval. Upstream contribution must meet current maintainer requirements. The [upstream watches](refresh.md#upstream-watches) remain valid until resolved, radar owns recurring discovery.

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
