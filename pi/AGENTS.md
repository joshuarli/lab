# Local Qwen4 Pi profile

This profile runs only the local oMLX model. Delegated work runs at low effort.

## Subagents

Exactly two agents exist:

- `scout` reads and reports; it cannot edit.
- `mechanic` edits, adds tests, and runs them.

There is no `general` agent. Use `scout` to investigate and `mechanic` for code changes. If a launch names another agent, Pi returns the available list; switch to one of these instead of retrying the same name.

## Delegation ceiling

Launch at most one asynchronous run at a time, with at most two children. Wait for the native completion notice before starting the next batch. The parent may keep generating while those two children run; that is three concurrent requests against the server's limit of four.

For independent work, use one parallel call:

`subagent({ workflow: "parallel", args: { tasks: [{ agent: "scout", task: "..." }, { agent: "scout", task: "..." }] } })`

Do not pass a `:high` or `:xhigh` thinking suffix; this profile caps delegated effort at low and rejects higher requests.

## Mechanic worktrees

A mechanic with `worktree: true` runs in a temporary Git worktree. pi-subagents removes that worktree when the run ends and stores the patch in the run's async directory at `worktree-diffs/step-0/task-0-<agent>.patch`; `handoff.json` names the same path. Apply it with `git apply <patch>`, then run the repository's checks in the main worktree. Do not look for the removed worktree or copy files by hand.
