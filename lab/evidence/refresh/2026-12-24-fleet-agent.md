# Can Ember fix fleet defects on its own?

Design, written on 2026-12-24 before any model call of this run. Results go
below it.

## Question

In the [fleet ticket run](2026-12-24-fleet-tickets.md#results), Ember got the
defective module and wrote a patch without tools. It solved 19 of 20 tickets,
and a reviewer would merge 14 of them. A queue without supervision asks more: find the
code, run the tests, write new ones, and decide when the work is finished. Can
Ember do that from a ticket alone?

| Part | Content |
| --- | --- |
| Hypothesis | From the ticket and the repository, Ember delivers at least 15 patches of 20 that pass the hidden tests and that a reviewer marks *merge* |
| Disproof | Fewer than 10 such patches |
| Inputs | The same 20 tickets and texts, XSH `4d1ff90c1285`, its guide and the judge image, all by the digests of that run |
| Must hold | Commands of the model run only in the disposable guest: no network, disk or host directory, and an ordinary user. The author process on the host keeps its tools off. Patches are judged only in the offline container. Held-out tasks stay sealed |
| Budget | 20 trials, at most 30 replies each and 500 author calls in all, on Joshua's included subscription. No paid route. One guest at a time |

This is a replay, so an accepted patch ships nothing.

## What the author gets

The rules of the exchange, the 11 KB guide and the ticket's text. It is **not**
told the module, the tests, or whether a hidden test exists. The repository is
complete at the commit before the fix, as a single commit without history.

Each reply holds one shell command. It runs in the guest, and the next message
shows its exit status and up to 10,000 characters of output. The whole exchange is
sent again with every call, because a call keeps no session. The author ends the
work itself with `<done/>`. Work not finished after 30 replies counts as failed.

The author is `muse-ember-1.1` at medium thinking, as before.
[The runner](../../fleet_agent.py) holds the exact rules it reads. The guest has
the judge's own userland, so a test behaves the same in both.

## Checks before the first call

- Without a model, on all 20 tickets: every listed test that exists at the base
  commit passes in the guest, and the shipped fix, written there by a command,
  comes back as a patch that the judge accepts. The guest first had no
  clock, which broke four of those tests. It now starts with the host's time.
- With Ember, on a two-file toy repository that is no ticket: two rehearsals of 12 and 8
  calls. In the first, the runner refused commands that shared a line with other text, so
  it now takes both forms. The rules the author reads did not change. These
  calls do not count towards the budget.

## Judge

The patch is applied to the base commit. The fix's own versions of the listed
tests then replace whatever the author left there, and run offline. The patch is **accepted**
when every listed test passes.

A reviewer from another model family then marks each accepted patch *merge*,
*merge after changes* or *wrong*, against the ticket's text and beside the fix
that shipped. The 19 accepted patches of the earlier deciding sample are
marked again in the same shuffled batch, without saying which run a patch is
from. So both runs are compared by one reviewer with one standard. Added tests
are judged separately and do not change the mark, because the earlier author could
not write any.

## Measures

- **Primary:** tickets with a patch that is accepted and marked *merge*.
- **Also:** tickets accepted, those tickets per elapsed hour with failures included,
  replies and tokens per ticket, whether the author changed the right module,
  whether it added a test, and the cause of every failure.

## Decision rule

| Accepted and marked *merge*, of 20 | Then |
| --- | --- |
| 15 or more | Propose a first queue of live fleet tickets. Every patch is reviewed, and Joshua decides merges |
| 10 to 14 | Fix the largest cause of failure, then repeat once with tickets this lab has not used |
| Fewer than 10 | Working alone costs more than it gives. Name the module in the ticket and use the author without tools |

The comparison with the earlier run is descriptive: 20 tickets with one trial
each cannot show a small difference.

A trial lost to the provider or the runner runs once more. If it is lost
again, the run stops until the cause is found.

## Known limits

- The tickets are not new to the lab, although nothing was tuned on them since.
  The fixes are public, so Ember may have seen some.
- The texts were written for an author who sees the module. They sometimes name a function
  or a file, which makes finding the code easier than in a real ticket.
- `stuff-tools-lock` and `stuff-musl` need a test configuration that names their
  test file. The author can see it.
- Medium thinking and a plain shell loop are one setting. The result says
  nothing about FX or another harness.
