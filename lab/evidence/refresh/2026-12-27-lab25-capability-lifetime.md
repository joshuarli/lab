# LAB-25 preregistration: rooted ownership versus manual path cleanup

Registered before first experiment; only source inspection preceded design.
[Task](../../../docs/research/LAB-25-capability-lifetime.md).
Research screen of existing language semantics, not a proposal for new syntax.

## Hypothesis and disproof
Can a simple capability-lifetime decision rule replace repeated manual
close/removal without changing intended authority or failure behavior?
The existing distinctions may suffice: ordinary lexical ownership when
release failure can be discarded; with when release failure is part of
a successful body's result; retain explicit ordered cleanup where semantics
require it. A rooted temporary directory must not be deleted by a cached
ambient pathname after that pathname ceases to refer to its owned identity.
Source inspection suggests the current lint.redundant-close may erase an
observable temporary-root close error despite root binding staying local:
it accepts tempdir/tempdir_in, treats host_path as a borrowed root receiver
and cannot account for subsequent path operations through that derived Path.
We will test the exact lint output and applied fix in an isolated fixture.

Disproof of an unconditional simplification: any lost checked release
failure, reordered cleanup, changed body failure, wrong identity removal,
or different bytes/mode of the ordinary write. A negative result counts;
do not force a rewrite. No finding about actual caller exploitability;
the authority question concerns deliberately constructed private local
directory replacement, not external actors or live publication.

## Inputs
Exact current fleet source inspections before selecting controls:
- usr main `0b76e9fdc450376f1f9c1d41ab8eb5242b417c55`:
  [sync_xsh_lock.write_lock](https://github.com/joshuarli/usr/blob/0b76e9fdc450376f1f9c1d41ab8eb5242b417c55/tools/sync/sync_xsh_lock.xsh#L210-L215)
  blob `a322d94eba5f00fb8387790d1c9022c5cb0c32a3`;
  [sync_ownership.settle_write](https://github.com/joshuarli/usr/blob/0b76e9fdc450376f1f9c1d41ab8eb5242b417c55/tools/sync/sync_ownership.xsh#L245-L249)
  blob `9abfbefdce8636aa16183bcf1fa0d27003d302c2`. Both local open_root
  plus close defer, atomic write; latter explicitly regular_or_absent.
  [sync_links.publish](https://github.com/joshuarli/usr/blob/0b76e9fdc450376f1f9c1d41ab8eb5242b417c55/tools/sync/sync_links.xsh#L825-L834)
  blob `4e0b881c55cf105ed52f8b6db300e073f8e7ca83`, retains parent fsync
  and explicit durability ordering; do not simplify away durability.
  [workflow-lint.read_regular](https://github.com/joshuarli/usr/blob/0b76e9fdc450376f1f9c1d41ab8eb5242b417c55/tools/workflow-lint/src/action_lock.xsh#L64-L71)
  blob `3bb1d16d6bb0f04b586eb6052e26b1c075808a45`, existing with pattern.
  [sync_grok.signature_ok/version_smoke](https://github.com/joshuarli/usr/blob/0b76e9fdc450376f1f9c1d41ab8eb5242b417c55/tools/sync/sync_grok.xsh#L85-L108)
  blob `ca8c1d31015cc5bc29736554268ae6640b01e63e`, actual tempdir+
  close defers and derived host paths for external tool output. Source
  study only; no Grok, codesign or external execution.
- Laputa master `90bd9474c1e823288e3881fd889b1ce36f5d2086`:
  [pm/remote.xsh](https://github.com/laputa-systems/laputa/blob/90bd9474c1e823288e3881fd889b1ce36f5d2086/pm/remote.xsh#L134-L151)
  blob `c9fdc4208fe61e75ef68b412bc5be24b1e575da7`: parent FsRoot,
  owned parent.tempdir(prefix:), cached host path and extra deferred
  path removal. Source operation copies and rename_noreplace to publish;
  don't change or execute that publication. Test only the extracted
  cleanup pattern with synthetic names under a private test root.
- XSH shipping pinned `4201fdd5ccafb958839a81aa25558a671ed31d9c`, Linux
  x86-64 Crabc xsh SHA
  `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`,
  xsht SHA `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`.
  Current inspected master `3aa4dcb9692136f1fd0b3797653a0c4a6fd69639`
  has byte-identical Git blobs for SPEC.md
  `87451d5087f31484f99752149397312b863c1f1e`,
  lint_redundant_close.rs `212d7a6e97f782a4a02b1060627690ba343771a7`,
  fs_root_lifetime.xsh `e3760542e2f8428443180fb23d32de480d077003`.
  Actual executable tests only on released 4201, not a claimed build of
  new master. SPEC §§8.7,10.4,11.8, existing lifetime test already proves
  primitive replacement preservation; novelty is composition and lint
  producer proof, not the primitive alone.

## Actual tests and must-hold
Hand-write confined deterministic analogs of these callsites. Use only new
scratch allocated for this study and owned by the test; any names moved,
deleted, or replaced are generated inside it. No external files, processes,
network, live fleet checkout writes, real publication or external actors.
All XSH tests use the same fixture/arguments for normal and
XSH_INTERNAL_TEST_FORCE_FRAMES=1. Exact status/output/diagnostic parity
between routes, allowing only physical scratch path normalization in stored
receipts; actual source/failure kind/cleanup ordering remain exact.

1. Plain opened root: original explicit close defer, ordinary lexical
   owner, and with resource version of an atomic write. Keep exact relative
   leaf, regular_or_absent and mode; all write same bytes/mode, preserve
   complete body error on deliberately incompatible destination. No
   altered fsync/durability policy. Use separate fresh marker paths in
   scratch, no timing/throughput measurement.
2. Owned temporary-root cleanup: actual parent.tempdir and cached host path.
   Unchanged path: normal release and normal raw-path defer both remove
   owned child and not unrelated sibling. Controlled replacement of the
   generated child path: original now named moved, replacement directory
   with sentinel constructed in the same private parent. Compare (a) raw
   Path removal defer modeled after Laputa, (b) ordinary lexical owned
   root, (c) explicit rooted close defer, (d) with owned root. Inspect
   both identities/markers after scope. Hypothesis (a) removes unrelated
   replacement marker; (b) preserves both but ignores release failure;
   (c)/(d) preserve markers and expose close failure. Preserve explicit
   close-vs-with destination distinction; test body failure plus release
   failure (primary remains body, secondary cleanup if reported).
3. A separate hand-written lint witness uses local fs.tempdir_in,
   immediate defer root.close()? (and bare defer variant), only direct
   root.host_path()/write borrowed root receiver reads, followed by
   synthetic local Path rename and replacement. No root aliases, earlier
   defers, or helper receiving the root. Run exact xsht lint
   --only lint.redundant-close on the fixture. Save diagnostics and
   expected behavior before applying --fix on a copy only; rerun checker
   and both released interpreter routes, compare full semantics and
   sentinel identities including close failure. Run lint on simple
   fs.open_root positive, block-defer form used by usr, and a prior defer/
   alias/early-close negative. Separate path-scope lint output only if
   applicable; do not redesign lint implementation. If fix removes an
   observable failure, reject broad lint simplification and support a
   narrow unclaimed issue after verified proof.
4. Bounded deadline within 100ms around a live owned root and built-in
   time wait (no external process); body prints defer marker while handle
   live, then timeout caught and scratch removed before continuation.
   One typed FsLock with/ordinary gate on disposable lock pathname:
   nonblocking competing acquisition refuses while held, succeeds after
   release. No external concurrency needed. Direct exact local use-after-
   release is a checker negative; a genuinely retained alias can fail at
   runtime under current documented limited analysis. Distinguish release
   through alias from a new live resource, no elaborate borrow calculus.

## Budget
At most five minutes active interpreter/lint time, 10s watchdog per
execution (100ms deadline test with built-in finite sleep), no author
calls, new compiler builds, paid resources or network inside fixture.
Small source and test artifacts only. Stop on any missing input/budget,
or unexpected out-of-scope effect; record rejected fixture syntax repairs
without changing the registered hypothesis or oracle.

## Decision rule
- **refine** existing guide if ordinary same-policy cases pass and negative
  controls distinguish the actual circumstances requiring explicit checked
  release or rooted identity. Record concrete receiving-project snippets,
  preserving durability and release-failure intent; don't edit production.
- **reject** any broad deletion rule or path-only replacement that erases
  observable failure, removes a replacement identity or changes ordered
  cleanup. If lint actually offers/removes such a defer and reference
  before/after semantics diverge, report an exact reproducible owner-facing
  unclaimed bug, no fix commit here.
- **inconclusive/defer** for blocked actual test or no demonstrated real
  problem. No new language construct justified only by a toy control.
  All later conclusions appended, never edit frozen design.

## Result (2026-12-27 UTC)

**Refine** the existing capability guide; reject unconditional deferred
close deletion and raw-path replacement of rooted cleanup. No new
language construct is justified by this screen. A concrete producer-proof
lint defect was reproduced and filed as unclaimed
[XSH #1712](https://github.com/laputa-systems/xsh/issues/1712).
No production code, fleet caller, release, roadmap or actual publication
was changed. No claim of an exploitable external actor/path; the tested
path changes occurred only in a generated private directory.

Actual source and output archive:
[assets/lab25-capability-lifetime](assets/lab25-capability-lifetime/).
The exact original and lint-fixed witnesses are included byte-for-byte;
main control SHA-256
`0b6e575b55a0c700c36e2c11d1a4a842622dd9498cf7ff9c45b9498ba4d77568`.
The manifest hash is
`a06970f21b1a1ee860d7fb148a9c9982fdda09c2bcfe0281b4ae9aeb5131c7d7`.
Reproduce only with new private output directory (must not already exist):

```sh
sh lab/evidence/refresh/assets/lab25-capability-lifetime/replay.sh \
  /path/to/release-4201fdd5/xsh /path/to/release-4201fdd5/xsht /path/to/new-output
```

The launcher checks both pinned binary digests, runs exactly 58 final
interpreter arms plus lint/fix/check (three successful/semantic lint
warnings, two refused fixes and direct use-after-release checker denial),
checks exact before/after source bytes, statuses and observations,
and retains both identities within each fresh per-case cwd. A separate
fresh-directory replay actually passed the entire script.
In public diagnostic copies only physical executable/fixture paths and
nondeterministic xsht timing-footer measurements are normalized; original
stdout/stderr digests are retained, all other text/spans compared.
No timing/performance claim. Initial checker rejects (removed Error.kind,
ambiguous ?? grouping) and original fixture sources are retained in attempts/.
Repair used existing Error.message/errno or direct propagation and exact
grouping; it did not change any release/identity outcome or regression
criterion. The direct propagating plain-write error supplement makes
the actual error code and location observable, not an inferred error kind.

### Ordinary plain-root writes and lifetimes

Main test: 32 final normal/forced arms, twenty successful exits and twelve
expected runtime failure exits; all per-mode normal/forced normalized
stdout/stderr and status agree exactly. The additional six explicit,
lexical and with rejected-write invocations (both routes) all exit 3
with same `fs-root-write` error, same directory-vs-regular-file message
and exact errno 21 and common observation span 27:9–27:16.
For successful rooted atomic writes, existing manual defer, ordinary
ownership and with all wrote identical bytes `payload`, mode 0640 and
reported identical body error message/errno on a directory destination.
This establishes the bounded local-write patterns, not external
publication/durability equivalence. No fsync call or durability parameter
is rewritten or removed.

The deadline test caught Timeout after a defer successfully read its
still-live owned root marker, then observed directory removed before
continuation. No body-completed marker. Both lexical and with FsLock
controls refused a second nonblocking lock while held, and acquired
it again after release. No external processes or uncontrolled timing
measurement. Direct use of exact released root is a checker error
`check.use-after-release` (exit 2); alias local is checker-valid but
actual use reports `root handle is not active`. This corroborates the
limited existing inferred lifetime scope, not a complete alias analysis.

### Root identity and release-failure intent

A child temporary directory is allocated by the same parent.tempdir pattern
as the inspected Laputa local publication branch. All original/replacement
directories and unrelated sentinels were generated by the fixture under
the same private scratch parent. The "replacement" case deliberately
renames the generated child to a sibling, creates a new directory at
the previous name and puts a sentinel there before cleanup.

| Cleanup shape (each tested normal/forced) | Unchanged child, successful body | Moved child + replacement, successful body | Moved child + replacement, failed body |
| --- | --- | --- | --- |
| cached Path.remove defer | Ok(7), owned child removed | Ok(7), moved marker survives, **replacement removed** | validation body-first, moved survives, **replacement removed** |
| lexical owned FsRoot | Ok(7), owned child removed | Ok(7), both markers preserved; release failure unreported | validation body-first, both preserved; release failure unreported |
| explicit defer root.close()? | Ok(7), owned child removed | fs-root, both markers preserved | validation body-first, both preserved; secondary fs-root cleanup diagnostic |
| with owning FsRoot | Ok(7), owned child removed | fs-root, both markers preserved | validation body-first, both preserved; secondary fs-root cleanup diagnostic |

The unrelated sibling sentinel survived **all** cases. On unchanged paths
the actual cached path no longer exists for all four arms. On replacement,
only raw Path cleanup deleted the newly different directory; the original
moved marker remained in all four arms. Both checked-root variants retain
the primary body error and report their own correctly attributed cleanup
location. There is no claim that with and defer agree outside the tested
normal/failing situations (including early returns or multiple defers).
Thus replacing raw-path cleanup with rooted identity is a substantive
authority improvement; replacing explicitly checked rooted release with
ordinary ownership is not automatically a semantically equivalent change.

### Actual lint proof defect (XSH #1712)

The original `temporary-defer.xsh` SHA-256
`4093821f56e71145e02b088036c9ded3bde4bcefd1ac60c794de020c24cbc276`
and bare variant `68b058f1b19966bbf561322202f470484e90fbe67270a44b3420188e56a42e93`
both become exact same fixed source
`a4927abc1f0543affdae6c6d767aa302d2ccc3600ba5fa7e8b9e954772a934b5`.
The selected lint `--only lint.redundant-close` reports warning and exit 1,
offers removal of the explicit defer, fix exits 0 and checker accepts
exit 0. This is an actual fix, not a suggested change we simulated.

| Witness | Lint before fix | Before fix XSH | Actual fixed source XSH |
| --- | --- | --- | --- |
| temporary root + `defer root.close()?` | warn 1 | Err, exit 3 | Ok(7), exit 0 |
| temporary root + bare `defer root.close()` | warn 1 | Err, exit 3 | Ok(7), exit 0 |
| temporary root + block `defer { root.close()? }` | no warning 0 | Err, exit 3 | unchanged, Err, exit 3 |
| plain `fs.open_root` local borrowed receiver | warn 1 | true, exit 0 | true, exit 0 |
| earlier defer + alias | no warning 0 | prior then true, exit 0 | unchanged, prior then true, exit 0 |

All twenty executions (five witnesses × original/fixed × both routes)
matched their expected outcome, including eight error exits; both
private identities were preserved in every temporary-root variant.
The original error is `fs-root: could not remove temporary root:
temporary root was moved or replaced; its directory was left in place`.
After lint fix the same written markers remain, but that observable
failure disappears. Existing ordinary rooted lifetime semantics were
correct; this is specifically a bad lint producer proof. The current
inspected master lint/SPEC/lifetime test blobs are unchanged relative to
the released proof pin; no claim of independently executing that current
master.

Issue search before filing covered redundant-close, deferred close,
temporary root/close/lint, tempdir/lint/release in issues and all-state PR
searches. No directly matching defect found. Prior unrelated cleanup
PR #1357 concerns concurrently removed entries (not lint). The unclaimed
issue includes complete confined fixture, commands, actual statuses,
binary/source pins, safe plain-root positive and negative controls, and
narrow acceptance. No production implementation performed. The existing
block form used in selected usr callsites is not auto-fixed by the tested
lint; do not claim it was affected. No claim that a second path-scope lint
is faulty; only the specific redundant-close producer proof was tested.

## Decision guide grounded in actual callers

1. **Use existing ownership by default, not extra close boilerplate.**
   The plain open_root in usr write_lock and settle_write is a local
   borrowed receiver with no escaping authority in the shown body.
   The bounded atomic-write analog passed ordinary lexical ownership,
   checked with and explicit defer. When the complete callsite owner
   chooses ordinary cleanup, the source can lose one redundant cleanup
   line. Where release failures are contractually surfaced, retain
   the explicit close policy or use with with correct tail propagation.
   For sync_links.publish, the explicit parent fsync and durability
   ordering are separate requirements, not "cleanup cruft".
2. **Use with when release error belongs in result.** Existing
   workflow-lint.read_regular is a good example. A body already returning
   Result must preserve tail semantics; with as a value can nest Result
   if blindly wrapped. Do not make every scope a with or erase every
   explicit close; those are not equivalent under error/cancellation.
   Uri/host output tempdirs (e.g. sync_grok) need particular care because
   derived ambient paths can outlive or rename the held identity. No
   external tool was executed in this study.
3. **Do not manually remove a rooted temporary directory by cached Path.**
   The independent synthetic control exactly matches the cleanup pattern
   of Laputa pm/remote.xsh (parent.tempdir, host_path, Path.remove defer).
   Prefer owned root teardown and explicitly choose whether its release
   error merits with, rather than delete the path's current occupant.
   A receiving owner should independently test the real publish branch,
   existing rename_noreplace/fallback/copy behavior, concurrent identity,
   and intended cleanup-failure policy before altering it. Our test does
   not establish that those conditions occur in actual deployment or
   that the remaining ambient publication paths are confined. No real
   publish branch or fleet content was run.
4. **Keep authority typed and precise.** Pass FsRoot + checked RelPath
   to rooted helpers; use host_path only where an interface actually
   demands a Path and keep lifetime/identity ownership with the root.
   Passing a resource lends it, returning/assigning to an outer scope
   transfers ownership as specified. Preserve old aliases and effects
   until known release; current checker tracks only exact local direct
   consuming operations. Never add a heavyweight borrow checker simply
   to solve these concrete patterns. If safe concurrency requires richer
   ownership inference later, qualify specific real escape/observer
   boundaries, not this small single-process experiment.

The best immediate outcome is a targeted guide clarification and fix
producer-proof conservatism for temporary roots (XSH #1712), followed by
callsite-owner review of actual selected patterns. This screen shows
the language already has most necessary primitives; any new API or
semantics requires a separate demonstrated real demand. No runtime or
language redesign, no native/capability compiler proof and no performance
claim.
