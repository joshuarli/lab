# Does a second reader make Ember's fleet patches fit to merge?

Design, written on 2026-12-24 before any model call that counts. Results go below it.

## Question

In the [first run in the guest](2026-12-24-fleet-agent.md#results), Ember solved all 20
tickets, and a reviewer would merge 14 of the patches. The bar was 15. The largest cause was
a change that went further than the ticket. The rules already forbade that, and Ember had read its
own diff again and kept those changes. So this run adds a second reader, which compares each patch
with its ticket before the work counts as done. It is the one repeat that the rule of
that run allows, on tickets this lab has not used.

| Part | Content |
| --- | --- |
| Hypothesis | With a second reader, Ember delivers at least 15 patches of 20 that pass the hidden tests and that a reviewer marks *merge* |
| Disproof | Fewer than 10 such patches |
| Inputs | 20 new tickets in [`fleet-tickets-2.json`](../../tasks/fleet-tickets-2.json) with [their texts](../../tasks/fleet-ticket-texts-2.md); XSH `4d1ff90c1285`, its guide and the judge image, all by the digests of the earlier runs |
| Must hold | Commands of the model run only in the disposable guest: no network, disk or host directory, and an ordinary user. Author and reader have no tools. Patches are judged only in the offline container. Held-out tasks stay sealed |
| Budget | 20 trials, at most 32 replies and 2 readings each, and 700 calls in all, on Joshua's included subscription. No paid route. One guest at a time |

This is a replay, so an accepted patch ships nothing.

## The second reader

When the author says it is done, a new call to the same model (`muse-ember-1.1`, medium
thinking) gets the ticket, the patch, the guide, and the changed files other than tests as they were before. It
does not see the author's exchange, the hidden tests or the shipped fix. It may report only two
kinds of defect: the patch changes behaviour that the ticket does not ask for, or a statement of the ticket
does not hold for some input. Its findings go back to the author with the note that they may be wrong. After two readings,
or when there are no findings, the work is done. [The runner](../../fleet_agent.py) holds the exact words.

The patch as it was **before** the first reading is kept and judged too. So the run shows what the
reader changed, on the same ticket and the same exchange.

**Check on old patches.** The reader read the 20 patches of the first run, whose
marks are known. It reported a defect in four of the six patches that were marked down, and
each report names the defect the reviewer had found. It missed `stuff-retention` and `stuff-registry-sources`. It also
reported something in four of the 14 patches marked *merge*. A rehearsal of the whole exchange on `laputa-route`, also from
the first set, showed that a second reading could contradict the first. So the second one now also gets the findings of the
first. Nothing else changed after these checks, and their calls do not count towards the budget.

## The tickets

Taken by a rule, not by hand:

1. Every commit since 2026-10-15 on the main branches of `stuff`, `buildlib` and `laputa` that is a `fix` or `feat`, changes 4 to 160 lines in exactly one
   XSH module besides tests and documentation, and changes at least one test. Modules of the
   first set are left out.
2. For each module the newest such commit whose tests run offline with this toolchain and of which at
   least one test fails without the fix. Older code often no longer checks with it; 20 of 41 modules dropped out here.
3. That gave 21. `laputa` `861cb2fcb` was dropped because its tests only compare the source text of the fix.

Two tests that need one particular implementation are not required: one in `laputa-image-key` looks for
helper names in the source, and one in `buildlib-job-pool` needs a program named `dd` on the path.

I wrote the texts from the fixes and their tests. Four independent readers then compared each text with its hidden tests and
the old code, without seeing the fix. They found one test that a correct patch could fail, three false statements and several sentences with two
meanings. All were corrected before the first call.

For eight of the 20, the tests need a name or signature that did not exist before, so the text prescribes it. That makes these
tickets more precise than real ones.

## Changes since the first run

- **The guest.** Commands run as an ordinary user that cannot write to the control line. After each
  command every process of that user is killed.
- **The judge.** A patch could have written its own result. Now a process of another user reports how the test runner
  ended, and the judge compares that and the results file with what the runner printed. I tried it: a patch that
  turned its failed test into a passed one in the results file was refused, and so was one that also stopped the
  test runner and printed results of its own. A patch that changes the test
  runner's memory while it runs could still cheat. Nothing in this run looks for that except the review of each patch.
- **Replies.** 32 instead of 30, because a reading costs replies.

Without a model, on all 20 new tickets and on the 20 old ones: every test that must keep
passing passes in the guest, and the shipped fix comes back as a patch that the judge accepts. Nine new
tickets have no test to keep, because their new test file does not check against the old module.

## Judge and review

As before: the patch is applied to the base commit, the fix's own tests replace whatever the author
left there, and they run offline. The patch is **accepted** when every required test passes.

Four reviewers from another model family each take five tickets and mark every accepted patch *merge*, *merge after
changes* or *wrong*, against the ticket's text and beside the fix that shipped. Where the patches before
and after the reading differ, the reviewer gets both, in random order and without being told what they are.

## Measures

- **Primary:** tickets whose final patch is accepted and marked *merge*.
- **The reader's effect:** for each ticket where the two patches differ, the marks before and after.
- **Also:** tickets accepted, those per elapsed hour with failures included, replies and tokens per ticket,
  findings per reading, and the cause of every failure.

## Decision rule

| Accepted and marked *merge*, of 20 | Then |
| --- | --- |
| 15 or more | Propose a first queue of live fleet tickets. Every patch is reviewed, and Joshua decides merges |
| 10 to 14 | Do not repeat again. Ember's patches need a reviewer that can change them. Report the causes and what a queue with that reviewer would cost |
| Fewer than 10 | Working alone costs more than it gives. Name the module in the ticket and use the author without tools |

The reader stays in the runner when it improved more marks than it made worse. Otherwise it goes.

A trial lost to the provider or the runner runs once more. If it is lost again, the run stops until the
cause is found.

## Known limits

- New tickets and the reader come together. The comparison with the first run mixes both, and only the
  comparison of the two patches of one trial isolates the reader.
- The fixes are public, so Ember may have seen some. The repository's own `TODO.md` sometimes describes the defect, as it would for a live ticket.
- 20 tickets with one trial each show large effects only.
- Reader and author are the same model and may share blind spots.

---

## Progress: 6 of 20 trials, paused

Nothing above this line changed after the first call that counts.

The run is paused until the weekly allowance of the Muse subscription resets on 2026-12-27 at 16:00 Pacific time. It stood
at 90% used, and the 14 remaining tickets need about 22%. The [session option](2026-12-24-fleet-session.md) would fit better, but switching in the
middle would mix two ways of asking in one result. So the rest runs as registered, with the runner of commit `b46fe8c`.

| Ticket | Final patch | Before the reading | Replies |
| --- | --- | --- | ---: |
| `buildlib-job-pool` | out of replies | never finished | 32 |
| `laputa-wifi` | accepted | accepted | 20 |
| `buildlib-json-positions` | accepted | accepted | 26 |
| `buildlib-quoted` | accepted | accepted | 27 |
| `buildlib-floats` | accepted | accepted | 16 |
| `buildlib-vm-budget` | accepted | accepted | 22 |

No patch has been reviewed yet, so this says nothing about how many are fit to merge.

The run was interrupted once during `buildlib-vm-budget`, for a reason outside it. That trial started again from
the beginning, and its lost calls count towards the 700.

After this run the judge was made stricter: the test runner's program can no longer be read by the user it runs as, so
Linux keeps patched code out of its memory. With the old judge a process of that user could write there. The stricter judge
will also be applied to all final patches of this run, as a check that changes no count.
