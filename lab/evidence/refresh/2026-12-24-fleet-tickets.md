# Can Ember fix real fleet defects?

Design, written on 2026-12-24 before any model call on these tickets. Results
go below it. The texts, the runner and the last
changes to the design were committed before the first call.

## Question

Ember solves 45 to 47 of 48 small standalone tasks within three programs, so those
tasks can no longer show progress. Can it repair modules the fleet ships? And
do the [lessons](2026-12-23-ember-fresh.md#results) dropped by a one-trial
margin, partly because of a compiler defect that is now fixed, help there?

| Part | Content |
| --- | --- |
| Hypothesis | With the current tools, Ember produces an accepted patch for at least 15 of 20 tickets within three attempts. The lessons raise that number. |
| Disproof | Fewer than 8 of 20 tickets accepted, or no more tickets accepted with the lessons |
| Inputs | Below, by revision and digest |
| Must hold | Every test that passed before still passes. The author has no tools. Generated code runs only in the offline container. Held-out tasks stay sealed |
| Budget | 80 trials, at most 240 author calls, on Joshua's included subscription. No paid route |

This is a replay. The 20 defects are already fixed, so an accepted patch
measures the author and ships nothing. The author writes text and the judge
runs it, so this does not test an agent that explores a repository.

## Tickets

Open fleet tickets cannot supply this run: few of them are XSH work that a
test can judge. These are merged fixes instead, chosen by rule:

1. All non-merge commits since 2026-11-20 on the default branches of Stuff,
   Buildlib, Laputa and usr whose type is `fix`, `feat` or `perf`, that change
   one existing XSH module and at least one XSH test, and nothing else but
   Markdown: 97.
2. Drop modules over 32 KiB (19), modules the lab has used before (8), all but
   the newest fix of a module (13), `perf` changes (5) and changes of more than
   80 lines (5). That leaves 47.
3. Run the fix's own tests on the fix, and again with only the module put back.
   Keep a commit when at least one named test goes from failing to passing and
   at least one passes both times.

Exactly 20 qualify, so none was picked by hand. No usr commit does,
because its tests are scripts with their own runner. The others that failed the
rule need a VM, a host tool or an older toolchain, or their tests do not check
without the new interface.

[`fleet-tickets.json`](../../tasks/fleet-tickets.json) freezes each base
commit, module, test file and test name.

| Ticket | Module | Fix | Lines in module | Lines changed | Tests that must start / keep passing |
| --- | --- | --- | ---: | ---: | --- |
| `stuff-clean` | `xsh/repomod/clean.xsh` | `c3cae26b4` | 238 | 4 | 1 / 10 |
| `buildlib-tool-install` | `src/buildlib/xsh/tool_install.xsh` | `c4fdab273` | 616 | 9 | 1 / 72 |
| `laputa-backup-quiesce` | `system/backup_quiesce.xsh` | `5a01ef044` | 484 | 2 | 1 / 12 |
| `laputa-phase` | `installer/phase.xsh` | `78b7ffb2f` | 137 | 8 | 1 / 6 |
| `laputa-route` | `packages/laputa-audio/route.xsh` | `14e30baa2` | 96 | 9 | 1 / 3 |
| `stuff-retention` | `xsh/repomod/retention.xsh` | `c48c4f561` | 753 | 7 | 1 / 14 |
| `buildlib-tool-cache` | `src/buildlib/xsh/tool_cache.xsh` | `8e398ed27` | 470 | 5 | 3 / 36 |
| `laputa-store` | `trust/store.xsh` | `80a731720` | 596 | 32 | 2 / 8 |
| `laputa-sources` | `pm/sources.xsh` | `113d6e071` | 873 | 11 | 1 / 19 |
| `stuff-laputa-rustix` | `xsh/repomod/laputa_rustix.xsh` | `37b7af1da` | 433 | 2 | 1 / 14 |
| `stuff-registry-sources` | `xsh/repomod/registry_sources.xsh` | `44cb91fa7` | 94 | 14 | 1 / 15 |
| `stuff-lint-workflow` | `xsh/repomod/lint_workflow.xsh` | `f4ab2f853` | 246 | 12 | 1 / 6 |
| `stuff-audit-sandbox` | `xsh/repomod/audit_sandbox.xsh` | `0878e68f0` | 737 | 6 | 1 / 14 |
| `stuff-legacy-scripting` | `xsh/repomod/legacy_scripting.xsh` | `d3ce2ba25` | 219 | 13 | 1 / 6 |
| `stuff-gc` | `xsh/repomod/gc.xsh` | `6e213a52a` | 142 | 35 | 3 / 13 |
| `stuff-owned-command-selection` | `xsh/repomod/owned_command_selection.xsh` | `813e482a8` | 823 | 25 | 1 / 10 |
| `stuff-baseline` | `xsh/upgrades/baseline.xsh` | `f2c4cc464` | 178 | 9 | 1 / 6 |
| `stuff-tools-lock` | `xsh/repomod/tools_lock.xsh` | `5aafa3149` | 184 | 10 | 1 / 8 |
| `stuff-musl` | `xsh/repomod/musl.xsh` | `59db25e7c` | 429 | 73 | 1 / 19 |
| `laputa-qemu` | `system/qemu.xsh` | `a31e67a10` | 678 | 9 | 1 / 25 |

[The ticket texts](../../tasks/fleet-ticket-texts.md) say what goes wrong, what
is wanted, and every name or message the tests compare exactly. They do not
describe the fix. Two readers who had not seen the fixes compared each text with
its tests and its module. They found two tickets that a correct patch could have
failed, `laputa-store` and `laputa-phase`, and unclear wording in others. All of
it was corrected before the first call. For `laputa-store` that meant stating a
file layout that its test requires, which comes close to describing the fix.

## Arms

The author is `muse-ember-1.1` through the pinned Muse CLI at medium thinking,
without tools. Each arm takes every ticket twice, and the arms alternate.

- **B:** XSH release `4d1ff90c1285`, its own guide, and exact repair before a
  rejection is shown.
- **C:** as B, with [the lessons](../../tasks/fleet-lessons.patch) applied to
  that guide. The text is unchanged from the `pre4` run.

| Input | SHA-256 |
| --- | --- |
| `xsh`, Linux arm64 | `6d0e6732ec641855360085dfa9b2b147d9236d214b8c8038ada73cf51f307cf7` |
| `xsht`, Linux arm64 | `f0657d495f1c4c8ca7cde3d062fdfd72a85a4e46e8fe8d87eece0358744c17f4` |
| Guide, arm B | `3b79482a0b67b7e9f7f791d41b4e38d22cd0a527d83772da40b45382cb2dd816` |
| Guide, arm C | `e08049a90c00ca859570c45a3886ef7bc92ad2e91e7d5a4afcd77c05d81013f5` |
| Judge image | `fed05abfa97c947798fd88621278a2ecd9c7334a840ac638a2c7719b461bb0c6` |
| Ticket texts | `9da859fd6656f21f59a1cb7b0f5a108842e8b9a1cd1579856921b6bbb239f46b` |

The author sees the ticket, the module at its base commit, the exported
signatures of the modules it imports, and the guide. It answers with exact
replacements in that one module. After a failed attempt it sees checker errors,
or the names and messages of tests that used to pass. It is never told that a
hidden test failed: that ends the trial.

## Judge

An offline container without network or capabilities holds the base commit and
the fix's test files, applies the answer, and runs the listed tests. A patch is
**accepted** when every listed test passes. An answer that does not apply counts
as an attempt.

Tests can accept a poor patch. So a reviewer from another model family, who is
not told who wrote it, reads each accepted patch beside the fix that shipped and
marks it *merge*, *merge after changes* or *wrong*.

[The runner](../../fleet_tickets.py) judges the shipped fix and the original
module of all 20 tickets as registered: every fix is accepted and every original
fails only its hidden tests. A call may take 15 minutes.

## Measures

- **Primary:** tickets accepted within three attempts, and accepted tickets per
  elapsed hour over the whole queue, failures included.
- **Also:** accepted at the first attempt, share marked *merge*, tokens per
  accepted ticket, review time per accepted ticket, and the cause of every
  failure: checker, broken test, hidden test or answer that does not apply.

## Decision rule

Read the author from arm B, first sample:

| Tickets accepted, of 20 | Then |
| --- | --- |
| 15 or more, and at least three quarters of them marked *merge* | Qualify an unattended queue of live tickets, with an agent inside the guest |
| 8 to 14, or 15 or more with fewer marked *merge* | Record the largest cause of failure as an XSH or ticket-form defect, then test an agent inside the guest |
| Fewer than 8 | Stop using a tool-less author for maintenance, and test an agent inside the guest |

In every case the next experiment is an agent that works inside a repository. No
result leads to another round of tuning the author without tools.

Read the lessons from all 40 pairs:

| C against B, tickets accepted | Then |
| --- | --- |
| The 95% interval of the difference, by bootstrap over tickets, is above zero | Propose the text for XSH's guide |
| At least 4 more, but the interval includes zero | Inconclusive. Do not ship it |
| Otherwise | Drop it for good |

Twenty tickets show only a large effect of the lessons.

A trial lost to the provider or the runner runs once more. If it is lost again,
it leaves both arms and is listed. A ticket found unfair later is reported both
ways.

## Known limits

- The fixes are public, so Ember may have seen some. Results are also given by
  merge date, and a patch that repeats the shipped fix is noted.
- The rule prefers small fixes in tested modules: 12 are from Stuff, 6 from
  Laputa and 2 from Buildlib. Harder work is not measured.
- One module at a time says nothing about finding the right module.

## Repeat the ticket check

For each entry, export `fix` from its repository into an offline container with
the toolchain above, and commit it to a new Git repository. When `config` is
true, the commit predates its test registration, so write `xsht-config.ini` with
`module_path = xsh` and `test_roots` naming the test files. From `cwd`, run
`xsht test` with the test files, or their base names when `cwd` is not `.`. Then
restore `module` from `base` and run it again.
