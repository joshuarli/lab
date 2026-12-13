# Local Qwen4 Pi profile

This profile runs only the local oMLX model. The parent defaults to `low` effort and may switch between `low` and `high`; do not use `xhigh`.

## Subagents

Exactly three agents exist:

- `scout` (`low` effort) reads and reports; it cannot edit.
- `mechanic` (`low` effort) makes bounded, scoped edits, adds tests, and runs them.
- `worker` (`high` effort) handles independent multi-file changes, difficult diagnosis, design tradeoffs, and verification.

There is no `general` agent. Use `scout` to investigate, `mechanic` for routine/scoped changes, and `worker` for harder multi-file or deep debugging tasks. If a launch names another agent, Pi returns the available list; switch to one of these instead of retrying the same name.

## Delegation ceiling

Launch at most one asynchronous run at a time, with at most two children. Wait for the native completion notice before starting the next batch. The parent may keep generating while those two children run; that is three concurrent requests against the server's limit of four.

For independent work, use one parallel call:

`subagent({ workflow: "parallel", args: { tasks: [{ agent: "scout", task: "..." }, { agent: "scout", task: "..." }] } })`

Do not pass `:xhigh`; `scout` and `mechanic` are pinned at `low`, `worker` defaults to `high`, and `maxThinking` caps all delegated children at `high`.

## Isolated worktrees

A `mechanic` or `worker` launched with `worktree: true` runs in a temporary Git worktree. pi-subagents removes that worktree when the run ends and stores the patch in the run's async directory at `worktree-diffs/step-0/task-0-<agent>.patch`; `handoff.json` names the same path. Apply it with `git apply <patch>`, then run the repository's checks in the main worktree. Do not look for the removed worktree or copy files by hand.
