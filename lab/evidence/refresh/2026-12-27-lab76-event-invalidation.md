# LAB76 — preregistration

Consumer source: current Stats FleetPage.tsx blob
23e28554a61623e33974fc02fdac700e9a06085a and queries.ts blob
421fedfbaeb36e50f15c1738cfdc70b88ab1e220; both still identical to LAB68's
pinned Stats commit 99f8ce86a4dc624284400dd39efa9d8c49d1efe8.
Actual source computes matching, placement, sorted roots, page and all-host
counts; guest/away and keyed root rendering; same-key refresh retention
with aborted callback guards. We model only these logical contracts, not
Solid/DOM, JS locale sorting, service transport, or async scheduling.

Pinned comparison: LAB68 corrected-2 XSH reference cache program and
unchanged independent Python full oracle/patch replay; exact published
XSH4201 Crabc x86 Linux, SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d.
Existing 35-event corpus must pass unchanged. New independently authored
large fixture uses 108-host snapshots, mostly sparse visible/offscreen
changes, filters, page, grouped topology, stable ties/order, delete then
reinsert, stale epochs and transactional invalid snapshots, plus dense
shrink/regrow. Generate the frozen oracle before candidate implementation.

Design: accepted replacement snapshots must be read/validated (the real
API does not prove trusted field-level deltas). Maintain persistent typed
index via exact field comparisons; only changed records or removals update
it. Track ordered identity plus filter keys, topology, names, CPU, status,
row changes and UI/event signals explicitly. Stage dirty propagation must
be conservative across dependencies. No full key serialization per
transition; no index rebuild for unaffected UI/async/stale events, and
no row payload work for known offscreen metric-only events. Allow full
stages on genuine structure/sort/order change. Logical fragments and
patch identity keep same LAB68 contract. Explicitly count snapshot reads,
old ID scans, index writes, field changes, row/structure scans, serialization,
and any remaining whole projection/patch scans. Do not pretend counts are
CPU or allocations; no runtime speed claim. Compare actual LAB68 baseline
on both same data sets and pinned release. Record worst dense refresh case.

Acceptance: independently verify exact status/effects/order/fragment bytes,
patch application and retained instance identity on every event, both normal
and forced interpreter. Explicitly count and require zero key serializations,
no full index rebuild on noncommit and zero row payload materialization on
known offscreen CPU-only refresh; candidate combined counted dependency
work (snapshot and ID reads + index writes + stage input/row work) must be
reported against LAB68 key/index/view work, not hidden. If bookkeeping
outweighs scans bound/reject. Deliberate mutants for omitted hidden CPU
sort dependency; deletion/reinsert stale index/identity; stale revision;
incoming order ignored, and row payload invalidation omitted must fail
independent oracle (no changing frozen sample). All actual source and
outputs kept portable, exact failures retained. No product changes,
models, held-out work, browser, services, real author/consumer execution
or new language syntax. No new Rust/core build.

## Registered follow-up arm — root-only metric dependency

Initial frozen candidate 7e05ce108d90b66f8c1d7e094b0f6925457c63c9 and
original baseline both passed all 35 and 109 events, default and forced
interpreter. All five preregistered mutation arms were rejected by
independent validation. On the large trace initial candidate actually
performed 33 sort and 38 page computations vs LAB68's 24 and 27;
the final eight guest CPU-only writes trigger unnecessary sort/page
body recomputation even though guest is not a sorted root.

Before the second arm's implementation/run: add a persistent typed
root-membership map, rebuilt only when placement computes (count
every root entry inserted), probe only a CPU-changed signal when
CPU sorting active (count every probe). Name/structure/filter/sort/page
dependencies unchanged, root membership sourced from previous proven
placement (if placement changes sorting is already dirty). Keep row
payload update for visible guest, no scanning full root keys.
Other fields, transition, patch and independent oracle unchanged.
Require exact 35/109 parity normal/forced, all five existing negative
modes rejected both routes, eight guest CPU changes do not cause sort/
page recompute. Count root membership maintenance and probe work
explicitly. Preserve initial candidate source and all receipts,
including extra conservative recomputations; this arm is not a
retroactive change to the original acceptance.

## Results

Exact prereg 784964d9e62175d2c81aa5f95040bfab5e1fe8b8, initial
implementation 7e05ce108d90b66f8c1d7e094b0f6925457c63c9, root-only
follow-up prereg 2a4c19e1f826d1320eea70d55f5a25525bc743fb.
Frozen input/oracles verified unchanged. The new dataset has 109
events, 108 valid hosts (109 in duplicate-ID negative), including
80 roots, 20 guests and 8 away hosts. Previously authored 35-event
fixture unchanged. Exact release default and
XSH_INTERNAL_TEST_FORCE_FRAMES=1: all 12 positive runs (2 datasets ×
3 arms × 2 routes) exit0 and independent verifier exit0. All 20
mutant runs (2 candidates × 5 mutants × 2 routes) execute fully
exit0 but independent verifier exits3 at precise first divergences:
sort event40; deletion event68; epoch event73; order event50; row
event7. Both routes byte-identical for each arm including mutants.
The original mistaken `xsh check` launch exits2 and is retained;
the actual `xsht check` passes both candidate sources without errors.

All three normal arms emit exact same transition statuses/effects,
ordered HTML fragment bytes, patch lists and retained-instance
semantics per event; actual in-XSH full differential true throughout.
Independent validator replays patch indices, tracks retained instances
and prohibits publication on stale/reject. Deletion event68 removes
root/h002 and its two guest-region keys; event70 inserts new root/h002
and distinct guest keys after absence, including changed markup.
Reorder-only event50 has no record updates yet changes tie ordering.
Stale epoch73 and duplicate validation77 do not publish or reconcile.
Repeated accepted snapshot78 reads 108 incoming/108 prior IDs but
writes zero host records and recomputes no stages.
Offscreen event5 CPU update name-sorted requires one host update,
no stages, one unchanged header item, no body materialization,
no serialization; pending removal only. Visible event7 changes one
row and serializes only it. Twelve offscreen events meet same gate.
Dense shrink83/regrow85 each replaces 85 host-index memberships;
all relevant stages recompute, not a zero-cost event.

| Counter (large, 109 events) | LAB68 | explicit | root-scoped |
|---|---:|---:|---:|
| Full index entries rebuilt | 11492 | 0 | 0 |
| Incoming snapshot records visited for reconciliation | — | 4234 | 4234 |
| Prior IDs visited for deletion | — | 4126 | 4126 |
| Incremental host index updates/removals | — | 313 | 313 |
| Typed field/membership signals | — | 313 | 313 |
| Signals traversed | — | 329 | 337 |
| Encoded dependency projection items | 50810 | 0 | 0 |
| Filter / placement | 17 / 16 | 17 / 18 | 17 / 18 |
| Sort / page | 24 / 27 | 33 / 38 | 25 / 30 |
| All-host counts | 9 | 8 | 8 |
| Counted stage input items | not instrumented | 6423 | 5703 |
| Body rebuilds | not instrumented | 44 | 36 |
| View/row payload items (includes header) | 2233 | 954 | 796 |
| Fragment serializations | 284 | 284 | 284 |
| Root membership map entries inserted | — | 0 | 1091 |
| Root membership probes | — | 0 | 12 |
| Heterogeneous counted item proxy | 64535 | 16379 | 16612 |

The 35-event regression corresponding summed proxies: LAB68 3121,
explicit 989, root-scoped 1067. Stage recomputations unchanged vs
LAB68 for 35, payload items369→182 and serializations98 unchanged.
Large explicit graph deliberately conservative: stage calls increase
relative to projected exact key comparison. Root membership eliminates
8 unnecessary guest-only sorts/pages/body rebuilds (events92..106
step2), but *raises* summed counted items by233 and 78 on regression
because constructing the set has a cost. The root map is not an
unqualified improvement over the simpler graph; retain as optional
bounded hypothesis pending matched runtime evidence.

**Interpretation of counters.** The proxy sums baseline index + encoded
projection + view inputs vs candidate snapshot + old IDs + index
writes + signal traversals + stage inputs + row inputs + root map
entries/probes. These categories are heterogeneous operation counts,
not instructions, latency, memory or equal-cost units. Candidate
snapshot reconciliation additionally constructs a temporary seen map
(one write per incoming record), does a prior-index lookup per incoming
record and order comparison, and checks deletion membership per prior
ID; those known extra operations are not included in the proxy. Even
adding one seen write, prior lookup and order comparison per incoming
record plus one membership probe per old ID gives explicit 33207
and root-scoped 33440 on large, before uncounted internals; not
a total cost bound. Full snapshot validation still runs unchanged
on accepted/rejected completion (not included in reconciliation
reads); existing list validation is quadratic. Map/list value
representation, copy-on-write/allocation costs, sort comparison
cost, multiple traversals inside stages, temporary cache maps,
view-item construction overhead, string work, mandatory header
reconstruction, immutable body concatenation, full differential
reference work and logical patch scans are not captured by proxy.
Counted stage inputs once per stage, not actual operations.
All three emit exact same patch streams and use same naive patch
routine (equal logical patch inputs; quadratic lookup/slicing work
untouched). No timing or allocation measurement, because process
includes independent full differential and output encoding and
would be misleading; this is deliberately not a speed claim.

## Decision

Refine the simpler typed event-to-field-invalidation architecture
as a measured logical-work experiment, not a production system.
No general revision cache assumption: Stats refresh observes full
snapshots; each accepted snapshot must validate/read and compare
identity/order before committing. Explicit dirty graph eliminates
whole-key serialization, persistent host map avoids full index
updates, sparse visible/hidden payload work is separated. Dense
changes correctly rederive, retained identity is independently checked.
Reject unconditional root-membership specialization on current
counted evidence: fewer redundant stage calls but extra bookkeeping
outweighs counted inputs; re-evaluate with actual representative
matched runtime/alloc cost (excluding validation oracle and trace
serialization), or reuse independently needed root membership.
Stage dirty closure still hand-wired, no general reactive scheduler,
effects async only modeled, no DOM/browser/JS/production performance,
no actual Stats source execution, no paid/model/held-out work.
Next actual consumer qualification should use native component scope
and browser/DOM semantics, actual network callback/cancellation
lifetime, matched Solid source behavior and resource budget. No new
language syntax or automatic universal optimization recommendation.

## Reproduction

[Assets](assets/lab76-event-invalidation/) are self-contained
(authored independent full oracle and original LAB68 verification
script unchanged, frozen fixture/outputs; baseline, original candidate,
root-scoped distinct sources). Exact published x86 Linux Crabc XSH
SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9
version4201fdd5ccafb958839a81aa25558a671ed31d9c. Verify manifests.
In private scratch copy relevant source, input and oracle as
input.json and oracle.json plus verify.py; isolated HOME/TMPDIR,
LC_ALL=C, XSH_MODULE_PATH=private cwd, XSH_PREPARED_CACHE=off.
Check only `xsht check --format json SOURCE.xsh`, then bounded
90s `xsh SOURCE.xsh normal` and same with forced frames; candidates
also sort/delete/epoch/order/row on large. Run independent verify.py
against each JSONL output; successful actual run exit0 including
the intentional mutants, but verifier rejects mutants status3. 
Receipt files preserve every stderr/status, verification output,
checks and both raw trace hashes. Default/forced exact-equal pairs
stored once as deterministic gzip; no loss of trace bytes.
Compare.py asserts actual complete patch-stream parity and work
controls, writes per-event-work.tsv. SHA manifest covers exact raw
receipts and compressed traces.
