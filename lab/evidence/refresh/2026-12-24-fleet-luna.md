# Can a cheap, weaker model repair the fleet with the same tools?

Design, written on 2026-12-24 before any call on the tickets that count. Results go below it.

## Question

Ember solved 20 of 20 fleet tickets alone in the guest, and a reviewer would merge 14 of the patches
([first run](2026-12-24-fleet-agent.md#results)). GPT-6 Luna is OpenAI's cheapest current model, and Joshua expects it to be much weaker. If
it does nearly as well, the guest, the guide and the checker carry much of the work, and fleet repairs cost cents. If it does not,
its failures show where XSH and the tools still need a strong author.

| Part | Content |
| --- | --- |
| Hypothesis | Luna delivers at least 10 patches of 20 that pass the hidden tests and that a reviewer marks *merge* |
| Disproof | Fewer than 10 such patches |
| Author and reader | `gpt-6-luna`, medium effort, through OpenAI's Responses API. The requests offer no tools, so it can only return text. Joshua allowed API credits for this on 2026-12-24 |
| Inputs | The 20 tickets, texts, guide, toolchain and judge image of the [second-reader run](2026-12-24-fleet-reader.md), unchanged |
| Must hold | Commands of the model run only in the disposable guest: no network, disk or host directory, and an ordinary user. Patches are judged only in the offline container. Held-out tasks stay sealed |
| Budget | 20 trials, at most 32 replies and 2 readings each, 700 calls and 5 US dollars in all. The runner enforces the calls; a repeat after a busy answer of the API is not counted. The dollars are checked by hand. One guest at a time |

This is a replay, so an accepted patch ships nothing.

## What differs from Ember's run

- **The model**, for both author and reader.
- **The exchange is kept.** Each request of the author holds the earlier messages unchanged, with the model's own encrypted reasoning, and
  the provider reads them from its cache. Ember's registered run sends the whole exchange as new text.
- **The judge** is the stricter one from the start, which keeps patched code out of the test runner's memory.

So a difference between the two runs is not the model alone. The rules, the reader's instructions and the number of
replies are the same words and numbers. They were written for Ember and are not tuned for Luna.

Ember's run is paused at 6 of these 20 tickets. Nothing that Luna shows changes a ticket, a text or a rule of that run.

## Pilot on five known tickets

These are the five tickets of the first set on which [Ember's kept exchange](2026-12-24-fleet-session.md) was measured, one trial each. The pilot checked the route. It does not count
towards the result or the budget. What changed after it is how the runner reads answers (below), and no word that Luna reads.

| Measure, same 5 tickets | Ember | Luna |
| --- | ---: | ---: |
| Accepted | 4 | 5 |
| Replies, median | 24 | 24 |
| Input tokens | 4.5 million | 2.7 million |
| Input read from the cache | 92% | 91% |
| Seconds per ticket, median | 152 | 135 |
| Cost of all five | subscription | $0.086 |

Five of Luna's 115 replies ran nothing. In one answer Luna can send several messages, and it sometimes repeats its command in each. The runner
joined them and refused the result. Now an answer ends with the first message that holds a command, because the model
wrote the rest without seeing the result. On the five saved answers this leaves exactly one command each. An answer that refuses, or
that is empty, counts as a reply that ran nothing.

Two repeats of the pilot tested that change and found two more faults of the route. In the kept exchange the shortened answer must be marked
as the final one. Marked as an interim message, it taught Luna to send more of them, up to 601 items in one
answer, until the API stopped it. And the API sometimes answers `400 invalid_response` to a request
that it accepts when it is sent again (6 of 6 times), so the runner now repeats it. One trial was lost to `400 invalid_prompt`, which can mean a
policy block. OpenAI advises against repeating that, so it stays a lost trial. In the last repeat all five patches were accepted again, for
$0.10 with the lost trials.

Nobody has reviewed these patches, so this says nothing yet about how many are fit to merge.

## Judge, review and measures

As in the [second-reader run](2026-12-24-fleet-reader.md#judge-and-review): hidden tests offline, then four blind reviewers from another model
family who mark each accepted patch *merge*, *merge after changes* or *wrong*, and who see the patch from before the reading too where it
differs.

- **Primary:** tickets whose final patch is accepted and marked *merge*.
- **Also:** tickets accepted, the marks before and after the reading, dollars and minutes per ticket with failures included, replies that ran nothing, and
  the cause of every failure.

## Decision rule

| Accepted and marked *merge*, of 20 | Then |
| --- | --- |
| 15 or more | Propose Luna as the author of a first queue of live fleet tickets. Every patch is reviewed, and Joshua decides merges |
| 10 to 14 | Keep Luna as the cheap author and test one change next: a stronger reader for its patches |
| Fewer than 10 | Do not use Luna for repairs. Sort its failures into language, scope and exploration, and use the language ones as evidence for XSH |

A trial lost to the provider or the runner runs once more. If it is lost again, the run stops until the cause is
found.
