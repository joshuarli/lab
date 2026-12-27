# LAB-14 companion — opt-in persistent packed record experiment

Prospective companion to LAB-14; owner’s standalone codec and parser census
remain separate. The real 64-object link admission failed as documented in [Lab #28](https://github.com/joshuarli/lab/pull/28); the full 1,217/1,309-object musl link is unavailable. This is an admitted parser-only secondary experiment with small real XLD regression controls, not proof of the primary product thresholds.

## Frozen implementation and build

Root-approved isolated base: XSH `4201fdd5ccafb958839a81aa25558a671ed31d9c`, plus the already-verified three-file B+alias patch SHA256
`a59eccbfa142d3bfdb5dbfa6516e77f102ce131f337fd1980040aef41ffbe206`.
Shared exact B library `0ae606653a718df23f8d1666346411fe65d12925d0a0ae3a987554952370dbd0`.
Frozen candidate patch `6fd22328ba49ea782c91b8fb27cd8b3dd0a148d415cedd9c4561b10400a2eb57` passes apply-check on this exact B+alias source. Candidate uses generic observed exact record shape (four signed Ints + one optional exact four-Int record, with names/order checked), retained Arc slab, explicit fallback and detached row materialization on read. It is experimental interpreter-only and defaults off, enabled only by process-start `XSH_LAB14_PACKED_RECORDS=1`. It does **not** claim zero transient reconstruction. Unknown flag values are off. Native package/load/install/start reject opt-in. Full verification remains unchanged.

Same pinned GNU x86_64 verification target, Rust 1.102.0-nightly `5b7b37aefcb5b2fba3c2392bc9065b9e4602d494`, Cargo c07ac2c4d, existing dependency mirror, `Cargo.lock` SHA256 `07719d70995e8215804515ded4ffcbc4e1b15af7f492a547f199430f0ea3be03` and toolchain file `66bb8d8f43ba11ffd86a053b83ac51066a000eef20731235b545dc0606e8fd44`. Shared core features allocator-bun/default/native-lex/native-tests/net/ssh/tools, verification O2, 64 CGUs, no LTO, CARGO_INCREMENTAL=0. Baseline unit graph SHA256 `440194fe01ed3b0a5bf7a16e95469abd95cd56fdf699d27ccf49572f3e81568c`, actual baseline build log SHA256 `ef31cb4243f485181031d58cebcc6e598b6bd8de30e7213b8e9d9df3beef0848`.
Actual preserved baseline A xsh SHA256 `b2fa547b383f04d16e434e5d3a3f97cc13a7f3cf1be1b52f75206c166c60da08`, xsht `6519441df297b4758d0c79e66c9344c4300d08ed051790b386e1c39a30e6b111`. One baseline bin+auxiliary xsht lib build 128s, B core verified unchanged before/after. B library includes earlier opt-in native-lex but no layout changes; same base for every arm.

One candidate core build only, same isolated checkout/cache and verified pins, budget 45m and >=750000 KiB free scratch and >=1500000 KiB MemAvailable. Actual command:
```sh
CARGO_INCREMENTAL=0 XSH_NATIVE_PROGRAM=/absolute/frozen/supplemental-package \
 cargo build -v -Z unstable-options --locked --offline --jobs 2 \
 --profile verification --target x86_64-unknown-linux-gnu \
 -p xsh -p xsht --features xsh/native-lex \
 --bin xsh --bin xsht --bin native-lex --bin native-program \
 --artifact-dir /absolute/fresh/candidate-artifacts
```
Supplemental existing package used only to verify native opt-in refusal and off controls: compiled.rs SHA256 `d3d9a5baa20ac33f6ce485c7aeb0f6c0da3ac39455a1ef5244707202bf3c4207`, image `6528b683d3b12975d0233ec5c64bb45981b185273e041a9b377d2181c6bc3937`, sources `cfd326d71765677bfae9560deada58aa7f2eae8c0c29ed38a23a108a8116402c`. No new consumer package/link or shipping claim. Preserve actual build result, core and four executable hashes before runs.

## Frozen data and exact gates

XLD current exact `a18d27b6dd885f487a7a7d65623753e9f6183bae`, same real archive original 64 object names digest `79fc961031423d3dab592df76f78d2be320399b3e25a778710883a1c81714dee`, name/size/SHA manifest `b725b7d16471a46f05b3d9f5f4674ed133bba9b359448d3f0b77a93d4338e762`. Verify all inputs prior to every batch. Existing exact checked-in/public Lab fixtures produced separately by owner:
- `census.xsh` SHA256 `a4993c2cbaf2228d81003e2896c2ca03975f85160d6c1c09ae24f927dadca45d`, pinned output `6ec142d71ec7f890e30799671da758ba767af207accbc6a17cdba1a57b9863fd` (21,165 B).
- `atoms.xsh` SHA256 `fe24ea364026493e6746af65997525b0f7f63afa48ba1f339f6b20e3b64781be`, exact 877,313B ordered atom output `d79f5a10d7e97666f849fef2efc438f604213d38189ffb293004ca872685b548`; source-present TLS relaxation control `--source-control` exact output `5c827ec44398af221e61a2c4fd206cbae67b8c10f4ad6648c909f0d204d35f82`.
- `packed-ownership.xsh` SHA256 `8313dbca0f5c4fa2f0262f2681b442ad0e671c129f7d107fde54537efd362969`: actual XLD record types, 24-row threshold crossing, nested Set/compound Set, COW saved snapshot, extrema/null/Some, sort/concat, Any/require/exact/stripped and width-mixed fallback. Exact known normal0, bounds3, negative3 and cleanup3 routes; compare full output and exact diagnostics/source span/call path to pinned records. Normalize only the precise `executable:` path per binary identity, never remove other diagnostics.
- `atoms-witness.xsh` SHA256 `8f9f836ede0937224df1b09c3c64579c0dd1c0f0bb5970ca2de1f6ac5a50d2b7`: independent marker after units retained, per-list BEGIN/END 13,731 each; normal pinned stdout equals atoms output; baseline stderr marker-only SHA256 `91c64de06bc5e2aa98293b51b2087b70ee1d7086b0a8f63c9017b7593bc4df5c`.
- Existing independent real two-object XLD controls (`main.o,answer.o`, truncated and CREL controls) input manifest `75b001883dbf89864260bac9ca54b2785248b3feecfd1d836eece4cf5621f7ac`, expected output manifest `c45b998f2b33d58ecb83e7caf3cd107c4f8a22892bc723678c1cdd2c86a8c7e9`. Reuse exact successful `-m elf_x86_64 -r`, final static link/emit-relocs + executable exit43, malformed/undefined no-output statuses; no full-archive retry.

Arms A = preserved baseline B+alias, O = candidate default/off, B = candidate opt-in on. All use same GNU profile/allocator, same exact XLD root, same fixture absolute names and all 64 paths in original order; `XSH_MODULE_PATH` exact XLD root, cache off, LC_ALL=C, no profiling/trace env during plain runs. One ordinary and one forced-frame each arm on actual census, ordered atoms, TLS source-control and ownership modes. Compare all to original pinned outputs and between arms. Missing shape activation, any semantic difference, silent panic, wrong diagnostics or failed resource gate stops measurement. A malformed opt-in value (2) must produce ordinary output and no trace events. Confirm candidate native-lex opt-in package and compare/load reject explicitly without publishing; native-program opt-in must status2/empty stdout/exact guard, opt-in off supplemental `bit-success` status0/empty outputs. Off native compare existing 1212 inputs/356 expected failures/0 mismatches, deadline/interrupt gates intact. Additional native launch test uses exact existing package only.

Separate trace-only witness on B and O, `XSH_LAB14_PACKED_TRACE=1`; stdout must match same exact atoms. O has marker-only stderr. At B's retention marker reconstruct live unique Arc backing IDs from pack/slice/push/store/drop; record actual live len/capacity/row/shape byte counts, account COW identity, drop, reallocation and read-materialize/fallback separately. Do not count cumulative pack events as retained; group per-list materialization by BEGIN/END and match live backing IDs at checkpoint. Initial exact final object cohort has 580 lists >=16 holding 26,834/45,828 rows; this is logical eligible ceiling, not observed runtime physical retention. A/O/B real row outputs must match. Candidate packed row vector capacity + shape size is requested bytes, not total allocator-resident size or measured baseline typed retained bytes. No physical baseline retained percentage claim from standalone mirror or thread-local estimates.

## Fixed sampling only after green semantic and retained witness evidence

Three Latin-square rounds A/O/B, O/B/A, B/A/O, serial same host/corpus. Separate plain and instrumented `xsht runtime-stats --json` batches (9 invocations per batch), each cap 120s, independent OS wait4 max RSS and exact stdout/stderr/status. Instrumented reports: construction and execution allocation requests/count/traffic, tracked live/peak/thread attribution; require tracking active and no route/worker mismatch. Do not conflate thread-local peak with retained physical typed storage or RSS. Record CPU/wall only context and A/A scatter from repeated baseline; no performance threshold claim on contention. All trace and witness runs excluded from timing. Fail closed on any mismatch/no actual packed storage. Original LAB-14 product thresholds (>=25% live target, >=8% peak, <=5% CPU regression) apply only to matched complete product workload and actual physical attribution; this secondary parser experiment may refine or falsify representation, never promote full product. No shipping, production source/PR edits or new release.

Independent witness summary decoder `witness-summary.awk` SHA256 `57b9fe801b073703cc2b90c31fe0d4a5a274fefd474d8b1bdaadbc6e79f9eb96`; marker-only anchored summary SHA256 `090931c907dd788bfff7b1efe0106b215997e5c3f1c08d4edc5041f56ef5370b`. Freeze these before candidate run. Decoder attributes exact per-list read events only to registered live checkpoint pointer, classifies late/ambiguous separately. Independent reviewer will inspect raw trace/metric receipts.

The independent wait4 qualification controller (local temporary tool, not production code) is frozen at SHA256 `4eedc113752b4830c9b29b26b6d6eca866b68abf54ff7eebbbb8dcfe7219e3a9` before executing any candidate. Separate `gates` and `measure` invocations; exact expected outputs/diagnostics and object manifest verified, native controls clear module-path override matching prior package execution, resource guard during all runs. Controller wall polling is context only. Candidate applied full combined source diff SHA256 `c411ae79cc6d26b49edf2290e7a95a16d56af1b6923340864e37e7e79b9c0b62`, unit graph confirms one exact core unit. No candidate outcome yet.

### Resource stop in initial build

First exact candidate Cargo attempt stopped by the preregistered memory guard (exit143, MemAvailable below 1,500,000 KiB; scratch space not exhausted). Build log SHA256 `e168f55e29a5aae1e5ef02c98077c4ee781ea8f96661b92cb346bc8aa87af214`, unit graph SHA256 `3d788b291e1e0a37a1a895dba1318d289d58837d1ddd5c4844f76e593119d64c`. No Rust error diagnostics; xsh metadata had been emitted and Cargo pipelined xsht library codegen while xsh core codegen was unfinished. No completed candidate xsh rlib or executable was present afterwards. Original baseline library copy and both baseline binaries rehashed exactly. No candidate execution or result. The resource guard is not weakened. Any resumed scheduling requires a prospectively recorded coordinator decision before running.

### Prospective resource-scheduling deviation (approved before continuation)

The coordinator approved exactly one same-source, same-toolchain, same-feature/profile continuation after the unsuccessful guard stop. Use one job and explicitly complete the XSH lib before compiling any dependent xsht or binaries; Cargo's initial multi-target metadata pipeline caused the resource stop. No profile, pins, optimizer, features, allocator, test, source, artifact/package or guard changes. Run `cargo build -v --locked --offline --jobs 1 --profile verification --target x86_64-unknown-linux-gnu -p xsh --features native-lex --lib`, same existing isolated worktree/cache/toolchain. Once the exact candidate lib succeeds, record its SHA256 and use the same original multi-bin command with jobs1 and a guard against **any second xsh core invocation**, verifying lib unchanged before/after. Total continuation bounded to the original 45m resource envelope (core 35m max, binaries 10m max), same scratch/memory minima; no parallel competitor build or benchmark. If the memory guard triggers again, stop and record failure without lowering safeguards. First failed attempt and unchanged baseline retained. No second successful core build, no candidate evidence inferred from compilation alone.

### Prospective activation witness amendment (before execution)

Independent LAB-14 reviewer identified a distinction: normal xsh trace alone does not prove actual packing under forced frames or under the xsht allocation tracker. The coordinator approved a separate exact all-64 `atoms-witness.xsh` trace-only run under forced xsh B and xsht runtime-stats B, same actual decoder/row markers and byte oracle. Separate controller SHA256 `1e7958bdce00c9e301611d19d69d7dd31275f0f8c554b7774e7ff84927572903`, original matched script unchanged. Require actual matched unique checkpoint backing and rows for each route to claim activation; absent/undecodable/unsupported marker evidence is explicitly no activation proof, not a pass. Separate stdout/status/trace/raw report retained. No instrumented duration, traffic, or RSS from these extra trace runs enters matched measurement; no benchmark inference from the flag alone. Run after original semantic gates and before interpreting candidate A/O/B stats evidence.

## Final integrated disposition on this host: resource-blocked / inconclusive

The approved same-profile, exact-feature serial continuation stopped the
**same memory guard**. Actual receipt: disk free2,415,556 KiB, memory
available1,493,468 KiB (<1,500,000 KiB). Exit143. This was lib-only jobs1,
with no pipelined xsht or dependent binary compile. The compiler emitted no
Rust error diagnostics, but no candidate core rlib completed and the artifact
directory remained empty. No bins phase, native opt-in refusal, retained
trace, A/O/B semantic or measurement runs were possible. No direct activation,
retained-storage result, allocation delta, peak RSS comparison or performance
claim follows. Do not run a third attempt or change the profile/guards.

| Actual artifact/context | SHA256 |
|---|---|
| exact combined source diff, preserved | `c411ae79cc6d26b49edf2290e7a95a16d56af1b6923340864e37e7e79b9c0b62` |
| serial core log | `ba8b0b2c9b02d399e14f44a5c4bb4a13900acec130d8b7c1e89c8d84e0c25b08` |
| serial resource stop receipt | `45f0f5faca102f6c3955930d5eb4e1845540af03c4b72d32ba0e36989b800b9c` |
| preserved original B rlib (rehash after both stops) | `0ae606653a718df23f8d1666346411fe65d12925d0a0ae3a987554952370dbd0` |
| preserved baseline A xsh | `b2fa547b383f04d16e434e5d3a3f97cc13a7f3cf1be1b52f75206c166c60da08` |
| preserved baseline A xsht | `6519441df297b4758d0c79e66c9344c4300d08ed051790b386e1c39a30e6b111` |

The source remains an isolated research candidate, not a validated runtime.
An additional independent source review found a **cross-program Name-owner
hold**: candidate `PackedRecords` retains field names as program-scoped
`Name` IDs. Existing XSH `src/runtime/eval/lowered_run/module_utils.rs:65–91`
`has_program_record_keys` and `own_cross_program_record_keys` only detect
ordinary record/list/shared-list representations, not packed-record DenseList
payloads; `retain_cross_program_values` and
`explicit_run.rs:4751–4762` invoke that exact ownership path on differing
`FullProgram` pointers. Leaving packed rows opaque to that conversion can
carry names across a symbol-owner boundary incorrectly. The intended parser
cohort imports static XLD modules and source inspection found no dynamic
eval/load-module call in those selected paths, but no candidate ran, so no
runtime owner-crossing claim or cross-program semantic qualification is made.
A future separately preregistered experiment needs actual boundary demotion or
owned names with an exact owner-crossing oracle. Keep opt-in research-only;
do not promote as a general representation.

**Decision:** defer this integrated build/measurement until an authorized
host has sufficient memory for the same exact profile and complete bounded
gates, or a separately reviewed leaner representation addresses the owner
boundary. Do not infer runtime safety from a metadata build or infer benefit
from the missing executable. The accepted existing LAB-14 all64 parser census
and standalone measured codec model, plus the separately recorded actual XLD
link refusal, remain valid within their stated limits. Full product threshold
remains unfulfilled. No XSH product branch, release, or promotion changed.

## Shared artifact metadata preservation limitation

The stopped core attempt replaced/deleted the original B full .rmeta sibling.
The independently preserved exact B rlib was compiled with
`-Z embed-metadata=no` and includes only a metadata stub, not a full standalone
Rust metadata library. A later authorized tiny emitter link against this copy
failed before producing an executable: `only metadata stub found for rlib dependency xsh. Please provide path to corresponding .rmeta file with full metadata`.
Original failure stderr SHA256 `7dfd6627be5d7c3b90d9bc8d66c084176d67d146f2d8df1db155121ab08674e5`.
Scoped artifact search found no original B full .rmeta. Candidate metadata is
different and forbidden. Preserve full .rmeta siblings with retained libraries
in future.

### Prospective one-shot metadata-only artifact recovery

Coordinator approved one bounded **metadata-only** operation, not core codegen,
Cargo or a new library/product. Exact original 491-token rustc invocation
(NUL-separated SHA256 `e85619c5c9a26ca22e3948b6d6a4813135c06c64c2c1c06f37f13e040dc393d9`,
original build log SHA256 `b17d45bd665e2274d5d2c276e377aecf7b57350475af056115182c2707b61c8c`)
at exact original source pathname restored to B+alias after freezing both
patch files. Only change `--emit=dep-info,metadata,link` to
`--emit=metadata` and `--out-dir` to fresh isolated output. Restore exact
original Cargo environment used for embedded sources, OUT_DIR generated
symbols SHA256 `cabcc83c2dc44a0a06d74d80cb217ddd3bf2e1fd2abb2a2dac51dd85ce2d75b2`,
original metadata identity `375d5dbbc147643b` and extra filename
`-b3c7476f44ef93d9`, all existing exact extern files and search flags.
One unused host-side xsh search directory is absent; no explicit extern file
is missing. Do not invent a dependency, substitute another metadata file, or
change a search flag; compiler failure stops the attempt. Same pinned rustc,
10m cap, unchanged 1.5GB memory guard.

Independent identity witness: exact rustc commit
[`5b7b37ae` metadata layout](https://github.com/rust-lang/rust/blob/5b7b37aefcb5b2fba3c2392bc9065b9e4602d494/compiler/rustc_metadata/src/rmeta/mod.rs#L81-L93)
and [encoder](https://github.com/rust-lang/rust/blob/5b7b37aefcb5b2fba3c2392bc9065b9e4602d494/compiler/rustc_metadata/src/rmeta/encoder.rs)
show that default crate hash is derived from the encoded full metadata and
then stored in the stub header. The independently verified B rlib's
`ar p lib.rmeta` ELF has a unique Rust metadata header at offset96,
version0x0c; original 16-byte SVH at header +24 is
`8b51e5f09d7ad4e370fa1d673d084c66`. Recovered full metadata must contain this
exact original SVH and exact target/identity, unlike the candidate metadata
SVH `1e1243f88d87c95ba736f295284234bb`. Require actual rustc dependency
acceptance against the preserved B rlib; any mismatch, guard, timeout or
missing explicit dep stops with no second attempt. This recovers only the
original pre-LAB14 B artifact identity, not candidate qualification.

### Metadata-only recovery result: output rejected, no retry

Exact source restored and B+alias diff independently rehashed to
`a59eccbfa142d3bfdb5dbfa6516e77f102ce131f337fd1980040aef41ffbe206`.
All 45 explicit dependency files verified before/after. Original B library
rehash unchanged. The one rustc metadata-only process exited0 at
84,066,235,354 ns without triggering a guard; emitted full 21,345,592-byte
metadata SHA256 `4b1db448dc60c49ff41ef2901afc0c5821de13b3ab819181cfff36e852346064`.
However the actual full header SVH was
`0cae0c65edd661f920b8939a12c1c7b6`, **not** the original B stub
`8b51e5f09d7ad4e370fa1d673d084c66`. The check failed closed (controller
exit1), no Rust consumer link was attempted, no second attempt or guessed
flag change. The recovered metadata and separate candidate metadata are
both rejected as companions to existing B rlib. No new working core.
Receipt SHA256 `f6a1ac8b814e0bc5c29d3213bea599068aa9c1d68b1349bb80d9df2d7562c0cd`;
actual argv JSON `06feaff0d91f52985fd23f51443b3261d43dedfb78306f99f192816cbc4b69a8`;
external dependency SHA manifest
`3ef69a96d9de5a6f07fb4575b4f658046e0359c97e9d7952afffa3a1ef1cd2e3`.
A likely explanation is that metadata-only compilation produces different
encoded metadata from the original codegen invocation; the cause is not
established and matching crate metadata cannot be assumed from matching
source/options alone. LAB23/LAB26 existing-artifact direct rustc links
remain blocked. Preserve exact rlib **and its full matching rmeta** in a
future authorized build; independently verify their Rust metadata SVH.

Additional source follow-on, not tested or implemented: actual XLD
`src/elf/object.xsh:397–412` appends packed `read_relocations` results to
initial empty relocation lists. XSH `src/runtime/eval/lower.rs:11079–11088`
List/SharedList-left plus DenseList-right unconditionally materializes
`to_values()`; nested path storage
`src/runtime/eval/lowered_run/indexed_run/assignments.rs:402–437`
may repack via held-value freeze. A future separately reviewed
empty-left append identity could preserve dense RHS after evaluating and
validating both operands, retaining exact effect/error/COW order and
avoiding reboxing/repacking. This is an unmeasured mechanism, not ownership
inference or an authorized change to the frozen patch. Current XLD field
names include non-preloaded `symbol`/`addend` (kind/offset/source are
preloaded), so the cross-program name-owner hold is material rather than
a generic theoretical concern.
