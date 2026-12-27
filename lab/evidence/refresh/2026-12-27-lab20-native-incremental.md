# LAB-20 preregistration: real native package invalidation
Frozen before any new package run (2026-12-27 UTC).

## Hypothesis and disproof
For unchanged source, exact emitter and environment, re-running the real
native package entry point should reproduce all payload bytes and refusal
rows. Publishing only changed staged payloads should preserve inode, size
and nanosecond mtime for identical bytes, without falsely retaining changed
artifacts. Actual local source edits may cascade through global indexes and
spans; quantify rather than promise fine-grained caching. Any byte mismatch
between a candidate publication and the fresh checked package, incorrect
fixture result, omitted tamper detection or nondeterministic same-input
result rejects the candidate. No independent full build, link or performance
claim is allowed by this design.

## Inputs
- XTS `296bb3346211fa91a6b28aeca644ea636430ac5c`, exact codeload archive
  SHA-256 `bdde57014a1eab1e9d38f08740df59dc3d599c02ac51bdebb758b02c27a09fe0`.
  Scanner `src/scanner/scanner.xsh` SHA-256
  `fab47733a0945e05dc84c56c60c101be78666e47215a17830d6ae7792b2da2ca`.
  Extract into owned, fixed absolute directory from verified archive.
- XSH4201 baseline existing native-lex SHA-256
  `abb8fc999fa2ef93d94d3d65fc6d37fb1902aa3eefa85cff05addcc4eb607218`;
  MIR candidate existing native-lex SHA-256
  `d51b566032d61a0c485095e72dfa23efaeec753799040bd922e12cc7339ad9fc`.
  Both are exact pinned Rust nightly 5b7b37aef, GNU x86-64 verification
  products; candidate is prior reviewed isolated Tranche A, not master,
  shipping product, or proof of newer runtime.
- Independent published static Crabc4201 x86 interpreter SHA-256
  `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`.
  Tool hashes checked before/after; shell utilities used only for local
  research orchestration. No Cargo or Forge new work.
- CLI actual `native-lex package src/xts.xsh <existing-directory>`, from
  same fixed XTS cwd/environment for each arm; set XSH_MODULE_PATH to
  extracted source root, XSH_PREPARED_CACHE=off, LC_ALL=C, isolated HOME.
  Direct GNU baseline anchor and MIR candidate are different emitters:
  compare image/sources and admission identities, not identical compiled.rs.
  All primary mutation comparisons use the same candidate emitter.
- Source inspection and existing receipts only before registration; historical
  `image/sources` may depend on cwd, so require equality within this run, not
  historical packaging paths.

## Method, exact edit sequence and controls
1. Fresh pristine baseline-emitter anchor; fresh MIR package into direct
   output D; repeat exact MIR package into D after >=20ms; capture status,
   stdout/refusals, time/CPU/max RSS (descriptive only), all three SHA-256,
   inode/size and ns mtime before/after. Verify byte equality. 
2. Initialize owned candidate publication P from D. MIR package fresh into
   staging S, compare every payload byte and hash against D; stage manifest
   accepted only for exact known emitter/source graph/three payload hashes.
   Prototype publisher checks manifest before any mutation, retains identical
   regular files byte-for-byte, replaces changed regular files by staged
   content; isolated single writer/no live reader. Capture stats before/after
   and equal fresh hashes. Retain output hashes and refuse damaged stage
   before publication. This does not skip checking/preparing/generating.
3. On independently restored original scanner bytes, insert exactly
   `# LAB20 comment-only span shift\n` before
   `export pure identifier_part(c: Str, initial: Bool) -> Bool {`.
   Fresh package, compare and apply conditional stage, all three output
   hashes must match fresh. Check unchanged interpreter fixture result.
4. Restore exact scanner bytes, repackage pristine and validate equality
   with initial pristine. Then replace exactly one
   `return true when !initial and n >= 48 and n <= 57` with
   `return true when !initial and n >= 48 and n <= 56` (same-length actual
   admitted function behavior change; isolated only). Fresh package and
   compare; independent interpreter fixture must change continuation of
   "9" to false while "8" stays true. Restore scanner and repackage pristine.
5. On restored original, add third default parameter to this function:
   `export pure identifier_part(c: Str, initial: Bool, allow_digit: Bool = true) -> Bool {`
   and change its first return condition to
   `return true when !initial and allow_digit and n >= 48 and n <= 57`.
   Existing calls omit default; interpreter default must preserve original
   values, explicit `allow_digit: false` must reject continuation "9".
   Fresh package, compare admission counts/identity/changed generated function
   bodies and global image tables. A refusal is recorded, not suppressed.
6. Restore pristine scanner and run one last actual package; require identical
   original source and fresh package hashes. Record all changed/generated
   file identities and counts (function text blocks with global indices are
   descriptive, not a safe compile unit). On a private stage copy, append a
   byte to compiled.rs after manifest; hash check must reject before any
   destination change; verify publication still exactly original. Never
   execute damaged package.
7. For each mutated source, the independent interpreter witness imports
   actual scanner, calls identifier_part("9", false), identifier_part("8",
   false), identifier_part("9", true), identifier_part("$", true), and the
   newly explicit third argument only in interface arm. No test source is
   part of actual XTS package graph. Actual package success means existing
   preparation/verifier accepted all entry source; no claim linked execution
   of mutated native code.

## Must hold
All exact source hashes and tool hashes verified; every consecutive pristine
package same bytes and admission; candidate publication after valid stages
equals fresh generated bytes; unchanged bytes preserve identity/timestamp
in candidate, tamper must refuse before destination mutation; actual source
interpreter oracle outputs exact. No cache of compiled code reused on only
name/index, no trust sidecar, no solving mismatch by editing the verifier.
We keep global file order and recognize compound image/source/code binding.
No external actions, no real consumer repin, no unapproved spend.

## Budget and stop criteria
At most 10 actual whole-XTS package invocations (anchor, D1, D2, S1,
comment, restore1, body, restore2, interface, final),
10 independent small interpreter invocations max, serial low priority after
shared lane coordination, <=3 minutes aggregate package wall time or first
failed invariant. No rustc build/links, no model calls. Stop if resource
contention or exact #1711/#1709 delivery requires attention. If an input cannot
be obtained, report blocked rather than swap it.

## Decision rule
Refine toward an isolated write-if-content-different product proposal only if
all unchanged bytes preserve stats and every changed valid stage matches
fresh exact artifacts with zero false reuse, all restores/oracles/tamper
controls pass. A changed payload on identical inputs or any stale/admission/
oracle failure -> reject or inconclusive with raw evidence; no performance
inference. A no-op gain in IDE/CI cannot be claimed until separate matched
real Cargo/Forge full executable build/run, including signature and
dependency invalidation, with exact shipping static product and Full
verification. Shard cache remains deferred absent stable per-unit identity
and cross-unit semantic verification.


## Execution deviations (append-only)
- First launch precondition failed before any emitter invocation: Dot Cloud lacks external `/usr/bin/time` (exit 127 from timeout; exact anchor output empty). No package or candidate result was produced. Preserve failed log; use Bash built-in elapsed/user/sys timing instead (no max RSS report) in a fresh isolated workspace. Same preregistered package/oracle/byte/mtime controls and call budget; no eligibility or decision change.


## Results — completed

Ten actual package calls completed, aggregate elapsed 76.714 s (sum of
process wall times; 63.502 s user, 12.768 s system). No timeout, compiler,
link or native-binary execution. Current host contention varied, so the
timings below are descriptive, not a speed comparison or admission proof
for current XSH master.

| Run | Elapsed s | Functions admitted | Changed function text blocks vs pristine MIR | Shared header changed | Native wrapper rows changed |
| --- | ---: | ---: | ---: | --- | ---: |
| Baseline GNU anchor | 10.978 | 316 / 1200 | 82 (different emitter) | yes | different code/entry expressions |
| D1 (pristine MIR) | 8.964 | 316 / 1200 | 0 | no | 0 |
| D2 (direct overwrite) | 9.693 | 316 / 1200 | 0 | no | 0 |
| S1 (staged identical) | 6.350 | 316 / 1200 | 0 | no | 0 |
| Comment-only span shift | 6.853 | 316 / 1200 | 20 | no | 0 |
| Restore 1 | 6.035 | 316 / 1200 | 0 | no | 0 |
| Equal-length actual digit boundary change | 8.246 | 316 / 1200 | 1 | no | 0 |
| Restore 2 | 6.831 | 316 / 1200 | 0 | no | 0 |
| Actual added default argument | 5.831 | 316 / 1200 | 57 | yes | 4 |
| Final restore | 6.933 | 316 / 1200 | 0 | no | 0 |

Count method: split text at top-level `fn xsh_<index>_<name>(` headers and
`pub const NATIVE:`, retaining entire function blocks including whitespace,
then compare by exact generated function identifier. All 316 identities
present in every package; 0 added/removed. The comment insertion changes
source spans of 20 functions without semantic changes; digit edit changes
only `xsh_253_identifier_part` (1/316). The argument change changes 57
generated blocks, global image header, 4 native registration closure
expressions, but not index/name/depth/fallibility metadata. It changes 29
refusal log rows solely by interned `Symbol(number)` ordinals (the raw logs
remain different; normalizing that specific ordinal yields identical
refusal rows). All other refusal logs byte-identical. Metadata equality is
clearly insufficient as a code-reuse key. No claims of safe reusable
function units or caller transitive coverage based on these text counts.

### Exact payload SHA-256

| Arm | image | sources | compiled.rs |
| --- | --- | --- | --- |
| D1, D2, S1, all restores | `08f6540e700e7e119ebe777bc79ca727fe146099d2e48be7131757b8457c5654` | `a9742d8527ce46a32243f029959f24fb5b4b0f2ab723160b1bf422a83ee8a065` | `1ace4b1fff9a877c9f403d9a03800ada4a35768028cee467d6b765d5fbb98209` |
| Comment | `1a6a8361207863b2fe4e3da408e8975c5ac3812672439d66cb2df5babbc8ab86` | `104ecf879054498eab372b3202172c07cf56f88c6895fd1c45830f5e833f82b0` | `7bf3916270181a66bf63c16c3d39e47d9d3c18fc5d53a792949b431536d2df86` |
| Body | `dc679f4c117694f1deb94074e1817ae442865c8315d27f300053e4e4fac26244` | `a973ac59ca482684fa15e337fbfbc1d585bbe7ae034e28ef1af105e9a6b5dcdb` | `5677fd126ec334633466a6d71953cba454b6cbb4ed1447f490f6f1d3fb02ca73` |
| Interface | `4ec4ed43e5f0d0764ded86e3d1eaaee5817aa4f48a671a400334992b5f23e766` | `dddb2ac0c720b820274c37bd4e88728d6152c21c83004bf2006e966cda0f0725` | `d474e7e4e2225c23ea33c8bc11a8694b0d7a1bac769846f5114f3f7e96fd00f0` |

Baseline GNU anchor image/sources bytes and refusal stdout/stderr matched the
MIR anchor exactly. D1/D2/S1/comment/body/restores refusal stdout SHA-256
`6bffd9d061f9bd5cb72677ecd52b9d06857a91cfd8803a7e25b08ebc8a80aa08`;
interface `ed645a318d922780bfea6eb928e334aa59861288bff919ba460bf71e8101d1f1`.
Absolute source paths are embedded, so fresh-directory reproduction requires
within-run equality, not these historical hashes.

### Publication and oracle

Direct repeated package wrote identical bytes but advanced all three mtimes:
image from nanosecond suffix `.859268738` to `.966356219`, sources
`.871267700` to `.010352280`, generated Rust `.875267354` to
`.010352280` (different seconds). Their sizes were 17,431,132; 1,337,782;
465,288 bytes respectively; direct inodes unchanged.

S1 staged publisher retained all 3 files (19,234,202 bytes), exact inode,
size, nanosecond mtime and bytes across all three. Stage hashes checked
before mutation. All 3 payloads replaced on each of the six real
mutation/restore transitions and verified fresh bytes/digest after each;
no file retained when bytes differ. Private tampered compiled.rs stage
failed SHA-256 before any destination mutation (exit 9); all destination
stat and digest rows unchanged. This is single-writer, trusted already
verified fresh stage, **not** a cryptographically authenticated artifact
cache, compound transaction, general path/race defense, or proof that a
stale/forged manifest with altered hashes is rejected. Identity receipts
record emitter/source graph and package payload hashes; the prototype
publisher checks the payload digest manifest in a controlled process, not
arbitrary external identity assertions.

Actual Crabc4201 independent scanner fixture outputs (case order: digit9
continuation, digit8 continuation, digit9 initial, dollar initial;
interface adds explicit allow_digit:false): pristine/comment/final
`true,true,false,true`, body `false,true,false,true`, interface
`true,true,false,true,false`. All statuses zero, empty stderr. Actual
source archive, emitter and interpreter hashes verified both ends;
restored scanner SHA unchanged and full src tree comparison to independently
extracted original showed no difference. No native code from mutated
packages executed or linked.

### Reproduction and boundary

[Replay driver](../../singularity/lab20-native-package/run.sh) retains the
exact control sequence, with only local binary/archive/work directory
paths parameterized after the run. Actual recorded local driver SHA-256
`844c39780a1440403505167bc6722df43ce3c39555334c5900ccf205792c670f`.
Set LAB20_WORK to a new empty directory, LAB20_BASELINE, LAB20_MIR,
LAB20_XSH, LAB20_XTS_ARCHIVE to the four inputs prescribed above, and run
`timeout 180s bash lab/singularity/lab20-native-package/run.sh`. It
verifies pins; emits per-call status/timing/stdout/stderr, each payload
digest/stats/identity, publication decisions, oracle outputs, tamper receipt.
Raw refusal bodies and absolute generated paths are not necessary to the
summary; the full reproduction outputs the local evidence.

The actual package preparation itself took 5.831–10.978 s per call even
for no-op: unchanged file publication alone cannot deliver instant edit-to-run.
The first safe next experiment would separately qualify full Cargo/Forge
build and linked execution with real XTS, proving no compiler invocation
on byte-identical package+runtime/toolchain/environment and correct
rebuild for actual changes. A real independently verified static product
would be required before any shipping claim. Stable per-unit layout, span
and prepared instruction identifiers, whole-bound package identities,
callee signatures/dependency hashes, and complete linking remain
prerequisites to safe partial unit reuse.

**Decision: refine.** A narrowly scoped write-if-content-different
proposal merits real compiler/link qualification, not production
promotion or split-unit adoption yet. The comment and ABI perturbations
show why naive per-function text hashes or name/ordinal lookup at runtime
cannot guarantee a match to a newer image. Prior archive subsecond
figures remain unqualified for real whole XTS.
