# Do the Ember gains carry over to tasks nobody tuned on?

December 23, 2026 UTC. Design, written before any model call on these tasks.
Results go below it.

## Question

Better checker messages, exact repair and a short lessons guide took Ember's
first programs from 17 to 28 of 48 on tasks that were already
[in use](2026-12-23-ember.md). Does that hold on 24 new tasks?

## Tasks

The `pre4` split of XSH's Code Mode, on branch `bench/pre4-tasks`. The tasks
are systems-glue work of the kind the fleet does: rollouts, lock updates,
garbage collection, log handling, manifests, mirrors. Their
authors were told not to open the held-out split, and no XSH message, repair
or guide line was written with one of them in view.

Before the first call, every task has two references that pass, one in XSH and
one in TypeScript, and wrong programs that its judge rejects. An independent
reader checked each description against its judge. The review found no
description that hides a rule the judge applies. It did find stated rules
that no judge case tested, and those cases are being added. No task changes
after the first call. A task found to be unfair later is reported both ways.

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

One harness revision runs all three. B and C share one run that alternates
their order, and A runs beside it. The digests are added here before the
first call. All arms use a case-sensitive disk.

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
