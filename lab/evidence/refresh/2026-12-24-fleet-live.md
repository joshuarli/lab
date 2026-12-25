# GPT-6 Luna on ten open fleet tickets

**Status: design, fixed before the first call.** Joshua approved this queue on 2026-12-24.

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
