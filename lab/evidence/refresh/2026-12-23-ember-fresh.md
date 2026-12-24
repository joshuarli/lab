# Do the Ember gains carry over to tasks nobody tuned on?

December 23, 2026 UTC. Design, written before any model call on these tasks.
Results go below it.

## Question

Better checker messages, exact repair and a short lessons guide took Ember's
first programs from 17 to 28 of 48 on tasks that were already
[in use](2026-12-23-ember.md). Does that hold on 24 new tasks?

## Tasks

The `pre4` split of XSH's Code Mode, at `3b463bcaefebdf17f0b6b17422506d1b302ac572`
([XSH #1366](https://github.com/laputa-systems/xsh/pull/1366)). The tasks
are systems-glue work of the kind the fleet does: rollouts, lock updates,
garbage collection, log handling, manifests, mirrors. Their
authors were told not to open the held-out split, and no XSH message, repair
or guide line was written with one of them in view.

Before the first call, every task has two references that pass, one in XSH and
one in TypeScript, and wrong programs that its judge rejects. An independent
reader checked each description against its judge. The review found no
description that hides a rule the judge applies. It did find stated rules
that no judge case tested. Cases now cover them, except four that #1366 lists.
No task changes after the first call. A task found to be unfair later is reported both ways.

## Arms

The author is `muse-ember-1.1` through Muse Code 1.5.4 at medium thinking,
stateless and without tools, with at most three programs per task. Each arm
runs every task twice.

- **A:** toolchain `1a5cd081e0d2` and the control guide, no repair. This is
  arm A of the earlier comparison, unchanged.
- **B:** the first XSH release that contains #1336, #1345 and #1358, that
  release's own `xsht guide`, and `lint --fix --only exact` applied before the
  author sees a rejection.
- **C:** as B, with the earlier lessons text added to that guide, word for
  word.

One harness revision runs all three: `fa3be804067081d57c174e88666184af93b1424f`,
which is the task revision plus one commit that asks `xsht` for its `exact`
profile. B and C share one run that alternates their order, and A runs beside
it. The digests are added here before the first call. All arms use a
case-sensitive disk.

**Correction, 01:27 UTC on December 24, before the counted run.** That revision
still held Ember to Luna's cap of 8,192 output tokens. The earlier comparison
used 32,768 ([XSH #1317](https://github.com/laputa-systems/xsh/pull/1317)), and
34 of its programs passed 8,192. The first run was stopped two minutes in, after
the cap had thrown out 2 of 36 trials. All 144 trials start again on
`a220f2c3bc4eecc39ff56581c016a71af4c53868` (branch `exp/pre4-run`), which is
the registered revision plus #1317. The 34 finished trials are not counted. The
results of five, all in arm A, had been seen by then; none from B or C had.

| Arm | Input | SHA-256 |
| --- | --- | --- |
| A | `xsh` | `4579a7f5a044d43fc0c3ffda50db9dfe44a40c605ac96186eafca972582c3b98` |
| A | `xsht` | `fd9e0d6fcb8e6e36c5dec2cb5896d9a2c8c2f595f3f621fbf15306da980b210c` |
| A | Control guide | `2d3067b46d007e699680e757300fba4d85348841e3db24fc931dd0d11ad8e88e` |
| B, C | `xsh` | `2c6d50b75ea2a7ba3d557d50f3ece0c5f02c0be3d33945f3c54f37c83cf28e33` |
| B, C | `xsht` | `8414cacc410f4d429827cddfe323c0278b6b63a066fcc525e5458c74e9ae8615` |
| B | Control guide | `9eeea1ccacdb15cf934232f5ba4ad29b8804b7866d2ea9822587c72fd05cd62e` |
| C | Lessons guide | `f2316337b309252734c689c6d6b603039c9779af6d803006a99cbe2c7630efdb` |

The B and C binaries are the Linux arm64 package that XSH's release workflow
built and tested for `f0c706485e2959b9e9902eb22c18df630262fcd9` (run
51462131664). Publishing was still queued when the trials began, so the
published files must be compared with these digests afterwards.

Arm A ran one trial of the exposed task `pre-symlink-audit` on the task
revision to prove that this harness still runs the old toolchain. With
`--repair`, the harness refuses that toolchain before any call. Arms B and C
ran one trial each of the same exposed task.

## Reading the result

- **Main question:** A against C, first program correct, by sign test over the
  task-and-sample pairs that differ, and by a bootstrap over tasks. It holds
  if the 95% interval of the difference is above zero.
- **Tools alone:** A against B, reported the same way. The tools ship whatever
  it says, because each one is a correct message or a repair with one reading.
- **Lessons:** C goes to XSH's guide if it solves at least three more first
  programs than B and no fewer within three. Otherwise it is dropped and not
  reworded against these tasks.
- **Also reported:** correct within three, programs and tokens per accepted
  task, median time to a correct program, first programs that pass the
  checker, and every task's result.
- A trial lost to the provider or the runner is run once more. If it is lost
  again, its task and sample are left out of every arm and listed.

After this run `pre4` counts as exposed. The held-out split stays sealed.
