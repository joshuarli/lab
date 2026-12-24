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

---

## Results

Run on 2026-12-24. Nothing above this line changed after the first call that
counts.

**Ember solved all 20 tickets on its own, and a reviewer would merge 14 of the
patches as they are.** That is one short of the bar again. It found the right module every time, and
in every trial it added a test that fails without its fix.

| Measure | Agent in the guest | Author without tools, first sample |
| --- | ---: | ---: |
| Accepted, of 20 | **20** | 19 |
| Accepted and marked *merge* | **14** | 13 |
| Merge after changes | 4 | 5 |
| Wrong | 2 | 1 |
| Input tokens per ticket | 687,000 | 15,000 |
| Output tokens per ticket | 27,000 | 4,400 |

The marks in both columns come from this run's review, so they share one standard.
The two results are the same within the noise of 20 tickets. What the agent adds is
that nobody has to name the module or write the tests.

The queue took 54 minutes for 20 tickets, one at a time: 22 accepted patches an hour, 15 of
them fit to merge. The median ticket took 135 seconds and 23.5 replies. The run
used 430 of 500 calls, and no trial was lost.

### Outcome by the rule

The second row applies: fix the largest cause of failure, then repeat once with
tickets this lab has not used.

**The largest cause is a change that goes further than the ticket.** It accounts for three of the
six patches marked down, and the rules already said to change nothing else:

- `stuff-owned-command-selection` (wrong) rewrote the shared command parser, so
  the rule now also reports other tools, which had to stay as they are.
- `stuff-retention` widened the check that decides whether an action is approved.
- `laputa-store` now deletes an existing generation that fails verification. It
  used to refuse.

The other three missed a case. All three are real:

- `stuff-gc` (wrong): when `ROOT/OWNER` is itself a Git checkout, a catalogued
  checkout inside it is no longer protected from removal.
- `stuff-registry-sources`: one submodule makes Git reject the whole
  list, so ignored directories are checked again.
- `laputa-route`: a sound card's name can count as its playback field.

All six passed every hidden test and Ember's own tests. Ember also read its diff again
before it finished, as the rules ask, and kept these changes. So the next version needs a
second reader, not a longer instruction.

**Added later on 2026-12-24.** Five of the six findings are now [tests](../../tasks/added-tests/) that the judge runs with
these tickets. Each passes with the shipped fix and fails with the patch of this run. The sixth,
`stuff-retention`, has none: neither the ticket nor the old behaviour clearly forbids what the patch does,
and another helper of that repository treats the action's name in the same way. That mark was probably too strict. The
published count stays as it was.

### Where the replies went

- 33 of 430 replies ran nothing, because they held no command.
- `stuff-clean` needed 29 replies. About ten went to the checker defect that
  also stopped the author without tools: a recursive procedure without a return
  type loses the type of its error. XSH has fixed it since (`8c0f34b573`).
- Five trials used 29 or 30 of 30 replies. All were accepted, but the limit was close.

### Every ticket

| Ticket | Replies | Seconds | Agent | Without tools |
| --- | ---: | ---: | --- | --- |
| `stuff-clean` | 29 | 204 | merge | not accepted |
| `buildlib-tool-install` | 24 | 229 | merge | merge |
| `laputa-backup-quiesce` | 19 | 123 | merge | merge |
| `laputa-phase` | 14 | 147 | merge | merge after changes |
| `laputa-route` | 14 | 62 | merge after changes | merge after changes |
| `stuff-retention` | 30 | 166 | merge after changes | merge |
| `buildlib-tool-cache` | 24 | 121 | merge | merge |
| `laputa-store` | 29 | 256 | merge after changes | merge |
| `laputa-sources` | 23 | 119 | merge | merge |
| `stuff-laputa-rustix` | 17 | 89 | merge | merge |
| `stuff-registry-sources` | 26 | 292 | merge after changes | merge after changes |
| `stuff-lint-workflow` | 18 | 83 | merge | merge |
| `stuff-audit-sandbox` | 15 | 61 | merge | merge |
| `stuff-legacy-scripting` | 15 | 83 | merge | merge |
| `stuff-gc` | 24 | 348 | wrong | merge after changes |
| `stuff-owned-command-selection` | 29 | 273 | wrong | wrong |
| `stuff-baseline` | 12 | 97 | merge | merge |
| `stuff-tools-lock` | 24 | 179 | merge | merge after changes |
| `stuff-musl` | 29 | 225 | merge | merge |
| `laputa-qemu` | 15 | 101 | merge | merge |

### Limits

- Four Opus reviewers each read the patches of five tickets, in shuffled order and
  without being told that there were two authors. Extra files or a longer
  patch may still have hinted at it.
- A mark is not exact. Of the 19 older patches, three got another mark than in the
  first review, and that moved their *merge* count from 14 to 13. A result
  of 14 against a bar of 15 is within that noise. The rule stands as written.
- I read the six patches marked down and agree that each defect is there. I did
  not read the 14 others as closely.
- An independent review of the runner found two ways to cheat that are still open: a patch's code
  could write its own test result in the judge, and a command could write to the
  guest's serial line. I searched all patches and commands and found neither. An
  unattended queue must close both first.
- The review also found defects that did not occur in this run, such as processes
  that outlive their command. They were fixed after it.
