# LAB-95 result: an actual WC UTF-8 helper family executing in the XSH-authored VM

Preregistration #114 / 0b2ce3c7dd826e3d3d3e652a2e87caea6092cec5 before new source adapters/reference/candidate execution. Pinned published Linux x86 Crabc 4201fdd5 exact XSH and xsht sha256 in prereg. Three real pinned core/wc.xsh pure helper functions (continuation, byte_in_range, sequence_width), exact contiguous lines99–135, 1,310 bytes SHA256 29d0697aeec1175ab146cdb5e024328812e98ff8eb55ddad50e3d18d186b50fd, full source Git blob 44eb7b58229a95cefb40d80cae5b04ca0c963990. Independently verified extraction against pinned Git commit. **Every one of 320 full source cases contains this exact unmodified prefix**; independent verify-source checks exact per-source hash, original owned file bytes and same complete reference source. Only owned entry adapters appended; no historical author corpus programs evaluated. These explicitly selected deterministic pure function bodies contain no external effects. No production/native/core/compiler release changes.

## Actual executable library rather than a rewritten surrogate

Keep LAB89 lexer/numeric/simple function helpers unchanged. Extend bounded Pratt token parsing only for necessary Bytes atoms, exact glued byte_at/len member calls, comparison groups separated by logical operators/argument commas, and larger bounded expression counts; composed control parser accepts guarded return when (lowered to typed if/return) and multiline glued-call arguments within parentheses. No general postfix guards, field/index/slice/member dispatch, arbitrary multiline continuation or value-if. The full real WC three-function family compiles and executes, including nested logic, multiline calls, lazy fallback and early guarded returns. No source rewrite or manual expansion of those functions.

VM representation: immutable Bytes payload is an exact ordered List[Int] of lexer-decoded bytes, restricted 0..255, max literal 1,024 bytes. Value copy/rebinding preserves alias snapshots. Only necessary Bytes typed input/locals/direct calls, byte_at(Int) with explicit internal OptionalInt presence (zero is present, negative/out-of-range absent), len(), lazy ?? Int fallback and scalar result. No generic aggregate or mutable payload, Bytes return/print, generalized optional/Result or external state. Actual compiler IR verifies byte payload, typed stack methods and fallback joins/call signatures alongside LAB89 branch target/typed stack verifier. Existing 4,096 total instruction budget preserved.

## Frozen reference and candidate

- 320 independent owned complete source adapters: all 256 single-byte lead values, 31 multibyte validity-boundary sequences, 7 offset conditions, direct continuation and byte_in_range controls, owned mixed stream scanner, immutable Bytes alias/rebind, byte-at absence/zero, lazy overflow and strict wrong-type/malformed/scope refusals. Exact independently expected outputs frozen before reference. 291 independent fatal UTF8 TextDecoder width-or-mixed-scan oracle cases (ignoreBOM=true); actual helper out-of-range returns1 because absent lead falls back to zero, reported as actual contract and not UTF8 validity. Direct helper/control values separately mathematically expected. All actual reference normal/force-frames 640 process runs agree on status, stdout and error class, and raw normal/forced reference stderr byte-identical. 312 successes, 1 expected integer-overflow, 7 refusals (6 actual reference parse/type rejects, 1 reference-valid unsupported Bytes slice), zero holds or math/reference disagreements.
- Actual XSH candidate batch compiled and executed 1,255 whole function bodies and 66,431 static bytecode instructions across all 320 exact-source programs. 312 success,1 runtime error,7 strict no-partial refusals, no holds or discrepancies. Actual whole scan adapter on mixed ASCII/NUL/multibyte/invalid/truncated data calls unmodified WC sequence_width as it traverses and returns 5 valid sequences, independently predicted. Actual F4 maximum scalar accepted width4; invalid leading/truncation/surrogate/overlong inputs match. Source-level helper width semantics, not total application WC, decoding, normalization or files.
- Frozen representative set 68 cases (4 single lead controls and all64 non-lead cases) executed in **136 actual candidate CLI processes** normal/forced against the corresponding already frozen actual references. 60 success exact stdout/status, 1 runtime status3/no stdout+semantic overflow class, 7 refusal status2/no stdout. Zero mismatches; diagnostic renderer/spans not claimed. Actual emitted IR for F4 max and mixed-stream scanner archived (the compiler-produced code is executable with real helper bodies).
- All 687 previous independently owned LAB83 and LAB89 frozen inputs replayed with exact old outputs/cases/compiled function/instruction counts (47/605/35 batches, no differences or partial code, including old budget outcomes). No repeated external reference processes for the previous inputs. All12 exact pinned xsht check/lint green. Prior synthetic typed stack join/backedge + target/type/depth/condition/fallthrough/no-return checks retained; new valid Bytes->OptionalInt->Int fallback join accepted, eight invalid data controls rejected (out-of-range byte high/low, wrong receiver/index, invalid optional production/fallback/join, wrong len receiver). Compiler-produced trusted IR only, not hostile arbitrary bytecode validator or memory/resource proof.

## Negative controls

Same fixed eight representative previously frozen owned case IDs (four-f4-max, whole-scan, alias-rebind, present-zero-lazy, absent-lazy-overflow, negative-index-fallback, end-index-fallback, byte-last), no reference changes between arms:
- Wrong NUL-as-absence: exit1, 1 exact failure, present NUL incorrectly evaluates overflowing fallback; genuine zero stays present in candidate.
- Wrong absent-as-present-zero: exit1, 3 exact failures (absent fallback overflow wrongly skipped, negative and out-of-range return zero instead of sentinel).
- Wrong unconditionally evaluate/choose lazy fallback: exit1, 5 exact failures (real F4 width, complete mixed scan, alias result, present-zero overflow, last-byte output).
- Wrong alias write-through mutates any previously copied equal Bytes slot on replacement: exit1, specifically alias-rebind value0 instead of expected20. Actual immutable value/reassignment witness is load-bearing, not only a structural assertion.
Deliberate copies only, candidate unchanged; mutant source/status/stdout identities retained. No timing or speed claim.

## Reproducible retained evidence

In lab/singularity/lab95-bytes-library, verified pinned products:

    node fixtures.mjs > fixtures.json
    node reference.mjs . "$XSH"
    node verify-source.mjs
    jq -c -f regression47.jq reference.json > runner-cases.json
    "$XSHT" check lexer.xsh numeric.xsh parser.xsh function_parser.xsh control_parser.xsh pipeline.xsh runner.xsh regression_runner.xsh run_owned.xsh frontend_runner.xsh expression_runner.xsh verifier_controls.xsh
    "$XSHT" lint lexer.xsh numeric.xsh parser.xsh function_parser.xsh control_parser.xsh pipeline.xsh runner.xsh regression_runner.xsh run_owned.xsh frontend_runner.xsh expression_runner.xsh verifier_controls.xsh
    "$XSH" verifier_controls.xsh
    "$XSH" regression_runner.xsh runner-cases.json
    node compare-cli.mjs . "$XSH"
    "$XSH" run_owned.xsh owned-cases/four-f4-max.xsh --ir
    "$XSH" run_owned.xsh owned-cases/whole-scan.xsh --ir

Retained fixtures/reference compressed deterministically as gzip base64 text; exact decompressed SHA256 fixtures d001d640ed9a8a88e88fdef5811a5751569f74ce8ffd519c8cdd06a5f3f73090, reference 96a1b0c8616e644cf8a35ece1270a204462b82cfa628d71d149ae1ee090780fc. Round-trip verified. `base64 -d reference.json.gz.b64 | gzip -d > reference.json` recreates exact oracle. Prior frozen inputs reconstruct via:
    
    jq -c -f regression47.jq "$LAB83/reference.json" > prior47.json
    base64 -d "$LAB83/boundary-raw.jsonl.gz.b64" | gzip -d | jq -cs -f regression605.jq > prior605.json
    jq -c -f regression47.jq "$LAB89/reference.json" > prior35.json
    "$XSH" regression_runner.xsh prior47.json
    "$XSH" regression_runner.xsh prior605.json
    "$XSH" runner.xsh prior35.json

Mutants: isolated copies same runner, same retained mutant-cases.json. First change `optional_int(data[byte_index], true)` to `optional_int(data[byte_index], data[byte_index] != 0)`; second change missing branch `optional_int(0, false)` to `optional_int(0, true)`; third delete VM fallback-skip's present conditional, retaining pop+fallthrough; fourth expand VM store: load prior slot and replacement, if both Bytes, incorrectly rewrite all equal prior slot values before the normal replacement. All exact mutant source hashes in manifest. Replay original positive and frozen negative controls; no original source evaluation outside the chosen deterministic pure library family. Next genuinely useful milestone is another exact real pure library routine requiring an adjacent data/control capability, not breadth-first grammar work or a native/full self-host claim.
