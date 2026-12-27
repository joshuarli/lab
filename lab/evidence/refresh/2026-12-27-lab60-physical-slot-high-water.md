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
