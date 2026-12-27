# Larger-host continuation: native convergence research

All arms below are experimental and **independent**. No production merge,
release, broad campaign claim or native performance assertion is implied.
The originating Linux cloud has a hard memory guard and the LAB14 build
stopped twice (including serial lib-only); do not retry it there. Use an
authorized memory-capable Linux host (e.g. Threadripper, dedicated available
memory and scratch space; prefer >=16 GiB available and >=8 GiB free scratch).
Keep the user's existing pinned Buildlib/toolchain and agent-admit/cpu-slot
workflow. If reproducing the GNU supplementary experiment, use the exact
GNU target/toolchain below; a musl/Crabc host build must be a separately
matched, preregistered target and not compared to the old GNU measurements.
Do not change allocator, compiler/profile/pins to make it fit.

## 1. Build and preserve the exact B baseline once

- XSH `4201fdd5ccafb958839a81aa25558a671ed31d9c`; [b-alias.patch](b-alias.patch)
  SHA256 `a59eccbfa142d3bfdb5dbfa6516e77f102ce131f337fd1980040aef41ffbe206`.
  Previously [qualified LAB12 B](../evidence/refresh/2026-12-27-lab12-native-b-4201.md),
  GNU native compare 1212/356/0 and 110/110 independent scalar/Tag/Bytes
  witnesses with expected refusals; direct scalar bypass held separately,
  not shipping or full XTS native proof.
- Fresh detached XSH checkout, `git apply --check /abs/lab/lab/lab14-integrated-layout/b-alias.patch`
  then apply. Verify `git diff --full-index --binary | sha256sum` equals
  the B patch hash. Keep exact full verifier. No active branch modification.
- GNU Rust nightly-2026-11-09, rustc
  `1.102.0-nightly (5b7b37aef 2026-11-08)`, full hash
  `5b7b37aefcb5b2fba3c2392bc9065b9e4602d494`, Cargo c07ac2c4d.
  XSH Cargo.lock SHA256
  `07719d70995e8215804515ded4ffcbc4e1b15af7f492a547f199430f0ea3be03`.
  Resolve only actual pinned dependencies via the authorized repository mirror
  first. Then build offline, serial core before bins to avoid pipelining:
  ```sh
  export CARGO_INCREMENTAL=0
  cargo build -v --locked --offline --jobs 1 --profile verification \
    --target x86_64-unknown-linux-gnu -p xsh --features native-lex --lib
  cargo build -v -Z unstable-options --locked --offline --jobs 1 --profile verification \
    --target x86_64-unknown-linux-gnu -p xsh -p xsht --features xsh/native-lex \
    --bin xsh --bin xsht --bin native-lex --artifact-dir "$B_BASELINE"
  ```
  This selects allocator-bun/default/native-lex/native-tests/net/ssh/tools,
  O2, 64 CGUs, no LTO. Verify one core unit and exact artifact identities.
- **Preserve the core .rlib AND full .rmeta siblings**, exact transitive
  dependency artifact paths/flags and build log/environment before any
  subsequent source experiment. The original cloud B rlib SHA256
  `0ae606653a718df23f8d1666346411fe65d12925d0a0ae3a987554952370dbd0`
  used `-Z embed-metadata=no`; stub SVH
  `8b51e5f09d7ad4e370fa1d673d084c66`. A metadata-only recovery emitted full
  metadata with different SVH `0cae0c65edd661f920b8939a12c1c7b6`; rejected.
  Do not pair mixed rlib/rmeta, repeat metadata-only guessing, or assume
  source hash alone guarantees compatibility. On the new host record fresh
  exact matching metadata and binary hashes, confirm a consumer crate can
  resolve the pair, and freeze them for the tiny future links. Keep preserved
  matching B outputs outside mutable Cargo artifact directories.

## 2. LAB14 persistent packed representation — one isolated candidate

See [full preregistration and failed build receipts](../evidence/refresh/2026-12-27-lab14-integrated-layout.md).
Exact root-approved [packed-runtime.patch](packed-runtime.patch), SHA256
`6fd22328ba49ea782c91b8fb27cd8b3dd0a148d415cedd9c4561b10400a2eb57`
against B+alias; combined B+packed source diff
`c411ae79cc6d26b49edf2290e7a95a16d56af1b6923340864e37e7e79b9c0b62`.
No completed candidate artifact or runtime proof yet. Candidate default off,
opt-in `XSH_LAB14_PACKED_RECORDS=1`, native packaging/launch must refuse.
The actual implementation reconstructs transient record cells on reads;
report retention and conversion separately. **Cross-program Name owner
bug risk** (`module_utils.rs` ignores packed record DenseList keys) remains
held; do not generalize to arbitrary scripts or production, even if the
bounded same-program corpus passes.

Apply this patch only to the isolated B source. Build core first with the
same exact command/flags above, then binaries serially. Include native-program
only for opt-in startup refusal, using a package built *off* from the archived
LAB12 [supplemental source](../singularity/phase4-b-4201/supplemental/native-b-dispatch-controls.xsh)
and sibling tag modules. Regenerate from exact source with pinned B emitter
and establish original 33/40 admission and known positive witnesses; package
paths may affect source/image bytes, so record new-host hashes and keep Full.
Old package hashes are in the prereg; do not silently pretend a regenerated
archive is the historical byte artifact.

**Exact smaller real corpus:** use the original GNU libxsh_net
`libxsh_net-9187bc184f23c453.rlib` (6,880,890 B, SHA256
`a0e0870039c61cde91053276a3debf48380d7e8c3c075984f07236cb812e85de`).
It was saved as a private user artifact; ask the owner for the file
rather than fetching/reconstructing a lookalike. Do not commit binaries.
Original [ordered member manifest](../lab14-record-layout/object.members)
and [name/size/SHA manifest](../lab14-record-layout/object.manifest.tsv)
are committed. Verify original archive SHA, use `ar t` and select all 64
.o entries in order (exclude only metadata); `ar p "$ARCHIVE" "$member"`
to fresh object files. Regenerate and compare the exact per-member manifest
before use. XLD source `a18d27b6dd885f487a7a7d65623753e9f6183bae`.
The full official 1217/1309-object musl fixture is distinct and unavailable:
see [LAB18](../../docs/research/LAB-18-native-workload-provenance.md).
Actual all-64 relocatable link was refused ([Lab #28](https://github.com/joshuarli/lab/pull/28),
[XLD #1](https://github.com/laputa-systems/xld/issues/1)); do not rerun
subsets or treat the parser cohort as a product-link benchmark.

- Use existing [census](../lab14-record-layout/census.xsh) and
  [atoms](../lab14-record-layout/atoms.xsh), the separate
  [packed ownership](packed-ownership.xsh) and
  [witness](atoms-witness.xsh)/[decoder](witness-summary.awk). Exact
  source and oracle hashes, input ordering and all routes in prereg; portable [ownership oracle](ownership-oracle.json) retains status, full stdout, exact stderr with only explicit fixture/executable path placeholders and original stream digests.
  With `XSH_MODULE_PATH=$XLD_ROOT XSH_PREPARED_CACHE=off`, invoke each
  script with all 64 object paths, then atoms `--source-control`, and
  ownership `normal|bounds|negative|cleanup`. Run A (baseline), O
  (candidate off), B (on), normal and forced frames; preserve error spans,
  stdout/stderr and status. When paths differ map **only** known executable
  and fixture path spellings in diagnostic oracles; never omit spans or
  other bytes. Re-run existing published XSH4201 reference controls if
  needed to establish portable expected diagnostics before candidate.
- Tiny real XLD CLI controls: [assembly and exact manifest](small-xld/).
  With GNU as2.44 run `as --64 -o fixture/main.o main.s` and same for
  answer.s; `head -c 63 fixture/main.o > fixture/truncated.o`.
  From the fixture's parent with XLD module path, run
  `xsh export-elf-control.xsh` to generate the seven exact CREL/RELA
  controls; validate `cd fixture && sha256sum -c ../fixture-inputs.sha256`.
  Use unchanged XLD `src/main.xsh -- -m elf_x86_64` with the actual
  `-static -e _start -o out main.o answer.o`, emit-relocs, `-r -o both.o`
  and second static link, CREL/RELA and malformed/undefined cases. Existing
  [expected file and diagnostic digests](small-xld/expected.sha256)
  plus observed exit43 for all three executables. These are independent
  regression controls, not claimed packed activation.
- Separate trace-only witness B normal, B forced and B xsht runtime-stats,
  O marker-only. Require actual live unique backing at checkpoint and
  equivalent ordered output; classify materializations/drops/late IDs.
  Actual trace/gates have not run. If green, separately do three Latin-square
  A/O/B, O/B/A, B/A/O plain and three stats rounds with independent RSS,
  allocation traffic and tracked peak separated. Freeze new-machine
  binary identities before measurement. These are the portable manual-equivalent
  gates for the frozen cloud controller described by SHA in the prereg; the
  path-bound temporary controller was not executed on a candidate or promoted
  as a portable runner. If no observed packed activation
  or semantic mismatch, no measured benefit conclusion. Full LAB14 primary
  thresholds remain untested even if small parser results are positive.

## 3. Other independently held mechanisms (do not stack the patches)

| Workstream | Exact source/patch and disposition | Next actual gate |
|---|---|---|
| LAB21 guard subtraction | [Merged Lab #33](https://github.com/joshuarli/lab/pull/33), seed `f23d8dd335403a39f7f0ddcffd64080f2a46a124` (not B seed). [Patch guide](../../docs/research/patches-lab21/README.md), common-stdlib.patch SHA `586a35ff6780c8324db27f3db4701d7d0bce2ccb8368ecd3967a1b0644b53624`, candidate-guard.patch `cedc0a09daad3c558e4d5677061d76639ed55ed8c2363fa3dbe7383cfa6b0883`. Source-only, both apply-check, incumbent checker 8 old+8 migrated+1 invariant green; no matched compiler result. | A seed+common, B identical+candidate each exact matched pinned build. B must reject old and admit migrated/all450 exposed accepted corpus, actual independent effect/cancel/argv controls and matching guide. No exposed program execution or dormant formal schema claim. Separate language decision. |
| LAB22 record observation | [Merged Lab #32](https://github.com/joshuarli/lab/pull/32), exact 4201 source-only, [record-observation.patch and decoder](../lab22-record-layout/), patch SHA256 `0625fb68cc1dce5127003482904b7258396c8a1cc2537e941f580914ea96a31c`, decoder `b9546f4ec41f5484b81b0aa07df025feafb45542c5df7a4423d3ab7eddcbe1d1`, shape manifest `32813d641aa8cb4479fcc34289416906d4b73d3d867640c6dce9a322d91178d7`. [Merged typed controls #37](https://github.com/joshuarli/lab/pull/37), commit `34513eb3952aee1fae9d554224d26bd3fde02a6f`, [own larger-host guide](../lab22-record-layout/LARGER-HOST.md). Actual current XTS Cursor11+Context57; typed reference controls qualified, no new instrumented observation run or layout patch. | One independently approved observation build only; actual construction/clone/COW/spread physical observations on exact current XTS Tinyspy corpus, do not conflate with LAB14 packed rows or propose layout wins from site counts. No product adoption. |
| LAB23 nested store consuming forwarders | [Merged independent reference #35](https://github.com/joshuarli/lab/pull/35), [effect contract](../evidence/refresh/2026-12-27-lab23-effect-contract.md), [merged prototype #36](https://github.com/joshuarli/lab/pull/36) at `3fddfbdc6485b92a39e4836ebd654e825006ef57`, [task](../../docs/research/LAB-23-native-consuming-forwarders.md) and [patches](../singularity/phase5_forwarders/), exact B+alias base. Translator-only clone-probe SHA `7c2031906d522c3078ec8efe0c8931034e868fc76f1bf4bc5cb03ae77e193ebe`; separate guarded helper SHA `90b8cf24bd53440962e9a5e2ecc379719a7249953e17146cdb858bed1cc8473f`. 18/18 normal/forced reference controls; 0/11 B baseline admitted; candidate emitter linking blocked by missing B full metadata. No native proof or ownership pass. | Use fresh matching B rlib/rmeta from Step1 for isolated emitter-only candidate, then exact two positives/nine refusals and actual native entry/fault/complete diagnostic/timeout oracle on real fixture; full unchanged XTS296bb334 scanner/Tinyspy gate. Guarded helper is a distinct alternative requiring review, do not mix. |
| LAB26 command splice AST inspector | [Exact inspector preregistration](https://github.com/joshuarli/lab/commit/2b66ab18ad8382c0001a02dec2db56fde4a54d6d), task/evidence LAB26, [inspector source](https://github.com/joshuarli/lab/blob/2b66ab18ad8382c0001a02dec2db56fde4a54d6d/docs/research/patches-lab26/inspect.rs) SHA `e96b60e2c1ecbec0bec219005d0469e95a3c1e273ffb0d69de2fc78456369490`. Seven exact controls preregistered at2b66ab18; no inspector link because B full matching metadata unavailable. Initial source oracle is command/non-command classification, not runtime argv evidence. | Tiny read-only AST inspector link from exact matching B library/metadata; check all seven role/byte-span controls before any fleet census. No core change or command-splice syntax proposal until actual evidence. |

Sequence to minimize core builds: first establish and preserve exact B pair,
then independent emitter/inspector tiny links without rebuilding B; choose
which single next large source experiment matters, each isolated from the
others. LAB21 different seed and semantic language change should remain
separate from the B representation arms. LAB22 observation and LAB14
representation have distinct purposes. All primary product qualification,
actual Crabc/musl both Linux architectures and user decisions remain
outstanding. **Nothing in this handoff grants production promotion.**
