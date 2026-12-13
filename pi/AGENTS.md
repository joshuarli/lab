# Local Qwen4 Pi profile

This profile runs only the local oMLX model. The parent defaults to `low` effort and may switch between `low` and `high`; do not use `xhigh`.

## Subagents

Exactly three agents exist:

- `scout` (`low` effort) reads and reports; it cannot edit.
- `mechanic` (`low` effort) makes bounded, scoped edits, adds tests, and runs them.
- `worker` (`high` effort) handles independently verifiable, reasonably scoped multi-file changes and difficult diagnosis. Do not hand it unattended architectural rewrites.

There is no `general` agent. Use `scout` to investigate, `mechanic` for routine/scoped changes, and `worker` for harder scoped fixes. If a launch names another agent, Pi returns the available list; switch to one of these instead of retrying the same name.

## Decomposing hard tasks

Instead of sending one open-ended problem to `worker`, decompose difficult tasks across roles:

1. `scout` (`low`) — locate the root cause, affected code, and relevant tests.
2. `worker` (`high`) — design and implement a precisely scoped fix.
3. `mechanic` (`low`) — add or tighten regression coverage.
4. `scout` (`low`) — independent read-only review of the diff.
5. Deterministic verification — run tests, lint, and regression checks in the main worktree.

## Delegation ceiling

Launch at most one asynchronous run at a time, with at most two children. Wait for the native completion notice before starting the next batch. The parent may keep generating while those two children run; that is three concurrent requests against the server's limit of four.

For independent work, use one parallel call:

`subagent({ workflow: "parallel", args: { tasks: [{ agent: "scout", task: "..." }, { agent: "scout", task: "..." }] } })`

Do not pass `:xhigh`; `scout` and `mechanic` are pinned at `low`, `worker` defaults to `high`, and `maxThinking` caps all delegated children at `high`.

## Isolated worktrees

A `mechanic` or `worker` launched with `worktree: true` runs in a temporary Git worktree. pi-subagents removes that worktree when the run ends and stores the patch in the run's async directory at `worktree-diffs/step-0/task-0-<agent>.patch`; `handoff.json` names the same path. Apply it with `git apply <patch>`, then run the repository's checks in the main worktree. Do not look for the removed worktree or copy files by hand.
