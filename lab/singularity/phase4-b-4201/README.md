# LAB-12 B replay artifacts (4201)

Experimental candidate only; see [evidence and disposition](../../evidence/refresh/2026-12-27-lab12-native-b-4201.md).
All files in this directory are source or bounded text evidence, not shipped binaries.

- `patches/final-b.patch` applies to exact XSH 4201fdd5. The prior
  `pre-alias-b.patch` and `bytes-len-alias.patch` preserve the discovered
  Bytes byte_len refusal and correction.
- `original/` preserves the exact first fixture/replay and final generated
  code; that direct scalar witness gate was rejected, not promoted.
- `supplemental/` preserves the exact preregistered test-only wrapper fixture,
  source modules, mode manifest, generated code and actual replay helper.
- `standalone/` preserves original feature controls, including the independent
  refusal controls. Run per-feature package/translate checks separately.
- `receipts/` has coverage, native-table and every actual supplemental run.
  Each TSV invocation row stores feature, selector, arm, exit status, SHA256
  of original stdout, original stderr and calls, then base64 stdout, portable
  stderr and calls. Decode the last three fields using normal base64; an
  field `-` denotes empty bytes. Only exact physical fixture/executable paths are
  replaced with `<fixture>`, `<interpreter>` and `<native>` in archived stderr;
  these are text receipts, not a fabricated executable or synthetic witness.

## Inputs and replay

Use a clean disposable XSH checkout of 4201fdd5ccafb958839a81aa25558a671ed31d9c,
the pinned Cargo.lock, Rust 1.102.0-nightly, x86_64 GNU host verification
configuration and offline resolved dependencies. Apply the final patch
(and always retain Full verification). In XSH checkout use existing Cargo:

```sh
git apply --check "$EVIDENCE/patches/final-b.patch"
git apply "$EVIDENCE/patches/final-b.patch"
cargo build --offline --locked --profile verification --target x86_64-unknown-linux-gnu -p xsh --features native-lex --bin native-lex
EMITTER="$CARGO_TARGET_DIR/x86_64-unknown-linux-gnu/verification/native-lex"
```

Use an isolated writable working directory containing copies of all
`supplemental/` files (including the two sibling modules). Invoke the
verified published 4201 xsh interpreter with the exact absolute fixture path;
set `LC_ALL=C XSH_PREPARED_CACHE=off XSH_NATIVE_TEST_DISPATCH=0`.
Create `baseline-interpreter/<feature>/<selector>/{default,forced}.{stdout,stderr,status}`
from each `modes.tsv` selector. Unset `XSH_INTERNAL_TEST_FORCE_FRAMES` for default
and set it to `1` for forced; require expected exit status and exact stdout/stderr
equality before packaging. Write `baseline-interpreter/results.tsv` matching
the recorded frozen table, and SHA256SUMS with absolute file paths (all 133
files, exclude SHA256SUMS). This is a new host-local freeze; source/executable
path placeholders in the archived receipt are not substituted into the real test.

Package the exact absolute combined fixture path using the verified emitter
with `XSH_MODULE_PATH` unset:

```sh
"$EMITTER" package "$WORK/native-b-dispatch-controls.xsh" "$WORK/package"
XSH_NATIVE_PROGRAM="$WORK/package" cargo build --offline --locked --profile verification --target x86_64-unknown-linux-gnu -p xsh --features native-lex --bin native-program
bash "$WORK/replay.sh" "$INTERPRETER" "$CARGO_TARGET_DIR/x86_64-unknown-linux-gnu/verification/native-program" \
  "$WORK/native-b-dispatch-controls.xsh" "$WORK/modes.tsv" "$WORK/package/compiled.rs" "$WORK/replay"
```

The exact package source and proof-image hashes may depend on the absolute
fixture path and compiler/toolchain. Before executing verify 33/40 admitted,
the seven original exclusions, all generated function table names, and the exact
compiled Rust direct-call structure; replay must require all per-selector
witnesses and zero forced witnesses, not just byte/status parity.
The supplemental replay is GNU-host verification, not a shipping gate.
The original fixture's strict witness replay is intentionally retained as
failed evidence; do not rerun link/qualification unless investigating precedence.

For inspection the archived package identities below are those of the actual
execution, not assumed reproducible across relocated paths:

| Package | compiled.rs SHA256 | image SHA256 | sources SHA256 |
| --- | --- | --- | --- |
| Pre-alias original (27/38) | 3d8e1bd79276947dee2ce6f6c480ce2015bec7ab3a4aa4e589ae94c5c65a13 | 82354eb0d6a942d672bfa300046d63f907339a32e3b06918c90d96e0995d3d6f | eb0a76499b29bf2718130c69385e36db2fba53b859cdc35c508d755a088469d9 |
| Corrected original (31/38) | d80f8469705c33b2e286653681d7bb9bfc71a0e53996ccf9dc8b2d3d2ddd3b18 | 82354eb0d6a942d672bfa300046d63f907339a32e3b06918c90d96e0995d3d6f | eb0a76499b29bf2718130c69385e36db2fba53b859cdc35c508d755a088469d9 |
| Supplemental (33/40) | d3d9a5baa20ac33f6ce485c7aeb0f6c0da3ac39455a1ef5244707202bf3c4207 | 6528b683d3b12975d0233ec5c64bb45981b185273e041a9b377d2181c6bc3937 | cfd326d71765677bfae9560deada58aa7f2eae8c0c29ed38a23a108a8116402c |
| Independent scalar final (15/15) | f523ed2d60558203fb98bf87a444dd7b6dd84c9a5c63315a51802b6c7f8d3383 | 2087dd4b924c214155e3c13f73ce05a904c23ef5b80b4350b1d06a4ebea2dc28 | d0fe87d3072f5872e72637499ca56c4d88ba31aa0653dea51e9d33e34cc044c0 |

Exact executable and library SHA256: baseline emitter
`abb8fc999fa2ef93d94d3d65fc6d37fb1902aa3eefa85cff05addcc4eb607218`;
pre-alias B emitter `05d1c45a25f8b5b0e49fb512f9f668de09dfaec2b70b05af61583b7e0727f1f7`;
corrected emitter `f26a7dcd3a878a8ab6e90c539bca105bc9f81be816e72c25dd77d63ded7ba73d`;
unchanged B library `0ae606653a718df23f8d1666346411fe65d12925d0a0ae3a987554952370dbd0`;
original linked binary `3b55284a1540f73d6efd6dd03e0fa0dd062f76171d1eeb2f33f4720d87a658fc`;
supplemental linked binary `80177453bafe50d85f20d650b907b2d4a4fbf95f1c2a8bb30e2229c0131d370f`.
