# Mistake corpus

234 XSH programs that agents submitted and that did not work, each beside a
program that did. They come from Code Mode trials on the exposed `pre`,
`pre2` and `pre3` tasks: 122 by `muse-ember-1.1` and 112 by
`Muse-Glimmer-1.5-30B-oQ4e`. No sealed task is here.

| File | Content |
| --- | --- |
| `cases.json` | Name, task, author and verdict: `rejected` by the checker, `failed` at run time or `wrong` output |
| `programs/NAME.submitted.txt` | What the author wrote, before any repair |
| `programs/NAME.accepted.txt` | What passed the judge: a later program of the same trial, or for `wrong` cases one from another trial of the task |
| `modules/TASK.txt` | The generated `svc.xsh` the task's programs import |
| `release-57ee69f9.jsonl` | What that release says about every submitted program |

## Replay a toolchain

```sh
xsh lab/mistakes/replay.xsh XSHT OUT.jsonl --against lab/mistakes/release-57ee69f9.jsonl
```

The replay only runs the checker, in about four seconds. It fails when a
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
