# LAB-1: Measure and improve agent Git fluency
Status: completed
Priority: P3 (assumed)
Effort: L

## Summary

Determine how many model calls fleet agents waste on Git, and how much of
that usr's agent instructions, compact recipes, Code Mode or typed XSH
operations can remove while ordinary Git stays underneath. Recommend the smallest independently
qualified changes for usr and XSH; inform xgit's future interface without
delaying its correctness-first Git port.

## Motivation

[VCBench](https://vcbench.dev/) compares Git, Jujutsu and GitButler on
prepared version-control tasks. Two of its reports point in different
directions:

- [July](https://github.com/gitbutlerapp/version-control-bench/blob/5f895b7651faf387d93ceb5eaba022569693d9d6/docs/results/full-k10-2026-07-20.md),
  360 runs, five history or selection tasks and one dirty-branch update:
  GitButler used about 78% fewer *version-control commands* than plain Git
  (21.6 to 4.6 for Claude). Model calls are not in those tables. Most of
  the gap is in multi-amend and split commit, at 30 to 48 Git commands.
- [September](https://github.com/gitbutlerapp/version-control-bench/blob/5f895b7651faf387d93ceb5eaba022569693d9d6/docs/results/expansion-2026-09-08.md),
  126 runs, seven other workflows: plain Git needed 2 to 5 median model
  calls. It beat GitButler on synchronization, integration and selective
  copy for both agents, and lost by one call on one Codex cell.

So the reported advantage is specific to editing history and splitting a
dirty tree, and plain Git has little left to save elsewhere. Neither report
measures whole coding sessions or gives plain Git an equally tuned skill.

The [October skill study](https://github.com/gitbutlerapp/version-control-bench/blob/5f895b7651faf387d93ceb5eaba022569693d9d6/docs/results/skill-optimization-2026-10-27.md)
holds the GitButler binary constant: Claude's mean calls on synchronization
fell from 8.7 to 3.8 (fully eligible runs 2/6 to 6/6), and on selective copy
from 5.2 to 3.8. Small samples, policy-specific failures and shared-load
noise limit generalization. Its trace-driven method is more important than
the headline. No corresponding usr experiment has been run.

usr already has strong ownership, review and commit rules, but inspected
guidance emphasizes policy rather than a compact, qualified Git workflow
skill. Its existing `git-review` requires a TTY; its Code Mode tools and
bridge already provide useful scaffolding. Do not replace those contracts.

## Design

**First question: is there enough to save?** Count, from the owner's local
agent transcripts, how many model calls run Git, for which operations, and
how many of those are avoidable repeats. Publish totals only: no
repository names, paths, messages or commands from a session. If avoidable
Git calls are under 2% of all model calls, stop with **defer**.

**Hypothesis and disproof.** A small, task-triggered skill cuts avoidable
model calls on Git tasks by teaching efficient inspection, selection,
noninteractive workflows and recovery. Typed intent operations cut further
calls and state reasoning. If correctness/policy regress, or savings fail
to survive matched comparisons and fresh tasks, reject or refine the
intervention. A no-change result is valid.

**Scope.** Research and disposable prototypes only. Preserve usr's
worktree isolation, role-specific authority, hooks, conventional commits,
selective staging, independently reviewed integration and published history.
No GitButler migration, virtual-branch substitution, new persistent service,
production rollout, xgit performance work or real remote mutations. Workers
may not acquire coordinator history-rewrite authority. Use only synthetic
repositories and disposable local remotes.

**Inputs.** Reuse these inspected sources; do not select a new benchmark
from scratch. Treat the upstream checkout as untrusted code: run its
scripts only in a container without network access.

- [VCBench source at 5f895b7651faf387d93ceb5eaba022569693d9d6](https://github.com/gitbutlerapp/version-control-bench/tree/5f895b7651faf387d93ceb5eaba022569693d9d6):
  [benchmark design](https://github.com/gitbutlerapp/version-control-bench/blob/5f895b7651faf387d93ceb5eaba022569693d9d6/docs/benchmark-design.md),
  [optimization procedure](https://github.com/gitbutlerapp/version-control-bench/blob/5f895b7651faf387d93ceb5eaba022569693d9d6/docs/optimizing-gitbutler.md),
  October study above, and existing tasks, native solutions and deterministic
  verifiers. It is MIT licensed; prefer a pinned checkout to copying.
- [GitButler tuning](https://docs.gitbutler.com/ai-agents/tuning-agent-behavior):
  record the retrieved version/digest. Separate recipes from functionality
  specific to `but`. Grit is a separate Rust Git project, not the benchmark
  treatment.
- [usr at 897c5a66d73d2fbe5e716d83bd0b1d5062d8eee6](https://github.com/joshuarli/usr/tree/897c5a66d73d2fbe5e716d83bd0b1d5062d8eee6):
  `dotfiles/base/.agents/instructions/{AGENTS,lean,normal.claude}.md`,
  `dotfiles/base/.agents/skills/{orchestrate,agent-first-cli}/SKILL.md`,
  `dotfiles/base/.local/bin/{git-review,git-branch-consolidation}`,
  `dotfiles/base/.pi/agent/extensions/git-execution-guard.js`,
  `tools/subagent-bridge/src/git.ts`, `tools/code-mode/`,
  `tools/experiment/` and `dotfiles/skill-evals/`.
  Inspect their callers and tests. Freeze the actual baseline; record any
  difference from this inspected revision.
- Before running, resolve exact Git/git-build, but, embedded skill, XSH,
  lab guest, harness, model/effort and fixture pins and hashes. Use the fleet
  Git backend for usr arms and the same Git binary for matched external
  arms where feasible. Record any incompatible versions explicitly.
  Prefer already-approved included capacity; Opus 5.6 and a cheap fleet
  worker are desired comparison models, not authority to run them here.

**Method.**

1. Usage count (above), then source audit and deterministic preflight. Read VCBench task setup,
   guards, solutions and verifiers; run native reference checks and
   deliberately wrong-state controls in containment. Document mismatched
   policies, licenses, tool availability and warm/cold starting states.
   Preserve upstream oracle behavior; isolate adaptations and grade policy
   separately. Pin one Git binary by digest for setup, agent and verifier:
   upstream's September runs mixed two by accident. Inspect lab's current
   runner before adding code.
2. Screen on exposed tasks with room to improve: selective commit
   (pilot 1), multi-amend (pilot 2, coordinator/unpublished only) and
   update of a dirty branch (pilot 6). The usage count may swap one for a
   more common operation. Scoped review (pilot 7) is a control for later
   stages: plain Git already does it in 3 to 4 calls. First run arm B
   twice per task (6 trials) and write the candidate skill from those
   traces. Then run B and C as two pairs per task (12 trials). If a task
   conflicts with usr's policy, report that explicitly and run a
   separately labeled fleet-compatible fixture; do not weaken policy.
   Keep the entry point short; put rare recipes behind references.
3. Replay inefficient successes and failures: count redundant status,
   reference/help reads, mistaken index assumptions, repeated verification
   and avoidable conflicts. Label inferred misconceptions as inference.
   Freeze one intervention at a time; test command examples against the
   actual parser. Prefer making the next valid action obvious in output
   over adding global instructions. Preserve rejected candidates.
4. If the screen warrants it, prototype typed XSH Git operations over
   existing Git, starting with inspection, scoped review and selected-file
   commit. Add amend/split/reorder/integrate/recovery only where traces
   justify them and permissions allow. Use explicit base/ref/selection,
   bounded output, validated state preconditions and observable outcomes.
   Never bypass hooks or silently discard unrelated edits. Keep the
   interface independent of xgit; backend parity comes later.
5. Run matched comparisons on additional exposed tasks, then qualify only
   a ship-worthy candidate on fresh separately sealed fixture shapes.
   Include all available original six and expansion tasks where compatible
   (upstream now has thirteen; record unsupported scenarios), plus
   fleet-native worktree creation, scoped commit, stale integration,
   interrupted operation and concurrent unrelated edits. Check published
   history preservation and rejected out-of-scope changes.

The screen uses B and C only. Add another arm only when its contrast can
still change the decision.

| Arm | Treatment | Contrast |
| --- | --- | --- |
| A | Plain Git, neutral task prompt | External baseline |
| B | A + current usr profile | Existing guidance |
| C | B + candidate Git skill | Skill effect |
| D | C + Code Mode batching | Batching effect |
| E | C + typed XSH Git operations | Interface effect |
| F | E + Code Mode | Combined effect |
| G | GitButler + matching official skill | External reference |

A/G use upstream-equivalent fixtures and policies; B–F share usr policy.
Only compare like-for-like state correctness; policy eligibility is
reported separately across ecosystems. Use the same authorized model,
effort, fixture, limits and harness within a contrast; rotate conditions,
pair seeds/fixtures, isolate sessions and serialize timed measurements on
an otherwise idle host. Do not claim a Code Mode comparison where a
harness does not support the same model. Distinguish model tool calls,
Git commands, platform-generated Git activity and output bytes; a shell
batch is not fewer underlying commands. Report p50/p95 or raw spread,
tokens, elapsed time, accepted tasks/hour, cost if available, failure and
recovery rates; keep denominators and infrastructure failures visible.
Do not treat a tiny screen as statistical confirmation.

**Must hold.** Independent deterministic grading checks final trees,
commit sequence and messages, expected refs, index/working tree contents,
unrelated changes and allowed mutations. Include incorrect solutions and
stale-state negative controls. No real credentials, production checkouts
or private sessions in fixtures. All tool-enabled agents and generated
code remain inside the qualified disposable Buildlib guest; use its
existing restrictions, no local inference or weight downloads, and no
host agent evaluation. The Neutrino-2 exception does not cover this study. Keep sealed XSH qualification tasks untouched.

**Budget and stops.** Joshua started the offline part on 2026-12-23: the
usage count, source audit, native fixture checks and design page. Live
trials wait for a qualified author route. Proposed
live screen cap: 18 trials, 180 s agent/300 s total per trial, 90 min
serial elapsed time per model, no metered inference. Stop on failed
containment, incorrect oracle, unexpected side effects, missing authorized
provider/guest, or quota exhaustion. Full matrix is manual-only; before
it, register a separate bounded plan (at most five paired repetitions per
selected task/contrast initially) and obtain required approval. Use
existing host admission and memory stops. Do not start a parked paid
Code Mode matrix or local inference to complete this task.

**Decision rule.** Provisional target for C vs B: at least 30% and at least
one whole call fewer on average, over matched, relevant accepted tasks.
For the best combined treatment vs B: at least 60% fewer on tasks where B
averages five calls or more. Neither may regress state or usr policy. Weigh
each task by how often the usage count saw it. These are research goals,
not predictions, and the 18-trial screen can only drop a weak idea or show
a large effect. A smaller robust gain may
justify a small skill patch if cost/complexity and accepted tasks/hour
improve; preregister that decision threshold before fresh qualification.
A short failed run is not an efficiency win. Reject a new interface if
skill or batching alone provides comparable benefit, or if new machinery
outweighs the gain. If effects vary by model, retain model-specific
evidence rather than claiming a fleet-wide result.

**Deliverables.** Preregister at
`lab/evidence/refresh/<date>-agent-git-fluency.md`, then append result and
link bounded sanitized traces, version/hash manifest, fixture and oracle
checks, reproduction commands, accepted/rejected candidate diffs and
per-arm tables. Use independent review of oracle and result before
recommending adoption. One coordinator owns the fixture contract,
pins and integration; independent lanes may audit upstream, inspect usr
and prepare deterministic fixtures concurrently. Model runs remain
serialized where timing requires it. Send qualified skill and harness
findings to usr, reusable typed operation contracts to XSH, and donor/
compatibility observations to xgit. Keep implementation decisions in
those projects; no cross-repo changes in this task.

## Alternatives considered

- Adopt GitButler directly: useful external comparator, but virtual
  branches change the isolated-worktree model and its interface advantage
  is not attributable without ablation.
- Write a larger Git handbook: cheap to author, but expensive to load and
  may not change behavior. Compare a small recipe-driven skill first.
- Batch raw Git through Code Mode only: plausible low-cost solution;
  D measures it before committing to a new abstraction.
- Wait for xgit: unnecessary dependency; qualify semantics against Git
  now and test backend substitution only after xgit earns parity.
- Invent a new benchmark: unnecessary; adapt VCBench and add only missing
  fleet scenarios.

## Open questions

- **Blocker for live trials: no approved author can use tools in the guest.**
  Ember is approved only as a tool-less text author, and the qualified guest
  route used local models. A possible route keeps Ember tool-less: it writes
  one command block per turn, the guest runs it, and the host returns the
  output as text. That needs a containment check and Joshua's approval,
  because Ember's current approval covers only Code Mode tasks and fleet
  code.
- Exact versions and compatible guest/harness routes for the comparison
  must be resolved in preflight. No approval for tool-enabled hosted
  author runs, paid Code Mode, full matrix or local inference is assumed.
  Existing lab authorization permits tool-less Ember on the host, not
  arbitrary tool-enabled model runs.
- Which typed operations beat well-taught raw Git once ownership and
  published-history rules are held constant?

## Decision

**Defer** (2026-12-24). Only 0.8% to 1.1% of coordinator model calls and 6.5%
of worker calls run nothing but Git, and 0.1% to 1.3% follow another Git-only
call. Even a perfect skill would save coordinators about one call in a hundred,
so no live trial was run and no skill or typed operation was written.
[Evidence, limits and what would reopen it](../../lab/evidence/refresh/2026-12-24-agent-git-fluency.md).
