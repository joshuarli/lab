# Fleet ticket texts, second set

What the author of the [run with a second reader](../evidence/refresh/2026-12-24-fleet-reader.md)
reads. Each says what goes wrong and what is wanted, and not how to fix it.

## buildlib-job-pool

`run_tasks` in the `c_build` module runs up to `jobs_count` tasks at once. The compilers it starts use threads of their own, and nothing limits both together. GNU Make's jobserver solves this with a FIFO that holds one byte, a token, for each job that may run. Today a program around `run_tasks` has to give a finished task's token back to the FIFO, where a compiler that already waits for a token takes it first, and the next task of the longest chain starts minutes late.

Wanted: `run_tasks` takes an optional third parameter `pool: Path? = null`, the path of such a FIFO. The caller fills it and keeps it open for reading and writing.

- Each running task holds one token of the pool. The number of running tasks never exceeds the number of tokens that `run_tasks` holds, and never `jobs_count`.
- When a task ends and another one can start, the finished task's token goes to that task directly. A tool that waits on the FIFO must not get it in between, also not when `jobs_count` is 1. Tokens that no task can use at the moment are in the pool, for the tools.
- `run_tasks` may have to wait for a token while tools wait too. It must wait in line like them and not poll.
- When `run_tasks` returns, every token it took is back in the pool, and it left nothing behind that still waits for one. This also holds after a task fails or its program cannot start, and for a token that arrives just as the build ends. Only tokens that the tools of a cancelled task had taken may be lost.

A failed task still ends the run with `make task 'NAME' failed`, and tasks that have not started then do not start. Without `pool` nothing changes.

## laputa-wifi

On the workstation, the Wi-Fi module `wifi.xsh` asks wpa_supplicant to scan and then lists the networks it heard. An access point's answer to a scan can get lost. The list then comes back empty, or joining a network fails with "is not in range" although it is there. Also, while the machine is connected, wpa_supplicant can stop refreshing the age of the connected network, and the list then leaves that network out as not heard lately.

Wanted: when a scan for the list finds nothing, look once more. When a scan for joining does not find the wanted network, look once more. In all other cases one scan is enough. The network that wlan0 is connected to counts as heard whatever its age. For this, `parse_network(answer, current)` takes a second parameter, the `id` of the connected network as wpa_supplicant's answer to BSS gives it. It defaults to "", which means that there is none. A hidden name is still never listed.

## buildlib-json-positions

Lock files that are not valid JSON are reported with the message and position that Python's `json` module would give, as in `invalid JSON: Expecting ',' delimiter: line 1 column 3 (char 2)`. Two cases differ from Python when a number is not finished, such as `0.`, `-01`, or `1e-`.

First, when that number is the whole document apart from whitespace, Python reads the valid start of the number and reports the rest as `Extra data`. We report `Expecting ',' delimiter`. For example `  -01` must give `Extra data: line 1 column 5 (char 4)` and `-2.75E+` must give `Extra data: line 1 column 6 (char 5)`. Inside an array or object, `Expecting ',' delimiter` is right.

Second, when a line break follows the unfinished exponent, as in `[1e` and then `]` on the next line, the position must be that of the `e`: `line 1 column 3 (char 2)`. This holds for `\n` and `\r\n`.

Wanted: both cases report what Python reports. Other messages do not change.

## buildlib-quoted

`quoted` in the `targets` module renders a string for error messages the way Python's `repr` does. It escapes the backslash, newline, carriage return, tab and the quote. Other control characters go into the message as they are, so a name with an escape character can change the terminal that shows it.

Wanted: every character up to U+00FF that Python's `repr` escapes is escaped the same way: the control characters U+0000 to U+001F and U+007F to U+009F, the no-break space U+00A0 and the soft hyphen U+00AD, each as `\x` and two lowercase hex digits. The existing escapes such as `\n` and the choice of quote stay. Other characters, such as `é`, `¡` or an emoji, stay as they are.

## buildlib-floats

The `python_json` module writes JSON with the same bytes as Python's `json.dumps`. Some small floating-point numbers come out differently. Python writes 0.00001 as `1e-05`, and we write `0.00001`. In the same way `-1.2345678901234567e-5` must become `-1.2345678901234568e-05` and `-0.000012` must become `-1.2e-05`.

Wanted: every floating-point number is written as Python writes it. Python uses the exponent form when the absolute value of a number other than zero is below 0.0001, so `0.0001` itself stays `0.0001`. Numbers that already come out right do not change.

## buildlib-vm-budget

Some hosts have the cgroup tree `/sys/fs/cgroup/experimental`. On such a host experimental workloads must run inside that tree, where limits apply. `start` in the `vm` module starts a QEMU guest from anywhere, so a guest can escape the limits.

Wanted: when `experimental` exists under the cgroup root, `start` refuses with the error `HostUnsupported` unless the calling process is inside the tree. Nothing is started then. The message names the experimental tree and tells the user to start through `smolrunners-launcher`. When the tree exists and the file that says where the process is does not, `start` also refuses with `HostUnsupported`, and the message says that it `cannot be read`. A host without the tree works as before.

For tests, `start` takes two more optional parameters of type `Path`: `cgroup_root`, by default `/sys/fs/cgroup`, and `self_cgroup`, by default `/proc/self/cgroup`. A new exported pure function `inside_experimental(listing: Str) -> Bool` gets the text of such a `/proc/PID/cgroup` file. Only the line of the unified hierarchy, `0::PATH`, counts. The process is inside when PATH is `/experimental` or lies below it. `/experimental-other/job` is not inside.

## laputa-image-key

`system/container_build.xsh` caches the QEMU disk images it builds under a key, `container_system_key`. The image build runs three tools of the checkout, all in `packages/laputa-fs/files`: `mkfs.ext4.xsh`, `mkfs.vfat.xsh` and `fat-put.xsh`. The key leaves out the first, so after a fix to the ext4 formatter the build still serves images made by the old one.

Wanted: the key changes when any of the three tools changes, and the list of tools exists in one place. That list is a new exported pure function `container_image_tools(root: Path)`. It returns a list with one record `{name: Str, path: Path}` for each tool, with the names `mkfs.ext4`, `mkfs.vfat` and `fat-put` and the tool's path in the checkout at `root`. `container_system_key` becomes exported and takes the checkout as a fourth parameter, `repo_root: Path`. The build itself still uses the checkout at `/src/laputa`.

## stuff-substitutes

`substitute` in `xsh/repomod/tools.xsh` finds the owned producers that replace a given tool. For each producer it returns only the first rule that matches. A caller that cares about one kind of rule, such as npm manifests, misses a producer whose earlier rule of another kind matched first.

Wanted: `substitute` takes an optional third parameter `kinds: List[Str]? = null`. When it is given, only rules of those kinds are looked at, and the first of them that matches, in today's order of the rules, is returned for each producer. The kinds are written as in the `kind` field of a match: `package:apk`, `action`, `url`, `manifest:npm`, `label`. `package:*` stands for all package managers. Without the parameter nothing changes.

## stuff-discover

`xsh/repomod/discover.xsh` finds an owner's repositories on GitHub and updates the catalog file. It has two defects.

First, it counts pages itself and stops at the first page with fewer than 100 entries. GitHub may send a short page and still have more. Wanted: it goes on as long as GitHub's `Link` header names a next page.

Second, `update` refuses to remove an archived repository from a catalog older than version 4, which has no `archived` section. Wanted: in such a catalog the repository's entry is deleted, together with its section `[overrides."OWNER/NAME"]` if there is one. The given name may differ in upper and lower case. The `removed` list of the report holds the name as the catalog wrote it. An owner whose last repository is deleted loses the `[repos."OWNER"]` section. When no repository at all would remain, `update` returns an error and leaves the file as it was. Comments and other sections stay. New repositories can be added in the same call. Catalogs of version 4 work as before.

## stuff-loc

`snapshot` in `xsh/repomod/loc.xsh` counts the lines of each repository in the catalog and writes the results to files. Three things are wrong.

First, when the path of a checkout contains a symlink, `checkout.location` refuses it, but the snapshot records the repository as unavailable and goes on. Wanted: when the location of any requested repository is refused, `snapshot` returns that error before it writes or deletes anything.

Second, when `git` itself cannot be run or takes too long, the whole snapshot ends. Wanted: that repository is recorded as failed, with an error that starts with `cannot resolve refs/remotes/origin/HEAD: `, and the others are still counted.

Third, the `state` of an `Inspection` is free text. Wanted: an exported enum `State { Complete, Failed, Unavailable }`. The files keep the words they have today, `complete`, `failed` and `unavailable`.

## stuff-cache-merge

The rule in `xsh/repomod/cache_write.xsh` warns when a job of a GitHub workflow reads a build cache that nothing in the job writes. It does not understand YAML merge keys. When a step takes its inputs from a shared mapping, as in `with: {<<: *cache}`, the rule sees neither the `cache-from` nor the `cache-to` in it and reports nothing.

Wanted: inputs that arrive through a merge key count like inputs written in place. A job whose only cache input is a merged `cache-from` is reported, and one whose merged mapping has both for the same cache is not. This concerns merge keys inside `with`, with one mapping or a list of them. As usual in YAML, a key written in place wins over a merged one, and an earlier mapping in the list wins over a later one. The findings, their messages and their order, which is that of the jobs in the file, stay as they are for all other workflows.

## stuff-claim-protocol

When an agent claims an issue, `comment_body` in `xsh/fleet/claims.xsh` writes a comment on it. The comment links to a page of our documentation for the rules, so another agent that meets the claim has to fetch and read that page first.

Wanted: the comment explains the rules itself and has no link: the text `https://` does not occur in it when the claim has none. The lines "Check or claim" and "Protocol" go away. After the JSON block, at the end of the comment, comes a collapsed section that starts with `<details><summary>Claim protocol</summary>` and ends with `</details>`. It says that the comment is a lease and that nobody else should work on the item while it is held, and it covers how to check, acquire, renew, release and take over a claim. At least these rules are in it, as `docs/fleet.md` and this module have them: how long a claim lasts by default and at most, until when its holder can renew it, when others can take it over, and which claim holds when there are several. For repository `acme/tool` and item 7 it contains these commands exactly, and other items accordingly:

- `uv run fleet claim acquire|renew|release|show acme/tool#7`
- `gh api -X POST repos/acme/tool/issues/7/comments -F body=@claim.md`

The first line of the comment and the JSON block stay as they are, and `read_claim` reads the comment as before.

## laputa-readiness

In `xinit` a service can `need` another one. It should start only when the other can serve. When the readiness check of a provider does not succeed in time, xinit marks the provider as `running` with `ready=false`, and then starts the services that need it although it said that it is not ready.

Wanted: a service that needs a provider starts only when the provider is running and ready. Until then it stays pending. xinit does not check again after the timeout, so it can stay pending. The provider itself stays `running` with `ready=false`. When a readiness check runs out of time, xinit prints a line `xinit-readiness-timeout: service=NAME timeout_ms=N` on standard error, with N as the service declares it. Dependencies through `uses` and `after` work as before, and so does a needed service that xinit does not know. A dependent that already runs is not stopped, and its restart after a crash does not wait for the provider, as before. All of this is about the scanner. Starting a service without the scanner keeps its order and its result.

## laputa-file-remote

`upload_immutable_repo_file` in `pm/remote.xsh` publishes an object that must never change afterwards. For a `file://` repository it checks whether the object exists, copies the file to `.NAME.tmp` beside it and renames that. Two publishers at the same time use the same temporary file and can both pass the check. Then both report success, although their contents differ and only one was kept.

Wanted: when several processes publish the same object at the same time, exactly one publishes it. The function returns `true` for that one. It returns `false` for any other whose bytes are identical, and an error for one whose bytes differ, as it does today for an object that already exists. A publisher never replaces the object and never touches another publisher's temporary files. It leaves no temporary files of its own, also when it returns an error. Only a killed process may leave some. An existing test in `tests/pm/pm_execute.xsh` expects the fixed name `.NAME.tmp` after a killed upload and its removal by the next one; adapt that test. The function's parameters and effects do not change. Repositories over HTTP do not change.

## laputa-in-tree-lock

`pm sources fetch --repo REPO --all` downloads the sources of all recipes. A Rust recipe names the lock file whose crates it needs. When that lock file lies in the repository itself, as in `repository/tool/Cargo.lock => vendor`, the command fails with "needs XSH_PM_REPOSITORY_ROOT", so `make fetch` cannot finish. Building the same recipe works.

Wanted: `pm sources fetch` finds such a lock file in the repository given by `--repo` and fetches its crates like those of any other recipe. The user does not have to set a variable.

## laputa-manual-index

`root_index_manual_pages` in `pm/root.xsh` builds the index of manual pages in a staging root that is not published yet. It first checks that the root has `usr/bin/makewhatis`, the loader and the libraries they need, and then runs makewhatis from the root. The checks use ordinary host paths. When `usr/bin/makewhatis` in the root was replaced by a symlink to a file outside the root, the checks accept that file and the function runs it.

Wanted: everything the function reads or checks before it starts makewhatis is resolved inside the root, so a manual directory, tool, loader or library that leads out of the root is refused with an error of the package manager and nothing is run. The message contains `selected-root` when a tool or library is refused, and does not show the path outside. A relative symlink that stays inside the root still works. An absolute one may be refused. Starting makewhatis itself may still use the host path. When there is nothing to index, the function returns the receipt unchanged, as today.

## laputa-late-writer

The package store takes a finished payload from a staging directory and copies it. It records the digest that was computed when the payload was staged. When something still writes to the staged file after that, the store publishes a copy that does not match its own record. Every later verification fails, and the artifact cannot be built again until it is garbage collected.

Wanted: `store.commit` fails when the bytes that it copied do not have the recorded digest. Nothing is published then, and the same key can be committed again with a good payload. The error is a `PackageContract` whose message contains `changed after hashing` and both digests. The check must hold for the copy in the store, so a write between the check and the copy is noticed too.

## laputa-operator-home

On first boot, `apply` in `system/first_boot.xsh` creates the operator's home, `.ssh` and `authorized_keys`. When the home or `.ssh` already exists, its mode stays as it was. If others can write to the home, the SSH server refuses the operator's key.

Wanted: after `apply`, group and others cannot write to the home, and its other permission bits are as they were. `.ssh` has mode 0700 and `authorized_keys` has mode 0600. `state_ownership`, which already refuses a wrong mode of `.ssh` and `authorized_keys`, also refuses a home that group or others can write to, with the message `operator home must not be group or world writable`.

## laputa-network-input

`packages/laputa-net/network_plan.xsh` reads a JSON file with the wanted, owned and observed network state and prints a plan. It ignores fields it does not know, so an additional field, such as a setting that the planner does not support, is dropped without a word.

Wanted: input that is not exactly a `NetworkPlanInput` is refused before anything is planned. The program then exits with an error, prints nothing on standard output, and shows the reason on standard error. The check is a new exported pure function `network_decode_input(raw: Str) -> Result[NetworkPlanInput, Error]`. Its errors are those of XSH's own decoders:

- A field that is unknown at any depth, missing, `null` or of another type gives an error of kind `schema` that names the path: `at intent.mtu: unexpected field`, `at observed.addresses[0].label: unexpected field`, `at intent: missing required field gateway`, `at $: missing required field owned`, `at intent.gateway: expected Str, found Null`, `at intent.ifindex: expected Int, found Str`.
- A key that occurs twice in one object gives `CodecError.DuplicateKey`, and an integer outside the signed 64-bit range gives `CodecError.Overflow`.

Values of the right type that make no sense, such as a prefix of 33, are still refused by the planner with today's messages.

## laputa-rescue

`rescue_plan` in `system/rescue.xsh` returns a `RescuePlan`, whose `command` holds the arguments for a QEMU that runs a rescue system with a broken disk attached, without the name of the program. It appends the path of the host's `e2fsck` with `-f -p /dev/vdb` to these arguments. QEMU cannot do anything with them, and nothing is repaired. Also, a comma in the path of the image or the disk is read by QEMU as the start of another option.

Wanted: `command` holds only the arguments that attach the rescue image and the disk, as today, and nothing of the repair. The repair command stays the one that `rescue_repair_argv` returns. `rescue_plan` no longer takes the checker: it is `rescue_plan(image: Path, disk: Path)` and returns `Result[RescuePlan, Error]`, with an error when either path contains a comma or whitespace.
