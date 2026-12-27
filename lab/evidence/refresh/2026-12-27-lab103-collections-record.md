# LAB-103 result: actual shuf wide-arithmetic collection and record execution

Preregistered #122 / b55c3e3d664c5fc4e9fd0b40e791d688ca6f996b before new fixtures/reference/candidate; explicit one-row prior scope amendment 81e654bf5e1de3bd0351eeae8eda1efc1900af58 before candidate execution (parent approved). Published Linux x86 Crabc XSH4201fdd5 / xsht pinned exact in prereg. Actual real source pinned core/shuf.xsh Git blob 9917f9d9bd72f49d1818f04e9979a734ccda0b9b, exact line43 WideSum schema plus exact contiguous functions lines73–134, combined SHA256 3745faf16ab2a2421af3aebe8d5c666712c5b2ac6de5a0a0e6b178e1438ffde7 verified against exact Git commit. All 278 full source cases contain those **unaltered source bytes** as verified independently with per-file and per-source SHA and reference file bytes. Only authored deterministic scalar/full-result entry adapters appended. Four actual pure functions wide_less, wide_add, wide_subtract, wide_bit_length, not the random draw/shuf command implementation, no historical author corpus evaluation or arbitrary effects.

## Necessary typed collection and record substrate

Retain LAB95 scalar/Bytes/optional/guarded return and LAB89 control/budget semantics. Add bounded homogeneous List[Int] literal/build, immutable-value binding/call/return, len, exact indexed read, named-list plain indexed write and list append assignment. Exact named negative *literal* read counts from end, -0 is index0, computed negative and all negative writes fail index-out-of-range; direct list literal past-end negative literal rejected before execution. Bounds and typed receiver/index/RHS all checked. Reference error-order controls establish evaluate the index expression before RHS (overflow wins against RHS division-by-zero), but out-of-bounds store check after RHS (overflow wins on invalid position if RHS overflows); candidate reproduces both. No slices, generic collections, arbitrary lvalue paths or compound index write.

One closed WideSum schema {value: List[Int], overflow: Bool}, exact field construction and named member projections, typed direct call return and value snapshot. VM represents list payload as XSH value-semantics List[Int], copying on update/append; a list extracted from a record and changed cannot mutate the record, and previously saved binding remains intact. Type-check and worklist verify homogeneous elements, list count, index/store/append, record field construction/projection, range operand, direct call argument and return signatures and existing exact stack join/branch targets. Verifier assumes compiler-owned scope/init discipline (not definite-initialization or hostile external bytecode guarantee, consistent with LAB104 abstract model boundary). Finite single-positional range(end) evaluated once, direction from zero including descending negative bounds; loop local immutable, global 4,096 VM instruction budget retained. No general range allocation contract or count bound beyond chosen bounded source+VM scope. Compiler accepts only fixed scalar entry or fixed aggregate print(json.encode(main())?) adapter; result serialization occurs outside typed VM, no arbitrary program IO or generic record encoders admitted.

## Actual qualification

- 278 new independently authored complete source programs: 252 BigInt independent matrix outcomes (81 full unsigned 64-bit pairs × comparison/addition/subtraction with 8-limb big-endian arrays modulo 2^64 and precise carry, plus 9 bit lengths), 10 owned value/alias/range controls, 8 runtime-error and 8 strict refusal controls. Every published same-source default/forced reference run matched independent expected values/field structures where specified, no holds; 556 actual process runs, reference raw diagnostic bytes identical across routes. Full BigInt oracle compared all array elements in exact order and all named record fields. Candidate compares actual reference exact serialized stdout, not a checksum or scalar projection surrogate. Reference returned canonical full record e.g. max+1 `{"overflow":true,"value":[0,0,0,0,0,0,0,0]}`, subtract underflow eight255, and bitlength64. Record field snapshot and independent list update/addition/range tests match.
- Candidate batch compiled/executed 1,356 actual whole function bodies / 57,662 static instructions across all278 complete source programs: 262 success, 8 runtime expected failures (five index-out-of-range, three integer-overflow), 8 strict no-partial refusal controls, zero holds/diffs/partial. Six reference static rejects and two valid unsupported (slice and non-WideSum record). Actual emitted wide_add and record alias IR retained. Frozen representative 50 cases × normal/forced =100 actual candidate CLI processes matched reference statuses and exact successful scalar/full JSON stdout; normalized runtime kind/status3/no stdout; strict refusal status2/no stdout. Zero failures (34 successes,8 runtime,8 refusals). No raw diagnostic render/span parity claim.
- Pinned static xsht check/lint all12 clean. Synthetic valid typed List[Int] update, WideSum construction/projection and typed direct call accepted; nine malformed variants blocked: wrong element kind/count/index/store/record/field/concat/range/call. Prior typed control-flow/Bytes verifier witnesses retained. No malformed IR executed.
- Previously frozen 1,007 owned inputs replayed, not externally re-referenced. Original unchanged LAB83 47 oracle explicitly produces the one expected `wrong admission unsupported-list` (exit1, no other difference); actual candidate direct source process returns status0/stdout2 matching immutable actual reference, because new List[Int].len is precisely intended. Preregistered adjusted one-row 47 replay gives21 success/15 runtime/11 refusals with zero differences (66 funcs351 instructions vs prior65/346; only newly qualified source). Other 605 LAB83, 35 LAB89 and 320 LAB95 receipts byte-identical old stdout and static counts, all zero errors. No silent scope change. Total 1,285 distinct owned program outcomes across previous/fresh experiments, one explicit prior scope merge, not full XSH grammar/system coverage.

## Mutants

Frozen 11 source case subset chosen from existing expected cases, same oracle and entire real function prefix. Wrong list-set fixed to index0 fails5 actual value/array discrepancies (subtraction, asymmetric add, list/record alias witnesses, append order). Wrong value snapshot write-through when list slot replaced fails3 distinct alias/list/record witnesses; actual copied record result incorrectly changes to [99,...]. Wrong WideSum overflow field flips Bool and fails5 full record outputs despite same array values. Wrong range step always +1 fails descending-range (bounded step-limit, not hang). All four isolated mutants exit1. Removing *only* typed list-build element check in verifier permits wrong Bool element where Int expected; actual verifier control assertion exits3 at wrong_element. Candidate unchanged, negative source/hash/receipts retained.

## Reproduction

Inside lab/singularity/lab103-collections-record with verified pinned product binaries:

    node fixtures.mjs > fixtures.json
    node reference.mjs . "$XSH"
    node verify-source.mjs
    jq -c -f regression47.jq reference.json > runner-cases.json
    "$XSHT" check lexer.xsh numeric.xsh parser.xsh function_parser.xsh control_parser.xsh pipeline.xsh runner.xsh regression_runner.xsh run_owned.xsh frontend_runner.xsh expression_runner.xsh verifier_controls.xsh
    "$XSHT" lint lexer.xsh numeric.xsh parser.xsh function_parser.xsh control_parser.xsh pipeline.xsh runner.xsh regression_runner.xsh run_owned.xsh frontend_runner.xsh expression_runner.xsh verifier_controls.xsh
    "$XSH" verifier_controls.xsh
    "$XSH" regression_runner.xsh runner-cases.json
    node compare-cli.mjs . "$XSH"
    "$XSH" run_owned.xsh owned-cases/add-6-1.xsh --ir
    "$XSH" run_owned.xsh owned-cases/record-field-alias.xsh --ir

Exact retained fixtures/reference compressed deterministically as gzip/base64 text; round-trip verified decompressed hashes fixtures1478964ff6bf1b2540c29865774f521b4a8bbbb31d0959485a559509b589b5a5 and reference4f63591bc2fbaa5e9018aaafbc8259c9cb5f0160b5d5fb6345ad2b75afc03263. `base64 -d reference.json.gz.b64 | gzip -d >reference.json` restores exact raw reference. Prior owned fixtures reconstructed without re-running external reference:
    
    jq -c -f regression47.jq "$LAB83/reference.json" > prior47.json
    base64 -d "$LAB83/boundary-raw.jsonl.gz.b64" | gzip -d | jq -cs -f regression605.jq > prior605.json
    jq -c -f regression47.jq "$LAB89/reference.json" > prior35.json
    base64 -d "$LAB95/reference.json.gz.b64" | gzip -d | jq -c -f regression47.jq > prior320.json
    "$XSH" regression_runner.xsh prior47.json
    jq -c 'map(if .id=="unsupported-list" then .oracle="success" else . end)' prior47.json > prior47-adjusted.json
    "$XSH" regression_runner.xsh prior47-adjusted.json
    "$XSH" regression_runner.xsh prior605.json
    "$XSH" runner.xsh prior35.json
    "$XSH" regression_runner.xsh prior320.json

Mutants in separate source copies: list-set `data[position] = stack[n - 1].integer` -> `data[0] = stack[n - 1].integer`; store wrong alias copies equal List[Int] slots and WideSum.data when a list binding is replaced, then performs original replacement; wide_record Bool -> negated Bool; range-step always +1; verifier deletes only `return false unless stack[n - row.arg..] == ["Int" for _ in range(row.arg)]`. Run first four on exact retained mutant-cases.json, verifier on verifier_controls only. Manifest pins source and raw receipts.

Executable real collection-and-record family advances self-hosting substrate, not full shuf, random draw, native compiler, generic collections, lifetime/ownership or full selfhost. No production/native changes or speed claims. Next adjacent useful family should be another actual deterministic consumer before expanding grammar broadly.
