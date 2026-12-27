# LAB82 — preregistration

LAB76 PR #98 frozen head44c043d21a33271f663a6a12740e889d4c911159
merged evidence in current Lab; use exact three source preimages and
109-event 108-host valid snapshot plus original 35-event regression.
No new event, behavior variant, product source, syntax, browser,
service, paid/model or held-out work. Stats source contracts already
pinned in LAB76+LAB68. Published x86 Linux Crabc XSH4201:
xsh SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d
xsht SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
`xsht runtime-stats --json REPORT SCRIPT -- MODE` exposes whole
construction/controller/execution thread-attributed allocation
traffic, not an in-script timing or allocation region. Requests and
requested bytes not physical heap/RSS. Peak is stage's saturating
thread-local balance high-water, not simultaneous live process heap.
No timing comparison under shared load. Inspect all phases and
workers; report stable/repeated differences, not CPU speed.

Before measurement:
1. Verify LAB76 source, inputs/oracles, full archived raw trace hashes.
   Execute original full differential for each architecture on 35
   and 109 event datasets, normal+forced, exact semantic/patch oracle.
   Actual original trace must byte-equal exact archived default/forced.
2. Auto-extract byte-exact prefix before top-level `let mode = args[0]`
   from each original (all functions and types unchanged); replace
   only top-level driver. Same original transition + derive/reactive +
   diff_nodes calls, always normal. Remove per-event independent
   derive(empty()) and full trace JSON encoding from hot loop. Keep
   independent proof outside measurement. Driver records compact
   per-event status, effects, node count and patch op counts plus
   final logical view. Full-trace observer additionally retains typed
   Trace values; uninstrumented verify mode serializes those after
   loop, no per-event encoding. Compact-only observer does not retain
   full Trace values. Both policies retain same compact record list and
   same final view; compact output emitted once post-loop, including
   identity of retention policy. Full-trace verify uses same loop and
   retention as retained measure; final output differs by observer only.
3. Check both generated sources and actual uninstrumented verify mode
   default/forced; independently compare every reduced Trace record
   exact fields against original independently accepted full trace
   (original oracle and identity verifier rerun before measurement).
   Then compact-only mode default/forced must byte-equal independently
   precomputed compact semantic summary and final view (JSON semantic
   equality and same raw bytes across matched architecture/route);
   retained measurement output similarly expected and equal except
   retention count differs by policy. No false claim that compact
   summary independently attests each per-event full node, because
   only full verify route proves those; exact shared core calls and
   output-only policy differences are retained/proven.

Measurement: each architecture × two datasets × two observer
policies × two serial repeated allocations (24 instrumented runs)
default frame setting unset, exact published xsht runtime-stats,
cache off, private HOME/TMPDIR, exact argv and stdin absent, LC_ALL=C,
90s per arm, shared load no timing. Require status0, empty stderr
(except documented tool diagnostic), exact compact result/status
per expected frozen summary, tracking_active true and execution
phase present. No warmup/time comparison or cross-policy physical
memory interpretation. Preserve all raw reports, repeated requests/
bytes/peak per phase; compare within exact policy/dataset. Retained
observer may lengthen COW lifetime unlike actual streaming product
and is only matched within policy. Compact observer still retains
compact event counts/effects; it does not retain full intermediate
nodes/patches. Both include loading JSON input, checking/preparation
(separate construction stage), compact output serialization, trace
in observer when retained, core patch scanning and common stats
instrumentation. No claims of per-method allocation attribution,
subtraction across independent runs or physical memory.

Decision before runs: if exact parity fails, do not profile that
arm; document blocker and preserve raw result. If actual allocation
reductions are repeatable in both policies, support scoped XSH
architecture experiment, not production adoption; if mixed or
root-map overhead, retain measured counterevidence and scope to
workload/policy. Always preserve genuine residual sorting, index
validation and patch costs; no target adjustment after results.

## Preflight manifest repair (before any XSH execution)

Original LAB76 manifest digest
6e3afb9cf5f24ca2121341148a07866ae9efc9b9316eee10461ff7c35f6993bf;
actual verification exit1 in fresh checkout, exactly one missing
untracked ignored Python import cache:

    63f39257ba75b8cc8a8fbc8bb5c6bea8caf0d9a3ffcb29718229ba974820865c  ./__pycache__/reference.cpython-312.pyc

Owner approved removing only that line from LAB76 SHA256SUMS.
Corrected digest 31b49e6e5a908f2abede8fcdbd44b6a749d038fed2fb0b3fd47f5efe415abdb4, 199 entries,
all corresponding tracked sources/receipts byte-exact and verified
exit0. No regenerated cache, source, oracle or result changes.
Complete original stderr/status and verification stream preserved.
