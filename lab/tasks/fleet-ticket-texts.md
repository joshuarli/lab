# Fleet ticket texts

What the author of the [fleet ticket run](../evidence/refresh/2026-12-24-fleet-tickets.md)
reads. Each says what goes wrong and what is wanted, and not how to fix it.

## stuff-clean

`repomod clean` removes build artifact directories such as `target`. When an entry inside one cannot be removed, for example a file in a directory without write permission, the reason is lost. The run fails later with "Directory not empty", which does not say what went wrong. When more than 65,536 entries cannot be removed, the command never ends.

Wanted: the first entry that cannot be removed ends the clean with that entry's own error, so standard error contains the system's message, such as "Permission denied", and the command exits 1. What could not be removed stays in place. An entry that has already gone is still not an error.

## buildlib-tool-install

Installing the tool `kache` fetches two archives, one for `kache` and one for `kache-engine`, and puts the two executables side by side in one directory. The archives will soon also hold a license, third-party notices and an SPDX file. The install drops them, so images built from it lose the notices. Both archives use the same names for those files, such as `LICENSE`.

Wanted: every other file of the `kache` archive is kept under `share/licenses/kache/` and every other file of the `kache-engine` archive under `share/licenses/kache-engine/`, in the same installed directory as the executables. File names, contents and modes stay as they are in the archive. The install's manifest lists these files like any other. When neither archive has other files, the installed directory holds only what it holds today, without a `share` directory.

## laputa-backup-quiesce

Before a backup, services are stopped through `xinit`. The step sends xinit's error output to the file `quiesce-xinit.err` in the scratch directory, reads it, and removes it. When xinit writes bytes that are not valid UTF-8, the step fails as it should, but the file stays behind.

Wanted: the file is gone after every outcome: success, a failed xinit, an xinit that cannot start, and error output that cannot be read as text. The failure is still returned as an error.

## laputa-phase

The installer reports each phase as one line on the serial console, and `phase_parse` reads it. The kernel prints on the same console. It once printed `clocksource: Marking clocksource tsc unstable` straight after a report, before that line's newline, and a complete installation was judged failed.

Wanted: a report that is followed by other text on its line parses to the same phase, result, time and detail as without that text. A report that is cut short, or that other text interrupts so that what remains is not a complete report with all its fields, still returns an error, also when the rest of the report follows the interruption. The whole report is one flat JSON object without nested objects. Its digests are plain text, and their form is not checked.

## laputa-route

The audio router chooses where sound is played and recorded from the text of `/proc/asound/pcm`. After `playback` or `capture` the kernel prints how many programs the device can serve at once, as in `playback 32`. Only devices where that number is exactly 1 are used, so a card that mixes several programs itself stays silent.

Wanted: a device can play when its line has a `playback` field and can record when it has a `capture` field, whatever the number. Which cards are preferred, and that the loopback device is never used, does not change.

## stuff-retention

The `mutation-lane` rule asks each repository for a pull request job that runs mutation tests on the changed lines. It accepts a job that installs its tool with `setup-uv` for Python or `cargo-mutants` for Rust. A repository tested with XSH installs its tool with the action `laputa-systems/buildlib/setup`, and the rule reports it as missing the job.

Wanted: in a repository that is not a Python one, a step that uses `laputa-systems/buildlib/setup` also counts as installing the tool. It counts only when the action is approved and pinned as the rule already requires of other actions. This also holds when the rule is asked for a particular `cargo-mutants` version. Everything else the rule asks of the job, such as a full checkout, still applies. When the job is missing and no `cargo-mutants` version is pinned, the message still starts with `missing supported pull_request mutants-diff job` and names the buildlib setup as a choice.

## buildlib-tool-cache

A tools lock file names one release archive for each tool and target. The reader accepts only the `.tar.xz` name of each archive. Older releases of `mold` have only a `.tar.gz` archive. The code that writes locks and the installer already support those, but reading such a lock fails.

Wanted: for `mold`, the reader also accepts the expected archive name with its final `.tar.xz` replaced by `.tar.gz`. The rest of the name must match exactly, including a version that itself contains `.tar.xz`. A wrong version, a wrong target or anything after the suffix is still `CacheError.Invalid`. Every other tool accepts only its `.tar.xz` name. `expected_asset` still returns the `.tar.xz` name.

## laputa-store

The trust store keeps the system's certificate bundle in numbered generations. There are two defects.

First, `trust_store_bootstrap_from_seeds` writes generation 1 in place. When the machine stops during that write, a partial bundle stays in `generations/1`, and every later update fails with "trust generation bundle digest mismatch". Wanted: a bootstrap that is cut short at any point does not block the next update, which completes and leaves the `staging` directory empty. Nothing else removes what an interrupted bootstrap leaves in `staging`. While generation 1 is prepared, its bundle is written under its final name, `ca-certificates.crt`, in one directory inside the store.

Second, a generation committed from staging keeps the private mode of its staging directory, 0700, so after an update only root can read the certificates. Wanted: every generation directory created from now on has mode 0755, and the bundle file in it 0644. This includes generation 1. Existing generations need no repair.

## laputa-sources

`tar_source_strip_components` decides how many leading path components to drop when a source archive is unpacked. It returns 1 when all entries share their first component. A release archive that holds a single file and no directory also matches, so its only file is lost.

Wanted: return 1 only when the shared first component is a directory. For an archive whose only entry is a file at the top level, return 0.

## stuff-laputa-rustix

A rule reports Rust crates that depend on `rustix` directly and not on the fork published as `laputa-rustix`. In a workspace, a member can write `rustix = { workspace = true }` and take the dependency from the workspace root. The rule reports such a member even when the root already uses `laputa-rustix`, and its automatic fix would write a manifest that Cargo rejects.

Wanted: a member's dependency with `workspace = true` is not reported, with or without other keys such as `features`. The root's own entry is checked as before.

## stuff-registry-sources

The `registry-sources` rule checks every lockfile below a repository's root. It also reports lockfiles in build output and caches that Git ignores, and no commit to the repository can fix those.

Wanted: when the root is a Git checkout, skip every directory that Git ignores. A lockfile that is itself ignored but sits in a directory that is not, such as an ignored `Cargo.lock` beside its manifest, is still checked. A root without Git, or a failing Git command, skips nothing. `check` may now start processes, so its declared effects become exactly `[fs, process, error]`.

## stuff-lint-workflow

This rule reports a repository that has no lint workflow, and always marks the finding as fixable. The fix adds a workflow that runs `make lint`, but does nothing when the Makefile has no `lint` target, so the finding then promises a fix that never comes.

Wanted: a missing lint workflow is fixable only when the repository's Makefile defines a `lint` target. Without a Makefile it is not fixable. The finding is reported either way, with the same file and message.

## stuff-audit-sandbox

`upgrade` runs `pnpm update --latest` in a sandbox, followed by one `!NAME` argument for each package whose version is held in the frontend version list. The release of pnpm itself is also held, in another file, but the command does not exclude it, so pnpm upgrades itself.

Wanted: the pnpm command also has `!pnpm`, placed before the other exclusions, as in `update --latest !pnpm !vite --registry=…`. It is there even when the frontend version list is empty. The commands that `tasks` returns do not change.

## stuff-legacy-scripting

`index_files` parses the output of `git ls-files -s -z` for the legacy scripting rule. A record without a tab, or with a file mode it does not know, is skipped silently, so a file could escape the rule unnoticed.

Wanted: `index_files` returns `Result[Tracked, Error]`. A record that is not empty and has no path, or a mode other than `100644`, `100755`, `120000` and `160000`, is an error. Empty records, such as the one after the final separator, are still skipped. Symbolic links (`120000`) and submodules (`160000`) are still left out. An empty listing is valid and has no paths. The working tree check reports an invalid listing the way it reports any checkout it cannot inspect.

## stuff-gc

`repomod gc` finds checkouts in the workspace that the catalog no longer lists. Checkouts live at `ROOT/NAME` or `ROOT/OWNER/NAME`. There are three defects.

First, a directory that cannot be read fails the whole command, and the message does not say which directory. Wanted: when the search cannot read a directory it has to look into, that directory gives one row whose `repository` is its path below the root, whose `action` is `skipped` and whose `message` is `cannot read directory: ` followed by the system's message, for example `cannot read directory: Permission denied (os error 13)`. The rest of the workspace is still processed, and the unreadable directory gets no second row.

Second, the search goes through every level of a directory that is not a checkout and reports one row for each file. Wanted: it looks no deeper than `ROOT/OWNER/NAME`. Whatever is at that level and is not protected is one row, named `OWNER/NAME`, and is judged by the existing rules without being searched, so a directory with files in it that is not a checkout is skipped with the existing message.

Third, only entries the catalog marks as managed are protected. A checkout of an entry marked `IGNORE`, or of one whose tags are still empty, is offered for removal. Wanted: the checkout of every entry in the catalog is protected and gives no row.

## stuff-owned-command-selection

This rule finds workflow jobs that use a tool from the runner where an owned build of the tool exists. Its fix adds a step that puts the owned build on the path. For `node`, the owned build is linked to musl. When the same job installs JavaScript packages, those bring native addons built for the runner's own C library, which the owned Node cannot load, and the job breaks.

Wanted: in a job where any step's `run` script installs packages with `npm`, `pnpm`, `yarn` or `bun`, a `node` finding is not fixable, and no change is planned for it. It does not matter whether the install comes before or after the use of node. The subcommands `install`, `i`, `ci` and `add` install packages, options may come before them, and the command may follow another one on its line, as in `cd web && npm ci`. Running a script, as in `pnpm --dir web run build`, does not install anything. The finding's message contains `installs JavaScript packages`. Findings for other tools in the job stay as they are.

## stuff-baseline

`from_status` turns the output of the status command into an upgrade baseline. Without a network, that command writes `null` for the `workflows` and `open_prs` lists and sets `ci_error`. The conversion then fails.

Wanted: `null` in either list is read as an empty list. The entry keeps the classification it gets from `ci_error`, which is `unavailable`, and its `workflows` and `conflicts` are empty. Any other value that is not a list, such as the number 1, is still an error.

## stuff-tools-lock

When a tools lock has a wrong `schema` or tag, the finding's message shows the value found. The messages are compared with those of an older Python tool, so a value is written as Python's `repr` would write it. Text, numbers, booleans and null already are. Lists and objects are written as JSON.

Wanted: a list or an object is also written as Python would, with every value inside it following the same rule. The schema `[true, null, "x"]` gives `tools.lock.json schema must be 1, found [True, None, 'x']`. An object is written like `{'key': 1, 'other': None}`.

## stuff-musl

`musl-toolchain.toml` must hold its dates as quoted text. The TOML decoder turns a bare date such as `released = 2026-03-20` into the same text as the quoted form, so a wrong file is accepted.

Wanted: before it does any work, `run_build` fails when a value in the file is a bare TOML date, time or date-time, with a message that contains `must not contain date or time values`. Dates in quoted text of any kind, including multi-line strings, and in comments are still accepted, also when a comment follows a value on the same line.

## laputa-qemu

`qemu_command_argv` attaches a root disk and, unless the profile is a development one, a state disk. The guest expects the root disk first. On `aarch64` the guest numbers these disks in the reverse of the order in which QEMU attaches them, so there it finds the state disk where it expects the root disk.

Wanted: when the target architecture is `aarch64` and both disks are attached, the state disk's device comes before the root disk's device in the arguments. On other architectures the root disk stays first. The arguments of each disk do not change, and each drive stays next to its device. A development profile still has only the root disk.
