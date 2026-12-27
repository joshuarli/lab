# LAB99 — preregistration

Actual Buildlib source read-only pin d2cf4d149c76bf0046e13189de9f01abce1b78b3.
src/buildlib/xsh/c_build.xsh blob e555721d1a08ec4a05837e798552bda8f04d79b1,
c_build_test.xsh blob ff759b17354c4bb948006c9dc82367d2aa208019.
run_tasks stores worker ProcessHandle rows, early signal readers and
FIFO token reader requests in one enclosing scheduler. Lines 1015+
on nonzero worker result cancel uncompleted workers then
return_tokens(pool, held, requests) before primary error. Lines
785+ explain why simply canceling reader is unsafe: it may have
taken a token but not yet finished; wait_ready drains each request
and returns token. Current test lines386+ intentionally delays dd
after token taken, requires all tokens restored after task failure.
Own pattern targets that semantic boundary; no claim bug or actual
full scheduler qualification. Scope has stamp/early-output/dynamic
graph/confinement decisions also not included. Buildlib own current
bootstrap/runtime lock different from existing executable (source
pin read, not run). XSH exact published4201 x86 Crabc binary SHA
67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d
xsht SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
docs/SPEC.md at4201 and current master identical blob87451d5087f31484f99752149397312b863c1f1e:
11.7 cancel consumes group/idempotent later, wait consumes aliases;
11.8 lexical resource transfer through nested result/container/outer
assignment, passed argument lends not transfer; scope cancels
owned activities before defers. Error payload can transfer resource,
so error family must not carry worker handle. Existing runtime test
resource-ownership.xsh blob0862c8025313edea273609ccc527c35c0cbbe7d4
already covers primitive liveness and worker foreign handle refusal;
process-failure-ownership.xsh blob488dfe0732c46056fade9cdb0950ab0ca8023ac8,
within.xsh blob d43f7008c22c8e1338a61103f1e95fa057f3a13b.
Novel actual composition is token conservation plus phases, not
rediscovery of primitive behavior.

Hypothesis: explicit worker cancellation loop can be removed only
if workers are owned in nested phase while token readers live in
outer phase and are explicitly drained after worker scope exits.
Borrowed reader passed to inner procedure must survive. An
unconditional all-owned lexical simplification loses a token
already read but not returned, even if no live children remain.
Use exact extracted Buildlib put_tokens/completed_index_key/
unanswered/return_tokens functions in test module (document any
actual mechanical source adaptation). Only owned private FIFO
and real dd, not external jobserver or actual Buildlib execution.

Controls in hand-authored private scratch:
- Initial one token, real owned reader actually reads (private token
  bytes file plus ready marker) then waits for release marker. Own
  peer worker writes ready and waits bounded; separate owned failure
  child exits nonzero after peer readiness, actual wait status.
  Explicit baseline cancel peer then prove reaped and borrowed reader
  live, release reader, exact return_tokens drain, actual token
  count1, checked primary TaskFailure unchanged; no late marker.
- Nested worker helper owns peer/failure, returns same checked
  primary (no handle payload); defer after cleanup proves peer
  reaped and outer reader still alive. Outer reader created through
  nested aggregate Result and assigned to outer List, later alias;
  drain exactly same helper, one token restored, primary retained.
  Outer unrelated **owned** sibling remains live until its own scope
  explicitly cancels; never signal foreign process. Compare explicit
  vs split observable failure/order/token/alias result.
- Deliberate wrong co-owned reader and peer in same helper scope:
  both are canceled before defers, consumed token marker present,
  no reader-done and actual token count0, checked failure preserved.
  This is a deliberately bad alternative, not Buildlib bug assertion.
- Deadline variant: worker born in bounded within scope, ready
  handshake then deliberate deadline. Defer sees worker reaped and
  outer borrowed token reader live; outer explicit drain restores
  one token, exact timeout message and cleanup order. Separate
  from normal nonzero primary, not automated external signal claim.
- Alias of returned reader: drain consumes child; later wait via
  alias fails, cancel via consumed alias succeeds idempotently;
  access handle metadata readable for exact owned pid liveness.
  Check-only direct consuming use rejected, structural ProcessHandle
  construction refused and with ProcessHandle refused (only fs
  capability forms support with). Foreign-worker actual par-map
  control: passed outer owned handle wait/cancel/wait_ready denied,
  local owned child can complete; outer remains live; no cross
  evaluator cancellation. This tests handle ownership, NOT OS
  sandbox/path authority (Buildlib Landlock remains separate).

Only generated private directories, exact pinned own XSH child
program, /bin/dd token read, /dev/null descriptors, no other file
or service, no network, no real output stamps, no arbitrary pids.
PID liveness signal0 only exact spawned owned child; cancellation
via own handle. Child marker-gated waits bounded (15s or less),
parent marker waits bounded, outer wall watchdog 30s/test,
all child self-timeout on unexpected parent failure. No sleep-as-
readiness assumptions; ready markers before failure, no racing
timing oracle. Existing FIFO descriptors opened private nonblocking,
explicit final close, token count via sentinel read. Separate fresh
paths per case and interpreter route, exact bytes/status/order,
no PID print or arbitrary kill. Both ordinary and forced XSH
frames. Actual checker-only negative snippets never execute.
If a checker/runtime mismatch, preserve initial failure and
ask coordinator for narrow prospective mechanical correction;
do not weaken expected token/authority/failure outcomes.
No new product source, compiler build, syntax or model/author/sealed
work. Even positive nested split is bounded to this pattern; real
dynamic scheduler moves requests across loops and has distinct
error/cancellation/early-output policies, requires separate owner
integration and full tests before any source simplification.

## Prospective check-only correction

Original fixture freeze e6f115aac7dbb86e7ab0c0a300fcfd91dccccdb2.
Actual main/child check0 first attempt. Structural ProcessHandle
forgery exact check.type-mismatch, second direct wait
check.use-after-release; original with-spawn snippet parse.expected-token
before resource type checker. Coordinator approved only binding
spawn result to local child then `with held = child { ... }`, to
test resource boundary rather than parse grammar. Keep original
source/check failure, exact corrected snippet frozen before recheck.
No runtime source or expected-output change.

## Actual results and exact mechanism

Prereg1d54ce3e2f4ea829fe4caaeb7c0cc48db9114165; frozen main/child
and initial check-only source e6f115aac7dbb86e7ab0c0a300fcfd91dccccdb2;
corrected check-only freeze7a449465127e45666c2d3407b86833b822b8d278.
Exact positive main and child xsht check succeed first attempt.
All initial negative checker receipts retained: explicit forged
ProcessHandle record check.type-mismatch ("runtime-only type and
cannot be constructed with a record literal; obtain it from spawn"),
direct second wait check.use-after-release with primary and source
release span; with direct spawn original parse.expected-token,
corrected existing local child with actual check.with-resource
("ProcessHandle is not one"). These negative snippets never run.
Actual checker spells additional supported with resource types beyond
early SPEC list; no proposed grammar/API change.

Exact extracted helper bodies independently verified against current
Buildlib source: completed_index_key, put_tokens, unanswered,
return_tokens, unchanged byte-for-byte in concatenated main.
Buildlib own src/runtime.lock e60163ca5089894c8401657dc70e9d30424f1e51,
bootstrap xsh-runtime.lock1e120b4f4ded33c6279bcdfa881cb00241e5298c;
actual tested runtime4201, no claim of that product pin running
whole scheduler. Existing /bin/dd SHA
77df5e24d6c8bb5e1736d1e21eb5b25699ba5215a797ee029fcf234a637c1619
and /bin/true SHA
b381cc8c55ec524b9fa92897f0882e855357468b4a763519cec47e05994d61ff.
Only generated private FIFO, owned exact XSH children and dd
private token byte, no live fleet data/network/source changes.

All 10 preregistered executions (5 cases × default/forced
frames) actual status0 and empty stderr, exact independent expected
stdout and exact paired mode bytes, no timeout guard. Marker evidence
exact hashes and sizes. Both explicit and split actual stdout
byte-identical:

    peer-reaped reader-live
    reader-drained alias-consumed cancel-idempotent
    outer-errdefer
    outer-defer
    tokens=1 primary=fixture worker failed sibling-live

Actual initial pool + byte consumed by owned reader before ready
marker, private token file exact "+". Reader waits release gate;
separate owned failure process exits7 and checked TaskFailure
becomes primary. Explicit branch cancels worker exactly before
reader gate/drain; nested branch owns worker/failure inside
callee, returns primary error without resource payload, automatic
scope cancellation stops/reaps peer before own defer. Outer-owned
reader, returned from nested aggregate and assigned across block
to outer list, passed inner as borrowed handle, still live at
defer. Explicit return_tokens waits reader, returns actual byte,
reader-done marker exact; post-drain aliases cannot wait again,
cancel no-op succeeds. Error cleanup outer errdefer then defer;
actual FIFO count1 (sentinel + read, original byte restored),
unrelated outer owned sibling remains live until own cancellation,
no late worker/sibling marker. No claim cancellation order of
multiple peers, process group descendant tree or OS recycled PID;
exact signal0 ESRCH probes used only on independently spawned
owned peer/reader with captured handle.

Deliberately wrong co-owned reader and peer:

    coowned-peer-reader-reaped
    outer-errdefer
    outer-defer
    tokens=0 primary=fixture worker failed sibling-live

Same independently checked actual reader token and ready marker
before error, both handles gone before defer, no reader-release/
done marker. FIFO count **0** despite cancellation success.
This demonstrates failure of blind lexical cancellation simplification
for transfer-in-flight; not proof of actual Buildlib defect
(the current explicit failure path is designed to prevent this).

Deadline case actual worker born inside within2s, ready marker
then deliberate 5s sleep. Deadline cleanup reaps worker before
defer, borrowed reader live, explicitly drained afterwards,
original timeout message "did not finish within 2s" retained,
outer errdefer then defer, tokens1; stdout identical split
except `primary=deadline`. No use of process timing as success
criterion; only actual deadline result and readiness/liveness.

Foreign evaluator authority actual two par-map workers each try
existing opaque outer handle: wait, cancel, wait list, wait_any,
wait_ready, wait_timeout each returns Err, local owned /bin/true
runs/waits successfully; outer handle still live then owner
cancels it. Actual stdout "foreign-refused local-completed
outer-live". This reproduces the real resource ownership
guard under this harness; does not grant filesystem authority
to child or test Landlock. Closed ProcessHandle construction and
local use-after-release checks prevent those direct misuses,
alias consumption remains runtime (not static unique linear
typing). Lifetime of returned/assigned aggregate verified.

## Decision

**Conditional source simplification, no language or product change.**
Existing lexical activities ownership can remove redundant explicit
worker cancel loop only if worker-owned scope actually ends before
token reconciliation and token reader requests deliberately remain
outer-owned/borrowed; preserve checked primary error, reader drain,
and exact defer/errdefer order. Auto cleanup is not an authority-
agnostic transaction rollback; it cannot know a reader took a
jobserver token before finishing. Real run_tasks also tracks
multiple dynamic requests/held tokens, peer subprocess groups,
completion indices, early signals and stamp publication; full
error paths, cancellation races and actual scheduler pin not covered,
including return_tokens failure replacing primary, partially
acquired tokens, worker descendants and token loss by a tool.
Do not apply mechanical cleanup removal or infer general
liveness/cancellation/lock/closed-fs proof. If Buildlib owner
chooses future simplification, keep explicit drain and separate
lifetime phase, actual existing token conservation and failed
stamp tests plus adverse cancellation/early-output controls.
Current language idiom sufficient for this narrow explicit scope
separation; no new syntax, API removal, issue or production patch.

## Reproducibility

[Assets](assets/lab99-jobserver-scope/) exact prereg frozen original
source, check-only correction separate and expected bytes,
Buildlib helper/source pin manifest and combined main.xsh.
Private scratch per mode/route, selected published XSH and xsht SHA,
LC_ALL=C, XSH_MODULE_PATH=source, XSH_PREPARED_CACHE=off,
private HOME/TMPDIR, PATH=/usr/bin:/bin. Original main+child
check-only `xsht check --format json NAME.xsh`; negative files
check only including corrected with. Then `xsh main.xsh --
MODE ROOT XSH_BIN CHILD_SOURCE` with 30s wall watchdog,
owned child marker waits and own <15s fallback. Fresh ROOT per
run, same source and argv for default and forced frames, no
real credentials or references. Compare exact stdout/status/stderr
and private token / ready/release/done marker hash+size with
frozen expectations. No PID or private path in receipts.
Raw ledger stores 88 exact stdout/stderr/status/comparison/marker
files deduplicated losslessly, verify_receipts.py checks full raw
hashes and outcomes, original parse and corrected checker diagnostic.
Source/original manifest and final evidence manifest verified.
