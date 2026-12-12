# Open work

Campaign closed. The setup in [README.md](README.md) is the everyday configuration: oQ4e with FP16 activations and DFlash, low effort, 48K context, two agents. The measurements behind it are in the README and [lab/evidence/2026-12/](lab/evidence/2026-12/). The December 3–5 experiment remains in [lab/REPORT.md](lab/REPORT.md).

- [x] Refresh the stack: oMLX 0.8.6rc1 from Homebrew. The PR #5981 fork is retired.
- [x] Screen precision and speculation: FP16 helps, MTP collapses under concurrency, DFlash helps a single stream, oQ3e is not faster.
- [x] Configure Pi through an opt-in agent directory using pi-subagents, with local-only model scope.
- [x] Qualify coding on six frozen historical tasks at 1, 2 and 4 agents, 32K and 48K, low and xhigh, and on Swift.
- [x] Run a 30-minute interactive Pi session with delegated scouts and mechanics, cancellation and resume. The outcome is in the README.
- [x] Close the campaign: setup verifies oMLX 0.8.6rc1 and Pi 1.8.0 with pi-subagents 0.87.0 through usr, the profile names `scout`/`mechanic`, delegated effort is capped at low, one async run may hold two children, and worktree patches are applied directly.
