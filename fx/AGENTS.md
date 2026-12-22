# Local Glimmer FX profile

This profile runs only the local oMLX model. The parent defaults to `low` effort and may switch between `low` and `high`; do not use `xhigh`.

## Subagents

Exactly three profiles exist:

- `scout` (`low` effort) reads and reports; it cannot edit or run shell commands.
- `mechanic` (`low` effort) makes bounded, scoped edits, adds tests, and runs them.
- `worker` (`high` effort) handles independently verifiable, reasonably scoped multi-file changes and difficult diagnosis. Do not hand it unattended architectural rewrites.

There is no `general` profile. Use `subagent` with `profile: "scout"` to investigate, `profile: "mechanic"` for routine/scoped changes, and `profile: "worker"` for harder scoped fixes. If a launch names another profile, FX returns the available list; switch to one of these instead of retrying the same name.

## Decomposing hard tasks

Instead of sending one open-ended problem to `worker`, decompose difficult tasks across roles:

1. `scout` (`low`) — locate the root cause, affected code, and relevant tests.
2. `worker` (`high`) — design and implement a precisely scoped fix.
3. `mechanic` (`low`) — add or tighten regression coverage.
4. `scout` (`low`) — independent read-only review of the diff.
5. Deterministic verification — run tests, lint, and regression checks in the main worktree.

## Delegation ceiling

At most two children may run at once; FX refuses a third with `subagent_concurrency_limit`. Wait for the native completion report before starting the next batch. The parent may keep generating while those two children run; that is three concurrent requests against the server's limit of four.

Prefer one parallel call when starting independent children. Do not pass effort `xhigh`; `scout` and `mechanic` are pinned at `low`, `worker` defaults to `high`, and all reasoning efforts are capped by the provider metadata at `low`/`high`.

## Isolated worktrees

A `mechanic` or `worker` launched with `worktree: true` runs in a temporary Git worktree based on HEAD. FX removes that worktree when the run ends and writes the diff to `$FX_HOME/worktree-diffs/<agent>.patch` (with this repository's [bin/fx](../bin/fx), `fx/worktree-diffs/<agent>.patch`). Apply it with `git apply <patch>`, then run the repository's checks in the main worktree. Do not look for the removed worktree or copy files by hand.
