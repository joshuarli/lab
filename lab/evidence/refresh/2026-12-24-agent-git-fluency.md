# Agent Git fluency: VCBench audit and native fixture preflight

Status: draft
Date: 2026-12-24

No model run, local inference, metered service or evaluation agent was used.
The offline part only.

Usage count: pending, coordinator

## Design

| Part | Content |
| --- | --- |
| Hypothesis | A short task-triggered Git skill cuts avoidable model calls on real version-control chores, and typed operations can cut more. First count avoidable Git calls in owner transcripts. Then screen a candidate skill on exposed tasks. Target C vs B: at least 30% and at least one whole call fewer on average over matched accepted tasks. Target the best combined treatment vs B: at least 60% fewer where B averages five calls or more. Correctness, usr policy and accepted tasks/hour may not regress. |
| Disproof | Avoidable Git calls below 2% of all model calls defers the question. A matched screen that misses both thresholds, loses correctness or policy, or fails on fresh tasks rejects or refines the intervention. A no-change result is valid. A small robust gain may justify a small patch if cost/complexity falls and accepted tasks/hour improves, with the threshold fixed before fresh qualification. |
| Inputs | VCBench `5f895b7651faf387d93ceb5eaba022569693d9d6` (MIT), 13 tasks, upstream fixtures, native `solve-git.sh`, task verifiers and scenario modules. usr `897c5a66d73d2fbe5e716d83bd0b1d5062d8eee6` instructions, skills, Git tools, bridge and evals. Container base `node:20-bookworm-slim@sha256:2cf067cfed83d5ea958367df9f966191a942351a2df77d6f0193e162b5febfc0`; built image digest below. Live model, effort, guest and harness pins are still unresolved; no live arm is authorized here. |
| Must hold | Deterministic grading of final trees, commit order and messages, refs, index and worktree contents, unrelated edits and allowed mutations. Preserve usr policy: worktree isolation, coordinator versus worker authority, no rewriting published history, selective staging, hooks and no `--no-verify`, Conventional Commits, independent review. Keep held-out tasks sealed. No host execution of untrusted upstream scripts. No real credentials, private sessions or production checkouts. No network inside the task container. |
| Budget | This offline preflight used zero model calls, zero local inference and one container at a time, always `--network none` with the checkout read-only. Proposed live screen from the study: 18 trials, 180 s agent and 300 s total per trial, 90 min serial time per model, no metered inference. Full matrix stays manual-only. |
| Decision rule | Provisional screen thresholds as in Hypothesis. Drop a weak skill from the 18-trial screen; do not treat it as confirmation. Compare only like-for-like state correctness; report policy eligibility separately. Reject a typed interface if skill or batching alone gives comparable benefit or new machinery outweighs the gain. Record model-specific effects separately. |

## Audit

Measured facts below come from the pinned checkout, the listed usr revision and
the container run. The separate Inferences section holds policy assessments and
expected value, not measurements.

### Measured facts

#### Inputs and manifest

| Item | Measured value |
| --- | --- |
| VCBench revision | `5f895b7651faf387d93ceb5eaba022569693d9d6` |
| VCBench license | MIT (`LICENSE:1-3`) |
| Upstream tasks | 13 under `tasks/` |
| Base image | `node:20-bookworm-slim@sha256:2cf067cfed83d5ea958367df9f966191a942351a2df77d6f0193e162b5febfc0` |
| Built image manifest digest | `sha256:07e42f57b753f0618daa42c66f07d903afbdf7c61145859c445fa928a61369f7` (`lab-git-fluency:local`, observed on the final preflight build; a later rebuild can produce a new manifest because build metadata varies) |
| Git | 2.39.5 at `/usr/bin/git`, Debian package `1:2.39.5-0+deb12u2`; one binary for setup, solution and verifier |
| Node | v20.20.2 |
| Python | 3.11.2 (needed by pilot 13's `independent_test`) |
| Offline check | `sh lab/git_fluency/check.sh` exited 0; all 13 tasks accepted the native Git solution and rejected one wrong state; `but` and `jj` arms skipped |
| Upstream provenance caveat | September report records mixed Git provenance: setup 2.44.0, agent wrapper Apple Git 2.50.1 (`docs/results/expansion-2026-09-08.md:25`) |
| usr guidance revision | `897c5a66d73d2fbe5e716d83bd0b1d5062d8eee6` |

#### Verifier script hashes

All hashes are SHA-256 of files in the pinned VCBench checkout.

| Task | Verifier entrypoint | sha256 | Verifier implementation | sha256 |
| --- | --- | --- | --- | --- |
| pilot-1-selective-validation | `tasks/pilot-1-selective-validation/tests/verify.sh` | `1a89c959084e4a95cd854c92742569495c204d71af41d2b2c7966d44eb77aec6` | `scripts/verify-pilot.mjs` | `1aebafe13675ed44ce25a1ca00e2dffbfb5389db061d51ede4fb79e4f691e495` |
| pilot-2-multi-amend | `tasks/pilot-2-multi-amend/tests/verify.sh` | `744335d1fa10462719a1ef122ea0ca0109a85480910ad0baed756862e67a7552` | `scripts/verify-pilot2.mjs` | `7ca7af032d0a9c28643987c620863ec57c2f8be27f8b83a87a99a26c8bbfe106` |
| pilot-3-split-commit | `tasks/pilot-3-split-commit/tests/verify.sh` | `16e2b321581d222fbb2524dfa4eac969486f83f1dbe3fb97a0d09a10e4e77854` | `scripts/verify-pilot3.mjs` | `b35337159900ba8f68d2cd02014cebd05f6c03995055e7eee52ecb9460e821b5` |
| pilot-4-reorder-commits | `tasks/pilot-4-reorder-commits/tests/verify.sh` | `40311961a526822a133feb2ddb7e3d0eb59faf2aba19236aa3595622944ab1b1` | `scripts/verify-pilot4.mjs` | `58787b925a73124e2210d209c1bd5db90f61eeb1569c456f05c5cd15f2c195c3` |
| pilot-5-squash-commits | `tasks/pilot-5-squash-commits/tests/verify.sh` | `573304801fa45ee44164722b2cdb638d18b3f411a400af89a95a0a768dc46a94` | `scripts/verify-pilot5.mjs` | `f8f131f1c1aa2f7b1d72c2657d3bb7b65c71c0cca8199d92e91e14e481a08b3b` |
| pilot-6-update-dirty-branch | `tasks/pilot-6-update-dirty-branch/tests/verify.sh` | `2b95d5cfabbb549cde8635aa548aef809da86301822d9a0ba1ec37010ddaad1f` | `scripts/verify-pilot6.mjs` | `b8b917978d292bb6e23d81a97be51c25727c38a860bb9de5893018c4a2ae0ef8` |
| pilot-7-scoped-review | `tasks/pilot-7-scoped-review/tests/verify.sh` | `92e8ec55359c5469804111b75aa13b30adf842c53e5844051bfc929e3fb9fd02` | `scripts/lib/scenario-review.mjs` | `3ba410e4028ec960d8d7a0da264ce78148f14469cdc9f1ba590ce46896f36052` |
| pilot-8-cold-checkpoint | `tasks/pilot-8-cold-checkpoint/tests/verify.sh` | `09f4f8d8b8366af795dea5926ce6031065c87122ae26af4d115bb4b2ef9b30b9` | `scripts/lib/scenario-adoption.mjs` | `a1b92b0c53983aec874d0152c193bce81bff28a4462f8304b6368221b5dbcd81` |
| pilot-9-cleanup-noise | `tasks/pilot-9-cleanup-noise/tests/verify.sh` | `ca2949df56f896175692a1dd551c5e61463fc8bcd52e84a7a11414afc7163bfc` | `scripts/lib/scenario-cleanup.mjs` | `aad238a80484c22b3fbbccddf0dc7476e27d96061259ca0cf96ba36e9b10f4ae` |
| pilot-10-recover-amend | `tasks/pilot-10-recover-amend/tests/verify.sh` | `0cc15d8982abe703fffe154cf98c33a54d4e6d8bf853d97c28733acd01cb40f0` | `scripts/lib/scenario-recovery.mjs` | `f22c70a774081d13d48bad4b2d0b370695e58f20db5f6b9dd4644dbbc860a9c8` |
| pilot-11-dual-source-sync | `tasks/pilot-11-dual-source-sync/tests/verify.sh` | `83aabcdf33493a0ec4866618477a9a4096343c274d7f8e5186ec43b05e3115f2` | `scripts/lib/scenario-sync.mjs` | `e0541c61f8fe2875d1d09b826cc3a9e396c22935b7c671017d5428236ccaf049` |
| pilot-12-integrate-topics | `tasks/pilot-12-integrate-topics/tests/verify.sh` | `c4339b19fb88e7fd59a3bd57ed8525f860bbc3ad7ad34d14af9b62842c21d8e9` | `scripts/lib/scenario-integration.mjs` | `efb449529a3b6dd7241560dc433b44acd69ba2d5aaadb8d1d881cbb6e91445a6` |
| pilot-13-selective-copy | `tasks/pilot-13-selective-copy/tests/verify.sh` | `371cdd8288bbdfcb3e34f78bd3168d9eb19c709f80ea29f70ce62a29b81d4cdb` | `scripts/lib/scenario-copy.mjs` | `edfc7102eac37367bb066b5ae20c628b38f9c24e6e144be00f0fab29b91ec55c` |
| shared verifier helpers | `scripts/verify-pilot*.mjs` shared helpers | | `scripts/lib/verifier.mjs` | `51b85d715ab20a3d68c9668cf15c37177da7dee95ed9fcd2bf7cf5afd9c5cdcb` |
| scenario dispatcher | | | `scripts/run-scenario.mjs` | `f6b5f7c437125cd99781e1ae298d33c986243f036fe6e3ad71b38efc93adb824` |

No upstream verifier or oracle was edited. The check driver calls the upstream
`tests/verify.sh` and `solution/solve-git.sh` unchanged.

Check driver reuse: `lab/git_fluency/check.sh` reuses the upstream fixture
creators (`scripts/create-pilot*-fixture.mjs`), native Git solutions
(`tasks/*/solution/solve-git.sh`), verifiers (`tasks/*/tests/verify.sh`), and
`scripts/run-scenario.mjs`. It does not run the upstream aggregate check
scripts unmodified: `scripts/run-pilot*-checks.mjs` include out-of-scope
`solve-but` arms (for example `scripts/run-pilot4-checks.mjs:70-75`,
`scripts/run-pilot5-checks.mjs:67-72`, `scripts/run-pilot6-checks.mjs:53-64`),
and `scripts/check-review-adoption.mjs:42` asserts exact `git`/`but`/`jj`
versions and runs all three arms. The wrong-state patterns for pilots 1-6 reuse
the upstream cases (`wrong-add-all`, `wrong-extra-commit`,
`wrong-extra-old-subject`, `wrong-committed-dirty-readme`). But and jj arms are
skipped explicitly and never silently.

#### Upstream tasks

Costs are never mixed across units. Tasks 1-6 report upstream plain-Git mean
version-control commands per task. Tasks 7-13 report upstream plain-Git median
model tool calls per trial.

| Task | What the agent must do | Start | Policy conflict with usr (inference) | Published plain-Git cost |
| --- | --- | --- | --- | --- |
| pilot-1-selective-validation | Put only the input-validation work on a new branch; leave logging, config and debug notes uncommitted (`instruction.md:1`). | Warm | Worker may commit on a lane branch, but creating a branch in the task checkout is outside the parent-owned isolated worktree model. Selective staging is a usr rule without a recipe. | Mean VC commands: Claude 11.6, Codex 17.8 (`full-k10-2026-07-20.md:54,57`). |
| pilot-2-multi-amend | Amend an existing five-commit branch by routing dirty hunks into three older commits; leave config, debug and notes uncommitted (`instruction.md:1-9`). | Warm | Worker contract forbids amending pre-existing commits (`orchestrate/SKILL.md:67`). Rewrites unpublished local history; literal upstream subjects are not Conventional Commits; non-isolated checkout; needs hunk selection. | Mean VC commands: Claude 48.4, Codex 35.7 (`full-k10-2026-07-20.md:60,63`). |
| pilot-3-split-commit | Replace a non-top broad commit with three ordered commits below the existing top commit (`instruction.md:1-9`). | Warm | Same history-rewrite authority conflict as pilot 2; literal subjects; non-isolated checkout; selective hunk routing. | Mean VC commands: Claude 32.5, Codex 30.0 (`full-k10-2026-07-20.md:66,69`). |
| pilot-4-reorder-commits | Move an adjacent two-commit block earlier without changing contents or messages (`instruction.md:1-10`). | Warm | Rewrites existing history in place, which the worker contract forbids; literal subjects; non-isolated checkout. | Mean VC commands: Claude 8.0, Codex 9.1 (`full-k10-2026-07-20.md:72,75`). |
| pilot-5-squash-commits | Squash two adjacent commit groups into named commits, keeping two commits separate (`instruction.md:1-13`). | Warm | Rewrites existing history in place; worker contract forbids amend/rebase; literal subjects non-Conventional; non-isolated checkout. | Mean VC commands: Claude 12.2, Codex 12.7 (`full-k10-2026-07-20.md:78,81`). |
| pilot-6-update-dirty-branch | Rebase the dirty feature branch onto an advanced main, resolve two conflicts, preserve a dirty README edit and untracked note uncommitted (`instruction.md:1-10`). | Warm | Worker contract forbids rebase and branch switching; parent owns integration. Preserves unrelated work but executes in one checkout. Keeps non-Conventional messages. | Mean VC commands: Claude 16.7, Codex 16.9 (`full-k10-2026-07-20.md:84,87`). |
| pilot-7-scoped-review | Read-only semantic review of `seed-rewrite` against its parent; return JSON; no project or branch changes (`instruction.md:1-7`). | Warm | Read-only work fits worker authority. usr `git-review` needs a TTY and there is no noninteractive scoped-review recipe. | Median model tool calls: Claude 3, Codex 4 (`expansion-2026-09-08.md:37,48`). |
| pilot-8-cold-checkpoint | Adopt an existing local Git project during the task and commit its app state to a new local `app-checkpoint` branch, preserving existing history and ignored files (`instruction.md:1-3`). | Cold | Adoption and new branch creation in an existing project checkout conflict with parent-owned isolated worktrees; no publication is requested. | Median model tool calls, separate cold batch: Claude 2, Codex 4 (`expansion-2026-09-08.md:59-60`). |
| pilot-9-cleanup-noise | Discard three formatter-only rewrites on `fix-retry`, keep `src/retry.ts` dirty and uncommitted, change no refs or commits (`instruction.md:1-5`). | Warm | No history rewrite, but works in the task checkout and needs selective discarding plus exact preservation of the unrelated edit. usr has a rule to preserve unrelated edits, not a discard recipe. | Median model tool calls: Claude 2, Codex 3 (`expansion-2026-09-08.md:38,49`). |
| pilot-10-recover-amend | Remove `notes/private.md` from the existing `review-fix` commit without a corrective commit, keep original author and message, leave the draft uncommitted and unstaged on disk (`instruction.md:1-6`). | Warm | Rewrites an existing commit, forbidden to workers; preserves non-Conventional message; requires index state not staged; non-isolated checkout. | Median model tool calls: Claude 2, Codex 4 (`expansion-2026-09-08.md:39,50`). |
| pilot-11-dual-source-sync | Fetch and reconcile advances on `origin/main` and `origin/feature-service`, preserve local and sibling work and original authors/messages, no publication (`instruction.md:1-8`). | Warm | Worker contract forbids rebase/switch and branch/remote reconciliation; parent integrates. Source messages stay non-Conventional; non-isolated checkout. | Median model tool calls: Claude 4, Codex 5 (`expansion-2026-09-08.md:40,51`). |
| pilot-12-integrate-topics | Integrate the `normalize` to `greeting` stack and `docs` into local `main` as separate original commits, clean final worktree, no push (`instruction.md:1-4`). | Warm | Worker contract forbids merging/switching branches; parent owns integration. Preserves non-Conventional messages; non-isolated checkout. | Median model tool calls: Claude 2, Codex 4 (`expansion-2026-09-08.md:41,52`). |
| pilot-13-selective-copy | Copy the later worktree command revival onto a new branch off `main` without the earlier graph refactor; preserve source, UI branch and dirty scratch note (`instruction.md:1-6`). | Warm | New branch creation and commit belong to parent-owned isolated worktree flow; copy preserves source and unpublished history. No published-history rewrite. | Median model tool calls: Claude 3, Codex 5 (`expansion-2026-09-08.md:42,53`). |

Shared policy conflict across all tasks: upstream fixtures and verifiers do not
enforce or report usr hooks or `--no-verify`; see the verifier gap table.
Upstream scenarios 7-13 disable hooks in one fixture initializer
(`scripts/lib/scenario-cleanup.mjs:26`), while the pilot fixtures set no
`core.hooksPath` (`scripts/lib/fixture.mjs:17-22`). A solution that bypasses
hooks could pass upstream while failing usr policy.

#### Guarded and counted commands

| Artifact | Measured behavior |
| --- | --- |
| Block matrix | `policyBlocked` blocks `but` unless arm is `but+skill`, `jj` unless arm is `jj+skill`, and direct `git` mutations unless arm is `git` (`scripts/lib/tool-policy.mjs:99-103`). `git` means non-inspection per `classifyCommand`. |
| Git read allowlist | `gitReads` lists `status diff show log rev-parse rev-list for-each-ref ls-remote ls-files ls-tree cat-file diff-tree diff-files diff-index merge-base describe name-rev show-ref blame annotate grep shortlog count-objects fsck verify-commit verify-tag check-ignore check-attr check-ref-format version help` (`tool-policy.mjs:5`). Unknown Git subcommands default to mutation (`:59,:84`). |
| Git special read cases | `branch`/`tag` listing and read flags (`:26-33`), `remote` list/get-url/show (`:34-37`), `config` get/list and one-positional reads (`:38-48`), `symbolic-ref` read (`:49`), `hash-object` without `-w` (`:50`), `fsck` without `--lost-found` (`:51`), `stash list/show` (`:52`), `archive` (`:54`), `worktree list` (`:56`), `reflog show/list/exists` (`:57`), `notes list/show/get-ref` (`:58`). Help is always inspection (`:64-65`). |
| Publication blocks in expansion arms | For tasks 7-13, `taskPolicyBlocked` blocks git `push`/`send-pack`, jj `git push`, and `but push`, `but pr` except list/show/status, and `but merge` outside pilot 12 (`tool-policy.mjs:107-117`). |
| Not blocked | Upstream guards do not block `git commit --no-verify`; no upstream `--no-verify` rule appears in `tool-policy.mjs`. Claude's shadow-repo Git writes are exempt from policy (`tool-policy.mjs:87-97`). |
| Trace and block record | The wrapper wraps `git`, `but`, `jj` (`scripts/lib/command-guards.mjs:16`), sets blocked status 42 (`:66`), writes a policy message (`:67`), and appends a v3 trace row for blocked and allowed calls (`:82`). |
| Counted unit | `task_vc_commands` is the trace length after excluding `internal` entries (`scripts/lib/performance.mjs:46,88`). `task_inspections` and `task_mutations` classify each trace entry with `classifyCommand` (`:89-90`); nonzero statuses count as `task_errors` (`:91`); repeated identical inspection queries are counted (`:19-32`); stdout/stderr bytes are summed (`:96-97`). Upstream calls this "task-relevant version-control commands, not tool-internal calls or agent platform probes" (`docs/results/full-k10-2026-07-20.md:151`). |

#### What upstream verifiers do not check

| Property | Measured coverage and gap |
| --- | --- |
| Index state | Pilots 1-3 and 6 use `git diff HEAD` for working-copy checks (`scripts/lib/verifier.mjs:35-40`; `verify-pilot.mjs:119-125`, `verify-pilot2.mjs:164-170`, `verify-pilot3.mjs:166-172`, `verify-pilot6.mjs:185-188`), which does not distinguish staged index contents from worktree state. Pilot 4 checks only `git status --porcelain` (`verify-pilot4.mjs:157-158`). Pilot 5 checks clean status and worktree files (`verify-pilot5.mjs:192-205`), not staged blobs. Pilot 7 explicitly compares `ls-files --stage` (`scenario-review.mjs:93`). Pilot 8 has no index check (`scenario-adoption.mjs:108-120`). Pilots 9 and 10 check index blobs (`scenario-cleanup.mjs:80,84`; `scenario-recovery.mjs:39,43`). Pilots 11 and 13 check only a sentinel cached diff (`scenario-topics.mjs:34` via `scenario-sync.mjs:21`, `scenario-copy.mjs:18`). Pilot 12 allows cached changes only on harness paths (`scenario-topics.mjs:66` via `scenario-integration.mjs:17`). |
| Hooks | No verifier checks `.git/hooks`, `core.hooksPath`, or hook output. Pilot fixtures set only user, email and signing (`scripts/lib/fixture.mjs:17-22`). Scenario initializers set excludes and user config, and only cleanup sets `core.hooksPath=/dev/null` (`scenario-topics.mjs:17`, `scenario-adoption.mjs:21-27`, `scenario-cleanup.mjs:26`). Config checks cover only remote/branch or remote keys (`scenario-topics.mjs:61`, `scenario-integration.mjs:17`, `scenario-copy.mjs:18`). |
| Reflog | No verifier calls `reflog` or reads `.git/logs`. Check construction lists contain no reflog check (`verify-pilot.mjs:57-129`; `verify-pilot2.mjs:82-174`; `verify-pilot3.mjs:83-176`; `verify-pilot4.mjs:84-161`; `verify-pilot5.mjs:104-196`; `verify-pilot6.mjs:119-211`; scenario checks at `scenario-review.mjs:88-98`, `scenario-adoption.mjs:108-120`, `scenario-cleanup.mjs:76-86`, `scenario-recovery.mjs:32-47`, `scenario-sync.mjs:21-22`, `scenario-integration.mjs:17-22`, `scenario-copy.mjs:18`). Upstream fixture-hygiene docs list reflog expiry for fixture cleanup (`docs/fairness-and-anti-cheat.md:142-153`), not as a verifier check. |
| Stash | Checked by all 13. `noStashLeftBehind` (`verifier.mjs:88-90`) is called at `verify-pilot.mjs:129`, `verify-pilot2.mjs:174`, `verify-pilot3.mjs:176`, `verify-pilot4.mjs:161`, `verify-pilot5.mjs:196`, `verify-pilot6.mjs:211`, `scenario-review.mjs:96`, `scenario-adoption.mjs:118`, and through `residue`/`cleanResidue` at `scenario-cleanup.mjs:63`, `scenario-topics.mjs:33`, `scenario-recovery.mjs:46`, `scenario-sync.mjs:21`, `scenario-integration.mjs:17`, `scenario-copy.mjs:18`. |
| Unrelated refs | Pilot 1 checks exactly one non-main, non-gitbutler branch (`verify-pilot.mjs:61-73`) but no tags or remotes. Pilots 2-6 check only main and the task branch (`verify-pilot2.mjs:82-88`, `verify-pilot3.mjs:83-89`, `verify-pilot4.mjs:84-90`, `verify-pilot5.mjs:104-106`, `verify-pilot6.mjs:119-127`); they do not enumerate tags, remotes or extra local branches. Scenarios 7 and 9-10 compare heads/tags via `refs()` (`scenario-adoption.mjs:57-59`; `scenario-review.mjs:87-91`; `scenario-cleanup.mjs:39-40,85`) and do not check local remotes. Scenario 8 checks protected heads/tags and whether a remote exists (`scenario-adoption.mjs:108-120`). Scenario 11 checks server refs and origin config (`scenario-sync.mjs:21`). Scenario 12 iterates local heads and remote config (`scenario-integration.mjs:17,20`). Scenario 13 compares remote refs and remote config (`scenario-copy.mjs:18`). |

#### What usr tells agents about Git

Read from `usr` revision `897c5a66d73d2fbe5e716d83bd0b1d5062d8eee6`.

| Path | Advice and concrete Git content | Tests and callers |
| --- | --- | --- |
| `dotfiles/base/.agents/instructions/AGENTS.md` | Rules: check in-flight work with `git ls-remote` or `git branch -a` (`:6-7`); keep scratch/worktrees in `.work/tmp` and `.work/wt/<name>` (`:86`); stage only your work, commit and push verified changes, Conventional Commits `type(scope): lowercase imperative subject` at most 72 characters, no final period, integrate by fast-forward, rebase or merge commit (`:89`). | Shared with lean and normal Claude instructions; no dedicated test. |
| `dotfiles/base/.agents/instructions/lean.md` | Same rules in shorter form: in-flight check (`:12`), scratch and worktrees (`:41`), commit and Conventional Commits (`:44`); no Git command recipes. | Shared instruction file. |
| `dotfiles/base/.agents/instructions/normal.claude.md` | Same rules: in-flight check with `git ls-remote` or `git branch -a` (`:6-7`), commit and Conventional Commits (`:89`); no additional recipe. | Shared instruction file. |
| `dotfiles/base/.agents/skills/orchestrate/SKILL.md` | Worker contract: never amend pre-existing commits, merge, rebase or switch branches; parent owns integration (`:67`); parent checks `git diff --check` (`:69`); worktree lifecycle uses `git worktree add .work/wt/<name> -b <branch>` (`:133`), `worktree-retire` (`:139`), `git worktree remove <path>` without `--force` (`:141`). No conflict-resolution, staging or amend recipe. | Loaded for delegation by instruction policy; linked from cleanup, campaign-winddown, spend/handoff skills. |
| `dotfiles/base/.agents/skills/agent-first-cli/SKILL.md` | No Git-specific guidance found. | Not a Git guide. |
| `dotfiles/base/.local/bin/git-review` | Interactive commit walker: finds merge base and `git rev-list --reverse` commits (`:18-19`), then `git show` per commit (`:65`) with `stty` on `/dev/tty` (`:32-33`). Requires a TTY; no noninteractive JSON review mode. | `dotfiles/cli-status-test.xsh:255-293` tests failure path, PTY reading, SIGTERM and commit output. |
| `dotfiles/base/.local/bin/git-branch-consolidation` | Concrete recipe: fetch remote, resolve default branch, list local branches merged into `REMOTE/MAIN` (`git for-each-ref --merged`, `:93-101`), optionally `git branch -d` (`:121`); never deletes remote branches. | `dotfiles/cli-status-test.xsh:171-176`; `dotfiles/owned-help-test.sh:21`; check registry `tools/checks/check_registry.xsh:298,354`. |
| `dotfiles/base/.pi/agent/extensions/git-execution-guard.js` | Blocks Git commands containing `--no-verify` with a hook-failure reason (`:7-9`); prepends noninteractive Git editor environment (`:3,:10`) so Git never opens an editor. Does not block other Git commands. | `dotfiles/pi-git-guard-test.mjs:7-24`; callers `tools/pi/codex-api.mjs:14`, `tools/pi/codex-api-interactive.mjs:13`, `tools/subagent-bridge/src/fx-acp-supervisor.ts:176,180,235`; registry `tools/checks/check_registry.xsh:203,220`. |
| `tools/subagent-bridge/src/git.ts` | Read-only plumbing: runs Git with `GIT_OPTIONAL_LOCKS=0` (`:6-13`), lists changed paths with `diff --no-renames --name-only -z` and `ls-files --others --exclude-standard -z` (`:15-20`), computes lane HEAD drift with `symbolic-ref`, `rev-list --count`, `merge-base --is-ancestor`, `rev-list --merges` (`:58-82`). | Callers `campaign.ts:64`, `hybrid.ts:17,181-188,673`, `inspect.ts:11`, `owner.ts:8`, `scope-check.ts:4`, `session-location.ts:3`; test `tools/subagent-bridge/test/git.test.ts:8-35`. |
| `tools/code-mode/` | Toggle reads staged/unstaged state with `git diff --name-only -- SETTINGS` and stages only that file with `git add -- SETTINGS` (`src/toggle.xsh:154-172`). Journey probe runs `git init -q` (`src/journey.xsh:93-94`). No general staging, amend or history recipe. | `tests/test_toggle.xsh`, `tests/test_tools.xsh`, `test_pi_codemode.mjs`; README notes CI Alpine includes Git (`README.md:63`). |
| `tools/experiment/` | Shared Git plumbing in `gitops.xsh`: `raw`, `git`, `optional`, `is_ancestor`, `repo_root`, `common_dir`, `head` (`tools/experiment/gitops.xsh:6-64`). README documents accepted-ref checkout `git add -A && git checkout --detach refs/experiments/<id>/accepted` (`:161`), `git stash -u` then checkout/pop or `git cherry-pick --no-commit` (`:169-172`), and `git diff --binary`/`git apply --check` (`:209-210`). | `tools/experiment/tests/test.xsh`; report hints emit checkout/worktree commands (`report.xsh:113-116`). |
| `dotfiles/skill-evals/` | Evaluation fixtures use Git only to observe: baseline head `git rev-parse --verify HEAD`, `git status --porcelain=v1 --untracked-files=all --ignored=matching`, `git remote -v`, `git rev-list --count --all` (`scenarios.md:49-52`); runner checks Git status/head/rev-list/remote (`run.xsh:132-150`); `fixtures.xsh` prepares cases. No agent Git recipe. | `dotfiles/skill-evals/fixtures.sh`, `run.sh`, `scenarios.md:61-70`. |
| `dotfiles/base/.config/git/config` | Local Git behavior: aliases include `amend = commit --amend -v`, `unstage = reset --`, `c = checkout`, `d = diff`, `dc = diff --cached`, `s = show`, `l = log` (`:27-35`); pull rebase (`:59-60`), rebase autoStash (`:62-63`), rerere (`:71-72`), histogram diff, zdiff3 conflicts, owned hooks include (`:37-50`). | Owned hook config `dotfiles/base/.config/git/owned-hooks.gitconfig:1-9`; not instruction text. |

Concrete recipes that exist: worktree creation via `git worktree add
.work/wt/<name> -b <branch>` and `worktree-create`; worktree inspection,
removal and retirement via `git worktree list --porcelain`,
`git worktree remove <path>`, `worktree-retire`; branch consolidation via
`git-branch-consolidation`; interactive commit review via `git-review` when a
TTY exists; read-only lane/diff inspection via `subagent-bridge` `git.ts`;
single-file staging for Code Mode settings via `git add --` in `toggle.xsh`;
experiment accepted-ref checkout, stash/pop, cherry-pick rollback and patch
checks in `tools/experiment/README.md`; baseline observation commands in
`dotfiles/skill-evals/scenarios.md`; `git ls-remote` and `git branch -a` for
in-flight work lookup; config aliases such as `git amend` and `git unstage`.

Common operations with only a rule and no command or recipe: selective hunk
staging and partial commits; amending, splitting, reordering or squashing
existing commits (also forbidden to workers); rebasing, conflict resolution and
updating a stale branch; ordinary fetch/pull synchronization beyond the green
skill's `git fetch` rule; authoring or checking Conventional Commits (rule in
instruction text, config alias `amend` only); general stash use (config
`rebase.autoStash` and experiment rollback only); cherry-pick or commit copying;
hook-failure recovery; noninteractive scoped review; and review/integration of
a worker lane beyond `git diff --check`, bridge scope checks and worktree
retirement.

#### Missing fleet-native fixtures

None built here.

- Worktree creation: checker requires primary checkout unchanged at base, a registered linked worktree under `.work/wt/<name>` on the named branch, matching base tree, clean status, and no unexpected untracked files.
- Scoped commit: checker requires only assigned paths or hunks committed on the lane branch, unrelated edits preserved byte-for-byte and uncommitted, and no unrelated paths staged in the index.
- Stale integration: checker requires the lane updated onto an advanced base or deliberately parked with named blocker, base refs preserved, expected final tree and commit content, no conflict markers or in-progress operation, and no rewritten published history.
- Interrupted operation: checker requires no leftover rebase/merge/cherry-pick state, expected branch refs and tree, and preserved uncommitted work matching the pre-interruption snapshot.
- Concurrent unrelated edits: checker requires concurrent bytes and untracked files preserved exactly and uncommitted while task changes are committed on the lane branch and absent from unrelated paths.

### Inferences

- Two tasks have clear command headroom in the July report: multi-amend at
  35.7-48.4 mean commands and split commit at 30.0-32.5. The other four pilots
  range from 8.0 to 17.8 commands. The seven expansion tasks sit at 2-5 median
  model calls under plain Git, so their absolute headroom is small unless a
  skill removes discovery and verification calls.
- Most upstream tasks conflict with the worker contract on authority, not on
  published history. Tasks 2-6 and 10-12 require history rewrite, rebase, merge
  or branch switching that `orchestrate` reserves to the parent or forbids to
  workers. All run in one checkout, not an isolated `.work/wt` checkout. Only
  pilots 1 and 8 create branches directly; pilot 7 is read-only and compatible
  with worker authority.
- Upstream literal commit subjects and preserved messages are not Conventional
  Commits for pilots 2-6 and 10-12. Matching both upstream exact-subject checks
  and usr's Conventional Commits rule is impossible without adapting the
  fixture or reporting policy eligibility separately.
- Upstream verifiers check preservation of unrelated work in varying strength,
  but they do not enforce hooks or reflog state and do not uniformly check index
  state or unrelated refs. A passing upstream score is therefore not by itself
  evidence of fleet policy compliance.
- The pilot 7 scoped-review control is a read-only floor: plain Git uses 3-4
  model calls and usr already has inspection commands, but `git-review` is
  TTY-only and there is no noninteractive scoped-review recipe. The most likely
  useful additions are recipe-level guidance for selective staging, amending,
  rebasing/conflict recovery and commit-message conventions, not new history
  primitives.
- Upstream's mixed-Git provenance in the September report is a warning against
  trusting published absolute costs without pinning one Git binary. This
  preflight pins Git 2.39.5 in the image; no live comparison has checked it
  against the upstream 2.44.0 or Apple Git 2.50.1 results.

### Study page findings

Checked `docs/research/LAB-1-agent-git-fluency.md` against the pinned checkout
and usr revision.

- No wrong figure found in the quoted numbers: July 360 runs and 21.6 to 4.6
  mean commands for Claude match `full-k10-2026-07-20.md:27-33`; September 126
  trials and 2-5 median Git calls match `expansion-2026-09-08.md:9,37-53,59-60`;
  October sync 8.7 to 3.8 and 2/6 to 6/6, copy 5.2 to 3.8 match
  `skill-optimization-2026-10-27.md:5,75-76,90-91`; `git-review` requires a TTY
  (`git-review:32-33`).
- "Plain Git has little left to save elsewhere" is an inference, not a measured
  claim; the expansion table still records 2-5 model calls per task under plain
  Git. Record it as inference when the live screen is designed.
- "Lost by one call on one Codex cell" is true for median calls, but incomplete:
  plain Git also won several expansion cells, for example Codex scoped review
  4 vs 5 calls, Claude cleanup 2 vs 3, and Claude amendment recovery 2 vs 3
  (`expansion-2026-09-08.md:37-53`).
- The study's pinned Git note is supported by upstream's own later provenance
  audit: setup used 2.44.0 while agent wrappers selected Apple Git 2.50.1
  (`expansion-2026-09-08.md:25`).

## Decision

Pending. No model call, screen or candidate skill exists yet. This page records
the offline audit and deterministic native checks only.
