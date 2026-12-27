# LAB-68 preregistration: typed reactive fleet list

[Task](../../../docs/research/LAB-68-fleet-reactive.md), beyond LAB43.
Freeze fixture, independent oracle, processor and patch checks before
candidate execution. No production changes or actual Stats data.

## Actual current architecture

Stats master 99f8ce86a4dc624284400dd39efa9d8c49d1efe8,
cloudflare/src/client/pages/FleetPage.tsx blob
23e28554a61623e33974fc02fdac700e9a06085a: matching memo filters chosen
status + trim/lower search by name/id, placement memo splits online
roots, guests under matching online parents, and away hosts. Sorting
uses name tie-break, missing metrics always last in either direction;
page size10, current page clamped to computed count. Search/status
toggle resets page1; parent guest expansion in a signal and
distinct keyed For instances for root, nested guest and away rows.
Status counts are based on all hosts, not search results. Actual sort
effect deactivates prior async callbacks, retained data on failure via
loadFleetMetrics/rows and status notices. cloudflare/src/client/queries.ts
blob 421fedfbaeb36e50f15c1738cfdc70b88ab1e220 implements
createRefreshRetention/loadQuery: same-key settled previous data survives
failure, aborted callbacks not used. Actual consumer source read-only,
no server/API/browser/network execution.

This pilot fixes a narrow *logical list* model with preclassified
status, names/IDs, optional CPU metric, guestOf parent (only one
level in admitted input), name ascending and CPU descending. All
names ordered using nonambiguous chosen fixture ASCII names and
name tie-break, not claiming general JS Intl locale collation.
Search/selected statuses, guest placement, page clamp and all-host
status counts follow these source contracts. Simplified logical
HTML article/summary/notice, not actual Solid DOM, scale, network
rate or chart rendering. Refresh event model is a deterministic
single snapshot generation with active-generation cancellation,
same-data retention on failure and stale response suppression,
*inspired* by actual active/retention behavior; no claim of full
concurrent Stats query lifecycle parity.

Exact released XSH4201 4201fdd5ccafb958839a81aa25558a671ed31d9c,
x86-64 Crabc xsh SHA
67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht SHA 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
No compiler build. Lab base 3e9b0f2b4bc2803b8e4b96da2baae9f4e85fe7fc.

## Hypothesis, independent reference, admission

A small typed dependency graph can skip some full computations while
preserving exact output and state/effect ordering. The actual candidate
maintains matching/place/sort/page/count cache keys as exact encoded
projections of required input fields; typed state, hosts, transitions,
placement, items, node and patch payload records carry meaning. Full
path derives from empty cache on every event, independently crossed
with Python reference which directly computes all stages (no candidate
cache/patch algorithm). Candidate compares full nodes and emits logical
operations. Independent Python patch replay maintains logical instance
IDs, requires retained region-qualified keys never remove/reinserted,
verifies exact final ordered node and escaped markup bytes under every
event. Distinct root, guest and away regions deliberately allow
remount when a host moves between regions; no actual browser DOM identity
or focus assertion. Duplicate host ID, invalid page must reject
atomically, old state/cache retained, no patch. Deterministic logical
effect records request/cancel/commit/error/stale/reject order; no actual
network or host effects. Stale/rejected events must produce no
publication. Inputs are private synthetic examples, not real hosts.

Frozen independent reference.py generates input.json SHA
3a67fa7690f11d222e784b528172bc9243a7aec6592dc22b578a3afdecb14cb5
and oracle.json SHA
5d96a13c62eb02ddf52d437d8086507de7446c0f3c8555ebd49e79af9caee67f.
Initial 12 online roots, two attached guests, two away hosts,
missing CPU, hostile escaped name. Over 30 deterministic transitions:
initial generation, open guest, update visible metric, update offscreen
metric unchanged sort, CPU ranking and second page, metric crosses
page, guest-only search and promotion, status selection, name sort,
parent goes offline, overlapping requests and stale completions,
retained snapshot failure with adversarial error string, duplicate ID
rejection/recovery, clamped page, empty filter result, shrink/grow
with requested page clamp, invalid page. No trailing real API calls.
Input snapshot valid hosts have unique IDs, nonempty id/name, no slash
in id, admitted statuses and optional CPU within range. No general
cyclic/multilevel guest topology, URL, arbitrary HTML, JS/CSS,
browser sanitization or other metrics.

## Evaluation and disproof

- Actual frozen XSH reactive.xsh: check with xsht cache off, then run
  mode normal using input.json read only in private scratch; same
  release normal and forced frames, compare exact output/status. Each
  event report includes reference-independent state/patch/ordered
  counters, full_equal. Independent verify.py rejects incorrect
  transition/order/status/escaped bytes, patch replay, preserved
  logical key identity, or publication after rejected/stale input.
- Recompute measurements are exact counts *within this model*:
  invocation counts of filter, placement, sort, page, counts;
  row/summary/notice serialization calls. Track index_items,
  key_items (projected records/IDs actually checked for key generation),
  view_items even for unchanged events. This model still constructs
  keys and views and compares lists/map entries; patch algorithm is
  simple, worst-case quadratic. No throughput, allocation or wall
  speed benchmark; no claim this beats existing Solid. Require any
  work reduction to be accompanied by complete verified correctness
  and explicit cost limits. Candidate can fail to show work reduction.
- Mutants, exact same fixture and executable mode:
  sort omits CPU metric in sort key, row reuses old HTML just by key,
  recreate removes/reinserts all logical instances each event,
  escape omits ampersand escaping, epoch deliberately bypasses stale
  generation guard. Validate each independently; expect the stale
  sort and row and escape to fail exact logical-view, recreate to fail
  retained-key identity despite final bytes, epoch transition/effect
  mismatch. If a mutant survives, report; no oracle weakening.
- 1 checker and 12 maximum actual runtime arms (six modes × normal/
  forced), 60s each, eight CPU minutes. Check-only prior to execution.
  No unsupported fixture repair without new precise registration,
  preserve failures, no model, real consumer execution, API/browser
  calls, host device, backend change or core build.

Decision: if match and meaningful observed projection reduction,
consider existing typed XSH library-level explicit dependency keys,
keyed patch and transaction primitives for a real frontend pilot only
after independent full consumer/browser qualification. Do not invent
generic reactive language, native DOM or frontend framework. If model
fails or work reduction marginal, hold/reject; no speed or browser
claims without separate evidence.

## Supplemental registration: output record syntax only

The original candidate check rejects before execution at line304:108:
an abbreviated constructor-style field patches: was used in a record
literal, causing expected expression and closing delimiter recovery
diagnostics. Parent approved prospective one mechanical correction:
patches: patches in the output record only. The original candidate
and diagnostic are retained; every input, oracle, stage, patch, mutant
and counter is unchanged. Check exactly this corrected source before
any runtime. If a new error occurs, stop affected run and preserve it.

Second check rejects the reserved patch standard-module shadow and
two places where Map.get yields Result rather than Optional (and the
consequent nested Result mismatch). Parent approves the exact intended
missing-key recoveries: index.get(id) ?? null and
prior.entries.get(i.key) ?? null, preserving branches already checking
absence, and rename the owned helper patch to diff_nodes at declaration
and its single call site. No changes to the frozen oracle, fixtures,
keys, stage graph, candidate arithmetic, mode, ordering or counters.
Both earlier failures preserved; check corrected-2 prospectively.

## Results

Original prereg b3f6f21de90449f370891bba5f0ae87dd0d2d4aa froze
35 events, independent Python full oracle and XSH candidate before any
checker run. The initial check failed at report record syntax.
Prospectively approved correction 17fa9ec847c859ca60bb4fabf11887a203880c98
resolved it, then check failed named helper/module collision and Map.get
Result-versus-Optional assumptions. Prospectively approved correction
120f24f36153b6b10c227292237fb77fee0b7bbf recovered absent map keys to
null at the two existing optional checks and renamed the helper. Exact
corrected-2 checker exits0. All earlier fixture diagnostics remain
archived and source unchanged except these approved corrections.
Oracle/data/verifier, mode semantics, cache paths and patch algorithm
did not change. No candidate compiler, product change, model, real
consumer/API/browser/device, or host effects.

### Actual reactive projection and patch oracle

All 12 actual XSH arms (six modes times default/forced) finish exit0,
35 JSONL event records each, empty stderr; every default and forced
trace pair was byte-identical. The normal model verifier passes in both
routes: all independent Python expected event statuses, ordered logical
effect records, keys and escaped HTML bytes equal the XSH output.
The per-event independent patch interpreter validates exact final
nodes, index/key operations, retained logical instance identity, and
no publication on stale/rejected transitions. The in-language full
derive-from-empty-cache path also equals all 35 candidate node arrays;
independent reference prevents mere self-comparison from serving as
the oracle. Normal exact raw stdout SHA-256
42507cdf1912285e3bb0540e1e87691dc846bb2e654ecfc880225e6c15e4f1ac.

Measured work in the actual model:

| Operation | Incremental calls/items | Full recompute calls/items |
| --- | ---: | ---: |
| Matching projection | 11 | 35 |
| Guest/away placement | 11 | 35 |
| Root ordering | 14 | 35 |
| Page clamp and selection | 17 | 35 |
| All-host status count | 5 | 35 |
| Total stage recomputations | 58 | 175 |
| Logical fragment serializations (rows + summary/notice/pending) | 98 | 369 |
| Index inputs | 522 | 522 |
| Projected dependency key inputs | 2230 | 2230 |
| View items constructed | 369 | 369 |

This is 117 fewer stage recomputations (66.9%) and 271 fewer
serializations (73.4%) for the exact 35-event workload; it is *not*
66.9% or 73.4% runtime savings. Both paths still assemble index inputs,
encode/compare projected keys, construct view items, inspect old
entries and generate patches. The measured key input count counts
records/IDs included in the actual key construction, not CPU or
allocation overhead; comparisons/encodes, map reads and patch index
scans also cost work. The simple patch algorithm has quadratic worst
case, and the experiment deliberately also runs independent full
projection on every event for qualification. No timing/allocation
claim or comparison to browser/Solid performance.

Normal patch stream: 83 inserts, 77 removes, 12 moves, 15 updates.
Logical retained keys never remount through reorder. Selected
discriminating stages and exact transition effects (zero-based events):

- 2 opens the attached guest while filter/place/sort/page/count
  stages all unchanged; render two fragments, two operations.
- 4 visible CPU update under name sort renders one of 14 logical
  items, no projection-stage recomputation. 6 offscreen CPU update
  renders none of 14, emits only pending indicator removal.
- 7 CPU sort changes sort/page, not filtering or placement.
  10 changed metrics under active CPU sort update ranking/page
  despite unchanged match/placement/counts (render one of five).
- 11 guest-only search promotes guest to standalone root when its
  parent is not matching; status/filter view 13 shows away-only.
  17 parent offline transition changes placement; distinct region
  keys deliberately remount when a logical host changes keyed list
  (not a browser observation).
- 19 active generation6 cancellation before request7, no logical
  patch. 20 stale success6 and 22 stale failure6 publish zero
  patches; 21 active failure7 retains host rows and emits a single
  escaped warning plus pending removal. 24 duplicate-ID snapshot
  rejected with zero publication and prior pending state retained;
  25 legitimate recovery completes8, removing pending only.
- 26 page99 clamps to available pages, 27 empty search result,
  31 shrink clamps page and 33 growth restores requested page
  (actual chosen model semantics). 34 page0 rejects, no changes.

All source-derived subsets and transaction outcomes, complete
escaped summary/name/notice bytes and ordered logical patch outputs
are in the oracle and trace. Names/host IDs are synthetic, no actual
consumer data. Preclassified status and fixture-stable lexical names
are intentional; no general locale collation proof.

### Independent mutants (actual execution, no oracle changes)

Every intentionally broken mode itself exits0, but independent
verification exits3 in both routes. Exact failures:

| Mutant | First divergence | Actual defect exhibited |
| --- | --- | --- |
| sort | logical-view event10 | omits CPU metric dependency, stale ranking/page |
| row | logical-view event1 | key-only HTML reuse ignores changed view payload |
| recreate | identity event1 | removes retained summary key, remounts all nodes |
| escape | logical-view event1 | fails ampersand escaping on adverse fixture name |
| epoch | transition event20 status | accepts stale completion |

The recreate mutant's *all 35 event statuses, effects and final
logical nodes* exactly equal independent expected and in-language
full_equal is true; only the patch identity oracle exposes the
unnecessary removal/reinsertion. Its defect would be missed by a
final markup comparison alone. This is logical keyed-instance
preservation, not browser physical node/focus/interactivity evidence.
All other mutants fail a specific actual semantic or transition
difference. Full raw mode trace hashes (normal equals forced):

- normal 42507cdf1912285e3bb0540e1e87691dc846bb2e654ecfc880225e6c15e4f1ac
- sort 041c95b046f1ac4202c753eedebfe82a2f180a3973436d451a5eadfe339623c7
- row b48de704c97aaad4fca384fbfa8608171abe4f09e6054c81b7a232e3cc4aceaa
- recreate 772227c2305f595c1e54fdc3d9c95a97f20564004c9d24ba13aada8543bd1315
- escape 0fc81ab9f07ab4aab899145c0a206dd15f1d0002641a21990dc9affc090624ca
- epoch b75ca08d824c4eb731090c7031aca225cd7cef28fa4a5dd53e42aafcffb96038

## Decision and bounded architecture handoff

**Refine a library-level experiment**, not new language syntax or a
generic reactive runtime. Typed XSH records, pure state transitions
with explicit validation/effect commit, contextual raw-at-sink
escaping, explicit projected dependency contracts and region-qualified
stable keyed patches are sufficient for this substantial deterministic
FleetPage-like logical view. Real work skipping is demonstrated
in stage/serialization counts while retaining independent oracle,
identity and transaction semantics. The existing prototype's eager
key materialization and simple patch scans are explicit costs:
before proposing actual consumer adoption, use real scoped component
qualification, measure end-to-end elapsed time, memory, bytes and
DOM operations against existing Solid on identical state/event
traces, and investigate cheap revision/dependency tracking and
linear keyed diff only if measured bottlenecks warrant. Retain
full recomputation oracle and adversarial error/identity tests as
independent controls. No recommendation to replace whole browser
stack or assume new compiler/frontend architecture on these counts.

Scope limits: one deterministic list component model inspired by the
current Stats source, not source translation/equivalence proof of
FleetPage. Preclassified statuses; name ascending and CPU descending
only; one-level guests, controlled names/IDs; no actual APIs,
streaming async runtime, concurrent enqueue, actual refresh cache
controller, client router, cursor/focus, accessibility, DOM, browser
performance, client JavaScript, charts, CSS, GPU, device,
access-control or security qualification. HTML only fixed escaped
text and quoted attributes with controlled region and IDs; no script
or arbitrary URL/markup context. No author/model throughput
measurement. No production integration or issue filed.

## Reproduction and exact evidence

[Assets](assets/lab68-fleet-reactive/) contain frozen independent
reference.py, authored input.json, oracle.json, actual XSH processor
original and both corrected copies, independent patch verify.py, all
checker and verification statuses, per-event-counters.tsv, raw
stdout/stderr checksum ledger, and full exact JSONL output per mode
compressed losslessly with deterministic gzip. Each forced-mode trace
was verified byte-identical with its corresponding default before
archiving (both raw digests preserved, one identical copy compressed);
there is no omitted differing output. Check diagnostic scratch path
only normalized; prereg manifest verified unchanged. Final
SHA256SUMS digest
51307cd0025dc0d137d849baf7d9677056435a46ff274cc3d3843689dfb6bcaa
(86 entries; verified). Independent reference.py verifies the frozen
oracle without executing candidate or product.

For replay verify pinned binary and prereg manifests, copy the exact
corrected-2/reactive.xsh and input.json into private cwd, run
xsht check --format json reactive.xsh with cache off and private
XSH_MODULE_PATH. The two original invalid syntax/type checks are
retained, not runtime inputs. Run xsh reactive.xsh MODE with cache
off, default and XSH_INTERNAL_TEST_FORCE_FRAMES=1, 60s bound for
normal/sort/row/recreate/escape/epoch. The only input read is the
authored fixture; no actual web or consumer. Feed each JSONL output
to the unchanged verify.py beside frozen oracle.json. Accept normal
exactly status0, mutants expected verifier status3 and documented
first divergence; compare actual output bytes, not stage/time.
