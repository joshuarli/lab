## buildlib-existing-links
### BLIB-17 · P3 · An archive can redirect a symlink that was already in the destination

- **Area:** archive extraction, XSH safe_extract
- **Where:** `remove_escaping` in `src/buildlib/xsh/safe_extract.xsh`, which judges only the links the archive wrote
- **Problem:** Extracting into a non-empty destination can change where an existing link leads. With `keep -> q/..` already there and dangling, an archive that adds `q -> .` makes `keep` resolve to the destination's parent. `extract` succeeds, and every link the archive wrote is inside the destination.
- **Recommendation:** Decide whether `extract` promises anything about existing links. Either require an empty or new destination, or judge existing links that resolve through a written one, and test the chosen rule in `safe_extract_test.xsh`.
- **Fix with:** none
- **Effort:** M

## laputa-owed-restart
### LAP-171 · P2 · xsh-infra skips a restart for good when a deploy stops before it

- **Area:** xsh-infra · convergence
- **Where:** `xinfra/lib/infra/engine.xsh` (`absorb`, `HostState.changed`); `xinfra/lib/infra/compare.xsh` (`any_changed`); `xinfra/docs/OPERATIONS.md` ("Applying again converges")
- **Problem:** Which resources changed is kept only in the memory of one `apply`. When a file changes and a later resource fails or the controller is interrupted before the service that names the file in `restart_on`, the next `apply` sees the file as unchanged, skips the restart and exits 0. The service keeps running with its old configuration. The same happens to a `command` with `run_on`. Seen at `cfa40704` with a local host: a file, a failing command and a command with `run_on` the file. First apply: `conf=changed gate=failed restart=blocked`, exit 3. After the cause was fixed: `conf=unchanged gate=changed restart=skipped`, exit 0.
- **Recommendation:** Before changing a resource that others name as a trigger, record on the host which triggered resources are owed a run, and remove each record after its run succeeds. Treat a recorded resource as triggered. Add the case above to `test-engine-semantics`, and correct the two sentences in `OPERATIONS.md` that promise a second apply converges, or make them true.
- **Fix with:** none
- **Effort:** M

## laputa-fat-put
### LAP-133 · P4 · fat-put writes only a single file into a FAT image

- **Area:** Filesystem tools
- **Where:** packages/laputa-fs/files/fat-put.xsh
- **Problem:** fat-put creates the EFI/BOOT directory chain and one file. A second loader, a config file or the kernel-update path in the ESP need more files, which today means rebuilding the image.
- **Recommendation:** Let fat-put add several files in one run, with the 32-byte entry and '..' cluster tests extended to a directory holding two files.
- **Fix with:** none
- **Effort:** S

## laputa-backup-lock
### LAP-115 · P3 · Backup retries can run into the scrub window; only calendar spacing separates them

- **Area:** System, backup, timers
- **Where:** profiles/qemu-maintained/etc/laputa/timers/jobs.d/backup.json and backup-scrub.json; system/backup.xsh entry points; `test_shipped_scrub_job_reads_data_outside_the_quiesced_backup_window`
- **Problem:** The backup starts at 03:47 UTC with a 60 minute timeout and two retries 5 minutes apart, so it can run until about 06:57. The scrub starts at 05:17. `overlap: "skip"` is per job, and missed-run coalescing and manual runs also ignore the calendar. The test proves only that the scrub starts after one backup attempt's timeout. rustic tolerates concurrent readers and writers through delayed pack deletion, so this is not a known corruption path; the cost is a scrub that reads a repository mid-backup, fails its own unchanged-snapshot check or reports transient errors, and a documented separation that nothing enforces.
- **Recommendation:** Take one `fs.lock()` on a per-repository lock file in the `run`, `scrub` and `init` entry points and hold it across the repository operation, including the child process. Give the scrub a declared bound: wait up to it, then exit with an explicit busy outcome that the receipt and log record. No new scheduler or lock tool. Test with a backup retry still active when the scrub is due: the scrub waits or reports busy, succeeds after release, and a cancelled holder releases the lock without leaving a child that outlives it. Keep the corruption drill passing.
- **Fix with:** none
- **Effort:** S

## laputa-guest-flags
### LAP-83 · P3 · Guest drills copy the seed's musl rustflags and XSH features

- **Area:** Build
- **Where:** `guest/qemu-developer-proof.xsh` (`STATIC_MUSL`, `FEATURES`) and `tests/integration/fixtures/successor_guest.xsh` (`STATIC_MUSL`); `seed/xsh_seed.xsh` (`xsh_seed_clang_rustflags`, `xsh_seed_features`)
- **Problem:** The seed builds, with Docker and with installed tools, take their flags and features from `seed/xsh_seed.xsh`. The two scripts that run in a guest without a checkout still write their own copy of the `__isoc23_*` aliases, and the Developer drill has its own feature list (no ssh, with `xsht/native-tests`). A seed flag change does not reach them.
- **Recommendation:** Give both scripts the flags from the host, through the drill's kernel words or the inputs disk, and state the feature difference where the Developer drill is defined; rerun both drills.
- **Fix with:** single-source-of-truth
- **Effort:** S

## laputa-clock-guest
### LAP-144 · P3 · The DHCP VM pause and wall scenarios fail before the guest starts

- **Area:** xinit tests
- **Where:** xinit/tests/fixtures/dhcp_vm_host.xsh (`SCENARIO=pause|wall`); the clock guest's import of `tests.support.dhcp_scenario`
- **Problem:** The clock guest imports `tests.support.dhcp_scenario`, which needs the `test` module that exists only under `xsht`. The staged initramfs runs plain `xsh`, so `pause` and `wall` fail on master with the pinned core and with the core at the revision `docs/QEMU.md` cites. Only `nic` runs. laputa #86 moved the host side to `vm.xsh`, and its QMP `stop` and `cont` calls are proven by `set_link`, not on a real guest.
- **Recommendation:** Move what the clock guest needs out of the `test`-dependent support module (or stage the module it needs), then run `pause` and `wall` inside an admitted bench leaf.
- **Fix with:** root-cause
- **Effort:** S

## laputa-phase-report
### LAP-161 · P3 · A kernel message can still cut into an installer phase report

- **Area:** Installer · proof harness
- **Where:** `installer/phase.xsh` (`phase_write_text`, `phase_parse`), `system/installer_proof.xsh` (`installer_phase_reports`)
- **Problem:** The installer writes its `LAPUTA_INSTALL_PHASE` lines to the serial console the kernel also prints on. On 2026-12-23 `clocksource: Marking clocksource tsc unstable` followed a report's JSON before its newline, and `installer-qemu-test` failed after a complete install. The parser now ignores text after the object. A message inside the object still loses the report and fails the run; that has not been seen, and a rerun would pass.
- **Recommendation:** Send the reports through `/dev/kmsg`, which the kernel prints as whole lines, or give them a virtio console of their own. Check the console loglevel and the `printk.devkmsg` rate limit first, and prove it with `make installer-qemu-test`.
- **Fix with:** none
- **Effort:** S

## stuff-merged-tickets
### fix(fleet): validate merged ticket identities before integration

Observed real cross-worktree ticket collision in XSH. Both separately green/lintable branches started at master90ebbba3 with Next:623 and allocated different XSH-623 records. Exact dry-run Git merge of narrow repair PR #1476 (c7dd9fdd) and external integration PR #1449 (12020e80) succeeds mechanically, tree2775b0ce, but the merged canonical TODO.md duplicates both XSH-274 and XSH-623. This defeats fleet todo discovery/sync even though Git itself reports no conflict. Both PRs have exact handoff comments; no separate merge attempted.

Use the existing single-integrator/worktree/fleet claim model, not another database or ACL: allocate numeric IDs through the repo integrator for concurrent ticket edits, and require a read-only canonical todo validation on the *predicted integrated tree* before merge/mirror reconciliation (and after landing if base/head moved). On collision, retain both legitimate requests with distinct permanent IDs, correct Next, and preserve example association. Do not treat a clean Git merge as schema validity. Add deterministic fixture reproducing independent worktrees allocating same Next and a move/delete duplicate; the integrated preflight must detect both. Keep usr generic; its separate positional example ownership defect is joshuarli/usr#320.

This is a fleet machinery handoff based on exact current XSH branches, not a request to modify or merge other owners' branches.

## stuff-toolchain-pins
### repomod fix: recurring fixer deficiencies observed in Tier 2/3 burndown

Observed across a 74-repo rollout of `repomod fix` (2026-12-19). Each item reproduced against generated PRs that needed manual follow-up.

1. **rust-toolchain fixer leaves CI pins stale.** It bumps rust-toolchain.toml but does not update hardcoded dtolnay/rust-toolchain pins in .github/workflows/*.yml. Seen in smolith (10 pins), fz (matrix), hickory-dns. Result: miri/musl jobs ran an older nightly than the lockfile.

## stuff-cargo-source
### repomod fix: recurring fixer deficiencies observed in Tier 2/3 burndown

Observed across a 74-repo rollout of `repomod fix` (2026-12-19). Each item reproduced against generated PRs that needed manual follow-up.

5. **registry-sources cannot repair a .cargo/config.toml that already defines [source].** Falls back to 'point crates-io at sparse+https://crates.17166969.xyz/current/crates-io/ by hand'.
