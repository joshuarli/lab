# Prospective environment-only correction

Original first run exited 133 before Node loaded verify.mjs: V8 Failed to reserve virtual memory for CodeRange. First stdout empty, first stderr retained; no source, fixture, summary, or raw output was executed. The 1 GiB virtual address cap is not an observed RSS bound failure. Try once with `node --jitless --max-old-space-size=256 verify.mjs`, same `ulimit -v 1048576`, same 90 s timeout, no model/fixture/oracle/source modification. This is an environment-only deterministic semantic replay, no CPU comparison. Stop if startup remains infeasible.
