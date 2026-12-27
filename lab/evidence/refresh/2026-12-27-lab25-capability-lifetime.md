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
