# Prepared-host execution packet (NOT executed in this environment)

One purpose: render the **actual** Stats Solid FleetPage, then compare
overlapping settled logical behavior to previously independently
qualified XSH component projection. Do not implement a TS clone of
place/filter/sort or another XSH synthetic oracle. Do not claim
product replacement from this isolated test.

## 1. Exact environment and source

Use isolated authorized larger Linux host (Threadripper or disposable
guest with working network namespaces). Clone exact Stats SHA
99f8ce86a4dc624284400dd39efa9d8c49d1efe8 in fresh scratch. Verify
all paths/versions listed in stats-source.tsv and clean tracked source.
Restore exact root Node26.13.1, pnpm12.21.0 and locked workspace
dependency closure; do not use executor Node24, pnpm11 or alternate
Solid. Owned fleet Node release and candidate Chromium release
metadata in artifact-screen.json; verify actual archive/manifest/
acceptance bytes and target/runtime closure before use. Exact
Playwright 1.65.0 package embedded browser manifest/expected revision
must be inspected from frozen dependency closure. Only use an
already approved prebuilt browser compatible with that tool and
its launch options; do not assume owned Chromium156.0.8078.79-r3
is compatible merely because release exists. Resolve actual
browser executable path and SHA, version, startup/route/DOM
capability under offline containment; if cannot, stop rather than
fallback to system Chromium or silently disable sandbox. Exact
pinned toolchain install/build setup outside this packet requires
existing authorization, no network during tests.

Before browser or build, execute both real repository gates:
```sh
make node-ready
scripts/offline-run.sh true
```
Both must exit0. Current host fails both; do not bypass. Work with
private HOME/TMPDIR under authorized scratch .work/tmp, cleared
Cloudflare/CF, Stats/service tokens and irrelevant credentials,
LC_ALL=C, approved pinned PATH. Run build/test via existing
scripts/offline-run.sh, using only local cached dependencies.
Do not run deploy, captured replay, external services, actual data,
or asset downloads. If dependencies not already materialized but
an authorized complete offline store exists, use only
`pnpm install --offline --frozen-lockfile` inside offline guard.
Use repository actual
`pnpm --filter @stats/telemetry build:all` to create matching local
assets and its worker-static browser fixture; retain exact lock,
build receipts and asset tree hashes. No TypeScript bundle stand-in.
No source writes to real repository; only fresh disposable clone.

Use actual test fixture `cloudflare/test/ui/fixtures.ts` static server
branch (not node.spec.ts or local-stack.spec.ts); it calls
ensureBuilds(["stats"]) and openAssets then serves exact built assets
on random 127.0.0.1 port. Original Playwright config testDir
./test/ui, desktop Chromium, 1280×720. In scratch only create config
overlay based on exact pinned cloudflare/playwright.config.ts:
preserve project/viewport settings, explicitly set approved verified
Chromium executablePath in project launchOptions, fixed locale
en-US, block service workers so routing is authoritative,
workers1/retries0, no traces/screenshots containing real data.
Record overlay bytes. Do not weaken app/browser protections.
Run selected existing synthetic lifecycle tests first, as:
```sh
scripts/offline-run.sh pnpm --filter @stats/telemetry exec playwright test \
  --config lab93-playwright.config.ts test/ui/lifecycle.spec.ts \
  --project=desktop --workers=1 --retries=0 \
  --grep 'fleet refresh reports a row failure|fleet requests /system only on mount|virtual machines stay folded|fleet metric sorting loads every matching|fleet metric sorting reports an off-page|list refresh retains fleet content'
```
The exact config path is relative to cloudflare script cwd; confirm
test discovery/`--list` after overlay before executing. Do not select
captured replay or external deployments. Adapt only approved tool
paths, not selectors/oracles. Record selected test IDs/results,
unexpected request ledger/errors; fail on skipped/unexpected test.

## 2. Actual route setup and test-side adapter

Use exact lifecycle.spec.ts helpers source (local test-only extract):
NOW, createGate, hostBundle and fleetBundle;
fulfillHistory from history-route.ts constructs **actual binary
API history protocol** through existing support/history.ts encoder.
Do not fake DOM or replace live query code. Keep helper source identical
except intentional synthetic payload fields noted below. Copy one
new test in disposable clone cloudflare/test/ui/lab93-fleet.spec.ts,
using `import {expect,test,type Page,type Route} from "./fixtures";`.
Fixture receives page and serverOrigin. Install a global route before
goto; all HTTP requests must be same exact static origin. For API
routes explicitly fulfill only synthetic host listing, known host
system/history, capabilities and services; all unexpected
API or non-origin request abort + record as test failure. For
ordinary static asset requests allow route.continue only exact
fixture origin, read-only GET/HEAD. No service workers, no service
credentials or authorization headers; no user network.
If source actually issues an unexpected route, record and inspect
actual source before accepting new synthetic route, no blanket API
success/empty fallback. Existing lifecycle installBaseRoutes and
replay capability mock source identify actual shapes.

API synthetic input is **exact prior authored LAB76 regression-input.json
and large-input.json**, read locally from Lab; snapshots only use
accepted complete events indicated by checkpoints.json or intermediate
valid ones in exact order. Map each authored id bijectively to API
hostId `h_` + UTF8 bytes hex right-padded to exactly32 hex digits
(all admitted fixture IDs are short ASCII; assert no collision and
reverse map). Set guestOf mapped parent when nonnull; copied name
unchanged, createdAtMs=NOW-86400000. Set revoked, online,
lastReceivedAtMs and `freshness:{state:...}` explicitly to represent
desired model label per actual api.ts:decodeHost -> status.ts:statusFor:
online/reporting, stale/stale, offline/offline, unknown/unknown,
no samples/awaiting-first-observation, revoked=true. Do not use
online=false + old timestamp as offline: actual fallback is stale.
Do not include retired host (model lacks that state). No real host
identity. Mock /api/v1/hosts/*/system as existing test valid
Synthetic EPYC 16 threads response. Exact fleet history payload
shape from lifecycle hostBundle/fleetBundle, same 16 cpuCount for
all hosts; set synthetic constant cpu.user=model integer,
cpu.system=0, idle=100-model percentage, iowait/steal=0.
Actual cpuUsed adds user+system, machine.headline CPU sorts
occupied cores = (percentage/100)*16, thus same ordering for this
fixed-core subset. Null CPU: do not coerce to zero. Before including
large null-metric sorting, separately qualify actual encoder valid
summary with absence of CPU group and real machine.headline
undefined in existing actual component; if unsupported, record
that subset unqualified. Regression name-sort hidden h12 has null
initially and should not request it; after event6 h12 has88 and
all roots measured before CPU sort. Away host metrics not requested
and not asserted. All actual histories local encoded, no live reads.

Freeze virtual clock NOW using existing page.clock.install; ensure
automatic interval ticks do not race authored explicit refresh,
e.g. pause advancing clock or account for extra ticks explicitly.
Tests must settle via locators/poll on actual pending, responses,
aria-busy and metric content, never sleeps/DOM rewrite. Every
manual refresh updates route snapshot and history data **before**
clicking actual Refresh; record host request and visible history
response as completed (do not pass unchanged keys before refresh
actually settles). Avoid automatic timer calls in matched trace;
separate existing tests qualify interval behavior. Gate closures
release in finally; no unowned processes or state.

## 3. Extract and compare actual overlapping projection

checkpoints.json is static extraction from frozen prior independent
LAB76 oracle, itself validated against actual XSH library in LAB88;
not a new expected DOM simulation. Each entry records exact event
index, target table/away ordered keys, name/status/integer CPU,
guest count/expanded, abstract summary and presence of notice.
Read both fixed input event lists and checkpoint file; never generate
expected from actual component or reimplement place/sort in test.

At every admitted settled event read actual
`page.getByRole("table",{name:"Fleet hosts"})` tbody rows in order
and first-cell host link href route id. Map back to authored id;
region root vs guest via actual .trend-guest on first cell, whose
parent is preceding enclosing root's id, assert known guestOf
relationship. Arrow/fragment rows transient loading must settle;
actual count and ordered keys must exactly equal expected table.
Read actual `getByRole("group",{name:"Hosts not reporting"})`
links in order and map away/id. Missing group/table is empty only
if expected empty. Validate names as displayed text from EntityCell
link / away link's direct text before cell-note, guest indicator
`guest, already counted`, actual .trend-guests count label and
aria-expanded. Compare status through actual online marker title
and away .cell-note leading exact label (ignore actual formatted
age). For measured visible nonnull CPU assert actual CPU percent
text in .trend-end and same integer after UI formatting; do not
assert away CPU or null without separately admitted history shape.
Compare sorted key order only in exact name ascending / CPU
descending, controlled ASCII/numeric names and all-equal cores.
Use actual status chip button label plus .chip-count and aria-pressed
when toolbar present; absent chip with zero count may be omitted
by implementation, search/chips absent when allTotal≤10 and
unfiltered. Check actual page controls when visible and ordered
root count; parsing abstract summary text is for reference only,
not expecting product DOM text to match synthetic summary.
Fixture adverse name zeta&lt;&amp;&quot;' expected literal text,
verify no interpreted element/script injection (limited literal
text regression, not general XSS qualification).

Identity: keep actual DOM element handles (root/guest tbody tr
or away anchor) for prior key; for every retained same-region key
overlap compare same actual node object (e.g. page.evaluate with
previous/current handles and JS strict equality), not only
isConnected or comparing innerHTML. Removed then reinserted
must produce distinct DOM object, old disconnected. Do not require
identity across role change guest→root or root→away, or page
unmount/reinsert. Record per-event expected/observed key list,
retained/removed/inserted keys, actual identity check, order,
name/guest/expanded/status/metric, request route+completion
and any mismatch; no generated HTML expectation override.

## 4. Primary concrete event sequence

Use regression 35 trace as first gate; initial actual default
sort is SIZE, not model NAME. After mount click Host exactly once
from size to ascending; assert aria-sort then compare checkpoint1.
Event2 Show 1 guest under h01 (token from mapped host id);
checkpoint2. Update route to snapshots4 then6 and click Refresh
separately, wait actual refresh settlement; check checkpoints4/6,
new visible percentage and retained identity, hidden model h12
CPU change no premature root render. Event7 switch CPU from name
by **two clicks** to descending (new column starts ascending, verify
aria-sort), allow full matching history load and settled aria-busy
false; all roots have known metric now. Event8 Next page, compare
ordered rows. Event10 refresh snapshot, compare page2 metric
reorder. Search guest-one event11 (guest promoted because parent
not matching); clear event12. Toggle offline event13 then14;
away group only when selected, restore prior order. Switch name
ascending event15. Refresh status/guest promotion snapshot17.
Compare distinct region identities and retained keys. For event21
collapse model's two pending epochs/stale event20 into **one actual
host-list refresh failure**, history gate may remain deferred as
existing list-refresh retention test; assert retained visible
keys/instances and warning exists (not exact model text, actual
API error is formatted). Restore positive snapshot25 with manual
Refresh; warning clears and retained view exact. Do not send
invalid duplicate snapshot24 (model rejects, actual API parser
does not guarantee same policy). Use search nothing matches event27,
clear event28, Next page event29 (skip direct page99 event26,
unavailable UI action but search resets page anyway).
Refresh shrink snapshot31 then regrow33; compare real clamped
visible page, preserve actual identity rules, if regrow differs
because actual UI resets requested page then report intentional
or unmet semantics, don't edit oracle. Invalid event34 page0
not available; exclude.

Separate actual existing lifecycle cancellation tests require
off-page history fetch, cancellation when sort switches, stale
completion not publish, actual error notice and recovery. Do not
declare internal modeled request epochs/effect strings equivalent
to actual Promise/AbortController behavior; report actual cancellation
requests, stale result nonpublication and retained content separately.
Only advance to larger 109 checkpoint packet after small actual
parity. Replay valid authorized snapshots/events in sequence;
skip direct page99 event52 (search reset53), malformed duplicate77,
stale/double epoch73/74 and invalid79–81 with explicit separate
actual lifecycle tests for cancellation/failure. To assert large CPU
sorting, first demonstrate correct actual undefined metric fixture
for null; if not supported, compare large name-sorted portion
through event37 only, no invented zero. Large event50 stable tie
reorder, 68/70 delete/reinsert key, and 92..106 guest CPU-only
updates are important checks after metric fixture admission.
Treat event75 as actual one failure retention and 78 recovery
(not model epoch mapping). Any other mismatch/unsupported path
remains logged rather than silently remapped.

## 5. Honest acceptance and deliverables

Require actual existing selected lifecycle tests plus new real component
test, exact pinned source/asset/browser verification, allowed routes
only and actual unique key/node identity, status/filter/order/page,
refresh retention/cancel and no stale publication for admitted
subset. Retain actual output per checkpoint, exact XSH expected
projection, browser logs, request/abort receipts, first failure
and supported/unsupported matrix; independent review of actual
evidence. Any unrun step is unqualified (including toolchain or
namespace blocker), no fabricated screenshot/DOM/test counters.
Explicit non-overlap: whole Stats frontend, default size sort,
name descending, CPU ascending, other sort columns/charts/capacity
aggregate/layout/focus/accessibility, real timer semantics,
asynchronous data integration/warnings, missing/retired sources,
exact arbitrary Unicode locale collation, validation of malformed
API snapshots, literal model effect logs, actual service auth,
browser/physical device performance. No production merge or
language/framework recommendation from this packet alone.
