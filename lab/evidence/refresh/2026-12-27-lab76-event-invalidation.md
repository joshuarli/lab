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
