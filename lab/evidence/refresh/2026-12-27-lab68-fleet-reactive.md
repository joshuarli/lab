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
