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
