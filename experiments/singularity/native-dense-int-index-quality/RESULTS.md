# Native code quality: dense integer indexing, prospective factor

**Reference qualification only; native candidate unbuilt.** Exact XSH
ordinary release `34d13701b43f9850420efc98e68b0f87bec74565` and XLD
`b392fad3ae3e81d596a571b344135b5269f1f2a8`. [Source identities](SOURCE.tsv)
and prior [prospective registration](prospective/PREREG.md) delimit the
factor. This checkpoint neither changes XSH nor claims a speedup.

## Why this factor

Current tracked generated cases (Git d0ce1cc5, lines 172, 174, 851–858)
route scalar integer indexing through `rt.list_at(...At)?.int()`.
Runtime (05eb5138, 823, 1016–25, 1074–76, 1210–16) uses generic value
and read representations; ordinary dense storage
(`src/runtime/eval.rs` Git 026a3f568ff35f4bed3bbd981e7999b934797cda,
2514–21) constructs a generic Int or Null first. The three relevant
unchanged XLD kernels are binary search, list sum and sorted merge.
Checked arithmetic is already inline with cold failure handling.
A possible narrow factor is a checked scalar direct access for a proved
`List[Int]` borrow-place index, retaining generic fallback for all
other representations, same signed conversion, fault and At, and no
new admission. No production patch is included or applied; the private
draft is not compiled or measured. Existing optimizing codegen may
already remove this work; actual A/B assembly must settle that before
claiming a material optimization.

## Actual bounded reference results

The current ordinary pair hashes match XLD lab locks: xsh
`97807843b025a8194718a85f7beb5da2a6678261fa739e20995b1ab5bb6d4ad8`;
xsht `2ef6ee8fd31b3134ad2c1e617271bf8cdc4830fca0226b665c8cca8d289e1fd9`.
[Exact commands and raw output](ordinary-reference/normalized-receipts.jsonl)
cover 47 subprocesses; all controller assertions passed:

- 10 ordinary checker runs, all status 0; stderr is ordinary checker
  timing. 30 ordinary runtime arms (15 source/argument combinations
  each default and forced frame routes), each pair byte-equal before
  normalization. Positive list alias/copy and singleton output
  `11 33 91 7`; short-circuit output `false true true false`.
- Five signed/out-of-bounds controls (negative, len, Int min/max, empty)
  status 3, empty stdout, `index-out-of-range: list index`, exact span
  2:3–2:16. Nested base failure first at 2:3–2:12, index division failure
  at 5:10–5:15, both actual status 3 empty stdout.
- Six seed1/6, blocks4 varying inputs, output exact to an independent
  integer oracle and the ordinary routes.
- One local Rust compiler invocation, six emitted executable
  functional observations, all status 0 and same exact varying outputs.
  Rust compiler nightly 2026-11-09 (1.102.0), local
  x86_64-unknown-linux-gnu, flags `-O -C overflow-checks=yes --target
  x86_64-unknown-linux-gnu -A dead_code`. This is not the pinned
  owner musl build or same machine-code comparison; no timing recorded.
  The emitted binary is not included.

Input/output arithmetic independently rederived by the reviewer, along
with raw hashes and route checks; reviewer did not execute any tests.
The [metadata verifier](verify.py) checks the published normalized
receipts and independent oracle without invoking any product/compiler.
No claim about which physical storage form ordinary source constructs.
The derived varying Rust source retains kernel bodies but removes
original `inline(never)` attributes; the XSH kernel definitions are
unchanged. Historical six owner source/checksum controls are retained
separately; the old full-count values are not rerun at current pin.

## Before any performance assertion or promotion

The prior preregistration remains immutable. Clarification for a future
run: freeze exact build tool/flags/target/CPU settings, actual current
generated source and binaries before recording timing; declare separate
A/A and B/B paired repeats and preselect mirrored A/B blocks before any
execution. The prior A/B gate is a proposal, not yet a measurement.
The varying arithmetic oracle's logical-visit field counts search
calls or list/merge logical elements, **not** actual index loads,
machine instructions or executed loops. Verify actual assembly and
work retention in each engine, especially any invariant pass/hoist.
Use equal valid work, no Rust-only barrier, no unchecked behavior as
a supposed equivalent checked comparator. Separately enforce exact
ordinary/native positive/refusal/fault/span/interruption controls and
actual native dispatch (not timed). Runtime storage representations,
including optional and boxed/shared lists, must be explicitly qualified.
No polling/overflow/cleanup relaxations. Test actual unchanged XLD/XTS
whole gates on the exact candidate before promotion. No actual native
assembly, native dispatch, allocation, CPU/wall/RSS, 2x Rust parity or
whole-workload throughput result exists in this checkpoint.
