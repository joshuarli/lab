# Mistake corpus

450 XSH programs that agents submitted and that did not work, each beside a
program that did. They come from Code Mode trials on exposed tasks: 122 by
`muse-ember-1.1` and 112 by `Muse-Glimmer-1.5-30B-oQ4e` on `pre`, `pre2` and
`pre3`, and on `pre4` 175 by `neutrino-2`, 38 by `gpt-6-luna` and 3 by
`gpt-6.2-sol`. No sealed task is here.

**Count Neutrino separately.** Neutrino-2, by Fermion Research, wrote [no correct
first program at low effort](../evidence/refresh/2026-12-24-neutrino.md#writing-xsh).
Its mistakes show what an author who does not know XSH meets. They do not say
what to fix first for Ember.

**Never train on the Neutrino programs.** The Fermion Community License 1.1
gives its users the text the model writes, but forbids using it to train,
distil or improve a language model that is not derived from Neutrino. Using it
to test XSH's checker is not that.

**Count Luna and Sol separately too.** They are from the
[second author comparison](../evidence/refresh/2026-12-25-second-model.md), where
every program got the exact repairs before the check. A program that worked after
the repair is not here, so the corpus understates slips such as `not x`: it was in
48 of Luna's 72 first programs. Do not train on these programs either.

| File | Content |
| --- | --- |
| `cases.json` | Name, task, author and verdict: `rejected` by the checker, `failed` at run time or `wrong` output. Neutrino, Luna and Sol cases also have the effort, which of the three attempts it was, and whose program was accepted |
| `programs/NAME.submitted.txt` | What the author wrote, before any repair |
| `programs/NAME.accepted.txt` | What passed the judge: a later program of the same trial, or for `wrong` cases one from another trial of the task. For Neutrino, 45 come from the same trial, 41 from another Neutrino trial and 89 from Ember. For Luna, 28 come from the same trial and 10 from another Luna trial; Sol's 3 come from the same trial |
| `modules/TASK.txt` | The generated `svc.xsh` the task's programs import |
| `release-57ee69f9.jsonl` | What that release says about the 234 Ember and Glimmer programs |
| `release-f0c70648.jsonl` | What that release says about the 409 without Luna and Sol |
| `release-ba7e3f2c.jsonl` | What that release says about all 450 |

## Replay a toolchain

```sh
xsh lab/mistakes/replay.xsh XSHT OUT.jsonl --against lab/mistakes/release-ba7e3f2c.jsonl
```

The replay only runs the checker, in seconds. It needs a toolchain that
accepts every accepted program, so `f0c70648` or later. It fails when a
toolchain rejects an accepted program, or when a checker or repair run ends in
a way it does not know. For each submitted program it records the errors and
warnings (both make `xsht check` fail), whether each one carries a help or a
note, and whether the exact repairs are enough: those named in `replay.xsh`
that the toolchain also lists. `--against` prints what changed. An error marked
`(bare)` states a problem without explaining it.

| Toolchain | Ember repaired | Ember bare first error | Glimmer repaired | Glimmer bare first error |
| --- | ---: | ---: | ---: | ---: |
| Release `57ee69f9` | 13 | 44 | 10 | 48 |
| [XSH #1264](https://github.com/laputa-systems/xsh/pull/1264) | 14 | 44 | 14 | 48 |
| [XSH #1302](https://github.com/laputa-systems/xsh/pull/1302) | 13 | 24 | 10 | 46 |
| [XSH #1316](https://github.com/laputa-systems/xsh/pull/1316) | 13 | 35 | 10 | 44 |
| [XSH #1329](https://github.com/laputa-systems/xsh/pull/1329) | 14 | 41 | 11 | 41 |
| [XSH #1331](https://github.com/laputa-systems/xsh/pull/1331), on #1329 | 17 | 39 | 12 | 39 |
| [XSH #1332](https://github.com/laputa-systems/xsh/pull/1332), on #1331 | 17 | 24 | 12 | 13 |
| [XSH #1336](https://github.com/laputa-systems/xsh/pull/1336), all of the above | 18 | 5 | 18 | 7 |
| [XSH #1360](https://github.com/laputa-systems/xsh/pull/1360), on #1336 | 18 | 5 | 19 | 7 |
| [XSH #1367](https://github.com/laputa-systems/xsh/pull/1367), on #1358 | 18 | 5 | 19 | 7 |
| [XSH #1379](https://github.com/laputa-systems/xsh/pull/1379), on #1345 and #1358 | 17 | 5 | 18 | 7 |

Release `f0c70648`, which has most of these changes, gives the same Ember and
Glimmer counts as #1336: 18 and 18 repaired, 5 and 7 bare. For Neutrino it
repairs none of 175, accepts 8 that ran and failed or were wrong, and leaves
82 first errors bare. The commonest are assigning to a `let` (19, where the
message itself names `var`), a missing name (10), a duplicate name (8), and
field access and type mismatch (6 each).

Release `ba7e3f2c` accepts every accepted program. It repairs 17 Ember and 20
Glimmer programs, and leaves 7 and 8 first errors bare; the new bare ones are
`check.bool-statement`, which lost its help. It accepts 26 Ember, 19 Glimmer and
11 Neutrino programs as submitted, 9 more than `f0c70648`. Nobody has judged
those 9. For Luna it accepts 2, repairs 8 and leaves 4 first errors bare. All 10
that pass the checker are programs that ran and were wrong. For Sol it repairs
none of 3 and leaves 2 bare.

#1379 repairs one program fewer on each side because it accepts them as
written: `ember-pre3-path-dedupe-1` and `glimmer-pre2-hosts-merge-2`. The judge
has not run them.

## Limits

An accepted program is not a correct one. When a change makes the checker
accept more of these programs, judge the newly accepted ones with Code Mode's
offline container judge, never on this host. The `wrong` cases must not
become easier to write: a new spelling that turns a rejection into wrong
output is a loss.

An explained error is not proof that an author can use the explanation. Only a
live comparison shows that. Later mistakes in a program can hide behind a
parse error.

Failed and wrong programs of `pre-rename-batch` and `pre-symlink-audit` are
left out, because those trials ran on a disk that ignores case.
