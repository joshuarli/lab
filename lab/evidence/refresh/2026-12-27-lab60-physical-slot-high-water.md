# LAB60 preregistration

Pinned XSH current source `ff1c5833289462e40959fb4693743d6e137d8235`.
lower.rs blob bafcc23fbeec11658d5a0a65bc757adfe79a6069;
lowered_run.rs 8d0730aec9e7e71c25774301a7ae706fc57c67e1;
indexed/full.rs db5ff84fc0b9e4da9ceb53a47741f0d2fdd6e84d (exact local match).
explicit_run.rs current 3624db581f6629b8bd89dcde11f9bc5d2ef324a3 differs local
f8593c9133949c471f964c4cf195a129b5ee6aa2, directly inspected current remote
take_slot_scopes (3012–3018), push_static_arguments preparation (around 5500):
still clear/resize owner array and reserve full slot capacity.
Published experiment runtime distinct from source:
4201fdd5ccafb958839a81aa25558a671ed31d9c x86-64 static Crabc,
xsh SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d;
xsht SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.

Source selection prior actual complete LAB16 pinned XTS
da7241273b4f8fc5f8f86f0f6dad70dd20646851 parser.xsh SHA256
7ccf24f70feaee5a87478e6767d8e55df1762d0c6da5fe343064919cbf7156bd.
Existing x86 runtime b29303014216eda9e3ec3625f37d1b89d9003c34 xsht SHA
8083ce60ddf32bf51e7036a4b2a30a996f99e1eebede9d4e1d82bdfced582fa7.
Tinyspy 7-source baseline actual profile artifacts:
transpile SHA02f588e1b0d831608d509c967df85029c1d8e7475bc0ace4ab8ef8b8653a0c02,
diagnostics SHA869a5134301bcefc02c972bb42f764a9ce3366bac8056f92000aa66ff62517b3.
Both complete, zero dropped/omitted, execution status0.
Summed exclusive observed-site denominator transpile 798,297,286 ns,
diagnostics 927,462,277 ns; expression 445 calls 129,978,512ns and
181,406,659ns respectively. Root site transpile inclusive 793,692,644 ns
and diagnostics main 927,462,277. These historical instrumented site times
are attribution context only, not speed or exclusive slot cost.

First source lexical census expression definition 5203–6177:
178 matches of line-leading simple let/var declarations (excludes pattern,
inline, synthesized temporaries and other source shapes). Initial three
exclusive branches 5209–5217 (3 obvious locals), 5218–5240 (5 locals incl
nested arm), 5241–5260 (4 plus pattern binding). These are distinct source
declarations; do not assert exact physical count or safe reuse across
all branches without checked lifetime. Four shared visible locals at
5205–5208. Source unique binding identity, captures/escape, reentrant
call, movable host resource, defers, debug/trace/evaluation and owner
scope cannot be silently remapped or dropped.

Frozen controls `docs/research/patches-lab60/{wide,compact}.xsh`.
Wide cold branch has a chain of 65 named Int locals, compact one reassignable
Int local, both 64 checked adds. Cold branch remains unexecuted in hot
measurement; same exact hot behavior and typed Token argument, static pure
recursive depth branch. The source variants differ only in cold branch
declarations, not root harness or hot path. No assertion that compiler
actually allocates exactly 64 more slots (verify only with future instrumentation).
Check both once; run ordinary/marker-set semantic controls hot(3,2),
cold, scope, fault. Positive hot stdout6, cold65, scope defer:left+left
snapshot then defer:right+right snapshot with distinct after binding;
fault status3, before/cleanup, no unreachable. Source line/position differ
between variants (do not demand byte-identical fault spans across changed
files); exact within-mode diagnostic status/order and within fixture normal
vs marker. Raw traces on same four modes compare event kind/name/API/payload
ordering across variants excluding source positions/timing; exact all
non-timing fields within each fixture normal vs marker. No trace-based
performance or direct route coverage inference.

Ordinary `XSH_PREPARED_CACHE=off xsht runtime-stats --json <report> <fixture> -- hot N D`
N=250/2500, D=0/16 for each variant, plus exact repeat of N2500 D16
(10 runs). Record actual status/stdout/stderr and stable execution allocation
requests, requested bytes and peak thread balance only; no timing, RSS or
exclusive attribution. Profile once per fixture hot 3,2 only to verify
complete attribution/no scalar-plan route, no speed or leaf-route claim.
Preregister economically meaningful source-level screen: ≥10% relative
requested bytes on repeated deep hot scenario, or ≥1KiB deeper-versus-shallow
increment in wide-minus-compact capacity/requested bytes (not asserted
per-call saving), actual counter identity and semantic parity. Any
nonzero static data alone without real source candidate is insufficient.
If negative hold; if positive still hold product implementation until exact
verified per-slot inputs/route and matched actual XTS product benefits.
No compiler or product changes. No new models/timing.

## Actual results — 2026-12-27 UTC

Exact fixture SHA256 wide 675ac445f3e0438fa1d2e3f9a31dc78637243046845926b966be8928c8511e82,
compact 5ded6c4169ce91a2ff10c555949fb4e6d6194031c9f029ddcb4426c136d5ecf3.
Published `xsht check wide.xsh compact.xsh` exit0; no correction.
16 direct executions (2 variants × normal/canonical force marker ×4 modes),
16 raw trace runs, and 2 profiles all followed preregistered outcomes.
Actual marker XSH_INTERNAL_TEST_FORCE_FRAMES=1. No direct leaf/frame witness
from traces, no native eligibility inference.

Mode stdout including newline:
- hot (3,2): `6\n`, status0
- cold: `cold:65\n`, status0
- scope: `defer:left\nkept:left; after:after\ndefer:right\nkept:right; after:after\n`,
  status0. Retained branch record snapshot and distinct later same spelling.
- fault: `before\ncleanup\n`, status3; no unreachable. Both actual first cold
  checked addition overflow (wide at 7:14–20 `v0 + 1`; compact at 7:5–8:1
  `place += 1`), same kind/message integer-overflow, source positions
  intentionally distinct. Within each fixture normal/marker exact
  stdout/stderr, no changed diagnostic source. No other stderr.

Within each fixture trace arrays after deleting only duration_us and
start_time_us exactly matched normal/marker-set. Across variants deleting
source_span and definition_span as well resulted in identical arrays for
each mode (all event IDs, links, kinds, names, API IDs and payloads remain).
Exact within-fixture normalized trace SHA256 of JSON.stringify(array):

| Mode | Events per trace | wide | compact |
|---|---:|---|---|
| hot |26|ce57c9f0bb7c753a70969cc3aaf251ed2f2d3ad2de83ab9fc2e661c460bfd165|c9d29958e16b626e72dd40b26458e424084e48b1f258d69e517d67b848d7c532|
| cold |10|b0c626dc12ba9a84a1f8f894034584e45d05071ebfc88ea76e0dffd8508fbd4c|a47a35845a4ddfa57b7eb6f2258c8e5f56229645583e77a555df4f6f4f2e3a8a|
| scope |14|7c3fccdf118c0d40f684e13c77493315b2d61f2c3f0f5dafcda8d90cbc3ed1d9|63583662863aad0ce8f1efd0720a12f101b375454042b0788d8c1c4ee644a234|
| fault |13|de41c7b8020107b71cd697a7cb82ffb2918eec2dc6c09049f1402dd442ffad62|b4b842af7a5976e15b87829c60d45e84feb1182f5e0f7abd369d38e4d8430fd5|

Profiles complete true, dropped0, omitted0; each actual choose has 3 direct
and 6 recursive observed calls, all scalar_plan_calls0. No exact leaf/frame
route witness; no performance interpretation. SHA256 profile-wide
6b84ad91c7bb9fe5c70e60a0a5f909d31e34bde7fb33715f19aebbe004b6fb8a,
profile-compact 264ce9c5bb52f454ef86dc478e1010f1c53cf5df68607ae01648b825a1754f94.

### Ordinary measured allocation requests (not timing)

All 10 actual `runtime-stats` reports tracking_active=true, status0,
no stderr, expected 500 or 5000 stdout. Runtime's actual report fields
execution.alloc_count, execution.alloc_bytes and execution.peak_bytes.
Peak is saturating thread-local balance (not live heap, phase delta or RSS);
allocation requests are cumulative, not exclusively attributable to slots.
[Exact ten compact row receipts](2026-12-27-lab60-slot-controls.jsonl) retain
original report SHA256, output, status and fields, omit diagnostic timers.

| N | Depth | Compact requests / bytes / peak | Wide requests / bytes / peak |
|---:|---:|---|---|
|250|0|325 / 22,840 / 19,180|327 / 25,752 / 21,724|
|2500|0|325 / 22,840 / 19,180|327 / 25,752 / 21,724|
|250|16|12,528 / 10,148,672 / 43,268|12,531 / 10,192,576 / 86,804|
|2500|16|120,528 / 100,868,672 / 43,268|120,531 / 100,912,576 / 86,804|
|2500 repeat|16|120,528 / 100,868,672 / 43,268|120,531 / 100,912,576 / 86,804|

Shallow request difference +2 / +2,912 bytes; deep +3 / +43,904 bytes,
both fixed over the call-count sweep. Deep-vs-shallow wide−compact request
increment **40,992 bytes** exceeds the preregistered 1KiB criterion;
deep observed thread peak balance difference +43,536 bytes (86,804 vs
43,268). Repeat exactly reproduced request counts/bytes/peak. But both
n250→n2500 depth16 curves change identically by 108,000 requests and
90,720,000 bytes; depth0 curves also flat. No measured per-call allocation
gain. Deep request difference only 0.0435% of compact cumulative bytes at
n2500, does not meet 10% cumulative criterion. Larger simultaneous active
frame storage/capacity hypothesis is consistent with actual result, but
cannot attribute exact bytes to physical slots or prove high-water count
from counters. This is a bounded memory/capacity result, no timing, RSS,
whole-product improvement or speed claim. No consumer rewrite/compiler run.
