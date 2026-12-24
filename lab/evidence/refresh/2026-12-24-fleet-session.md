# What does a fleet repair cost in context?

Measured on 2026-12-24. The first [run in the guest](2026-12-24-fleet-agent.md) sent the whole exchange
again with every reply, 687,000 input tokens for each ticket. Can the provider reuse what it has already read?

**Yes. When the CLI keeps the session, 92% of the input is read from the cache, and a run uses
about a third of the subscription allowance.** The runner has a `--session` option for it. It is
not the default yet, and the [second-reader run](2026-12-24-fleet-reader.md) does not use it.

## The old way reuses nothing

A new `muse exec` call for every reply repeats the earlier text exactly, but
the provider reported cached tokens in none of the 430 calls of the first run. With `--session-id`, the
runner sends only the new result, and the CLI adds it to the exchange it keeps. Sessions live in the run's
own output directory, not among the user's.

## Five known tickets

One trial each, with a second reader, on tickets of the first set.

| Measure | Whole exchange sent again | Session kept |
| --- | ---: | ---: |
| Input tokens read from the cache | 0% | 92% |
| Input tokens for 1% of the weekly allowance | about 0.7 million | about 2.3 million |
| Accepted, of the same 5 | 5 | 4 |

The left column is the first run, which had no reader and so needed fewer replies. The allowance is shown in whole percent, and
the five trials moved it from 90% to 92%, so the saving lies between a half and three quarters. `stuff-musl` is the one that was not accepted: its patch
passed the hidden tests before the reading, and the author used up its 32 replies on the findings. It needed
29 of 30 in the first run. Trials did not become faster. Most of the time goes to writing, not to reading.

A first attempt failed for a reason of its own: in a kept session Ember sometimes closes a command like a tool call, with
`</…parameter>` instead of `</command>`. Seven of 32 replies ran nothing. The runner now accepts that form.

## What this decides

- Use `--session` for the next run that is registered with it. Five tickets do not show that quality is the same.
- Shortening old output is not worth a test now. It would lose information, and would change the text that the cache relies on.
- One run of 20 tickets in the old way takes about a third of a week's allowance.
