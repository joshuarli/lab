# LAB114 — actual checked octal field decoding

**Disposition:** a qualified research substrate, not a product or general self-hosting decision. The bounded XSH-authored source parser, typed IR compiler and interpreter execute the original deterministic tar octal-field decoder, including a returned nominal checked error and early checked propagation. This adds a new complete source-to-execution contract to LAB103 rather than a rewritten algorithm or a parser-only witness.

## Source and reference

- XSH source `4201fdd5ccafb958839a81aa25558a671ed31d9c`, `core/tar.xsh`; exact Git blob `b558da68f40a8ec26ba70ba407b0fe45bd3bfba0`, full file SHA256 `7a3c4433fc4d222660bd9210a8394b51a31325f953991c8bcd6906a2521fad42`.
- The exact declaration at line 6 and unchanged function lines 92–105, concatenated, SHA256 `e2a0c39db77da1a82cbcdf0e783d2251bf155a4fa8808bf1f77bb7c4b0f41778`. All 139 programs begin with exact source bytes, verified against local pinned Git and the actual executed files. Only independently authored pure adapter bodies follow.
- Published x86 Linux Crabc XSH binary SHA256 `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`. No new compiler, source change, repin, host effects, actual tar operations, or historical author corpus evaluation.
- Frozen 139 inputs before reference and candidate: 115 independent BigInt byte-field grid rows (including intermediate signed add/multiply overflow), 24 owned difference witnesses. Published interpreter reference ran each in ordinary and forced frames with prepared cache off: 278 process rows, all matched predeclared oracle, both routes had byte-exact stdout/status/stderr; no holds or reclassification. Raw evidence decoded SHA256 `32ebd698cca09e9b45178c3a74f0aba5bcff8c55c888fb3fef6b3703eb79e5fd`. JSON stdout is compared as raw UTF-8 text, **not** through JavaScript numeric conversion; large integer outputs remain exact.

## Actual behavior

- Candidate compiler/VM: 139 source programs, 127 status-0 returned results (108 Ok / 19 Err), 6 actual VM arithmetic overflows, 6 explicit refusals, 0 difference, 0 partial, 0 hold. 278 compiled functions / 10,394 instructions.
- Refusals: 2 actual reference static errors (wrong Ok payload and named-error payload), plus 4 valid full-language forms deliberately outside this bounded compiler (status test of non-Result, ? in Int-returning function, unguarded break, non-wildcard Ok pattern). Each candidate refusal has no executable instructions or partial output.
- Actual examples: spaces/NUL delimiters ignore invalid later bytes; octal twenty 7s returns `1152921504606846975`; leading 1 + twenty 7s returns `2305843009213693951`; 21 7s or start+length signed overflow genuinely raise integer-overflow status 3. A returned Invalid for a non-octal first byte is **successfully observed as a value**, not a VM failure.
- Exact first-error order: invalid first field suppresses later overflowing input; real overflow first remains runtime failure; normal checked error messages “first” and “second” are preserved and ordered. Copies alias immutable result snapshots; later replacement does not change retained Ok or Err. Ordinary result status tests agree with product. UTF-8 error payload é 雪 and empty text are unchanged; nested guarded break targets the nearest loop and result six is exact.
- Fixed trusted top-level match adapter checks full returned payload and actual `error is TarError.Invalid` nominal test plus exact message. It is an observation adapter, **not** a claim to compile general match/case, arbitrary error kinds or causes.

## Substrate

- One closed nominal error kind from exact `error TarError = Invalid` source declaration; literal ordinary string payload decoded by the already qualified lexer, represented as UTF-8 byte values. No general Str data manipulation, no other enum/error families.
- Explicit Result[Int] constructors and status inspection `is Ok(_)` / `is Err(_)`. Direct call returns Result just like other typed values. `result-try` pops an Ok into Int on continuation; Err returns the **unchanged result value** from the current frame, discarding the frame stack and suppressing later operations. No implicit wrapping qualification or ? outside a Result[Int] frame.
- A guarded `break when condition` lowers to a conditional jump plus temporary break marker; a containing loop resolves only its own markers to the exit. Nested loops resolve first. The prior bare-break refusal remains; this is not arbitrary loop-control admission.
- Compiler IR verification checks typed stack joins, slot types, prior-callee signatures, UTF-8/byte payload validity, result success/error operand tags, status/try inputs, try return context, and resolved branch target validity. 2 new valid result controls plus 10 deliberately malformed ones reject, in addition to all older verifier controls. The error edge exits the frame; success edge continues with Int. This is still compiler-owned IR, no hostile-code verification or proof of definite slot initialization, no lifetime/ownership optimization or generic algebraic effects. Existing source lowering checks lexical initialization.

## Regression and independent runner

The actual CLI runner (separate process of the XSH-authored compiler, not in-program benchmark) exercised 59 predefined representative cases × normal and forced frames, cache off: 48 returned results, 5 runtime overflows, 6 strict refusals per route, all 118 matched exact reference stdout/status and canonical VM diagnostic class. Reference raw stderr bytes are retained, but the VM does not reproduce Rust raw diagnostic rendering, and no such claim is made.

The prior 1,285 frozen owned source cases all replay exactly with no new scope changes or differences. They use the LAB103 preregistered single previous promotion of original LAB83 `unsupported-list` (List.len now deliberately supported) and retain the original historical refusal oracle separately. The inputs are bound by digest in `regression-inputs.txt` instead of duplicating preceding large corpus receipts.

| Batch | Programs | Success | Runtime | Budget | Scope refuse | Differences |
|---|---:|---:|---:|---:|---:|---:|
| LAB83 original (prior promotion recorded) | 47 | 21 | 15 | 0 | 11 | 0 |
| LAB83 integer boundary | 605 | 471 | 134 | 0 | 0 | 0 |
| LAB89 control flow | 35 | 18 | 4 | 2 | 11 | 0 |
| LAB95 actual WC Bytes family | 320 | 312 | 1 | 0 | 7 | 0 |
| LAB103 actual shuf WideSum family | 278 | 262 | 8 | 0 | 8 | 0 |

All 12 executable compiler/harness files passed pinned `xsht check` and `xsht lint`. `tar-family.xsh` is the original externally sourced partial module fixture; it is not an executable harness file and no lint claim is made for its intentionally unused definitions.

## Sensitivity controls

Five **executed** independent single-mutation variants on the same 14 frozen positive cases: discard early Err propagation (5 wrong outcomes); overwrite message bytes (8); change error tag to success (9); invert result status (2); turn guarded break into fallthrough (2). Each candidate process actually exited 1, with specific mismatches rather than compile/load failure. The break mutant changed bounded nested loop result 6 to 15 and returned an unexpected error for valid delimited octal. A sixth independently compiled verifier mutant removes only the Result-return context guard; it admitted a malformed Int-returning frame with a result-try edge, and the targeted actual verifier assertion exited 3. Raw receipts and exact mutation generator are included.

## Reproduce

Use the exact published binary above, not current development or experimental XSH. Verify the source checkout matches the pinned Git revision and file SHA. Decode each `.json.gz.b64` as `base64 -d <name.json.gz.b64 | gzip -d >name.json`; decoded identities in `manifest.txt`.
```sh
node verify-source.mjs /path/to/pinned-xsh-checkout # after reference files are materialized
node fixtures.mjs >fixtures.regenerated.json
cmp fixtures.json fixtures.regenerated.json
node reference.mjs . /path/to/exact/xsh # optional independently rerun owned reference
XSH_PREPARED_CACHE=off /path/to/exact/xsh runner.xsh runner-cases.json
XSH_PREPARED_CACHE=off /path/to/exact/xsh verifier_controls.xsh
node compare-cli.mjs . /path/to/exact/xsh
node mutants.mjs
for m in propagate message tag status break; do
  XSH_PREPARED_CACHE=off /path/to/exact/xsh "mutant-$m/runner.xsh" "$(pwd)/mutant-cases.json"
  # expected exit 1, with specific mismatch count above
done
/path/to/exact/xsh mutant-verifier/verifier_controls.xsh # expected exit 3
```
For corpus replay use the previous Lab experiment's recorded runner inputs validated with `regression-inputs.txt` and the current `runner.xsh`. The original source fixture is not executable standalone. No benchmark claim: the cloud host is shared, and no matched compile/run timing was attempted. No native coverage, generic self-hosted compiler, full Error or Result semantics, or effect handling claim.

The separate untouched historical original-47 replay explicitly retains its one already-known mismatch `wrong admission unsupported-list`, pipeline exit 1; adjusted prior47 replay has zero differences. This is the earlier LAB103 approved scope change only, not a new LAB114 promotion.
