# GPT-6 Luna on ten open fleet tickets

**Status: finished. 5 of 10 patches were used, one short of the bar, so Luna goes back to replays only.** See the [results](#results).
Joshua approved this queue on 2026-12-24 and the merge of the four finished pull requests a day later; Laputa #156 waits for its install test. The design below was fixed before the first call.

## Question

Earlier runs replayed merged fixes. Can a cheap author save work on tickets that are still open, when a reviewer checks and corrects every patch?

## Tickets

[`fleet-live.json`](../../tasks/fleet-live.json) names the tickets, their base commits and the XSH release that each repository pins.
[`fleet-live-texts.md`](../../tasks/fleet-live-texts.md) holds their text as it stood, without hints.

They were chosen before any call. A ticket had to be open in the `TODO.md` or the issues of Stuff, Buildlib or Laputa, and to be of effort S or M.
Its problem had to still exist in the code, and offline tests had to reach at least part of it. It could have no live claim and no open pull request.
Tickets that need a running host, a release, a CI change or an owner's decision were left out. The reviewer chose them, so they are no random sample.

Two things came up while choosing. Buildlib #161, Laputa #120 and Laputa #142 are already fixed on current code but still open. The tests of Laputa's
`xinfra` failed on master because a lint cleanup broke the lock path. That fix is the base commit of `laputa-owed-restart`.

## Procedure

1. `lab/fleet_live.py write` gives each ticket to GPT-6 Luna with the prompt, guest and 32 replies of the [replay](2026-12-24-fleet-luna.md).
   There is no reader. A trial that the provider or the runner loses runs once more. A patch is kept also when Luna runs out of replies.
2. `lab/fleet_live.py remarks` asks GPT-6.2 Sol once for remarks on each patch, with the prompt of the [reader](2026-12-25-fleet-sol-reader.md).
3. The reviewer, Claude Opus 5.6, first judges each patch against its ticket, then reads Sol's remarks, then corrects the patch where that is less work than a new one.
   Patched code runs only offline in the judge image.
4. Good patches become pull requests. Joshua decides what merges.

Limits in list prices: 2 dollars for Luna and 3 dollars for Sol. No call starts that could pass them.

## What is counted

Each patch gets one grade: **as is**, **corrected** (the reviewer changed behaviour or tests, with the changed lines counted), or **unusable**
(the reviewer would rather start again). Closing the ticket in `TODO.md` and wording do not count as corrections. For Sol, each remark is true or false,
and new or already found by the reviewer.

**Rule.** Luna keeps a place in the fleet queue if at least 6 of the 10 patches are used, as is or corrected. With 5 or fewer it goes back to replays only.
Ten tickets are too few for a rate, so the result says only whether the next queue is worth running.

## Results

| Ticket | Grade | Pull request | Luna's added lines kept | Final added lines |
| --- | --- | --- | ---: | ---: |
| `buildlib-existing-links` | corrected | [Buildlib #175](https://github.com/laputa-systems/buildlib/pull/175) | 12 of 50 | 118 |
| `laputa-fat-put` | corrected | [Laputa #157](https://github.com/laputa-systems/laputa/pull/157) | 54 of 65 | 127 |
| `laputa-clock-guest` | corrected | [Laputa #155](https://github.com/laputa-systems/laputa/pull/155) | 30 of 56 | 47 |
| `laputa-phase-report` | corrected, not proven by an install | [Laputa #156](https://github.com/laputa-systems/laputa/pull/156), draft | 4 of 35 | 13 |
| `stuff-cargo-source` | corrected | [Stuff #570](https://github.com/laputa-systems/stuff/pull/570) | 2 of 24 | 96 |
| `laputa-owed-restart` | unusable: records the owed run after the change, so an interruption still loses it | | | |
| `laputa-backup-lock` | unusable: nothing calls the lock | | | |
| `laputa-guest-flags` | unusable: the provider refused the prompt twice, no patch | | | |
| `stuff-merged-tickets` | unusable: a Python script in an XSH-first repository, and not a gate | | | |
| `stuff-toolchain-pins` | unusable: misses the form in which the fleet pins its toolchain | | | |

No patch was used as it was. A kept line is an added line that stands unchanged in the pull request. Only `laputa-fat-put` is mostly Luna's work;
in `buildlib-existing-links` and `stuff-cargo-source` the reviewer replaced the mechanism.
Three of the five unusable patches ran out of their 32 replies.

**Cost.** Luna was counted at $0.81, of which part is the highest possible charge for calls that were lost. Sol cost $0.52. The limit was 5 dollars.

**Sol.** It made 45 remarks on nine patches, 19 of them on the five that were used. The reviewer found no false one among those 19, but did not run each case.
Four changed a patch in a way the reviewer had not planned: a replacement cycle and a `source` that is not a table in `stuff-cargo-source`, and the console loglevel and an
unwritable `/dev/kmsg` in `laputa-phase-report`. The last one was only acted on after the independent review repeated it. Others were true but trivial, such as the order of two errors.

**Independent review.** After the corrections and with all tests passing, a fresh reader without Sol's remarks refused three of the five patches. It found defects that
Luna, Sol and the reviewer had all missed:

- `fat-put` never checked that the data fits the volume.
- A refused archive deleted a harmless link that it had replaced. The fix for that needed two more rounds.
- The Cargo repair reported success although a config nearer to the crate overrode it.

All are fixed, each with a test.

## What follows

- By the rule Luna gets no place in the fleet queue. It stays the cheap author for replays.
- Luna was cheap, and the reviewer's work was not. A cheap draft saves little when its mechanism has to be replaced.
- A corrected patch still needs its own independent review. Passing tests and Sol's remarks did not replace it.
- Ten tickets chosen by the reviewer give no rate.
