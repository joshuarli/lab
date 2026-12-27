# LAB-49 — computed versus prebound Bool route

[Task](../../../docs/research/LAB-49-bool-call.md); frozen Lab base
`d170daf0d5add17e42822298736c964d8698296b`. Independent of LAB44
enum/control-flow work. No production/native compiler changes.

## Actual source occurrence screen before synthetic execution

Current XSH master 75b973873fea4edfd4eb70dc80312e488b6de7d9,
scalar_calls.rs exact Git blob bf72266eb97f06726d0c01a15774a39277f7f69e,
identical to published 4201. Existing direct Bool argument candidate
requires is_in_place and decoded ExprView::Bool or ExprView::Param
(scalar_calls.rs:2144–2157); comparison expression itself is not accepted
by that direct-site shape. LAB44 actual `step_bool(i < j)` scalar route
0/25 on b293 and4201; integer direct positive 25/25 vs forced0. That
prior result did not prove general Bool slots or literal are refused.

Exact current XTS da7241273b4f8fc5f8f86f0f6dad70dd20646851 and same
prior complete profile as LAB35/39 (uncompressed SHA
02f588e1b0d831608d509c967df85029c1d8e7475bc0ace4ab8ef8b8653a0c02,
b293 complete true, zero dropped/omitted, seven-source Tinyspy transpile).
Read-only source join validated profile definition/call span against
exact source bytes. No actual consumer run or source edit. Screen pure
sites with definition and call spans; parse simple visible declaration
header up to body. Broad header textual Bool/default grep yielded
150 sites/8501 calls (including e.g. nested Map[Bool], not actual Bool
parameter). A stricter simple `pure name(params) -> return {`
header/parameter screen (no nested parentheses, explicit named Bool or
true/false default) identifies 147 sites/8419 calls. Of these, **10
sites/943 calls** have literal Int/Bool result and named Bool parameter;
no site has all declared parameters matching primitive Int/Bool.
The ten actual calls below have no computed Bool argument:
 
| Site | Helper | Calls | Bool actual operand(s) |
| --- | --- | ---: | --- |
| 313 | async_arrow_follows(Cursor, Bool) | 352 | annotated |
| 314 | generic_arrow_follows(Cursor, Bool) | 332 | annotated |
| 290 | using_follows(Cursor, heading=false) | 130 | omitted |
| 301 | using_follows(Cursor, heading=false) | 87 | omitted |
| 388 | arrow_follows(Cursor, Bool, generic=false) | 31 | annotated, omitted |
| 763 | generic_arrow_follows(Cursor, Bool) | 5 | true |
| 356 | identifier_part(Str, Bool) | 2 | true |
| 882 | using_follows(Cursor, heading=false) | 2 | omitted |
| 913 | arrow_follows(Cursor, Bool, generic=false) | 1 | true, omitted |
| 914 | arrow_follows(Cursor, Bool, generic=false) | 1 | annotated, omitted |

All scalar_plan_calls0 in these actual historical observed sites.
Cursor-taking helpers read mixed values/perform lookahead and do not
become existing scalar bodies merely by binding a Boolean. Identifier_part
has Str and nontrivial string operations. Three directly Str-return
sites/19 calls (emitted_specifier, named_list) have complex non-trim
bodies and other forbidden shapes; remaining simple headers mostly
return mixed records/lists/Results and include nonprimitive parameters.
Not a full typed AST census, all-repository inventory or assertion no
other workloads matter. We have zero observed strict primitive
computed-Bool candidates in this fixed actual measured product, not
zero across all XTS source. Larger actual complex computed Bool
e.g. union_or_intersection first_checked: !leads_function or depth >= 48
site202 is Cursor+ParsedType, outside scalar admission; do not count
its 382 calls as eligible.

Reproduction of narrow screen: for each pure profile site with known
definition/call span, map /run/A/ relative file to exact checkout,
slice by byte offsets, match header beginning
`^(?:export\\s+)?pure\\s+\\w+\\s*\\(([^()]*)\\)\\s*->\\s*(Int|Bool)\\s*\\{`.
Split simple parameter text by comma, select at least one matching
`^[a-zA-Z_]\\w*\\s*(?::\\s*Bool(?:\\s*=\\s*(?:true|false))?|=\\s*(?:true|false))$`.
Strict primitive subset requires all params match
`^[a-zA-Z_]\\w*\\s*(?::\\s*(Int|Bool)(?:\\s*=\\s*(?:true|false|-?\\d+))?|=\\s*(?:true|false|-?\\d+))$`.
Inspect the actual source call text for Bool operand position/name, not
mere presence of operators elsewhere. Explicitly excluded generics,
complex/nested parameter spellings, inferred signatures, opaque aliases
and incomplete span joins, so no claim of exhaustive eligibility.

## Registered independent route, ordinary allocation and observer controls

[controls.xsh](../../../docs/research/patches-lab49/controls.xsh),
blob 01627ed0c5eaabcbcb8121220a9c92d8b5245530.
Exact current prior 4201fdd5ccafb958839a81aa25558a671ed31d9c published
x86 static xsh SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht SHA07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
Use exact pair, all in private scratch; prepared cache disabled.
No new toolchain/core, models, author/fleet code, sealed tasks, timing.
One bounded mechanical checker-directed correction if needed before
runtime, no route expectation or semantic oracle change.

1. Check source; ordinary and requested forced `xsht profile --quiet
   --json <report> controls.xsh -- <mode> [args]`.
   Complete true, zero dropped/omitted, exact target call spans.
   Computed vs immutable bound mode n100, checksum50.
   Each flip called exactly100; ordinary computed expected0 scalar
   and bound expected100 (disproof if not), forced all0.
   Distinct literal versus direct-param wrapper route: `routes`
   exact output `literal; parameter; default; optional\n`;
   flip4 (two literal, two nested wrapper), from_param2,
   default_flip2, optional_flip2. Literal Bool expected scalar1/1
   each, direct wrapper route measured not presumed. Distinct
   default omitted vs supplied calls must preserve output; omitted
   expected scalar0, supplied expected1, optional shape expected0.
2. Effects-original and effects-bound exact stdout first, second, false
   with two tracked calls and one both. Naive reversed binding outputs
   second, first, false (intended divergence; no generalized binding
   before earlier argument). Fatal-original and fatal-bound 0 must
   exit3 with division-by-zero at exact common fail_bool source,
   no stdout, fail_bool1, both0. Fatal-naive0 prints false/status0
   and fail_bool0, illustrating eager call operand is not body lazy
   guard. All nonfatal status0 stderr empty; forced target scalar counts0.
   Total 9 profile modes × 2 routes =18 bounded reports. No changed
   source just to force admission.
3. Actual current 4201 trace raw JSONL on computed/bound n100 and
   fatal-original/bound0 ordinary and requested forced, eight traces.
   Match profile status/stdout/stderr exactly and common event identity
   (event ID, parent, depth, kind/name, source and definition span),
   comparison within same source mode, not across changed caller spans;
   no timing. Trace events expose only actual selected observer
   projection, not full cancellation or coverage parity.
4. Ordinary `XSH_PREPARED_CACHE=off xsht runtime-stats --json <report>
   controls.xsh -- computed|bound 250|2500`, all same checksum
   (125/1250), status0, stderr empty, tracking_active true.
   Repeat each n2500 once, six reports. Compare exact execution
   alloc_count/alloc_bytes slopes difference /2250. Repeat stability
   required exact or <=0.5% plus ≤16 bytes /1 request floor.
   Preserve allocation evidence even if route fails. Report source-level
   requested allocations only, not exclusive frame attribution or
   product benefit, no timing fields. No other benchmark.
5. Low priority sequential tiny source calls, watchdog15s each,
   coordinate other lanes; no simultaneous quiet timings or heavy
   core build. Stop if checker/semantic infrastructure obstructs.
   Save compact report digests and actual output, call/trace identities
   and counters. No re-run to engineer positive.

Decision predeclared: if intended bound route really admits and ordinary
allocation slope lower, refine source mechanics (one evaluation at
original argument position before call, no reorder/duplicate/drop,
existing scalar check/value boundary unchanged); but reject standalone
product change on zero actual measured eligible XTS candidate. If
bound doesn't admit, reject this premise and record exact witness.
Never claim general computed Bool route conversion, observer/poll
preservation or product speed. Reopen only with meaningful actual
omitted route occurrence, proved typed and ordered entry, exact
observer/cancellation/first-fault parity and actual real product
economics. No consumer change or compiler patch from this study.

## Result

Pending.

### Actual result — 2026-12-27 UTC

Exact fixture unchanged, Git blob 01627ed0c5eaabcbcb8121220a9c92d8b5245530,
SHA-256 b7dd62a2cd6f5459a6c05008651dbb4c10d12965db79440b2aed77a93b22a05f.
4201 checker exited0 without corrections. All 18 actual profiles completed
with preregistered exact output, expected exit (including two fatal modes
per route), complete true and zero dropped/omitted hooks, and exact
per-mode function call counts.

| Observed source route | Calls per ordinary arm | Actual scalar entries ordinary | Forced |
| --- | ---: | ---: | ---: |
| flip(i % 2 == 0) computed | 100 | **0** | 0 |
| let flag: Bool = expression; flip(flag) | 100 | **100** | 0 |
| flip(true) / flip(false) | 1 each | 1 each | 0 |
| from_param(true/false) and forwarded flip(flag) | 2 each | 2 each | 0 |
| default_flip() | 1 | 0 | 0 |
| default_flip(false) | 1 | 1 | 0 |
| optional_flip(true/null) | 1 each | 0 | 0 |
| effects-original both(tracked..., tracked...) | 1 | 0 | 0 |
| effects-bound both(first, second) | 1 | 1 | 0 |
| effects-naive both(first, second) | 1 | 1 | 0 |
| fatal-original / fatal-bound fail_bool(zero) | 1 each | 1 each | 0 |
| both in fatal-original/bound, fail_bool/both in fatal-naive | 0 | 0 | 0 |

Exact observed computed call span562..578 (`flip(i % 2 == 0)`)
and immutable prebound call span810..820 (`flip(flag)`).
This is positive Bool plan entry evidence and closes LAB44's computed
argument-only negative on this source shape. Literal callsites908..918,
928..939; forwarded flip span78..88 two entries. Supplied/default:
omitted1004..1018 0/1, supplied1028..1047 1/1. Optional values both
0/1 (not proven general optional route admission). No generalization to
Tag, complex Record or actual native program.

Source-order effect controls original/bound printed first, second,
false; naive source moved second earlier and printed second, first,
false **even though actual scalar route admitted**. Route admission
alone therefore says nothing about validity of moving an argument.
Fatal-original and fatal-bound both fail at exact fail_bool division
operation in same source with no stdout, fail_bool1 and both0;
naive body-style short circuit returns false without ever calling
fail_bool. These are actual independent negative divergences,
not production defects. No timing/alloc interpretation from profiles.

[Actual route receipts](2026-12-27-lab49-route-controls.jsonl),
18 records, 17,189 bytes, blob b379cd68d5c928ab5e45b478e03b0ebc9a042546,
SHA e60c113c2325e80d90ff5563860d84bfd4cbc0cf76b8dd76ed0f96245dd3d50d.
Rows preserve exact site span/text/totals, report digest, status and
output/diagnostic, executable path normalized only. Profile does not
classify all non-scalar alternate paths.

All eight actual trace runs agree exactly with corresponding profile
status and output. Within a source mode ordinary and forced ordered
selected event identities are byte-identical:
- computed:206 events, SHA 4a96bdb7d21d58da787af91051cc5fe75ad9a955eefb13c0b5bd562326920cfc;
- bound:206 events, SHA 706a5abe532ba77ae65cbd668887dfe87f011a2aa661f396de9fb5aefcf8f459;
- fatal-original:7 events, SHA acc14733e5668bde56251d2560a621b18ba7eab71dee87689cac85f46b31491a;
- fatal-bound:7 events, SHA 71d8ede15af9d7783c1619305c796918af68b006233c96bfc293a7ab73f6a6cb.

[Trace report receipts](2026-12-27-lab49-trace-controls.jsonl)
blob e785abf1dab66150e64f2f396c7aa594f715aa3e,
SHA 488c1fdd39abfdde24cd584d6af67ad78e2a4b5e8bf6f9d0bc227259cb07cddd;
[common compact trace identity](2026-12-27-lab49-trace-identity.jsonl)
426 rows with source/definition offset projections,
blob 25bb90ced3014b35ff7f5ea6301734f906092eb4,
SHA 12e37fa9bf5da4fa334303881af0b4a4764bdba6a137608571a05e1dc92a92f2.
Computed and bound source spans differ, so no across-source trace
identity claim. Actual observer route equality in a fixture also does
not prove OS signal/checkpoint, full coverage, or arbitrary compiler
hoisting legality.

### Actual ordinary allocation economics

All six ordinary XSH_PREPARED_CACHE=off runtime-stats controls
tracking_active true, status0 with exact checksum 125 / 1250,
empty stderr. Both high-n repeats exact counts and bytes:

| Arm | n250 alloc requests | n250 alloc bytes | n2500 requests | n2500 bytes | Repeated n2500 requests/bytes |
| --- | ---: | ---: | ---: | ---: | --- |
| computed | 88 | 10693 | 88 | 10693 | 88 / 10693 |
| prebound | 79 | 7761 | 79 | 7761 | 79 / 7761 |

The two-size requested allocation slopes are **exactly zero for both
arms** (0 bytes and 0 requests/iteration). Difference is constant
9 requests / 2932 bytes of whole execution at either size, not
per-call savings or classified frame bytes. The existing ordinary
non-scalar route is allocation-flat in this tiny single-call loop.
The route change is verified, but the hypothesis of a lower *per-call*
ordinary allocation slope is disproved. Do not turn the fixed amount
into a percentage throughput/speed or extrapolate to XTS.

[Six exact ordinary allocation receipts](2026-12-27-lab49-allocation-controls.jsonl),
1,491 bytes, blob ea82da28ed489a4e1e25d48fd4d3ecc91fe892ed,
SHA 3f1e037a556923199a87aa6c4701d723518a5f2e1ed96a63ac6665bc67a7ab24.
Report SHA differences on equal counters include non-used diagnostic
timing fields. No timings reported or interpreted. Preparation/routing
shape and runtime execution behavior can differ; no exclusive frame
overhead attribution.

### Decision

**Refine one source-mechanics fact; reject standalone production change.**
Prebinding a computed Bool exactly once as an immutable local can
admit the existing direct scalar plan in this tested shape, without
changing the already planned callee. If an actual future consumer
benefit appears, the minimal candidate is an ordered original argument
evaluation into a typed immutable temporary and passing that bound
slot through existing checks. Do not move it ahead of earlier
arguments or later defaults, across mutation/resource/fault boundaries
or earlier control predicates; do not drop or duplicate it. Unsupported
body/type/default/optional/observer routes continue refusing. Preserve
source error, observer, cleanup and exact poll/cancellation obligations.
No need to generalize arbitrary caller Bool expression lowering or
introduce a new effect language for this observation.

Both receiving-product and per-call allocation premises fail here:
no actual computed Bool in the strict observed XTS Int/Bool header
pool, and exact ordinary per-call allocation slopes equal zero despite
the route difference. Fixed 2932-byte difference and equal trace
identities within source mode are not a real product speedup.
Reopen only substantial actual eligible computed-Bool callsite
attribution and a verified source-preserving route/interrupt/observer
contract with real matched consumer economics. No compiler build,
production source/PR or native route changes, no model or sealed tasks.
