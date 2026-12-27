# LAB-18 — Phase IV provenance recovery (preregistered)

Preregistration date: 2026-12-26. Task: [LAB-18](../../../docs/research/LAB-18-native-workload-provenance.md).
Frozen task at commit `0364b85a052ae3151e06d5eca0268e583e40c07a`.
Task text SHA256: `e0b2ea2aae18c9ac050ba11ed2211d75c12d4199ae977ec7f97f16bee7d36863`.

Question: Can the exact original Phase IV XTS generated package and XLD 41-object input be recovered and independently bound to source/toolchain/arguments? No benchmark run, production edit, heavy build, sealed input, credentials search or alternate provider. Search the reviewed Lab archive commit `7f960c408fc245e821ce6d6ee704e611dfdfaf19`, relevant Git/history/PR and exact authorized workflow artifact metadata for the historic XSH `cbfcff1791a41ceecc43db100081303af6355549` and XTS `08f501b5185949daec8360916bf06e161e65d728`. Historical XLD input/source unpinned; do not infer a revision from byte counts. Use available exact recent alternatives XSH `4201fdd5ccafb958839a81aa25558a671ed31d9c`, XTS `296bb3346211fa91a6b28aeca644ea636430ac5c`, XLD `a18d27b6dd885f487a7a7d65623753e9f6183bae`, coordinated with LAB-14.

Search budget 30 minutes active. For each result record ref/path/run ID, artifact name and available digest, actual accessibility and scope. Original requires verified complete original source, toolchain, command, input manifest and exact artifact bytes/digests; otherwise distinguish historical missing, partial evidence, reproducible regeneration, and pinned current alternative. Matching sizes/counts/exit alone are insufficient. Stop at complete evidence or exhaustion of known authoritative sources; no claim of global absence. Preserve the historical receipts and report exact blockers/recipe/remaining gates.

## Results: recoverable code, missing original artifact provenance

Disposition: **refine/defer historical qualification**. The bounded search did
not recover complete original package bytes or the XLD revision/object manifest.
This is absence from the searched authoritative sources, not proof of global
nonexistence; the original devbox owner may still have them.

| Exact source checked | Observation |
|---|---|
| [Lab #21](https://github.com/joshuarli/lab/pull/21), original head `50778f45a5622b5323f182e7e791138ae3f052d0`, final head `35dd4310b0d57d787b91e406da06f7995fca5874`, merged `7f960c408fc245e821ce6d6ee704e611dfdfaf19` | All 14 changed files were enumerated across pages. They contain the donor, model code, receipts, verifier and planning documents, but no generated program package, executable, workload input manifest or raw timing samples. PR discussion endpoint and merged review timeline returned zero comments. |
| [Phase IV donor](https://github.com/joshuarli/lab/blob/7f960c408fc245e821ce6d6ee704e611dfdfaf19/lab/singularity/patches-phase4/0001-phase4-unified-native-substrate.patch) | SHA256 `f83d05ae3c85c5ad6da529406519e574bbb53ffc5ecab026c84932e94aafca6d`; previous exact historical apply-check passed, not a build. Incremental and fuzz receipt JSON SHA256 `3ee0f47227df131293322a70d9c94e8f391bdbfa6dccdb055bdd2ad14ec56bd2` and `b69effe0f9fab99b281f3046d3250b95e52899756c5423b2f6d4d0a233ec9998`. |
| [Historical incremental driver](https://github.com/joshuarli/lab/blob/7f960c408fc245e821ce6d6ee704e611dfdfaf19/lab/singularity/phase4_inc/bench_inc.py#L32-L70) | Explicitly expects `/home/antigravity/w/xsh`, `/tmp/phase4-pkg/xts/{compiled.rs,image,proof,sources}`; captures Cargo's live rustc flags rather than retaining the actual original command or dependency hashes. Results also reference `/tmp/phase4-inc-work/{xts_types.rs,xts_driver.rs}`. These paths were checked narrowly and absent on the currently attached Linux cloud, which is **not** the original devbox. The fuzz driver similarly names missing `/tmp/phase4-bins/{base/xsh,p4/native-lex}`. |
| Exact GitHub runs: XSH [Test 51981044931](https://github.com/laputa-systems/xsh/actions/runs/51981044931) and [Lint 51981044912](https://github.com/laputa-systems/xsh/actions/runs/51981044912), XTS [native 51983055371](https://github.com/laputa-systems/xts/actions/runs/51983055371) | Successful push runs at the historical pinned commits, but the artifact endpoint returned an empty list for each. The corresponding exact-commit PR-run queries returned none. Lab original/final PR head, archived merge push and preimage push returned no runs. These are not evidence of a donor build. |
| Relevant GitHub search and branch inventory | Four scoped issue searches (Phase IV/native, phase4-pkg, 41-object, 245,660) found only the already scoped delivery #1708. Four scoped commit searches (Phase IV, native-xts, native-xld, 41-object) found only the archive merge. Lab singularity branches yielded six names over both pages, including `research/singularity-phase4` and prior `research/singularity-v2`; Phase IV report exists only on the former of those two queried branches. No phase4 branch in the three product repositories; no singularity branch in XLD. |
| Previous LAB-9/10/11 XLD fixtures | Documented runtime closures are 1,218 x86 and 1,309 ARM objects in earlier receipts, not 41. The earlier ARM manifest is 36,718,024 bytes. Current exact XLD manifests are measured below. Neither count, source date, size nor exit54 identifies the 41 original object files. |

### Source recovery versus exact historical reproduction

Historical XSH and XTS source pins are real. The [historical XSH toolchain lock](https://github.com/laputa-systems/xsh/blob/cbfcff1791a41ceecc43db100081303af6355549/rust-toolchain.toml)
says `nightly-2026-11-09` with rust-src/llvm-tools; Git blob `ebe81958a5e6d5fce0f68a821608fa48c38f5547`. The historical Cargo.lock blob is
`c6b94f2040103a3b35a2ab97a92d1aeff1fa68d5`. The report instead states
`rustc 1.100.0 (0ef1bc386 2026-11-09)`. The independently available same-date
component set reports rustc `1.102.0-nightly (5b7b37aef 2026-11-08)`,
commit `5b7b37aefcb5b2fba3c2392bc9065b9e4602d494`. Do not silently normalize
this discrepancy or substitute a different compiler and call it the original.

The [historical XTS benchmark driver](https://github.com/laputa-systems/xts/blob/08f501b5185949daec8360916bf06e161e65d728/dev/perf/consumers.xsh)
has explicit Mitt (3 files) and Tinyspy (12 files) transpile argv; its
[scanner oracle](https://github.com/laputa-systems/xts/blob/08f501b5185949daec8360916bf06e161e65d728/dev/scanner-oracle.xsh)
defaults to the 7 Tinyspy source files. None identifies the reported 10-module
245,660-byte TS corpus or its 186,330-byte JS output. The original exact
selected argv/inputs, output hashes, original compiler invocation, proof,
timings and binaries remain unavailable. No original XLD commit or 41-object
manifest was found. An exact original replay is blocked until the author
supplies the original paths or content-addressed archive and build receipt.

**Regeneration recipe, explicitly a new experiment** (not run by LAB-18):
1. Obtain clean detached checkouts of the historical XSH and XTS commits
   above. Record tree IDs, exact donor patch hash, Cargo.lock hash,
   rustc/cargo `-Vv`, target, host, dependency hashes and Buildlib inputs.
   Apply the original donor before building, in that isolated XSH checkout:
   `git apply --check /absolute/archive/lab/singularity/patches-phase4/0001-phase4-unified-native-substrate.patch`,
   then `git apply` only if exact. Do not alter active XSH.
2. Use the exact repository toolchain/dependency pins; if original historical
   toolchain cannot be established, state that clearly. For a supplementary
   GNU experiment the supported build path is
   `cargo build --locked --offline --profile verification --target x86_64-unknown-linux-gnu -p xsh --features native-lex --bin native-lex`.
   Run from the historical XTS root with `XSH_MODULE_PATH=.`:
   `native-lex package src/xts.xsh /absolute/new/pkg`.
   Capture the complete refusal/admission list, generated source and every
   package member (including donor `proof` if present). Record SHA256 per
   member, checkout absolute spelling/module path, args, environment and
   timestamps of execution/compilation. This preserves the recipe, not
   the original bytes. The old [dev/native.xsh](https://github.com/laputa-systems/xsh/blob/cbfcff1791a41ceecc43db100081303af6355549/dev/native.xsh)
   already describes the actual package/build seam.
3. With `XSH_NATIVE_PROGRAM=/absolute/new/pkg`, build `native-program`
   using the same exact pinned product/profile; the output is executable,
   not an XSH script, so pass the CLI arguments directly. **Keep Full
   verification** in any donor run (`XSH_NATIVE_VERIFY_FULL=1`); do not
   promote the held experimental Trust sidecar. Require matched complete
   stdout/stderr/status/output tree, normal/forced interpreter and native
   actual dispatch, diagnostics and cleanup/interruption witnesses. Without
   the original 10-module input manifest, choose and label a supported
   alternative, not a reconstructed original.
4. Do not guess the XLD source revision or reconstruct a 41-object workload
   from count and byte size. Require original source, original ordered
   SHA256 manifest and commands. If unavailable, use the independently
   reproducible current manifest below.

### Pinned alternative — present-day exact consumer evidence

These observations are from previous/shared local qualification, not new
performance experiments. Rechecked file hashes here. They are separate from
the historical result, and GNU standalone is not shipping musl/Crabc
qualification.

- XSH baseline `4201fdd5ccafb958839a81aa25558a671ed31d9c`, exact published
  x86 Crabc xsh SHA256 `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`;
  xsht `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`.
  GNU verification compiler uses pinned rustc 5b7b37aef, Cargo c07ac2c4d,
  Cargo.lock SHA256 `07719d70995e8215804515ded4ffcbc4e1b15af7f492a547f199430f0ea3be03`,
  unchanged source and exact selected candidate patch. Baseline standalone
  emitter SHA256 `abb8fc999fa2ef93d94d3d65fc6d37fb1902aa3eefa85cff05addcc4eb607218`.
- XTS `296bb3346211fa91a6b28aeca644ea636430ac5c` source archive SHA256
  `bdde57014a1eab1e9d38f08740df59dc3d599c02ac51bdebb758b02c27a09fe0`.
  CLI root `src/xts.xsh` SHA256 `d583cd242c59a88fcf29b9a1eab91eb0b2f05bbd7a3da1fee80a0d39c571742a`;
  scanner oracle SHA256 `409f6e22b30ae2b825af8f95b198a158999f736eb0c2160aa4f494808f6fbc9a`.
  Package the CLI and oracle separately as above. CLI package (baseline)
  `compiled.rs` `910bbac19c7480bdf7457f3819fd30ada25314f4b060ab571950264294a1a466`,
  image `7c1d1452829e39691b8e843804129ddb441683fc10bfc48613555262a72ac592`,
  sources `9ce55dbd7e25f94ff816099b789d0061eed10d1c9517ac3dd31835757455a115`;
  316/1200 native functions admitted. Current isolated B alias candidate
  331/1200, image/sources identical, generated source SHA256
  `759a1820da357212a68b792b967720c7381bfaf372f807a185feb139512d63e7`.
  Oracle 37/64 baseline → 44/64 B, generated candidate
  `b5a50cc59e9542de834fe29ad49962568a3240e3412f5076cc8caf6ac09589ad`.
  Current scanner `scan_word` still refuses checked/compound nested store;
  `scan`/`first` refuse transitively. B is package coverage only on the full
  XTS CLI, not demonstrated full scanner native execution.
- Exact 12-file XTS workload (30,850 input bytes), from the checked-in
  consumer harness:
  ```sh
  export XSH_MODULE_PATH=. XSH_PREPARED_CACHE=off
  # fresh OUT for each arm; from XTS root.
  "$NATIVE_EXE" transpile tests/external/tinyspy "$OUT" \
    src/constants.ts src/index.ts src/internal.ts src/restoreAll.ts src/spy.ts \
    src/utils.ts src/spyOn.ts test/class.test.ts test/index.test.ts \
    test/mod/mod.test.ts test/mod/mod.ts test/mod/other.ts
  ```
  Compare with `"$XSH" src/xts.xsh -- transpile ...`, same argv, and
  `XSH_INTERNAL_TEST_FORCE_FRAMES=1` interpreter repeat. Input manifest
  SHA256 `f03223444e87d1913e00cc6e1e39c69ecbf19324071afc28d026205010b69059`
  (sorted relative names from `tests/external/tinyspy`, normal sha256sum
  lines). Exact output 12 JS files, 23,666 B, output manifest SHA256
  `0987db9e55ef18aa27bf3ffcda07e8773ba7db00340ab54a4e95c5b23b3cd6ea`
  (sorted names prefixed `./` from output root, normal sha256sum lines).
  Expected rc0, stdout `12\n`, empty stderr. Separate malformed
  transpile, type-error check, bundle, help and scanner oracle tests.
  Previous actual GNU linked baseline SHA256
  `5ee926cfcebd0d7eadc31b2ec46ad440c85db68b9811193adc900b9f405f3b01`
  and MIR-only SHA256
  `60634c8c6729a2cdbf552a993f8eeae499c67292711f95b7abf9d6c6f3ebebab`
  passed all six CLI controls with identical bytes/status/diagnostics.
  Separate actual native dispatch instrumentation recorded identical 70
  distinct outer entry IDs/names, not all dynamic calls. This is reliable
  current-source matched evidence; no historical 10-module or speed claim.
- XLD `a18d27b6dd885f487a7a7d65623753e9f6183bae` source archive SHA256
  `8855121130d7e90d33e2e5202b2b39554164a0f1883d3d65c819c10478ad906d`.
  CLI `src/main.xsh` SHA256 `22f328611e1f14d4a0733e723795b1f0810bfc3e50cbb80dafe2290a5327a73a`.
  Actual full baseline package 290/1407, corrected B alias 459/1407,
  identical image `cea127866b1d8fad94a5aeed0103c3fbfeebdc0b2c912c72e8670b9c68ad9249`
  and sources `990d5f3dc7e1ecf505f6c58160c0221e13e56a600cc59ae442ee56c7b680ad86`;
  generated source baseline `b7cd136fa5a4e02f17e93b4f3088151605fa623efe99e5051e535fb0bc9921eb`
  and B `242b6737b3a5d72f4fdb1cbeb1ac5855f2824e063dccdf2d3039d3027a8f3f9a`.
  Independent interpreter small-control gate: actual ELF/Reloc/Emit 225
  cases pass normal and forced at the pinned XLD revision; two-object
  executable SHA256 `015ff48c8c9d1ea98c58aaf35c93ee5a6f6a44ea54a5fe16ead99795f59c01a6`
  exit43, controlled undefined/truncated/malformed CREL input refuses.
  Prior input manifest SHA256 `75b001883dbf89864260bac9ca54b2785248b3feecfd1d836eece4cf5621f7ac`
  and output manifest `c45b998f2b33d58ecb83e7caf3cd107c4f8a22892bc723678c1cdd2c86a8c7e9`;
  those are small independent controls, not historical 41 inputs.
- **Full exact XLD runtime fixture:** current committed
  [x86 manifest](https://github.com/laputa-systems/xld/blob/a18d27b6dd885f487a7a7d65623753e9f6183bae/dev/runtime-fixture/inputs.x86_64.tsv)
  SHA256 `f94a95a2d939863b21cf50eddd562b251d3b3587106b16fcb640f5ecce2352b0`
  contains exactly 1,217 named object entries, 35,138,392 B. ARM manifest
  SHA256 `3fe693c4f32e23a331c904ed9937b65f331a015f9d5d9b6b608314ac5cdb84dc`,
  1,309 objects, 36,718,024 B. The recipe pins XSH runtime object producer
  `8f648bcc3551b26326f8e20861a6cd7dae66917b`, test image
  `sha256:b95d844cc19c1534c80a0ee1908537fca29b9f972cf1dce8d36491669491d80f`,
  rustc 5b7b37aef, musl target, verification profile. Producer source is
  distinct from the XSH interpreter/native runtime used to run XLD.
  On the authorized Docker-capable host with exact pinned image, registry
  and source present, from XLD root:
  ```sh
  TARGET=x86_64 sh dev/runtime-fixture/prepare.sh
  sh dev/runtime-fixture/verify.sh dev/runtime-fixture/inputs.x86_64.tsv \
      .work/tmp/runtime-fixture/objects-x86_64
  TARGET=x86_64 sh dev/runtime-fixture/run.sh
  ```
  No `--update`. Existing script verifies every object digest and uses
  the exact ordered object/CRT/sysroot/library/linker arguments, ELF
  verifier, semantic comparison to mold and actual binary execution. The
  expected stdout is `runtime-fixture codecs=gzip,bzip2,xz,lzma,zstd detected=zstd suffix=zstd index=107 missing=0\n`
  at exit0. To compare native XLD, substitute only the XLD invocation in
  an isolated matched copy of the checked-in harness, same args/cwd/input
  objects, verify byte-identical output against interpreted XLD and keep
  mold semantic/TLS/runtime gates. Measure cold/warm and actual native
  dispatch independently, not from admission alone. **Full fixture/native
  delivery was not run here**: Docker and exact object closure unavailable.
  LAB-14 covers a separate supplemental GNU libxsh_net archive census;
  do not conflate that with the full musl fixture.

All original PR receipts remain intact. The missing original artifacts can
be recovered only from the originating environment or an explicitly
authenticated archive with exact source, toolchain invocation, inputs,
outputs and hashes. If they surface, repeat provenance checks and matched
replay; until then, use current pinned reproducible alternatives and leave
all historical timing and full native product claims held.
